"""Unit tests for opt-in PIN-protected LAN Phone Remote."""

from __future__ import annotations

import json
import urllib.error
import urllib.request

from nexus_overlay.phone_remote import PhoneRemoteServer, is_phone_remote_enabled


def test_phone_remote_default_off_localhost_invariant(monkeypatch):
    monkeypatch.delenv("NEXUS_PHONE_REMOTE", raising=False)
    monkeypatch.setattr("nexus_overlay.config.get_overlay_config", lambda: {})
    assert is_phone_remote_enabled() is False


def test_phone_remote_pin_auth_and_actions(monkeypatch):
    monkeypatch.setenv("NEXUS_PHONE_REMOTE", "1")
    assert is_phone_remote_enabled() is True

    events = []
    srv = PhoneRemoteServer(
        host="127.0.0.1",
        port=0,
        pin="482910",
        on_steer=lambda t: events.append(("steer", t)),
        on_toggle_mic=lambda: events.append(("mic", True)) or True,
        on_cursor_speed=lambda s: events.append(("speed", s)),
        on_emergency_stop=lambda: events.append(("stop", True)),
    )
    port = srv.start()
    try:
        url = f"http://127.0.0.1:{port}/api/action"

        # 1. Wrong PIN -> 401
        req_bad = urllib.request.Request(
            url,
            data=json.dumps({"action": "steer", "text": "hi"}).encode("utf-8"),
            headers={"Content-Type": "application/json", "X-Nexus-Pin": "000000"},
            method="POST",
        )
        try:
            urllib.request.urlopen(req_bad, timeout=3)
            raise AssertionError("Expected 401")
        except urllib.error.HTTPError as exc:
            assert exc.code == 401

        # 2. Valid PIN -> steer, toggle_mic, cursor_speed, emergency_stop
        for payload in (
            {"action": "steer", "text": "move to folder_b"},
            {"action": "toggle_mic"},
            {"action": "cursor_speed", "speed": "fast"},
            {"action": "emergency_stop"},
        ):
            req_ok = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json", "X-Nexus-Pin": "482910"},
                method="POST",
            )
            with urllib.request.urlopen(req_ok, timeout=3) as resp:
                assert resp.status == 200
                body = json.loads(resp.read().decode("utf-8"))
                assert body["success"] is True

        assert ("steer", "move to folder_b") in events
        assert ("mic", True) in events
        assert ("speed", "fast") in events
        assert ("stop", True) in events
    finally:
        srv.stop()
        from nexus_tools.automation_guard import get_automation_guard
        from nexus_tools.brain_steer import clear_steer_interrupt
        from nexus_tools.win_driver.errors import clear_input_cancel

        get_automation_guard()._state.abort_event.clear()
        clear_steer_interrupt()
        clear_input_cancel()
