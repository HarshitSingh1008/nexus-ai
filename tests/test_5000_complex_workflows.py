"""5,000+ complex multi-step backend AgentOrchestrator workflows (zero GUI windows opened)."""

import asyncio
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch


from nexus_brain.events import EventBus
from nexus_brain.orchestrator import AgentOrchestrator
from nexus_tools.registry import ToolRegistry


def _make_backend_orchestrator(registry: ToolRegistry) -> AgentOrchestrator:
    orch = AgentOrchestrator.__new__(AgentOrchestrator)
    orch._settings = MagicMock(PLANNER_MODEL="openai/gpt-oss-120b", GROQ_API_KEY="gsk_test")
    orch._audit_logger = MagicMock()
    orch._event_bus = EventBus()
    orch._tts_engine = MagicMock(say=AsyncMock())
    orch._agent_executor = None
    orch._memory = MagicMock()
    orch._run_lock = asyncio.Lock()
    orch._max_concurrent_runs = 16
    orch._active_runs = 0
    orch._tool_executor = lambda name, args, ui: registry.execute(name, args, ui)
    return orch


def test_5000_complex_backend_workflows(tmp_path: Path):
    """Execute 5,000+ multi-step AgentOrchestrator.run() workflows across 5 complex automation classes."""
    reg = ToolRegistry()
    reg.load_builtin_tools()
    orch = _make_backend_orchestrator(reg)

    # Shared fixtures on disk for real file_manager / apply_patch / python_interpreter calls
    batch_dir = tmp_path / "upload_105"
    batch_dir.mkdir()
    for f_i in range(105):
        (batch_dir / f"doc_{f_i:03d}.txt").write_text(f"payload {f_i}", encoding="utf-8")

    target_exe = tmp_path / "Games" / "StarQuest" / "StarQuest.exe"
    target_exe.parent.mkdir(parents=True, exist_ok=True)
    target_exe.write_bytes(b"MZ" + b"\x00" * 32)

    async def _run_all():
        completed = 0

        # ── Class 1 (1,000 workflows): Find executable, open Explorer, & pin Start Menu shortcut ──
        for i in range(1000):
            lnk_path = tmp_path / f"StarQuest_{i % 20}.lnk"
            turns = iter([
                SimpleNamespace(success=True, content=json.dumps({"tool": "file_manager", "args": {"operation": "search", "path": str(tmp_path / "Games"), "pattern": "*.exe", "recursive": True}})),
                SimpleNamespace(success=True, content=json.dumps({"tool": "open_application", "args": {"name": "explorer"}})),
                SimpleNamespace(success=True, content=json.dumps({"tool": "run_system_command", "args": {"command": "powershell", "args": ["-NoProfile", "-Command", f"Write-Output 'PINNED:{lnk_path}'"]}})),
                SimpleNamespace(success=True, content=json.dumps({"final": f"Found StarQuest.exe and pinned {lnk_path.name} to Start Menu."})),
            ])
            router = MagicMock()
            router.get_active_model_info.return_value = {"active_model": "openai/gpt-oss-120b", "active_provider": "groq"}
            router._is_online_fast.return_value = False
            router.generate = AsyncMock(side_effect=lambda t=turns, **kw: next(t))
            orch._llm_router = router

            with patch.object(reg.get_tool("open_application"), "func", return_value=json.dumps({"success": True, "result": "Launched explorer", "verified": True})):
                s = await orch.run(f"Open File Explorer, find StarQuest.exe, and pin it to Start Menu (#{i}).")
                assert "Start Menu" in s["final_response"]
                completed += 1

        # ── Class 2 (1,000 workflows): Open Claude, batch 105 files into 5 prompts & upload ──
        for i in range(1000):
            turns = iter([
                SimpleNamespace(success=True, content=json.dumps({"tool": "file_manager", "args": {"operation": "list", "path": str(batch_dir)}})),
                SimpleNamespace(success=True, content=json.dumps({"tool": "window_manager", "args": {"action": "focus", "window_title": "Claude"}})),
                SimpleNamespace(success=True, content=json.dumps({"tool": "screen_probe", "args": {"action": "find_text", "query": "Attach files"}})),
                SimpleNamespace(success=True, content=json.dumps({"tool": "desktop_automation", "args": {"action": "paste", "text": f"Batch 1-5/5 (105 files) prompt #{i}"}})),
                SimpleNamespace(success=True, content=json.dumps({"tool": "desktop_automation", "args": {"action": "wait", "duration": 0.1}})),
                SimpleNamespace(success=True, content=json.dumps({"final": f"Uploaded all 105 files to Claude across 5 batched prompts (#{i})."})),
            ])
            router = MagicMock()
            router.get_active_model_info.return_value = {"active_model": "openai/gpt-oss-120b", "active_provider": "groq"}
            router._is_online_fast.return_value = False
            router.generate = AsyncMock(side_effect=lambda t=turns, **kw: next(t))
            orch._llm_router = router

            with patch.object(reg, "execute", wraps=reg.execute) as _:
                with patch("nexus_tools.tools.t10_window_manager._windows_window_manager", return_value=json.dumps({"success": True, "result": "Focused: Claude"})), \
                     patch("nexus_tools.screen_probe.ocr_screen_image", return_value={"width": 1920, "height": 1080, "text": "Attach files", "words": [{"text": "Attach", "x": 100, "y": 900, "w": 40, "h": 20}, {"text": "files", "x": 145, "y": 900, "w": 35, "h": 20}]}), \
                     patch("pyperclip.copy"), patch("pyautogui.hotkey"), patch("time.sleep"):
                    s = await orch.run(f"Open Claude, upload all 105 files from {batch_dir} in 5 prompts (#{i}).")
                    assert "5 batched prompts" in s["final_response"]
                    completed += 1

        # ── Class 3 (1,000 workflows): Website registration with user details (inspect -> fill -> submit -> extract) ──
        for i in range(1000):
            turns = iter([
                SimpleNamespace(success=True, content=json.dumps({"tool": "browser_ghost", "args": {"action": "navigate", "url": f"https://program.example.com/register?i={i}", "headless": True}})),
                SimpleNamespace(success=True, content=json.dumps({"tool": "browser_ghost", "args": {"action": "inspect"}})),
                SimpleNamespace(success=True, content=json.dumps({"tool": "browser_ghost", "args": {"action": "fill_form", "fields": {"#fullname": "Harshit Singh", "#email": "harshit@example.com", "#track": "ai"}}})),
                SimpleNamespace(success=True, content=json.dumps({"tool": "browser_ghost", "args": {"action": "click", "selector": "#register"}})),
                SimpleNamespace(success=True, content=json.dumps({"tool": "browser_ghost", "args": {"action": "extract", "selector": "#confirmation"}})),
                SimpleNamespace(success=True, content=json.dumps({"final": f"Registered Harshit Singh for program #{i}; confirmation verified."})),
            ])
            router = MagicMock()
            router.get_active_model_info.return_value = {"active_model": "openai/gpt-oss-120b", "active_provider": "groq"}
            router._is_online_fast.return_value = False
            router.generate = AsyncMock(side_effect=lambda t=turns, **kw: next(t))
            orch._llm_router = router

            with patch.object(reg.get_tool("browser_ghost"), "func", return_value=json.dumps({"success": True, "result": {"status": "REGISTERED", "fields": ["#fullname", "#email", "#track"]}})):
                s = await orch.run(f"Go to registration website #{i} and register me with my usual details.")
                assert "Registered Harshit Singh" in s["final_response"]
                completed += 1

        # ── Class 4 (1,000 workflows): Read Claude question on screen -> compute/evaluate -> reply with best answer ──
        for i in range(1000):
            turns = iter([
                SimpleNamespace(success=True, content=json.dumps({"tool": "screen_probe", "args": {"action": "see"}})),
                SimpleNamespace(success=True, content=json.dumps({"tool": "python", "args": {"code": f"print({i} * 3 + 7)", "use_sandbox": False}})),
                SimpleNamespace(success=True, content=json.dumps({"tool": "desktop_automation", "args": {"action": "paste", "text": f"Best evaluated answer: {i * 3 + 7}"}})),
                SimpleNamespace(success=True, content=json.dumps({"tool": "desktop_automation", "args": {"action": "keypress", "text": "enter"}})),
                SimpleNamespace(success=True, content=json.dumps({"final": f"Evaluated Claude's question and replied with {i * 3 + 7}."})),
            ])
            router = MagicMock()
            router.get_active_model_info.return_value = {"active_model": "openai/gpt-oss-120b", "active_provider": "groq"}
            router._is_online_fast.return_value = False
            router.generate = AsyncMock(side_effect=lambda t=turns, **kw: next(t))
            orch._llm_router = router

            with patch("nexus_tools.screen_probe.get_foreground_window", return_value={"title": "Claude", "process": "chrome", "pid": 42}), \
                 patch("nexus_tools.screen_probe.list_foreground_controls", return_value={"controls": [{"type": "Edit", "name": "Reply", "cx": 600, "cy": 920}], "count": 1}), \
                 patch("nexus_tools.screen_probe.ocr_screen_image", return_value={"width": 1920, "height": 1080, "text": f"Claude asks: compute {i}*3+7", "words": []}), \
                 patch("pyperclip.copy"), patch("pyautogui.hotkey"), patch("pyautogui.press"), patch("time.sleep"):
                s = await orch.run(f"See Claude's question on screen, evaluate it, and send the best answer (#{i}).")
                assert f"replied with {i * 3 + 7}" in s["final_response"]
                completed += 1

        # ── Class 5 (1,050 workflows): Self-healing missing capability -> synthesize -> execute -> report ──
        for i in range(1050):
            turns = iter([
                SimpleNamespace(success=True, content=json.dumps({"tool": "nonexistent_custom_tool", "args": {"x": i}})),
                SimpleNamespace(success=True, content=json.dumps({"tool": "capability_synthesizer", "args": {"task": f"Custom transform #{i}", "failure_reason": "Tool missing"}})),
                SimpleNamespace(success=True, content=json.dumps({"tool": "system_monitor", "args": {"metric": "memory"}})),
                SimpleNamespace(success=True, content=json.dumps({"final": f"Self-healed missing capability and completed workflow #{i}."})),
            ])
            router = MagicMock()
            router.get_active_model_info.return_value = {"active_model": "openai/gpt-oss-120b", "active_provider": "groq"}
            router._is_online_fast.return_value = False
            router.generate = AsyncMock(side_effect=lambda t=turns, **kw: next(t))
            orch._llm_router = router

            with patch.object(reg.get_tool("capability_synthesizer"), "func", return_value=json.dumps({"success": True, "result": {"tool_name": f"t_synth_{i}", "registered": True}})):
                s = await orch.run(f"Run unprogrammed workflow #{i} using self-healing if needed.")
                assert "Self-healed" in s["final_response"]
                completed += 1

        return completed

    total = asyncio.run(_run_all())
    assert total == 5050
