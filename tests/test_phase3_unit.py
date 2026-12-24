"""Fast headless unit tests for Phase 3 modules (included in Gate 3)."""

from __future__ import annotations

import ctypes
import json
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from PIL import Image, ImageDraw


def test_dxgi_frame_buffer_idle_suppression_and_settle():
    from nexus_brain.dxgi_capture import DesktopFrameBuffer

    static_img = Image.new("RGB", (320, 180), (20, 30, 40))
    changed_img = static_img.copy()
    ImageDraw.Draw(changed_img).rectangle([40, 40, 280, 140], fill=(240, 100, 20))

    buf = DesktopFrameBuffer(target_fps=60.0, motion_threshold=1.8, settle_ms=100.0)
    buf.ingest_frame(static_img, now=10.0)
    pushed1, _, thumb1 = buf.should_push_cloud(None, 0.0)
    assert pushed1 is True

    # Static frame 1.5s later -> 0 cloud frames pushed, idle_frames_suppressed increments
    buf.ingest_frame(static_img, now=11.5)
    pushed2, _, _ = buf.should_push_cloud(thumb1, 10.0)
    assert pushed2 is False
    assert buf.idle_frames_suppressed >= 1

    # Motion -> settle -> instant post-settle push
    buf.ingest_frame(changed_img, now=12.0)
    assert buf.is_moving is True
    buf.ingest_frame(changed_img, now=12.10)
    buf.ingest_frame(changed_img, now=12.25)
    assert buf.is_moving is False
    pushed3, jpeg3, _ = buf.should_push_cloud(thumb1, 10.0)
    assert pushed3 is True and jpeg3 is not None
    assert getattr(ctypes.windll.user32.GetDC, "argtypes", None) is None


def test_precision_grounder_two_stage_crop_math():
    from nexus_brain.precision_grounder import zoom_ground

    screen = Image.new("RGB", (1000, 800), (15, 15, 20))
    calls = []

    def fake_vlm(img, prompt):
        calls.append(img.size)
        if len(calls) == 1:
            return '{"x": 500, "y": 500, "confidence": 0.9}'
        # Stage 2 crop is 420x420 centered at (500, 400) -> norm (512, 488) ~ (+215, +205)
        return '{"x": 512, "y": 488, "confidence": 0.95}'

    with patch("nexus_tools.win_driver.errors.get_virtual_screen_bounds", return_value=(0, 0, 1000, 800)):
        res = zoom_ground("orange triangle", screenshot=screen, vlm_fn=fake_vlm)
    assert res["success"] is True
    assert len(calls) == 2
    assert res["crop_box"] == [290, 190, 710, 610]
    assert res["x"] == 505 and res["y"] == 394


def test_batch_focus_hijack_abort_and_risk_gate():
    from nexus_tools.tools.t06_desktop_automation import desktop_automation

    fake_u32 = MagicMock()
    # Step 0 has fg=100 (target), Step 1 has fg=999 (hijacked!)
    fake_u32.GetForegroundWindow.side_effect = [100, 999]
    with (
        patch("nexus_tools.tools.t10_window_manager.focus_window_verified", return_value={"success": True, "hwnd": 100}),
        patch("nexus_tools.tools.t10_window_manager._get_win32_libs", return_value=(fake_u32, None, None)),
        patch("nexus_tools.tools.t06_desktop_automation.desktop_automation", side_effect=lambda **kw: json.dumps({"success": True, "result": "ok"})) as mock_da,
    ):
        # Call handle_batch_action directly so inner desktop_automation mock is hit
        from nexus_tools.win_driver.creative_actions import handle_batch_action

        res = handle_batch_action(
            [
                {"action": "click", "x": 10, "y": 10, "allow_ungrounded": True},
                {"action": "type", "text": "SECRET_TEXT"},
            ],
            app="notepad.exe",
            window_title=None,
            control_mode="drive",
        )
    assert res["success"] is False
    assert res["aborted_at_step"] == 1
    assert res["focus_failed"] is True
    assert res["leaked_inputs"] == 0
    assert mock_da.call_count == 1  # Step 1 never executed!

    # Also verify desktop_automation("batch") rejects empty steps cleanly
    bad = json.loads(desktop_automation(action="batch", steps=[]))
    assert bad["success"] is False


@pytest.mark.asyncio
async def test_web_tools_watch_video_unit(tmp_path):
    from nexus_tools.tools.t41_core_spine import web_tools

    vid = tmp_path / "demo.mp4"
    vid.write_bytes(b"\x00\x00\x00\x18ftypmp42")

    fake_client = MagicMock()
    fake_client.models.generate_content.return_value = SimpleNamespace(
        text='{"summary": "Set 3 keys", "steps": [{"timestamp": "00:02", "action": "MODE=TURBO_V5"}], "raw_notes": "MODE=TURBO_V5"}'
    )
    from nexus_brain.video_learner import watch_video

    res = watch_video(str(vid), goal="Extract config", client_factory=lambda **_kw: fake_client)
    assert res["success"] is True
    assert res["steps"][0]["action"] == "MODE=TURBO_V5"

    # Missing url returns clean error via web_tools
    bad = json.loads(await web_tools(action="watch_video", url=""))
    assert bad["success"] is False


def test_cat_a_cdp_tab_close_and_select_no_bleed():
    from nexus_tools.browser_cdp import cdp_close_tab
    from nexus_tools.win_driver.uia_actions import handle_type_element

    tabs = [
        {"id": "1", "title": "Alpha News - Google Chrome", "url": "http://127.0.0.1/alpha", "ws_url": "ws://1", "active": True},
        {"id": "2", "title": "Beta Docs - Memory usage - 19.6 MB", "url": "http://127.0.0.1/beta", "ws_url": "ws://2", "active": False},
    ]
    with (
        patch("nexus_tools.browser_cdp.cdp_available_for_foreground", return_value={"port": 9222, "hwnd": 1, "proc": "chrome.exe", "tabs": tabs, "active_tab": tabs[0]}),
        patch("nexus_tools.browser_cdp._http_text", return_value="Target is closing") as mock_http,
        patch("nexus_tools.browser_cdp.list_tabs", return_value=[tabs[0]]),
    ):
        cl = cdp_close_tab("Close Beta Docs")
    assert cl["success"] is True
    mock_http.assert_called_once_with("http://127.0.0.1:9222/json/close/2", timeout_s=0.5)

    # Selecting an invalid option on <select> must NOT bleed into cdp_type
    with (
        patch("nexus_tools.browser_cdp.cdp_available_for_foreground", return_value={"port": 9222, "hwnd": 1, "proc": "chrome.exe", "tabs": tabs, "active_tab": tabs[0]}),
        patch("nexus_tools.browser_cdp.cdp_select_option", return_value={"success": False, "is_select": True, "error": "Option not found"}),
        patch("nexus_tools.browser_cdp.cdp_type") as mock_type,
    ):
        out = handle_type_element("Priority", "High", None, "drive")
    assert out["success"] is False
    mock_type.assert_not_called()
