"""NEXUS AI v6.0-M0 — Read-only Gemini API capability probe.

Tests configured api_key_pool slots against candidate v6 models and Live endpoints.
Logs ONLY slot numbers (slot=1, slot=2) — NEVER raw API keys or env dumps.
"""

from __future__ import annotations

import asyncio
import importlib.metadata
import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _load_env_quietly() -> None:
    try:
        from dotenv import load_dotenv
        for env_path in (ROOT / ".env", Path.home() / ".nexus_ai" / ".env"):
            if env_path.is_file():
                load_dotenv(env_path, override=False)
    except Exception:
        pass


def _classify_error(exc: BaseException) -> Tuple[str, str]:
    msg = str(exc or "").strip()
    low = msg.lower()
    for code in ("403", "404", "429", "400", "401", "503"):
        if code in low:
            short = msg.splitlines()[0][:70]
            return code, f"{type(exc).__name__}: {short}"
    if "not found" in low or "is not supported" in low:
        return "404", f"{type(exc).__name__}: {msg.splitlines()[0][:70]}"
    if "quota" in low or "rate" in low or "resource_exhausted" in low:
        return "429", f"{type(exc).__name__}: {msg.splitlines()[0][:70]}"
    if "permission" in low or "forbidden" in low:
        return "403", f"{type(exc).__name__}: {msg.splitlines()[0][:70]}"
    return "ERR", f"{type(exc).__name__}: {msg.splitlines()[0][:70]}"


def _probe_generate(client: Any, model: str, thinking_level: Optional[str] = None) -> Tuple[str, float, str]:
    from google.genai import types

    t0 = time.perf_counter()
    try:
        cfg_kwargs: Dict[str, Any] = {"max_output_tokens": 256, "temperature": 0.0}
        if thinking_level and hasattr(types, "ThinkingConfig"):
            cfg_kwargs["thinking_config"] = types.ThinkingConfig(thinking_level=thinking_level)
        resp = client.models.generate_content(
            model=model,
            contents="Reply with one word: OK",
            config=types.GenerateContentConfig(**cfg_kwargs),
        )
        ms = (time.perf_counter() - t0) * 1000.0
        txt = str(getattr(resp, "text", "") or "").strip().replace("\n", " ")[:24]
        return "OK", ms, f"text={txt!r}"
    except Exception as exc:
        ms = (time.perf_counter() - t0) * 1000.0
        status, detail = _classify_error(exc)
        return status, ms, detail


async def _probe_live_connect(api_key: str, model: str) -> Tuple[str, float, str]:
    from google import genai
    from google.genai import types

    t0 = time.perf_counter()
    client = genai.Client(api_key=api_key, http_options={"api_version": "v1beta", "timeout": 10000})
    cfg = types.LiveConnectConfig(response_modalities=["AUDIO"])
    try:
        async with asyncio.timeout(8.0):
            async with client.aio.live.connect(model=model, config=cfg):
                ms = (time.perf_counter() - t0) * 1000.0
                return "OK", ms, "BidiGenerateContent handshake ok"
    except Exception as exc:
        ms = (time.perf_counter() - t0) * 1000.0
        status, detail = _classify_error(exc)
        return status, ms, detail


def _list_visible_models(client: Any) -> Dict[str, str]:
    visible: Dict[str, str] = {}
    try:
        for m in client.models.list():
            name = str(getattr(m, "name", "") or "")
            short = name.removeprefix("models/")
            methods = ",".join(getattr(m, "supported_actions", None) or [])
            visible[short] = methods or "listed"
    except Exception as exc:
        visible["__error__"] = _classify_error(exc)[1]
    return visible


def main() -> int:
    _load_env_quietly()
    os.environ.setdefault("NEXUS_HEADLESS", "1")
    from google import genai
    from nexus_brain.api_key_pool import get_api_key_pool

    sdk_ver = importlib.metadata.version("google-genai")
    pool = get_api_key_pool()
    slots = getattr(pool, "_slots", []) or []

    print(f"google-genai SDK version: {sdk_ver}")
    print(f"Configured key slots: {len(slots)}")
    if not slots:
        print("No API keys configured in environment / .env.")
        return 1

    gen_models: List[Tuple[str, Optional[str]]] = [
        ("gemini-helium", "minimal"),
        ("gemini-helium", "medium"),
        ("gemini-4-hydrogen", None),
        ("gemini-4-neon", None),
        ("gemini-3.8-flash", None),
        ("gemini-3.5-flash-lite", None),
    ]
    live_models = ["gemini-live-1", "gemini-4-live"]
    catalog_models = [
        "gemini-live-1",
        "gemini-4-live",
        "gemini-live-duplex-1",
        "gemini-decision-2",
    ]

    rows: List[Tuple[str, str, str, str, str, str]] = []
    catalog_rows: List[Tuple[str, str, str]] = []

    for idx, entry in enumerate(slots, start=1):
        slot_num = entry.get("slot", idx) if isinstance(entry, dict) else idx
        slot_label = f"slot {slot_num}"
        api_key = entry["key"] if isinstance(entry, dict) else entry.api_key
        client = genai.Client(api_key=api_key, http_options={"api_version": "v1beta", "timeout": 10000})

        print(f"Probing {slot_label}...", flush=True)
        visible = _list_visible_models(client)
        for cm in catalog_models:
            if "__error__" in visible:
                catalog_rows.append((cm, slot_label, f"ERR ({visible['__error__']})"))
            elif cm in visible:
                catalog_rows.append((cm, slot_label, f"VISIBLE ({visible[cm]})"))
            else:
                catalog_rows.append((cm, slot_label, "NOT_LISTED"))

        for gm, tlevel in gen_models:
            label = f"{gm} ({tlevel})" if tlevel else gm
            print(f"  generate_content {label}...", flush=True)
            status, ms, detail = _probe_generate(client, gm, thinking_level=tlevel)
            rows.append((label, slot_label, "generate_content", status, f"{ms:.0f}", detail))

        for lm in live_models:
            print(f"  live.connect {lm}...", flush=True)
            status, ms, detail = asyncio.run(_probe_live_connect(api_key, lm))
            rows.append((lm, slot_label, "aio.live.connect", status, f"{ms:.0f}", detail))

    print("\n### Model Probe Results")
    print("| Model | Key Slot | Endpoint | Status | Latency (ms) | Detail |")
    print("| --- | --- | --- | --- | --- | --- |")
    for model, slot_label, kind, status, ms_str, detail in rows:
        print(f"| `{model}` | {slot_label} | `{kind}` | **{status}** | {ms_str} | {detail} |")

    print("\n### Model Catalog Visibility (`client.models.list()`)")
    print("| Model | Key Slot | Catalog Status |")
    print("| --- | --- | --- |")
    for cm, slot_label, cstatus in catalog_rows:
        print(f"| `{cm}` | {slot_label} | {cstatus} |")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
