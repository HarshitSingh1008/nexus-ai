"""Regression tests for tool registry, model identity, routing, screen vision, and browser automation."""

import asyncio
import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from nexus_brain.orchestrator import RouteTier, route_request
from nexus_overlay.core_integration import OverlayIntegration
from nexus_tools.registry import ToolRegistry
from nexus_tools.screen_probe import find_text_on_screen, see_screen
from nexus_tools.tools.t05_browser_ghost import browser_ghost
from nexus_tools.tools.t06_desktop_automation import desktop_automation
from nexus_tools.tools.t32_screen_probe import screen_probe


def test_registry_loads_at_tool_decorated_tools_and_skips_helpers():
    reg = ToolRegistry()
    reg.load_builtin_tools()
    names = set(reg.list_tools())
    expected = {
        "open_application",
        "desktop_automation",
        "browser_ghost",
        "run_system_command",
        "file_manager",
        "web_search",
        "web_manager",
        "screen_probe",
        "window_manager",
        "capability_synthesizer",
    }
    assert expected.issubset(names)
    assert "check_ssrf" not in names
    assert "validate_tool_schema" not in names


def test_routing_preserves_greetings_and_does_not_hijack_questions():
    tier_greet, _, _ = route_request("Hello there")
    assert tier_greet is RouteTier.CHAT_ONLY

    tier_model_q, _, _ = route_request("Hello , what ai model are you currently ?")
    assert tier_model_q is RouteTier.PLANNER

    tier_exp, tool_exp, args_exp = route_request("open file explorer")
    assert tier_exp is RouteTier.DETERMINISTIC
    assert tool_exp == "open_application"
    assert args_exp == {"name": "explorer"}

    tier_fuzzy, tool_fuzzy, args_fuzzy = route_request("open NordPad please")
    assert tier_fuzzy is RouteTier.DETERMINISTIC
    assert tool_fuzzy == "open_application"
    assert args_fuzzy == {"name": "Notepad"}


def test_orchestrator_wraps_all_tools_and_sets_runtime_identity(monkeypatch):
    from nexus_brain.orchestrator import AgentOrchestrator
    from nexus_config.settings import Settings

    monkeypatch.setenv("GROQ_API_KEY", "gsk_test_dummy")
    assert Settings(GROQ_API_KEY="gsk_test_dummy").PLANNER_MODEL == "openai/gpt-oss-120b"
    orch = AgentOrchestrator()
    assert orch._agent_executor is not None
    note = orch._build_runtime_identity_note()
    assert "openai/gpt-oss-120b" in note
    assert "Alibaba" not in note


def test_screen_probe_see_and_find_text():
    fake_fg = {"hwnd": 1, "pid": 100, "process": "chrome", "title": "Claude"}
    fake_ctrls = {
        "controls": [{"type": "Edit", "name": "Reply to Claude", "cx": 500, "cy": 700}],
        "count": 1,
    }
    fake_ocr = {
        "width": 1920,
        "height": 1080,
        "text": "Claude asks: Which database should we use?",
        "words": [
            {"text": "Which", "x": 100, "y": 200, "w": 50, "h": 20},
            {"text": "database", "x": 160, "y": 200, "w": 80, "h": 20},
        ],
    }
    with patch("nexus_tools.screen_probe.get_foreground_window", return_value=fake_fg), \
         patch("nexus_tools.screen_probe.list_foreground_controls", return_value=fake_ctrls), \
         patch("nexus_tools.screen_probe.ocr_screen_image", return_value=fake_ocr):
        snap = see_screen()
        assert snap["foreground"]["title"] == "Claude"
        assert snap["controls"][0]["cx"] == 500
        assert "Which database" in snap["ocr_text"]

        res = json.loads(screen_probe(action="find_text", query="which database"))
        assert res["success"] is True
        assert res["result"]["count"] == 1
        assert res["result"]["matches"][0]["cx"] == 170
        assert res["result"]["matches"][0]["cy"] == 210


def test_desktop_automation_wait_and_screenshot(tmp_path):
    res_wait = json.loads(desktop_automation.invoke({"action": "wait", "duration": 0.1}))
    assert res_wait["success"] is True

    fake_img = MagicMock()
    fake_img.width = 1920
    fake_img.height = 1080
    with patch("pyautogui.screenshot", return_value=fake_img), \
         patch("nexus_tools.screen_probe.ocr_screen_image", return_value={"text": "Hello Screen"}):
        res_ss = json.loads(desktop_automation.invoke({"action": "screenshot"}))
        assert res_ss["success"] is True
        assert res_ss["result"]["ocr_text"] == "Hello Screen"
        assert "base64" not in res_ss["result"]


def test_browser_ghost_persistent_form_fill():
    import urllib.parse

    html = (
        '<html><body><form>'
        '<input id="nm" name="name" type="text">'
        '<select id="role" name="role"><option value="dev">Dev</option><option value="ops">Ops</option></select>'
        '<button id="sub" type="button" onclick="document.body.dataset.done=document.getElementById(\'nm\').value+\':\'+document.getElementById(\'role\').value;">Go</button>'
        '</form></body></html>'
    )
    url = "data:text/html," + urllib.parse.quote(html)
    try:
        r1 = json.loads(browser_ghost.invoke({"action": "navigate", "url": url, "headless": True, "wait_seconds": 0.1}))
        assert r1["success"] is True
        r2 = json.loads(browser_ghost.invoke({"action": "inspect"}))
        assert r2["success"] is True
        assert len(r2["result"]["fields"]) == 2
        r3 = json.loads(browser_ghost.invoke({"action": "fill_form", "fields": {"#nm": "Alex", "#role": "ops"}, "wait_seconds": 0.1}))
        assert r3["success"] is True
        r4 = json.loads(browser_ghost.invoke({"action": "click", "selector": "#sub", "wait_seconds": 0.1}))
        assert r4["success"] is True
        r5 = json.loads(browser_ghost.invoke({"action": "execute_js", "javascript": "document.body.dataset.done"}))
        assert r5["result"] == "Alex:ops"
    finally:
        r6 = json.loads(browser_ghost.invoke({"action": "close"}))
        assert r6["success"] is True


def test_overlay_integration_preserves_chat_history():
    integration = OverlayIntegration.__new__(OverlayIntegration)
    integration._tts_engine = MagicMock()
    integration._tts_engine.is_speaking.return_value = False
    integration._orchestrator = MagicMock()
    integration._orchestrator.run = AsyncMock(
        side_effect=[
            {"final_response": "First reply"},
            {"final_response": "Second reply"},
        ]
    )
    integration._chat_history = []
    integration._thread_id = "overlay-test"

    asyncio.run(integration._process_text_input("First question"))
    asyncio.run(integration._process_text_input("Follow up"))

    second_call_kwargs = integration._orchestrator.run.call_args_list[1].kwargs
    hist = second_call_kwargs["session_context"]["history"]
    assert len(hist) == 2
    assert hist[0]["content"] == "First question"
    assert hist[1]["content"] == "First reply"


def test_event_bus_and_overlay_initialize_do_not_duplicate_handlers():
    from nexus_brain.events import EventBus, EventType, UserMessage

    bus = EventBus()
    calls = []

    async def handler(ev):
        calls.append(ev.content)

    bus.subscribe(EventType.USER_MESSAGE, handler)
    bus.subscribe(EventType.USER_MESSAGE, handler)
    asyncio.run(bus.emit(UserMessage(request_id="r1", content="hi", source="text")))
    assert calls == ["hi"]


def test_overlay_sanitize_preserves_bullet_newlines():
    integration = OverlayIntegration.__new__(OverlayIntegration)
    raw = "- Item 1: 10 GB\n- Item 2: 5 GB\n\n- Item 3: 2 GB"
    cleaned = integration._sanitize_for_chat(raw)
    assert cleaned == "- Item 1: 10 GB\n- Item 2: 5 GB\n- Item 3: 2 GB"


