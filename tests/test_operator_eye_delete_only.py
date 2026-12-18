"""Regression tests for Always-On EYE, Delete-Only approval, Win32 drag/clipboard, and Groq max_retries=0."""

from __future__ import annotations

import asyncio
import json
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest


def test_eye_defaults_to_on_and_private_mode_blocks():
    from nexus_brain.live_session import GeminiLiveSession, LiveRuntimeConfig
    from nexus_config.runtime_spec import NexusRuntimeSpec

    spec = NexusRuntimeSpec()
    assert spec.live.vision_enabled is True
    assert spec.agents.desktop_control_mode == "drive"
    assert spec.agents.approval_mode == "delete_only"

    cfg = LiveRuntimeConfig()
    assert cfg.vision_enabled is True

    async def _run():
        session = GeminiLiveSession(cfg)
        session._session = MagicMock()
        session._private_mode = True
        assert await session.set_vision_watch(True) is False
        assert session._vision_watch is False

        session._private_mode = False
        assert await session.set_vision_watch(False) is False
        assert session._eye_muted_by_user is True

    asyncio.run(_run())


def test_delete_only_approval_policy():
    from nexus_brain.action_policy import ActionRiskClassifier

    # Non-delete actions are auto-approved under delete_only
    assert ActionRiskClassifier.requires_approval("desktop_automation", "drag", "delete_only") is False
    assert ActionRiskClassifier.requires_approval("open_application", "open", "delete_only") is False
    assert ActionRiskClassifier.requires_approval("file_manager", "write", "delete_only") is False
    assert ActionRiskClassifier.requires_approval("file_manager", "apply_patch", "delete_only") is False
    assert ActionRiskClassifier.requires_approval(
        "run_system_command", "run", "delete_only", tool_input={"command": "echo", "args": ["ok"]}
    ) is False

    # Destructive delete operations STILL require approval
    assert ActionRiskClassifier.requires_approval("file_manager", "delete", "delete_only") is True
    assert ActionRiskClassifier.requires_approval("file_manager", "rmdir", "delete_only") is True
    assert ActionRiskClassifier.requires_approval(
        "run_system_command", "run", "delete_only", tool_input={"command": "del", "args": ["foo.txt"]}
    ) is True
    assert ActionRiskClassifier.requires_approval(
        "run_system_command",
        "run",
        "delete_only",
        tool_input={"command": "powershell", "args": ["-Command", "Remove-Item foo.txt"]},
    ) is True


def test_desktop_automation_drag_and_clipboard_actions():
    from nexus_tools.tools.t06_desktop_automation import desktop_automation

    with patch("nexus_tools.screen_probe.win32_drag") as mock_drag:
        res = json.loads(
            desktop_automation(action="drag", start_x=100, start_y=100, end_x=300, end_y=250, duration_ms=250)
        )
    assert res["success"] is True
    mock_drag.assert_called_once_with(100, 100, 300, 250, button="left", duration_ms=250)

    with (
        patch("pyperclip.copy") as mock_copy,
        patch("pyperclip.paste", return_value="hello clipboard"),
        patch("ctypes.windll.user32.IsClipboardFormatAvailable", return_value=1, create=True),
    ):
        w_res = json.loads(desktop_automation(action="clipboard_write", text="hello clipboard"))
        r_res = json.loads(desktop_automation(action="clipboard_read"))
    assert w_res["success"] is True
    mock_copy.assert_called_with("hello clipboard")
    assert r_res["success"] is True
    assert r_res["result"] == "hello clipboard"


@pytest.mark.asyncio
async def test_llm_router_groq_max_retries_zero_and_skips_json_mode_for_gpt_oss_20b():
    from nexus_brain.llm_router import LLMRouter

    router = LLMRouter.__new__(LLMRouter)
    router._groq_client = None
    router._settings = SimpleNamespace(GROQ_API_KEY="gsk-test", LLM_REQUEST_TIMEOUT=15.0)

    with patch("groq.AsyncGroq") as mock_async_groq:
        await router._get_groq_client()
        _, kwargs = mock_async_groq.call_args
        assert kwargs.get("max_retries") == 0

    fake_client = MagicMock()
    captured_kwargs = {}

    async def _create(**kwargs):
        captured_kwargs.update(kwargs)
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content='```json\n{"ok": 1}\n```'))],
            usage=SimpleNamespace(prompt_tokens=5, completion_tokens=3),
        )

    fake_client.chat.completions.create = _create
    router._groq_client = fake_client
    router._get_groq_max_tokens = MagicMock(return_value=512)
    router._check_and_prepare_cloud_payload = MagicMock(side_effect=lambda _p, msgs: msgs)

    resp = await router._call_groq(
        model="openai/gpt-oss-20b",
        messages=[{"role": "user", "content": "hi"}],
        temperature=0.0,
        max_tokens=512,
        response_format={"type": "json_object"},
    )
    assert "response_format" not in captured_kwargs
    assert json.loads(resp.content) == {"ok": 1}
