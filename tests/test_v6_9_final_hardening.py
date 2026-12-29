"""Unit tests for NEXUS AI v6.9.0: Postcondition Verifier, MCP Env Isolation, Trust-Tier Gate & Task Bench."""

from __future__ import annotations

import os
import sys
from unittest.mock import patch

import numpy as np


def test_nexus_version_is_6_9_0():
    import main

    assert main.NEXUS_VERSION == "6.9.0"


def test_compute_action_diff_rejects_blinking_caret_and_accepts_panel_redraw():
    from nexus_tools.win_driver.action_verifier import compute_action_diff

    base = np.zeros((128, 128), dtype=np.uint8)
    caret = base.copy()
    caret[50:64, 60:62] = 255
    caret_res = compute_action_diff(
        {"hwnd": 100, "title": "Editor", "patch": base, "capture_ms": 4.2},
        {"hwnd": 100, "title": "Editor", "patch": caret, "capture_ms": 3.8},
    )
    assert caret_res["verified_change"] is False
    assert caret_res["verified_by"] == "none"
    assert caret_res["changed_pixel_pct"] < 1.5
    assert caret_res["capture_ms"] == 8.0
    assert caret_res["diff_ms"] >= 0.0
    assert caret_res["settle_ms"] == 0.0
    assert "hint" in caret_res and caret_res["hint"]

    panel = base.copy()
    panel[10:42, 10:50] = 220
    panel_res = compute_action_diff(
        {"hwnd": 100, "title": "Editor", "patch": base, "capture_ms": 5.0},
        {"hwnd": 100, "title": "Editor", "patch": panel, "capture_ms": 5.0},
    )
    assert panel_res["verified_change"] is True
    assert panel_res["verified_by"] == "visual_diff"
    assert panel_res["changed_pixel_pct"] >= 5.0
    assert panel_res["patch_delta_pct"] >= 1.2


def test_wait_for_editable_focus_separated_timings():
    from nexus_tools.win_driver.action_verifier import wait_for_editable_focus

    imm = wait_for_editable_focus(
        probe_fn=lambda: {"title": "Untitled - Notepad", "control_type": "Document", "name": "Text Editor"}
    )
    assert imm["editable"] is True
    assert imm["waited"] is False
    assert imm["settle_ms"] == 0.0

    calls = {"n": 0}

    def _delayed_probe():
        calls["n"] += 1
        if calls["n"] == 1:
            return {"title": "Program Manager", "control_type": "Pane", "name": "Desktop 1"}
        return {"title": "Editor", "control_type": "Edit", "name": "Input"}

    waited = wait_for_editable_focus(probe_fn=_delayed_probe, timeout_s=0.25, step_s=0.02)
    assert waited["editable"] is True
    assert waited["waited"] is True
    assert waited["settle_ms"] > 0.0


def test_verify_postcondition_all_predicates(tmp_path, monkeypatch):
    from nexus_tools.win_driver.action_verifier import verify_postcondition

    target_file = tmp_path / "out.txt"
    target_file.write_text("NEXUS_OK_PAYLOAD", encoding="utf-8")

    r_exists = verify_postcondition("file_exists", {"path": str(target_file), "min_bytes": 5})
    assert r_exists["passed"] is True and r_exists["verified_by"] == "postcondition"

    r_contains = verify_postcondition("file_contains", {"path": str(target_file), "substring": "OK_PAYLOAD"})
    assert r_contains["passed"] is True and r_contains["verified_by"] == "postcondition"

    monkeypatch.setattr("nexus_tools.win_driver.action_verifier._foreground_info", lambda: (12345, "NEXUS Cockpit"))
    r_win = verify_postcondition("window_title_contains", {"substring": "cockpit"})
    assert r_win["passed"] is True

    monkeypatch.setattr("nexus_brain.fast_path_os_actions.read_clipboard_text", lambda max_chars=2000: "copied-token-99")
    r_clip = verify_postcondition("clipboard_contains", {"substring": "token-99"})
    assert r_clip["passed"] is True


def test_build_safe_mcp_env_strips_host_secrets(monkeypatch):
    from nexus_tools.mcp_hub import build_safe_mcp_env

    for key in (
        "GEMINI_API_KEY", "GEMINI_API_KEY_2", "GROQ_API_KEY", "NVIDIA_API_KEY",
        "OPENROUTER_API_KEY", "SAMBANOVA_API_KEY", "CLOUDFLARE_API_TOKEN",
        "OPENAI_API_KEY", "ANTHROPIC_API_KEY",
    ):
        monkeypatch.setenv(key, f"secret-{key}")

    safe_env = build_safe_mcp_env({"CUSTOM_MCP_TOKEN": "scoped-123"})
    assert safe_env.get("CUSTOM_MCP_TOKEN") == "scoped-123"
    if "PATH" in os.environ:
        assert safe_env.get("PATH") == os.environ["PATH"]
    for secret_key in (
        "GEMINI_API_KEY", "GEMINI_API_KEY_2", "GROQ_API_KEY", "NVIDIA_API_KEY",
        "OPENROUTER_API_KEY", "SAMBANOVA_API_KEY", "CLOUDFLARE_API_TOKEN",
        "OPENAI_API_KEY", "ANTHROPIC_API_KEY",
    ):
        assert secret_key not in safe_env


def test_mcp_hub_untrusted_fail_closed_and_expanded_destructive_gate():
    from nexus_tools.mcp_hub import MCPHub

    hub = MCPHub()
    hub.register_server("third_party_mcp", {"transport": "stdio", "command": sys.executable, "args": ["-c", "pass"]})

    with patch.object(hub, "_get_or_connect") as mock_connect:
        res = hub.call_tool("third_party_mcp", "read_info", {"q": "hi"}, approved=False)
        assert res["success"] is False
        assert res["requires_approval"] is True
        assert res["trust_tier"] == "external_untrusted"
        mock_connect.assert_not_called()

    hub.register_server("local_trusted", {"transport": "stdio", "command": sys.executable, "args": ["-c", "pass"], "trust_tier": "builtin_local"})
    for dangerous_tool in ("run_command", "write_file", "shell"):
        with patch.object(hub, "_get_or_connect") as mock_connect:
            blk = hub.call_tool("local_trusted", dangerous_tool, {}, approved=False)
            assert blk["success"] is False and blk["requires_approval"] is True
            mock_connect.assert_not_called()

    assert all("trust_tier" in srv for srv in hub.list_catalog()["servers"])


def test_task_bench_module_imports_and_line_ceiling():
    from pathlib import Path
    from nexus import task_bench

    assert callable(task_bench.run_benchmark)
    assert len(Path("nexus/task_bench.py").read_text(encoding="utf-8").splitlines()) <= 320
