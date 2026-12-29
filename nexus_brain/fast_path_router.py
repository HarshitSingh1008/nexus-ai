"""NEXUS AI v6.0-M3 — <50ms Deterministic 0-LLM OS Fast-Path Router."""

from __future__ import annotations

import json
import re
import time
from typing import Any, Dict, Optional

_COMPOUND_RE = re.compile(r"\b(and|then|after|before)\b|[,;?]|https?://", re.IGNORECASE)
_VOL_SET_RE = re.compile(r"^(?:set\s+)?volume\s+(?:to\s+)?(\d{1,3})\s*%?$", re.IGNORECASE)
_BRI_SET_RE = re.compile(r"^(?:set\s+)?brightness\s+(?:to\s+)?(\d{1,3})\s*%?$", re.IGNORECASE)
_ROUTINE_RE = re.compile(r"^run\s+routine\s+([a-zA-Z0-9_\-\s]{2,48})$", re.IGNORECASE)
_FOCUS_RE = re.compile(r"^(?:switch\s+to|focus)\s+([a-zA-Z0-9][a-zA-Z0-9 ._\-]{0,36})$", re.IGNORECASE)
_COPY_CLIP_RE = re.compile(r"^copy\s+(.+?)\s+to\s+clipboard$", re.IGNORECASE)
_FIND_FILE_RE = re.compile(r"^(?:find|locate)\s+file\s+(.{1,60})$", re.IGNORECASE)
_OPEN_APP_RE = re.compile(r"^(?:open|launch|start)\s+([a-zA-Z0-9][a-zA-Z0-9 ._\-]{0,36})$", re.IGNORECASE)
_DISALLOWED_APP_TARGETS = frozenset({"tab", "new tab", "file", "folder", "url", "website", "page", "link"})
_BOOKMARKS = {
    "github": "https://github.com",
    "youtube": "https://www.youtube.com",
    "gmail": "https://mail.google.com",
    "gemini": "https://gemini.google.com",
    "chatgpt": "https://chatgpt.com",
}


def parse_fast_path_intent(
    text: str,
    *,
    memory_store: Any = None,
) -> Optional[Dict[str, Any]]:
    """Parse unambiguous single-intent OS/device/routine command, or return None to defer to LLM."""
    raw = str(text or "").strip()
    if not raw or len(raw) > 120 or _COMPOUND_RE.search(raw):
        return None
    low = " ".join(raw.lower().split())

    # 1. Exact Device Control intents
    exact_device = {
        "mute": {"action": "mute"},
        "mute audio": {"action": "mute"},
        "mute volume": {"action": "mute"},
        "unmute": {"action": "unmute"},
        "unmute audio": {"action": "unmute"},
        "unmute volume": {"action": "unmute"},
        "volume up": {"action": "volume_up"},
        "increase volume": {"action": "volume_up"},
        "volume down": {"action": "volume_down"},
        "decrease volume": {"action": "volume_down"},
        "brightness up": {"action": "brightness_up"},
        "increase brightness": {"action": "brightness_up"},
        "brightness down": {"action": "brightness_down"},
        "decrease brightness": {"action": "brightness_down"},
        "play media": {"action": "media_play_pause"},
        "pause media": {"action": "media_play_pause"},
        "play/pause": {"action": "media_play_pause"},
        "play pause": {"action": "media_play_pause"},
        "pause music": {"action": "media_play_pause"},
        "resume music": {"action": "media_play_pause"},
        "next track": {"action": "media_next"},
        "next song": {"action": "media_next"},
        "previous track": {"action": "media_prev"},
        "prev track": {"action": "media_prev"},
        "previous song": {"action": "media_prev"},
    }
    if low in exact_device:
        return {"kind": "tool", "tool": "device_control", "args": exact_device[low]}

    if m := _VOL_SET_RE.match(low):
        lvl = max(0, min(100, int(m.group(1))))
        return {"kind": "tool", "tool": "device_control", "args": {"action": "set_volume", "level": lvl}}

    if m := _BRI_SET_RE.match(low):
        lvl = max(0, min(100, int(m.group(1))))
        return {"kind": "tool", "tool": "device_control", "args": {"action": "set_brightness", "level": lvl}}

    # 1b. Deterministic local OS fast-paths (window, clipboard, file lookup)
    os_exact = {
        "snap left": "snap_left",
        "snap right": "snap_right",
        "maximize window": "maximize_window",
        "minimize all": "minimize_all",
        "show desktop": "minimize_all",
        "read clipboard": "read_clipboard",
        "what is on my clipboard": "read_clipboard",
        "whats on my clipboard": "read_clipboard",
    }
    if low in os_exact:
        return {"kind": "os", "action": os_exact[low]}
    if m := _FOCUS_RE.match(raw):
        return {"kind": "os", "action": "focus_window", "target": m.group(1).strip()}
    if m := _COPY_CLIP_RE.match(raw):
        return {"kind": "os", "action": "write_clipboard", "text": m.group(1).strip()}
    if m := _FIND_FILE_RE.match(raw):
        return {"kind": "os", "action": "find_file", "query": m.group(1).strip()}

    # 2. Explicit or saved Routine trigger
    if m := _ROUTINE_RE.match(raw):
        return {"kind": "routine", "routine": m.group(1).strip()}

    if memory_store is not None:
        try:
            for rt in memory_store.list_routines() or []:
                rname = str(rt.get("name") or "").strip()
                if rname and rname.lower() == low:
                    return {"kind": "routine", "routine": rname}
        except Exception:
            pass

    # 3. Single Bookmark or App Launch ("open <target>" / "launch <app>")
    if m := _OPEN_APP_RE.match(raw):
        target = m.group(1).strip()
        t_low = target.lower()
        if t_low in _BOOKMARKS:
            return {"kind": "os", "action": "open_bookmark", "url": _BOOKMARKS[t_low]}
        if t_low in _DISALLOWED_APP_TARGETS or "\\" in target or "/" in target:
            return None
        if len(target.split()) <= 3:
            return {"kind": "tool", "tool": "open_application", "args": {"name": target}}

    return None


async def try_fast_path(
    text: str,
    *,
    registry: Any = None,
    clocks: Any = None,
    memory_store: Any = None,
) -> Optional[Dict[str, Any]]:
    """Execute deterministic OS fast-path at 0-LLM cost and record SixClocks telemetry."""
    intent = parse_fast_path_intent(text, memory_store=memory_store)
    if intent is None:
        return None

    from nexus_brain.six_clocks import ActionClockRecord, get_six_clocks

    t0 = time.perf_counter()
    tracker = clocks or get_six_clocks()

    if intent["kind"] == "os":
        from nexus_brain.fast_path_os_actions import execute_os_fast_path

        parsed = execute_os_fast_path(intent)
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 3)
        ok = bool(parsed.get("success"))
        act = str(intent.get("action") or "os_fast_path")
        tracker.record(
            ActionClockRecord(
                tool=f"os:{act}",
                action=act,
                tier=0,
                provider_slot="fast_path_0llm",
                dispatch_ms=elapsed_ms,
                total_ms=elapsed_ms,
                verified=bool(parsed.get("verified", ok)),
                success=ok,
                zero_llm=True,
            )
        )
        return {
            "success": ok,
            "text": str(parsed.get("result") or parsed.get("error") or ("Done." if ok else "OS fast-path failed.")),
            "tool": f"os:{act}",
            "zero_llm": True,
            "elapsed_ms": elapsed_ms,
            "raw": parsed,
        }

    if intent["kind"] == "routine":
        from nexus_brain.routine_compiler import RoutineRunner

        runner = RoutineRunner(memory_store=memory_store, registry=registry)
        out = await runner.run_routine(intent["routine"])
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 3)
        ok = bool(out.get("success"))
        return {
            "success": ok,
            "text": f"Routine '{intent['routine']}' executed ({out.get('steps_executed', 0)} steps)." if ok else str(out.get("error") or "Routine failed"),
            "tool": f"routine:{intent['routine']}",
            "zero_llm": int(out.get("llm_calls", 0)) == 0,
            "elapsed_ms": elapsed_ms,
            "raw": out,
        }

    reg = registry
    if reg is None:
        from nexus_tools.registry import get_tool_registry
        reg = get_tool_registry()

    tool_name = str(intent["tool"])
    tool_args = dict(intent["args"])
    raw_out = await reg.execute(tool_name, tool_args)
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 3)

    parsed: Dict[str, Any]
    if isinstance(raw_out, dict):
        parsed = raw_out
    else:
        try:
            parsed = json.loads(str(raw_out))
        except Exception:
            parsed = {"success": True, "result": str(raw_out), "verified": True}

    ok = bool(parsed.get("success", True))
    tracker.record(
        ActionClockRecord(
            tool=tool_name,
            action=str(tool_args.get("action") or tool_args.get("name") or "fast_path"),
            tier=0,
            provider_slot="fast_path_0llm",
            dispatch_ms=elapsed_ms,
            total_ms=elapsed_ms,
            verified=bool(parsed.get("verified", ok)),
            success=ok,
            zero_llm=True,
        )
    )
    msg = str(parsed.get("result") or parsed.get("error") or ("Done." if ok else "Fast-path failed."))
    return {
        "success": ok,
        "text": msg,
        "tool": tool_name,
        "zero_llm": True,
        "elapsed_ms": elapsed_ms,
        "raw": parsed,
    }


async def maybe_handle_fast_path(
    text: str,
    *,
    ws_server: Any = None,
    state_cb: Any = None,
    subtitle_cb: Any = None,
) -> Optional[str]:
    """Run try_fast_path() and emit HUD tool/subtitle/idle events when a 0-LLM intent matches."""
    fp = await try_fast_path(text)
    if fp is None:
        return None
    from nexus_overlay.event_bridge import emit_final_reply, emit_tool_event

    reply = str(fp.get("text") or "Done.")
    emit_tool_event(
        str(fp.get("tool") or "fast_path"),
        "success" if fp.get("success") else "error",
        duration_ms=float(fp.get("elapsed_ms") or 0.0),
        ws=ws_server,
    )
    emit_final_reply(reply, ws=ws_server, subtitle_cb=subtitle_cb, state_cb=state_cb, set_idle=True)
    return reply
