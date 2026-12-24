"""Agentic video learning via Gemini video understanding (YouTube URLs & local .mp4/.webm)."""

from __future__ import annotations

import json
import logging
import os
import re
from pathlib import Path
from typing import Any, Callable, Dict, Optional

logger = logging.getLogger("nexus.video_learner")


def _get_api_key() -> Optional[str]:
    key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if key:
        return key
    try:
        from nexus_config.settings import get_settings

        s = get_settings()
        return getattr(s, "GEMINI_API_KEY", None) or getattr(s, "GOOGLE_API_KEY", None)
    except Exception:
        return None


def _parse_video_response(raw: str) -> Dict[str, Any]:
    m = re.search(r"\{.*\}", str(raw or ""), re.S)
    if m:
        try:
            obj = json.loads(m.group(0))
            if isinstance(obj, dict):
                return {
                    "summary": str(obj.get("summary") or ""),
                    "steps": list(obj.get("steps") or []),
                    "raw_notes": str(obj.get("raw_notes") or raw),
                }
        except Exception:
            pass
    return {"summary": str(raw or "").strip()[:500], "steps": [], "raw_notes": str(raw or "").strip()}


def watch_video(
    url: str,
    goal: str = "",
    *,
    client_factory: Optional[Callable[..., Any]] = None,
) -> Dict[str, Any]:
    """Ingest a YouTube URL or local video file via Gemini and extract timestamped steps."""
    src = str(url or "").strip()
    if not src:
        return {"success": False, "error": "url (YouTube URL or local video path) is required"}

    is_yt = bool(re.match(r"^https?://(www\.)?(youtube\.com|youtu\.be)/", src, re.I))
    local_path: Optional[Path] = None
    if not is_yt:
        if re.match(r"^https?://", src, re.I):
            return {"success": False, "error": "Only YouTube URLs or local .mp4/.webm/.mov paths are supported"}
        local_path = Path(src).expanduser()
        if not local_path.exists() or not local_path.is_file():
            return {"success": False, "error": f"Video file not found: {src}"}
        if local_path.stat().st_size > 100 * 1024 * 1024:
            return {"success": False, "error": "Video file exceeds 100 MB limit"}

    api_key = _get_api_key()
    if not api_key and client_factory is None:
        return {"success": False, "error": "GEMINI_API_KEY is not configured for watch_video"}

    from google import genai
    from google.genai import types

    client = client_factory(api_key=api_key) if client_factory is not None else genai.Client(api_key=api_key)
    prompt = (
        f"Goal: {goal.strip() or 'Extract every actionable configuration or workflow step shown in this video.'}\n"
        "Watch the video carefully and read all on-screen text, values, and actions.\n"
        'Return ONLY valid JSON: {"summary": "<concise summary>", '
        '"steps": [{"timestamp": "MM:SS", "action": "<exact step and values>"}], '
        '"raw_notes": "<all exact values/tokens observed>"}.'
    )

    uploaded_file = None
    try:
        if is_yt:
            video_part = types.Part.from_uri(file_uri=src, mime_type="video/mp4")
        else:
            assert local_path is not None
            ext = local_path.suffix.lower()
            mime = "video/webm" if ext == ".webm" else ("video/quicktime" if ext == ".mov" else "video/mp4")
            size = local_path.stat().st_size
            if size <= 18 * 1024 * 1024:
                video_part = types.Part.from_bytes(data=local_path.read_bytes(), mime_type=mime)
            else:
                uploaded_file = client.files.upload(file=str(local_path))
                video_part = uploaded_file

        models = [
            os.environ.get("NEXUS_VIDEO_MODEL", "").strip() or "gemini-2.5-flash",
            "gemini-3.8-flash",
        ]
        last_err: Optional[Exception] = None
        for model in dict.fromkeys(models):
            try:
                resp = client.models.generate_content(
                    model=model,
                    contents=[video_part, prompt],
                    config=types.GenerateContentConfig(temperature=0.0, max_output_tokens=1024),
                )
                text = str(getattr(resp, "text", "") or "")
                if text:
                    parsed = _parse_video_response(text)
                    return {"success": True, "source": src, "model": model, **parsed}
            except Exception as exc:
                last_err = exc
                continue
        return {"success": False, "error": f"watch_video failed: {last_err}"}
    finally:
        if uploaded_file is not None:
            try:
                client.files.delete(name=uploaded_file.name)
            except Exception:
                pass
