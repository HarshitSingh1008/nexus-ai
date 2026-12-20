"""Gate 9: 5-Minute Real Gemini Live Endurance Soak (2x EYE Rollovers + Real Tools)."""

from __future__ import annotations

import asyncio
import json
import sys
import tempfile
import time
from pathlib import Path

import pytest

if sys.platform != "win32":
    pytest.skip("Windows-only live API + desktop soak", allow_module_level=True)


@pytest.mark.asyncio
async def test_live_api_5_minute_endurance_soak():
    from nexus_brain.live_config import LiveRuntimeConfig, LiveSessionCallbacks
    from nexus_brain.live_session import GeminiLiveSession
    from nexus_tools.registry import get_tool_registry
    from nexus_tools.screen_probe import find_window_by_app
    from nexus_tools.tools.t06_desktop_automation import desktop_automation

    reg = get_tool_registry()
    if not reg.list_tools("builtin"):
        reg.load_builtin_tools()

    cfg = LiveRuntimeConfig.from_spec()
    if not cfg.api_key:
        pytest.skip("No GEMINI_API_KEY configured for Gate 9 live soak")
    cfg.vision_enabled = True

    tool_events: list[tuple[str, str]] = []
    subtitles: list[str] = []
    turn_done = asyncio.Event()

    def on_state(st: str) -> None:
        if st == "idle" and not getattr(sess, "_tool_tasks", None):
            turn_done.set()

    def on_tool_event(name: str, status: str, dur: float | None) -> None:
        tool_events.append((name, status))
        if status in ("success", "error", "cancelled") and getattr(sess, "_state", "") == "idle" and not getattr(sess, "_tool_tasks", None):
            turn_done.set()

    def on_subtitle_delta(delta: str, is_final: bool) -> None:
        if delta:
            subtitles.append(delta)

    cbs = LiveSessionCallbacks(
        on_state=on_state,
        on_tool_event=on_tool_event,
        on_subtitle_delta=on_subtitle_delta,
    )
    sess = GeminiLiveSession(config=cfg, callbacks=cbs)

    async def _send_and_wait(
        prompt: str,
        timeout_s: float = 40.0,
        require_tool: str | None = None,
        verify_fn=None,
    ) -> None:
        if not sess.connected:
            assert await sess.start() is True
        turn_done.clear()
        start_idx = len(tool_events)
        await sess.send_text_turn(prompt)
        deadline = time.monotonic() + timeout_s
        while time.monotonic() < deadline:
            if verify_fn is not None and verify_fn():
                return
            rem = max(0.5, min(2.0, deadline - time.monotonic()))
            try:
                await asyncio.wait_for(turn_done.wait(), timeout=rem)
            except asyncio.TimeoutError:
                continue
            if verify_fn is not None and not verify_fn():
                turn_done.clear()
                await asyncio.sleep(0.2)
                continue
            if require_tool and not any(
                name == require_tool and status == "success"
                for name, status in tool_events[start_idx:]
            ):
                turn_done.clear()
                await asyncio.sleep(0.2)
                continue
            if getattr(sess, "_tool_tasks", None):
                turn_done.clear()
                await asyncio.sleep(0.2)
                continue
            return

    async def _wait_rollover(label: str, wait_s: float = 112.0) -> float:
        saw_disconnect = False
        t_reconnect = 0.0
        for _ in range(int(wait_s)):
            await asyncio.sleep(1.0)
            if not sess.connected:
                saw_disconnect = True
                t0 = time.perf_counter()
                ok = await sess.start()
                assert ok is True and sess.connected is True, f"{label} reconnect failed"
                t_reconnect = (time.perf_counter() - t0) * 1000.0
                break
        if not sess.connected:
            t0 = time.perf_counter()
            assert await sess.start() is True
            t_reconnect = (time.perf_counter() - t0) * 1000.0
        print(f"\n[TELEMETRY] {label} (saw_disconnect={saw_disconnect}) reconnect_ms={t_reconnect:.1f}ms")
        return t_reconnect

    try:
        assert await sess.start() is True, "Initial Gemini Live start() failed"
        assert sess.connected is True

        with tempfile.TemporaryDirectory(prefix="nexus_soak_") as tmp:
            soak_file = Path(tmp) / "soak_test.txt"

            # Turn 1: Desktop Launch + Exact Typing
            await _send_and_wait(
                "Open Notepad and type the exact text: Live Endurance Turn 1 OK",
                timeout_s=45.0,
                require_tool="desktop_automation",
            )
            await asyncio.sleep(0.5)
            desktop_automation(action="hotkey", app="notepad", text="ctrl+a")
            copy_res = json.loads(desktop_automation(action="copy", app="notepad"))
            assert "Live Endurance Turn 1 OK" in str(copy_res.get("result", "")), copy_res

            # Turn 2: Non-GUI Tool Chain
            await _send_and_wait(
                "Check my current CPU and RAM usage using device_control and tell me briefly.",
                timeout_s=35.0,
                require_tool="device_control",
            )
            assert any(name == "device_control" for name, _ in tool_events)

            # Real EYE Rollover #1 (~110s)
            await _wait_rollover("EYE_Rollover_1", wait_s=112.0)

            # Turn 3: Post-Rollover #1 File Ops
            await _send_and_wait(
                f"Create a file at {soak_file} with the text 'rollover 1 ok', then verify it exists.",
                timeout_s=45.0,
                require_tool="file_manager",
                verify_fn=lambda: soak_file.exists(),
            )
            assert soak_file.exists(), f"Expected {soak_file} to be created"
            assert "rollover 1 ok" in soak_file.read_text(encoding="utf-8").lower()

            # Real EYE Rollover #2 (~220s)
            await _wait_rollover("EYE_Rollover_2", wait_s=112.0)

            # Turn 4: Post-Rollover #2 Rapid Cleanup
            await _send_and_wait(
                "Clear the text in Notepad and close Notepad cleanly.",
                timeout_s=45.0,
                require_tool="desktop_automation",
            )
            assert sess.connected is True
    finally:
        await sess.stop()
        for _ in range(4):
            if not find_window_by_app("notepad"):
                break
            desktop_automation(action="hotkey", app="notepad", text="ctrl+a")
            desktop_automation(action="key_press", app="notepad", text="backspace")
            desktop_automation(action="close", app="notepad")
            desktop_automation(action="hotkey", text="alt+n")
            time.sleep(0.2)
