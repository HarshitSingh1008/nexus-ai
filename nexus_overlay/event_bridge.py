"""Unified overlay event bridge for captions, tool spectrum events, and final replies."""

from __future__ import annotations

from typing import Any


def _resolve_cursor(cursor: Any = None) -> Any:
    if cursor is not None:
        return cursor
    try:
        from nexus_ui.agent_cursor import get_agent_cursor

        return get_agent_cursor()
    except Exception:
        return None


def _emit_ws_subtitle(ws: Any, speaker: str, text: str, *, reset: bool = True) -> None:
    if ws is None or not text:
        return
    if hasattr(ws, "send_subtitle_update"):
        ws.send_subtitle_update(speaker, text, reset=reset)
    elif hasattr(ws, "send_subtitle"):
        ws.send_subtitle(speaker, text, reset=reset)


def _emit_ws_state(ws: Any, state: str) -> None:
    if ws is None:
        return
    if hasattr(ws, "send_state"):
        ws.send_state(state)
    elif hasattr(ws, "set_state"):
        ws.set_state(state)


def emit_rolling_caption(
    speaker: str,
    text: str,
    *,
    cursor: Any = None,
    ws: Any = None,
    badge: str = "",
    reset: bool = True,
) -> None:
    """Broadcast a rolling caption to both the floating AgentCursor and WebSocket HUD."""
    clean = str(text or "").strip()
    if not clean:
        return
    spk = str(speaker or "nexus").strip().lower()
    cur = _resolve_cursor(cursor)
    if cur is not None and hasattr(cur, "set_rolling_caption"):
        try:
            cur.set_rolling_caption(spk, clean, badge=badge, reset=reset)
        except Exception:
            pass
    try:
        _emit_ws_subtitle(ws, spk, clean, reset=reset)
    except Exception:
        pass


def emit_tool_event(
    tool: str,
    status: str,
    detail: str = "",
    *,
    duration_ms: float = 0.0,
    ws: Any = None,
) -> None:
    """Broadcast a tool execution spectrum event to the HUD WebSocket server."""
    if ws is None or not hasattr(ws, "send_tool_event"):
        return
    try:
        ws.send_tool_event(str(tool or "tool"), str(status or "running"), duration_ms=float(duration_ms or 0.0), detail=str(detail or ""))
    except TypeError:
        ws.send_tool_event(str(tool or "tool"), str(status or "running"), float(duration_ms or 0.0))
    except Exception:
        pass


def emit_final_reply(
    text: str,
    *,
    ws: Any = None,
    cursor: Any = None,
    subtitle_cb: Any = None,
    state_cb: Any = None,
    set_idle: bool = True,
    badge: str = "",
) -> None:
    """Emit a final assistant reply across subtitle callback, HUD WS, cursor, and idle state."""
    clean = str(text or "").strip()
    if clean:
        if callable(subtitle_cb):
            try:
                subtitle_cb(clean)
            except Exception:
                pass
        emit_rolling_caption("nexus", clean, cursor=cursor, ws=ws, badge=badge, reset=True)
    if set_idle:
        if callable(state_cb):
            try:
                state_cb("idle")
            except Exception:
                pass
        try:
            _emit_ws_state(ws, "idle")
        except Exception:
            pass
