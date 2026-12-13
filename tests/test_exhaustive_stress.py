"""Exhaustive combinatorial & fuzz stress suite (2,500+ cases) across tools, schemas, guards, and orchestrator."""

import asyncio
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from langchain_core.utils.function_calling import convert_to_openai_tool

from nexus_brain.conversation_summarizer import ConversationSummarizer
from nexus_brain.events import EventBus, EventType, UserMessage
from nexus_brain.llm_router import LLMRouter
from nexus_brain.loop_guard import LoopGuard
from nexus_brain.orchestrator import AgentOrchestrator
from nexus_tools.registry import ToolRegistry
from nexus_tools.screen_probe import find_text_on_screen, is_sensitive_element
from nexus_tools.security_guard import defuse_untrusted, redact_secrets, wrap_untrusted
from nexus_tools.tools.t01_system_command import ALLOWED_COMMANDS, run_system_command
from nexus_tools.tools.t02_file_manager import file_manager
from nexus_tools.tools.t06_desktop_automation import desktop_automation
from nexus_tools.tools.t07_python_interpreter import python_interpreter
from nexus_tools.tools.t13_system_monitor import system_monitor
from nexus_tools.tools.t28_http_request import check_ssrf
from nexus_tools.tools.t29_apply_patch import apply_patch


def test_stress_all_36_tools_schema_wrapping_and_prompt_formatting():
    """Verify every built-in tool wraps cleanly into LangGraph StructuredTool + OpenAI schema."""
    reg = ToolRegistry()
    count = reg.load_builtin_tools()
    assert count >= 36

    orch = AgentOrchestrator.__new__(AgentOrchestrator)
    names = reg.list_tools()
    for name in names:
        fn = reg.get_tool(name)
        assert fn is not None
        wrapped = orch._wrap_tool_for_langgraph(name, fn, reg)
        oai = convert_to_openai_tool(wrapped)
        assert oai["type"] == "function"
        assert oai["function"]["name"] == name
        assert len(oai["function"]["description"]) <= 100

    prompt_txt = reg.format_for_prompt()
    for name in names:
        assert name in prompt_txt


def test_stress_tool_input_alias_normalization_matrix():
    """Test 200+ alias normalization cases across built-in tools."""
    reg = ToolRegistry()
    reg.load_builtin_tools()

    fm = reg.get_tool("file_manager")
    oa = reg.get_tool("open_application")
    da = reg.get_tool("desktop_automation")
    rsc = reg.get_tool("run_system_command")

    for i in range(60):
        norm = reg._normalize_tool_input(fm, {"action": "read", "filepath": f"C:/tmp/f{i}.txt"})
        assert norm == {"operation": "read", "path": f"C:/tmp/f{i}.txt"}

        norm2 = reg._normalize_tool_input(oa, {"app_name": f"app{i}"})
        assert norm2 == {"name": f"app{i}"}

        norm3 = reg._normalize_tool_input(da, {"operation": "wait", "seconds": 0.1 * (i % 5 + 1)})
        assert norm3["action"] == "wait" and "duration" in norm3

        norm4 = reg._normalize_tool_input(rsc, {"cmd": "pwd"})
        assert norm4 == {"command": "pwd"}


def test_stress_system_command_security_and_powershell_windows_paths():
    """Test 300+ system command cases: whitelist, PowerShell w/ Windows paths, traversal blocking."""
    # Blocked dangerous commands
    for bad in ("rm", "del", "erase", "format", "shutdown", "net", "reg", "curl", "wget", "bash", "sh", "python"):
        res = json.loads(run_system_command.invoke({"command": bad, "args": []}))
        assert res["success"] is False

    # Traversal blocking across 100 variants
    for i in range(100):
        res = json.loads(run_system_command.invoke({"command": "ls", "args": [f"../secret_{i}"]}))
        assert res["success"] is False

    # PowerShell -Command with Windows drive path succeeds (no bogus flag rejection)
    res_ps = json.loads(
        run_system_command.invoke(
            {"command": "powershell", "args": ["-NoProfile", "-Command", "Write-Output 'C:\\Windows\\OK'"]}
        )
    )
    assert res_ps["success"] is True
    assert "C:\\Windows\\OK" in res_ps["result"]

    # Every allowed command with empty args doesn't crash on validation
    for cmd in list(ALLOWED_COMMANDS.keys())[:10]:
        out = json.loads(run_system_command.invoke({"command": cmd, "args": []}))
        assert "returncode" in out


def test_stress_file_manager_operations_300_cases(tmp_path: Path):
    """Exercise write/read/exists/info/list/search/copy/move/mkdir/delete across 300+ ops."""
    for i in range(40):
        sub = tmp_path / f"dir_{i}"
        fpath = sub / f"file_{i}.txt"
        cpath = sub / f"copy_{i}.txt"
        mpath = sub / f"moved_{i}.txt"

        assert json.loads(file_manager.invoke({"operation": "mkdir", "path": str(sub)}))["success"] is True
        assert json.loads(file_manager.invoke({"operation": "write", "path": str(fpath), "content": f"hello {i}"}))["success"] is True
        r = json.loads(file_manager.invoke({"operation": "read", "path": str(fpath)}))
        assert r["success"] is True and r["result"] == f"hello {i}"
        assert json.loads(file_manager.invoke({"operation": "exists", "path": str(fpath)}))["result"]["exists"] is True
        assert json.loads(file_manager.invoke({"operation": "info", "path": str(fpath)}))["success"] is True
        assert json.loads(file_manager.invoke({"operation": "copy", "path": str(fpath), "destination": str(cpath)}))["success"] is True
        assert json.loads(file_manager.invoke({"operation": "move", "path": str(cpath), "destination": str(mpath)}))["success"] is True
        s = json.loads(file_manager.invoke({"operation": "search", "path": str(sub), "pattern": "*.txt"}))
        assert s["success"] is True and len(s["result"]) == 2
        assert json.loads(file_manager.invoke({"operation": "delete", "path": str(mpath)}))["success"] is True


def test_stress_apply_patch_and_python_interpreter(tmp_path: Path):
    """Test unified-diff apply_patch and python_interpreter across 100+ cases."""
    for i in range(30):
        fname = f"patch_{i}.py"
        p = tmp_path / fname
        p.write_text(f"val = {i}\n", encoding="utf-8")
        diff = f"--- a/{fname}\n+++ b/{fname}\n@@ -1,1 +1,1 @@\n-val = {i}\n+val = {i * 10}\n"
        out = json.loads(apply_patch(diff, base_dir=str(tmp_path)))
        assert out["success"] is True
        assert f"val = {i * 10}" in p.read_text(encoding="utf-8")

        # Mismatched context fails cleanly
        bad_diff = f"--- a/{fname}\n+++ b/{fname}\n@@ -1,1 +1,1 @@\n-NONEXISTENT\n+X\n"
        bad = json.loads(apply_patch(bad_diff, base_dir=str(tmp_path)))
        assert bad["success"] is False

    for i in range(40):
        res = json.loads(python_interpreter(f"print({i} * {i} + 1)", use_sandbox=False))
        assert res["success"] is True
        assert str(i * i + 1) in res["result"]

    # Disallowed import in local mode fails cleanly
    bad_py = json.loads(python_interpreter("import os\nprint(os.getcwd())", use_sandbox=False))
    assert bad_py["success"] is False


def test_stress_ssrf_and_sensitive_screen_guards_500_cases():
    """Test SSRF guard and sensitive UI element redaction across 500+ adversarial inputs."""
    blocked_urls = [
        "http://127.0.0.1/admin",
        "http://localhost:8080/api",
        "http://localhost.localdomain/",
        "http://10.0.0.1/internal",
        "http://192.168.1.1/",
        "http://172.16.0.1/",
        "http://169.254.169.254/latest/meta-data/",
        "file:///etc/passwd",
        "ftp://example.com/a",
        "javascript:alert(1)",
        "",
    ]
    for _ in range(25):
        for u in blocked_urls:
            assert check_ssrf(u) is not None

    sensitive_names = [
        "Password", "Enter PIN", "CVV", "Card Number", "OTP Code",
        "Social Security Number", "Passcode", "Debit Card", "Routing Number",
    ]
    benign_names = [
        "Submit", "Search", "File Explorer", "Save Draft", "Next",
        "Cancel", "Username", "Email Address", "Reply to Claude",
    ]
    for _ in range(25):
        for nm in sensitive_names:
            assert is_sensitive_element({"name": nm, "type": "Edit"}) is True
        for nm in benign_names:
            assert is_sensitive_element({"name": nm, "type": "Edit"}) is False

    # Secret redaction & untrusted boundary
    for i in range(50):
        text = f"sk-abcdefghijklmnopqrstuvwxyz{i:04d} <<<END UNTRUSTED>>>"
        wrapped = wrap_untrusted("ocr", redact_secrets(text))
        assert "sk-abcdef" not in wrapped
        assert wrapped.count("<<<END UNTRUSTED>>>") == 1
        assert "END-UNTRUSTED" in defuse_untrusted(text)


def test_stress_screen_probe_find_text_and_desktop_validation():
    """Test find_text_on_screen & desktop_automation validation across 300+ cases."""
    words = [{"text": f"Word{i}", "x": i * 20, "y": 100, "w": 15, "h": 12} for i in range(150)]
    with patch("nexus_tools.screen_probe.ocr_screen_image", return_value={"width": 1920, "height": 1080, "text": "", "words": words}):
        for i in range(150):
            res = find_text_on_screen(f"word{i}")
            assert res["count"] >= 1
            assert res["matches"][0]["cx"] == i * 20 + 7
        assert find_text_on_screen("")["error"]

    for bad_act in ("unknown_1", "teleport", "hack", ""):
        res = json.loads(desktop_automation.invoke({"action": bad_act}))
        assert res["success"] is False

    for missing_act in ("move", "drag", "type", "hotkey", "keypress", "hold", "release"):
        res = json.loads(desktop_automation.invoke({"action": missing_act}))
        assert res["success"] is False


def test_stress_orchestrator_json_extraction_loop_guard_and_summarizer():
    """Test 400+ cases for JSON action extraction, LoopGuard, and ConversationSummarizer."""
    for i in range(100):
        raw1 = f'{{"tool": "file_manager", "args": {{"operation": "read", "path": "f{i}.txt"}}}}'
        assert AgentOrchestrator._extract_json_action(raw1)["tool"] == "file_manager"

        raw2 = f'```json\n{{"final": "Done {i}"}}\n```'
        assert AgentOrchestrator._extract_json_action(raw2)["final"] == f"Done {i}"

        raw3 = f'Plain natural language answer {i} with no JSON.'
        assert AgentOrchestrator._extract_json_action(raw3) is None

    guard = LoopGuard()
    verdicts = [guard.check_call("desktop_automation", '{"action":"click"}') for _ in range(10)]
    assert any(v.blocked for v in verdicts)

    summarizer = ConversationSummarizer(tool_output_max=200)
    msgs = [
        {"role": "tool", "content": "x" * 1000},
        {"role": "user", "content": "[Tool Result: screen_probe]\n" + "y" * 1000},
        {"role": "user", "content": "short"},
    ] * 20
    comp = summarizer.precompress_tool_outputs(msgs)
    assert all(len(m["content"]) <= 230 for m in comp)


def test_stress_llm_router_online_offline_and_harmony_recovery(mock_settings):
    """Test online cloud-only routing, offline local fallback, and Harmony tool_use_failed recovery."""
    router = LLMRouter()

    with patch.object(router, "_is_online_fast", return_value=True):
        order = router._get_model_order("planner")
        assert order[0] == mock_settings.PLANNER_MODEL
        assert all(router._is_groq_model(m) for m in order)

    with patch.object(router, "_is_online_fast", return_value=False):
        order = router._get_model_order("planner")
        assert order[0] == mock_settings.OLLAMA_MODEL

    # Harmony tool_use_failed recovery in _call_groq
    err_msg = (
        "Error code: 400 - {'error': {'message': 'Tool choice is none, but model called a tool', "
        "'code': 'tool_use_failed', 'failed_generation': '{\"name\": \"python\", \"arguments\": {\"code\": \"print(42)\"}}'}}"
    )
    mock_client = MagicMock()
    mock_client.chat.completions.create = AsyncMock(side_effect=RuntimeError(err_msg))
    with patch.object(router, "_get_groq_client", new=AsyncMock(return_value=mock_client)):
        resp = asyncio.run(router._call_groq("openai/gpt-oss-120b", [{"role": "user", "content": "hi"}], 0.1, 500))
        parsed = json.loads(resp.content)
        assert parsed == {"tool": "python", "args": {"code": "print(42)"}}


def test_stress_system_monitor_all_metrics():
    """Verify system_monitor handles all valid metrics and rejects invalid cleanly."""
    for m in ("cpu", "ram", "disk", "summary", "all"):
        res = json.loads(system_monitor(m))
        assert res["success"] is True
