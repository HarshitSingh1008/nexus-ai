"""Unmocked Windows E2E Gauntlet for NEXUS AI v4.0.0."""

from __future__ import annotations

import json
import subprocess
import sys
import time

import pytest


pytestmark = pytest.mark.skipif(
    sys.platform != "win32",
    reason="Windows-only live E2E gauntlet",
)


def test_critical_runtime_imports():
    """Verify all critical runtime packages resolve cleanly."""
    import comtypes  # noqa: F401
    import dotenv  # noqa: F401
    import google.genai  # noqa: F401
    import PIL  # noqa: F401
    import pyautogui  # noqa: F401
    import sounddevice  # noqa: F401
    import websockets  # noqa: F401
    import win32com.client  # noqa: F401


def test_e2e_open_application_url_under_3_seconds():
    """URL open via open_application must return promptly without a 34s hang."""
    from nexus_tools.tools.t23_open_application import open_application

    t0 = time.perf_counter()
    res_raw = open_application("https://example.com")
    elapsed = time.perf_counter() - t0
    res = json.loads(res_raw)

    assert res.get("success") is True
    assert elapsed < 3.0


def test_e2e_run_system_command_cmd_builtin_and_start_process_policy():
    """Windows cmd built-in (echo) and Start-Process policy handling work cleanly."""
    from nexus_tools.tools.t01_system_command import run_system_command

    res_raw = run_system_command("echo", ["nexus_ok"])
    res = json.loads(res_raw)
    assert res.get("success") is True
    assert "nexus_ok" in (res.get("result") or "").lower()

    # Start-Process should not be rejected by _DANGEROUS_SHELL_RE
    ps_raw = run_system_command("powershell", ["-Command", "Write-Output 'Start-Process ok'"])
    ps_res = json.loads(ps_raw)
    assert ps_res.get("success") is True


def test_e2e_screen_probe_foreground_uia():
    """Real OS foreground window inspection via UIA/Win32 succeeds."""
    from nexus_tools.tools.t32_screen_probe import screen_probe

    res_raw = screen_probe(action="foreground")
    res = json.loads(res_raw)
    assert res.get("success") is True


def _launch_and_focus_notepad():
    """Launch Notepad and wait until it is focused in the foreground."""
    from nexus_tools.tools.t06_desktop_automation import desktop_automation
    from nexus_tools.tools.t32_screen_probe import screen_probe

    proc = subprocess.Popen(["notepad.exe"])
    for _ in range(10):
        time.sleep(0.4)
        desktop_automation(action="focus", window_title="Notepad")
        fg = json.loads(screen_probe(action="foreground"))
        title = str((fg.get("result") or {}).get("title") or fg.get("post_state", {}).get("title") or "").lower()
        if "notepad" in title:
            break
    time.sleep(0.3)
    return proc


def test_e2e_notepad_launch_type_and_verify():
    """Launch notepad.exe, type 'Nexus E2E OK', verify via clipboard, and close."""
    import pyautogui
    import pyperclip
    from nexus_tools.tools.t06_desktop_automation import desktop_automation

    proc = _launch_and_focus_notepad()
    try:
        type_res = json.loads(desktop_automation(action="type", text="Nexus E2E OK"))
        assert type_res.get("success") is True
        time.sleep(0.3)

        prev = ""
        try:
            prev = pyperclip.paste()
        except Exception:
            pass
        pyperclip.copy("")
        pyautogui.hotkey("ctrl", "a")
        time.sleep(0.1)
        pyautogui.hotkey("ctrl", "c")
        time.sleep(0.2)
        copied = pyperclip.paste()
        try:
            pyperclip.copy(prev)
        except Exception:
            pass

        assert "Nexus E2E OK" in copied
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=3.0)
        except Exception:
            proc.kill()


def test_e2e_notepad_operator_copy_paste_drag():
    """Full operator workflow: type, ctrl+a, copy, end, enter, paste (doubled), and smooth Win32 drag."""
    from nexus_tools.tools.t06_desktop_automation import desktop_automation

    proc = _launch_and_focus_notepad()
    try:
        t_res = json.loads(desktop_automation(action="type", text="Nexus Operator E2E"))
        assert t_res.get("success") is True
        time.sleep(0.2)

        desktop_automation(action="hotkey", text="ctrl+a")
        time.sleep(0.1)
        c_res = json.loads(desktop_automation(action="copy"))
        assert c_res.get("success") is True
        assert "Nexus Operator E2E" in (c_res.get("result") or "")

        desktop_automation(action="key_press", text="right")
        desktop_automation(action="key_press", text="enter")
        p_res = json.loads(desktop_automation(action="paste", text="Nexus Operator E2E"))
        assert p_res.get("success") is True
        time.sleep(0.2)

        desktop_automation(action="hotkey", text="ctrl+a")
        time.sleep(0.1)
        c2_res = json.loads(desktop_automation(action="copy"))
        assert (c2_res.get("result") or "").count("Nexus Operator E2E") >= 2

        d_res = json.loads(
            desktop_automation(action="drag", start_x=200, start_y=200, end_x=380, end_y=260, duration_ms=200)
        )
        assert d_res.get("success") is True
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=3.0)
        except Exception:
            proc.kill()
