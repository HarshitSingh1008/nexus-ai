"""NEXUS AI v6.3 — Opt-In Full-Duplex Peer Mode (gemini-live-duplex-1 over v1beta Interactions)."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from typing import Any, Dict, Optional

logger = logging.getLogger("nexus.duplex")

_ALLOWED_DUPLEX_LEVELS = frozenset({"low", "medium", "high"})


@dataclass
class DuplexSessionConfig:
    """Validated configuration for opt-in gemini-live-duplex-1 Live Interactions."""

    duplex_mode: bool = False
    model: str = ""
    api_version: str = "v1beta"
    thinking_level: str = "low"
    max_video_fps: float = 1.0

    def __post_init__(self) -> None:
        if not self.model:
            from nexus_config.model_registry import get_model_registry

            self.model = get_model_registry().get_model("gemini", "duplex", "gemini-live-duplex-1")
        self.api_version = "v1beta"
        lvl = str(self.thinking_level or "low").strip().lower()
        # gemini-live-duplex-1 rejects 'minimal' with INVALID_ARGUMENT
        self.thinking_level = lvl if lvl in _ALLOWED_DUPLEX_LEVELS else "low"
        self.max_video_fps = max(0.1, min(1.0, float(self.max_video_fps or 1.0)))


class DuplexSession:
    """Manages gemini-live-duplex-1 constraints: 1 FPS video throttle, epoch gate & complete() teardown."""

    def __init__(self, config: Optional[DuplexSessionConfig] = None) -> None:
        self.config = config or DuplexSessionConfig()
        self._last_video_ts: float = 0.0
        self._cancel_epoch: int = 0
        self._interaction: Any = None
        self.captions: Dict[str, Dict[str, Any]] = {}

    def should_send_video_frame(self, *, now: Optional[float] = None) -> bool:
        """Throttle input.video.append to <= 1.0 FPS client-side."""
        ts = float(now if now is not None else time.monotonic())
        min_interval = 1.0 / max(0.1, float(self.config.max_video_fps))
        if self._last_video_ts > 0.0 and (ts - self._last_video_ts) < min_interval:
            return False
        self._last_video_ts = ts
        return True

    @staticmethod
    def build_video_event(jpeg_b64: str) -> Dict[str, Any]:
        return {
            "event_type": "input.video.append",
            "mime_type": "image/jpeg",
            "data": str(jpeg_b64 or ""),
        }

    def begin_tool_epoch(self) -> int:
        return int(self._cancel_epoch)

    def bump_cancel_epoch(self) -> int:
        self._cancel_epoch += 1
        return int(self._cancel_epoch)

    def is_tool_epoch_valid(self, epoch: int) -> bool:
        return int(epoch) == int(self._cancel_epoch)

    def handle_transcript_event(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """Track overlapping user/model transcript events into rolling caption buffer."""
        source = str(event.get("source") or "model").lower()
        spk = "user" if source == "user" else "nexus"
        tid = str(event.get("transcript_id") or "")
        text = str(event.get("text") or "")
        prev = self.captions.get(spk)
        if prev and tid and prev.get("transcript_id") == tid:
            combined = (str(prev.get("text") or "") + text)[:800]
        else:
            combined = text[:800]
        entry = {"speaker": spk, "transcript_id": tid, "text": combined, "ts": time.time()}
        self.captions[spk] = entry
        from nexus_overlay.event_bridge import emit_rolling_caption

        emit_rolling_caption(spk, combined, reset=True)
        return entry

    async def close(self) -> None:
        """Always call complete() on teardown so idle sessions never linger 60s."""
        inter = self._interaction
        self._interaction = None
        if inter is not None:
            complete_fn = getattr(inter, "complete", None)
            if callable(complete_fn):
                try:
                    await complete_fn()
                except Exception as exc:
                    logger.debug("Duplex interaction.complete() failed: %s", exc)
