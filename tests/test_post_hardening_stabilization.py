"""Regression & security tests for the post-hardening stabilization pass."""

from __future__ import annotations

import json
import sys
import types
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest


def test_t01_blocks_shell_and_start_process_bypasses():
    from nexus_tools.tools.t01_system_command import run_system_command

    blocked_cases = [
        ("Start-Process", ["cmd", "-ArgumentList", "/c whoami"]),
        ("saps", ["powershell", "-enc", "ZQBjAGgAbwA="]),
        ("echo", ["ok", "&&", "del", "important.txt"]),
        ("echo", ["ok", "|", "findstr", "x"]),
        ("d^el", ["important.txt"]),
        ("del", ["important.txt"]),
        ("%COMSPEC%", ["/c", "dir"]),
    ]
    for cmd, args in blocked_cases:
        res = json.loads(run_system_command(cmd, args))
        assert res["success"] is False, f"Expected blocked for {cmd} {args}"


def test_t01_allows_safe_builtins_and_benign_start_process():
    from nexus_tools.tools.t01_system_command import run_system_command

    res = json.loads(run_system_command("echo", ["hello"]))
    assert res["success"] is True
    assert "hello" in (res.get("result") or "").lower()

    with patch("subprocess.run", return_value=SimpleNamespace(returncode=0, stdout="", stderr="")):
        res_sp = json.loads(run_system_command("powershell", ["-Command", "Start-Process notepad"]))
        assert res_sp["success"] is True


def test_t23_url_scheme_validation_and_fast_return():
    from nexus_tools.tools.t23_open_application import open_application

    for bad_url in (
        "file:///C:/Windows/System32/calc.exe",
        "javascript:alert(1)",
        "ms-msdt:/id PCWDiagnostic",
    ):
        res = json.loads(open_application(bad_url))
        assert res["success"] is False

    with patch("webbrowser.open", return_value=True):
        ok_res = json.loads(open_application("https://example.com"))
        assert ok_res["success"] is True
        assert ok_res.get("launch_mode") == "url_fast_return"
        assert ok_res.get("window_focus_verified") is False


def test_t06_uipi_sendinput_drop_returns_error():
    from nexus_tools.screen_probe import UIPIBlockedError
    from nexus_tools.tools.t06_desktop_automation import desktop_automation

    with (
        patch(
            "nexus_tools.win_driver.uia_actions.check_editable_focus",
            return_value=(True, {"name": "Editor", "role": "Edit", "editable": True}, None),
        ),
        patch(
            "nexus_tools.screen_probe.win32_type_unicode",
            side_effect=UIPIBlockedError("uipi_blocked: SendInput dropped synthetic input"),
        ),
    ):
        res = json.loads(desktop_automation(action="type", text="hello"))

    assert res["success"] is False
    assert res.get("uipi_blocked") is True
    assert res.get("input_dropped") is True


def test_t06_multiline_paste_delay_and_nontext_clipboard():
    from nexus_tools.tools.t06_desktop_automation import desktop_automation

    sleep_calls: list[float] = []
    with (
        patch(
            "nexus_tools.win_driver.uia_actions.check_editable_focus",
            return_value=(True, {"name": "Editor", "role": "Edit", "editable": True}, None),
        ),
        patch("time.sleep", side_effect=lambda s: sleep_calls.append(s)),
        patch("pyautogui.hotkey"),
        patch("pyperclip.copy"),
        patch("pyperclip.paste", side_effect=RuntimeError("non-text clipboard")),
        patch("ctypes.windll.user32.IsClipboardFormatAvailable", return_value=0, create=True),
    ):
        res = json.loads(desktop_automation(action="type", text="line1\nline2"))

    assert res["success"] is True
    assert any(s >= 0.15 for s in sleep_calls)


@pytest.mark.asyncio
async def test_llm_router_groq_400_fallback_extracts_fenced_json():
    from nexus_brain.llm_router import LLMRouter

    router = LLMRouter.__new__(LLMRouter)
    fake_client = MagicMock()
    calls = {"n": 0}

    async def _create(**kwargs):
        calls["n"] += 1
        if calls["n"] == 1:
            raise RuntimeError("400 invalid_request_error: json_validate_failed")
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content='Sure! Here is JSON:\n```json\n{"ok": true}\n```'))],
            usage=SimpleNamespace(prompt_tokens=10, completion_tokens=5),
        )

    fake_client.chat.completions.create = _create
    router._get_groq_client = MagicMock(side_effect=lambda: __import__("asyncio").sleep(0, result=fake_client))
    router._get_groq_max_tokens = MagicMock(return_value=512)
    router._check_and_prepare_cloud_payload = MagicMock(side_effect=lambda _p, msgs: msgs)

    resp = await router._call_groq(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": "hi"}],
        temperature=0.0,
        max_tokens=512,
        response_format={"type": "json_object"},
    )
    assert json.loads(resp.content) == {"ok": True}


def test_live_session_barge_in_flushes_prebuffer_and_queue():
    from nexus_brain.live_session import GeminiLiveSession

    session = GeminiLiveSession.__new__(GeminiLiveSession)
    import threading
    session._buf_lock = threading.Lock()
    session._playback_generation = 0
    session._pcm_buf = bytearray(b"\x01\x02" * 200)
    session._prebuffer_bytes = 5760
    session._priming = False
    session._turn_audio_done = True
    session._callback_active_audio = True
    session._output_stream = MagicMock()
    session._owns_output_stream = True
    session._last_barge_ms = 0.0

    session.flush_playback()

    assert len(session._pcm_buf) == 0
    assert session._prebuffer_bytes == 0
    assert session._callback_active_audio is False
    session._output_stream.abort.assert_called_once()


def test_uia_worker_frozen_comtypes_dir_and_permission_error_survival(tmp_path: Path, monkeypatch):
    from nexus_tools import uia_worker

    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    gen_dir = uia_worker._resolve_comtypes_gen_dir()
    assert str(tmp_path) in str(gen_dir)
    assert "NexusAI" in str(gen_dir)

    locked_file = gen_dir / "locked.py"
    locked_file.write_text("# locked", encoding="utf-8")

    worker = uia_worker.UIAWorker.__new__(uia_worker.UIAWorker)
    worker._running = False
    worker._ready_event = MagicMock()
    worker._coinitialized = False

    call_count = {"n": 0}
    fake_mod = SimpleNamespace(CUIAutomation=SimpleNamespace(_reg_clsid_="clsid"), IUIAutomation="iface")

    def _fake_get_module(name):
        call_count["n"] += 1
        if call_count["n"] == 1:
            raise ImportError("Typelib different than module")
        return fake_mod

    fake_comtypes = types.ModuleType("comtypes")
    fake_comtypes.CoInitialize = MagicMock()
    fake_comtypes.CoUninitialize = MagicMock()
    fake_comtypes.CoCreateInstance = MagicMock(return_value="iu")
    fake_client = types.ModuleType("comtypes.client")
    fake_client.GetModule = _fake_get_module
    fake_comtypes.client = fake_client

    with (
        patch.dict(sys.modules, {"comtypes": fake_comtypes, "comtypes.client": fake_client}),
        patch.object(Path, "unlink", side_effect=PermissionError("locked")),
    ):
        worker._run()

    assert call_count["n"] == 2
    assert worker._init_ok is True
