"""Contract & regression tests for Stage 1 Production Rebuild."""

from __future__ import annotations

import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest


def test_build_tool_declarations_matches_canonical_registry():
    from nexus_brain.live_session import build_tool_declarations
    from nexus_tools.registry import CANONICAL_LLM_TOOLS, get_tool_registry

    reg = get_tool_registry()
    decls = build_tool_declarations()
    decl_names = {
        fn.name
        for tool in decls
        for fn in (getattr(tool, "function_declarations", None) or [])
    }
    assert decl_names == set(CANONICAL_LLM_TOOLS)
    for name in CANONICAL_LLM_TOOLS:
        assert reg.get_tool(name) is not None, f"Missing canonical tool {name} in ToolRegistry"
    assert len(decl_names) == 12


def test_normalize_tool_input_aliases_and_int_coercion():
    from nexus_tools.registry import ToolRegistry

    def dummy_tool(
        action: str = "click",
        window_title: str = "",
        x: int = 0,
        y: int = 0,
        to_x: int = 0,
        to_y: int = 0,
        scroll_amount: int = 0,
        keys: str = "",
        text: str = "",
    ):
        return action

    normalized = ToolRegistry._normalize_tool_input(
        dummy_tool,
        {
            "operation": "drag",
            "title": "Notepad",
            "start_x": "100.0",
            "start_y": 200.7,
            "end_x": "300",
            "end_y": 400.2,
            "amount": "-3.0",
            "shortcut": "ctrl+c",
            "content": "hello",
        },
    )
    assert normalized["action"] == "drag"
    assert normalized["window_title"] == "Notepad"
    assert normalized["x"] == 100 and isinstance(normalized["x"], int)
    assert normalized["y"] == 200 and isinstance(normalized["y"], int)
    assert normalized["to_x"] == 300 and isinstance(normalized["to_x"], int)
    assert normalized["to_y"] == 400 and isinstance(normalized["to_y"], int)
    assert normalized["scroll_amount"] == -3 and isinstance(normalized["scroll_amount"], int)
    assert normalized["keys"] == "ctrl+c"
    assert normalized["text"] == "hello"


def test_action_risk_classifier_rules_and_delete_only_policy():
    from nexus_brain.action_policy import ActionRiskClassifier, RiskLevel

    classifier = ActionRiskClassifier()
    desktop_rules = classifier._RULES["desktop_automation"]
    for act in (
        "click",
        "double_click",
        "right_click",
        "type",
        "key_press",
        "press",
        "hotkey",
        "scroll",
        "scroll_down",
        "scroll_up",
        "mouse_move",
        "drag",
        "mouse_drag",
        "copy",
        "paste",
        "clipboard_read",
        "clipboard_write",
        "close",
        "focus",
        "list_windows",
        "minimize",
        "maximize",
        "snap_left",
        "snap_right",
    ):
        assert act in desktop_rules, f"Missing desktop_automation rule for {act}"

    probe_rules = classifier._RULES["screen_probe"]
    for act in ("foreground", "see", "snapshot", "controls", "ocr", "find_text", "query", "search", "find", "privacy_check", "set_of_mark"):
        assert act in probe_rules, f"Missing screen_probe rule for {act}"
        assert probe_rules[act] == RiskLevel.READ_ONLY

    assert not ActionRiskClassifier.requires_approval("desktop_automation", "drag", approval_mode="delete_only")
    assert not ActionRiskClassifier.requires_approval("file_manager", "write", approval_mode="delete_only")
    assert ActionRiskClassifier.requires_approval("file_manager", "delete", approval_mode="delete_only")


@pytest.mark.asyncio
async def test_desktop_automation_and_screen_probe_actions_via_registry():
    from nexus_tools.registry import get_tool_registry

    reg = get_tool_registry()

    ok_json = json.dumps({"success": True, "ok": True})
    fake_probe = {
        "success": True,
        "foreground": {"title": "MockWin", "process": "mock.exe"},
        "text": "mock",
        "elements": [],
    }
    fake_pg = MagicMock()
    fake_pg.position.return_value = (10, 20)

    with (
        patch.dict("sys.modules", {"pyautogui": fake_pg}),
        patch("nexus_tools.tools.t06_desktop_automation._get_desktop_control_mode", return_value="drive"),
        patch("nexus_tools.screen_probe.win32_click_at", return_value=(True, "")),
        patch("nexus_tools.screen_probe.win32_type_unicode", return_value=(True, "")),
        patch("nexus_tools.screen_probe.win32_drag", return_value=(True, "")),
        patch("nexus_tools.screen_probe.win32_hotkey", return_value=(True, "")),
        patch("nexus_tools.tools.t10_window_manager.window_manager", return_value=ok_json),
        patch("nexus_tools.tools.t11_clipboard_manager.clipboard_manager", return_value=ok_json),
        patch("nexus_tools.screen_probe.see_screen", return_value=fake_probe),
        patch("nexus_tools.screen_probe.find_text_on_screen", return_value=fake_probe),
        patch("nexus_tools.screen_probe.get_foreground_window", return_value=fake_probe),
        patch("nexus_tools.screen_probe.list_foreground_controls", return_value=fake_probe),
        patch("nexus_tools.screen_probe.ocr_screen_image", return_value=fake_probe),
        patch("nexus_tools.screen_probe.check_vision_egress", return_value={"allowed": True}),
        patch("nexus_tools.screen_probe.build_set_of_mark", return_value={"elements": [], "jpeg": b""}),
        patch("nexus_tools.screen_probe.push_som_to_live_session", return_value=True),
    ):
        for params in (
            {"action": "click", "x": 10, "y": 20},
            {"action": "double_click", "x": 10, "y": 20},
            {"action": "right_click", "x": 10, "y": 20},
            {"action": "type", "text": "abc"},
            {"action": "key_press", "keys": "enter"},
            {"action": "press", "keys": "tab"},
            {"action": "hotkey", "keys": "ctrl+c"},
            {"action": "scroll", "x": 10, "y": 20, "scroll_amount": 3},
            {"action": "scroll_down", "scroll_amount": 3},
            {"action": "scroll_up", "scroll_amount": 3},
            {"action": "mouse_move", "x": 10, "y": 20},
            {"action": "drag", "x": 10, "y": 20, "to_x": 30, "to_y": 40},
            {"action": "copy"},
            {"action": "paste"},
            {"action": "clipboard_read"},
            {"action": "clipboard_write", "text": "hi"},
            {"action": "close", "window_title": "MockWin"},
            {"action": "focus", "window_title": "MockWin"},
            {"action": "list_windows"},
            {"action": "minimize", "window_title": "MockWin"},
            {"action": "maximize", "window_title": "MockWin"},
            {"action": "snap_left", "window_title": "MockWin"},
            {"action": "snap_right", "window_title": "MockWin"},
        ):
            res = await reg.execute("desktop_automation", params)
            assert res is not None

        for params in (
            {"action": "foreground"},
            {"action": "see"},
            {"action": "snapshot"},
            {"action": "controls"},
            {"action": "ocr"},
            {"action": "find_text", "query": "Mock"},
            {"action": "query", "query": "Mock"},
            {"action": "search", "query": "Mock"},
            {"action": "find", "query": "Mock"},
            {"action": "privacy_check"},
            {"action": "set_of_mark"},
        ):
            res = await reg.execute("screen_probe", params)
            assert res is not None


@pytest.mark.asyncio
async def test_live_session_cancellation_real_name_and_disconnect_cleanup():
    from nexus_brain.live_session import GeminiLiveSession, LiveSessionCallbacks

    events = []
    mgr = GeminiLiveSession(
        callbacks=LiveSessionCallbacks(
            on_tool_event=lambda name, status, payload=None: events.append((name, status)),
        ),
    )

    async def slow_tool():
        await asyncio.sleep(10)

    t = asyncio.create_task(slow_tool())
    mgr._tool_tasks["call_999"] = t
    mgr._tool_call_names["call_999"] = "desktop_automation"

    await mgr._handle_tool_cancellation(SimpleNamespace(ids=["call_999"]))
    assert ("desktop_automation", "cancelled") in events

    t2 = asyncio.create_task(slow_tool())
    mgr._tool_tasks["call_1000"] = t2
    mgr._tool_call_names["call_1000"] = "screen_probe"
    mgr._state = "thinking"

    await mgr._handle_disconnect(RuntimeError("drop"))
    assert mgr._tool_tasks == {}
    assert mgr._tool_call_names == {}
    assert mgr._state == "idle"
    assert ("screen_probe", "cancelled") in events


@pytest.mark.asyncio
async def test_live_session_rollover_clears_resumption_handle():
    from nexus_brain.live_session import GeminiLiveSession

    mgr = GeminiLiveSession()
    mgr._session = MagicMock()
    mgr._vision_watch_enabled = True
    mgr._private_mode = False
    mgr._resumption_handle = "stale-handle-123"
    mgr._video_session_started_at = 0.0  # force immediate rollover (>110s elapsed)

    seen_handles = []

    async def fake_start():
        seen_handles.append(mgr._resumption_handle)
        mgr._vision_watch_enabled = False  # exit loop after one rollover

    with (
        patch.object(mgr, "_handle_disconnect", new=AsyncMock()),
        patch.object(mgr, "start", side_effect=fake_start),
        patch.object(mgr, "_send_one_screen_frame", new=AsyncMock(return_value=True)),
        patch("asyncio.sleep", new=AsyncMock()),
    ):
        await mgr._vision_watch_loop()

    assert seen_handles == [None]


def test_wake_word_routes_exclusively_to_live_when_connected():
    from nexus_audio.wake_word import WakeWordEvent, WakeWordState
    from nexus_overlay.core_integration import OverlayIntegration

    overlay = OverlayIntegration.__new__(OverlayIntegration)
    overlay._current_state = "idle"
    overlay._hold_active = False
    overlay._private_mode = False
    overlay._tts_engine = None
    overlay._process_text_input = AsyncMock()
    overlay.summon_overlay = MagicMock()
    overlay.set_state = MagicMock()

    dispatched = []
    overlay._run_coro_threadsafe = lambda coro: (dispatched.append(coro), coro.close())

    live = MagicMock()
    live.connected = True
    live._state = "idle"
    live.activity_active = False
    live.is_playing.return_value = False
    live.hold_activity = AsyncMock()
    live.send_text_turn = AsyncMock()
    overlay._live_session = live

    daemon = MagicMock()
    daemon._callback = None
    captured_cb = {}
    captured_busy = {}
    daemon.set_callback.side_effect = lambda cb: captured_cb.setdefault("fn", cb)
    daemon.set_busy_callback.side_effect = lambda cb: captured_busy.setdefault("fn", cb)
    overlay._wake_word_daemon = daemon

    overlay._hook_wake_word_callback()

    assert captured_busy["fn"]() is False
    overlay._current_state = "speaking"
    assert captured_busy["fn"]() is True
    overlay._current_state = "idle"

    # Bare wake phrase -> hold_activity("down", auto_stop=True)
    captured_cb["fn"](WakeWordEvent(type="transcription", text="Hey Nexus", state=WakeWordState.IDLE))
    live.hold_activity.assert_called_once_with("down", auto_stop=True)
    overlay._process_text_input.assert_not_called()

    # Wake phrase with trailing command -> send_text_turn("open notepad")
    captured_cb["fn"](WakeWordEvent(type="transcription", text="Hey Nexus open notepad", state=WakeWordState.IDLE))
    live.send_text_turn.assert_called_once_with("open notepad")
    overlay._process_text_input.assert_not_called()


def test_llm_router_get_hydra_client_is_loop_safe():
    from nexus_brain.llm_router import LLMRouter

    router = LLMRouter.__new__(LLMRouter)
    import weakref
    router._hydra_client = None
    router._hydra_client_loop = None
    router._hydra_clients = weakref.WeakKeyDictionary()

    async def get_client():
        return router._get_hydra_client()

    c1 = asyncio.run(get_client())
    c2 = asyncio.run(get_client())
    assert c1 is not c2
