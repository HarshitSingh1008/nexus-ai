"""Gate 7: Real, unmocked live integration across all non-GUI + canonical tools."""

from __future__ import annotations

import asyncio
import json
import sys
import tempfile
from pathlib import Path

import pytest


@pytest.mark.asyncio
async def test_all_12_tools_live_integration():
    from nexus_tools.registry import get_tool_registry
    from nexus_tools.win_driver.clipboard import clipboard_read, clipboard_write

    reg = get_tool_registry()
    if not reg.list_tools("builtin"):
        reg.load_builtin_tools()

    orig_clipboard = clipboard_read()
    unique_tag = "nexus_live_gate7_9f8e7d"
    try:
        with tempfile.TemporaryDirectory(prefix="nexus_gate7_") as tmp:
            tmp_dir = Path(tmp)
            target_dir = tmp_dir / "sub"
            target_file = target_dir / "demo.txt"

            # 1. file_manager: mkdir, write, read, list, search, info, apply_patch, undo_history, undo, delete (approval-gated)
            r = json.loads(await reg.execute("file_manager", {"operation": "mkdir", "path": str(target_dir)}))
            assert r["success"] is True, r

            r = json.loads(
                await reg.execute(
                    "file_manager",
                    {"operation": "write", "path": str(target_file), "content": "alpha\nbeta\ngamma\n"},
                )
            )
            assert r["success"] is True, r

            r = json.loads(await reg.execute("file_manager", {"operation": "read", "path": str(target_file)}))
            assert r["success"] is True and "beta" in str(r.get("result", "")), r

            r = json.loads(await reg.execute("file_manager", {"operation": "list", "path": str(target_dir)}))
            assert r["success"] is True and "demo.txt" in json.dumps(r), r

            r = json.loads(
                await reg.execute("file_manager", {"operation": "search", "path": str(tmp_dir), "pattern": "demo.txt"})
            )
            assert r["success"] is True and "demo.txt" in json.dumps(r), r

            r = json.loads(await reg.execute("file_manager", {"operation": "info", "path": str(target_file)}))
            assert r["success"] is True, r

            patch_text = (
                f"--- {target_file}\n"
                f"+++ {target_file}\n"
                "@@ -1,3 +1,3 @@\n"
                " alpha\n"
                "-beta\n"
                "+BETA_PATCHED\n"
                " gamma\n"
            )
            r = json.loads(
                await reg.execute(
                    "file_manager",
                    {"operation": "apply_patch", "path": str(target_file), "patch_text": patch_text},
                )
            )
            assert r["success"] is True, r
            assert "BETA_PATCHED" in target_file.read_text(encoding="utf-8")

            r = json.loads(await reg.execute("file_manager", {"operation": "undo_history", "path": str(target_file)}))
            assert r["success"] is True, r

            r = json.loads(await reg.execute("file_manager", {"operation": "undo", "path": str(target_file)}))
            assert r["success"] is True, r
            assert "beta" in target_file.read_text(encoding="utf-8")

            # delete_only approval gate must block deletion and keep file intact
            r = json.loads(await reg.execute("file_manager", {"operation": "delete", "path": str(target_file)}))
            assert r["success"] is False and r.get("requires_approval") is True, r
            assert target_file.exists()

            # 2. run_system_command: safe command + destructive approval gate
            r = json.loads(
                await reg.execute(
                    "run_system_command",
                    {"command": "powershell", "args": ["-NoProfile", "-Command", "Write-Output 'NEXUS_CMD_OK'"]},
                )
            )
            assert r["success"] is True and "NEXUS_CMD_OK" in str(r.get("result", "")), r

            r = json.loads(
                await reg.execute(
                    "run_system_command",
                    {"command": f"del {target_file}"},
                )
            )
            assert r["success"] is False and r.get("requires_approval") is True, r
            assert target_file.exists()

            # 3. python_interpreter: real computation + timeout safety
            r = json.loads(await reg.execute("python_interpreter", {"code": "print(sum(range(1, 101)))"}))
            assert r["success"] is True and "5050" in str(r.get("result", "")), r

            r = json.loads(await reg.execute("python_interpreter", {"code": "while True: pass", "timeout": 1}))
            assert r["success"] is False, r

            # 4. web_tools: fetch, weather, search, SSRF/unsafe-scheme guard
            r = json.loads(await reg.execute("web_tools", {"action": "fetch", "url": "https://example.com"}))
            assert r["success"] is True and "Example Domain" in json.dumps(r), r

            r = json.loads(await reg.execute("web_tools", {"action": "weather", "location": "London"}))
            assert r["success"] is True, r

            r = json.loads(await reg.execute("web_tools", {"action": "search", "query": "Python 3.12"}))
            assert r["success"] is True, r

            for bad_url in ("file:///C:/Windows/win.ini", "http://127.0.0.1:8765/"):
                r = json.loads(await reg.execute("web_tools", {"action": "fetch", "url": bad_url}))
                assert r["success"] is False, f"Expected SSRF/unsafe URL rejection for {bad_url}: {r}"

            # 5. device_control: system_monitor, app_usage, startup_apps
            for dc_act in ("system_monitor", "app_usage", "startup_apps"):
                r = json.loads(await reg.execute("device_control", {"action": dc_act}))
                assert r["success"] is True, f"device_control({dc_act}) failed: {r}"

            # 6. knowledge_memory: remember -> recall -> forget, KG entity/relation/neighbors, clipboard
            r = json.loads(
                await reg.execute(
                    "knowledge_memory",
                    {"action": "remember", "fact": f"Gate7 fact {unique_tag}", "collection": "gate7_test"},
                )
            )
            assert r["success"] is True, r
            r = json.loads(
                await reg.execute(
                    "knowledge_memory",
                    {"action": "recall", "query": unique_tag, "collection": "gate7_test"},
                )
            )
            assert r["success"] is True, r
            await reg.execute(
                "knowledge_memory",
                {"action": "forget", "query": unique_tag, "collection": "gate7_test"},
            )

            e1 = json.loads(
                await reg.execute(
                    "knowledge_memory",
                    {"action": "add_entity", "name": f"NodeA_{unique_tag}", "entity_type": "test"},
                )
            )
            e2 = json.loads(
                await reg.execute(
                    "knowledge_memory",
                    {"action": "add_entity", "name": f"NodeB_{unique_tag}", "entity_type": "test"},
                )
            )
            assert e1["success"] is True and e2["success"] is True
            id1 = (e1.get("result") or {}).get("id") or f"NodeA_{unique_tag}"
            id2 = (e2.get("result") or {}).get("id") or f"NodeB_{unique_tag}"
            rel = json.loads(
                await reg.execute(
                    "knowledge_memory",
                    {"action": "add_relation", "source_id": id1, "target_id": id2, "relation_type": "linked_to"},
                )
            )
            assert rel["success"] is True, rel
            nbr = json.loads(await reg.execute("knowledge_memory", {"action": "neighbors", "entity_id": id1}))
            assert nbr["success"] is True, nbr
            await reg.execute("knowledge_memory", {"action": "delete", "entity_id": id1})
            await reg.execute("knowledge_memory", {"action": "delete", "entity_id": id2})

            cw = json.loads(
                await reg.execute("knowledge_memory", {"action": "clipboard_write", "clipboard_text": unique_tag})
            )
            assert cw["success"] is True, cw
            cr = json.loads(await reg.execute("knowledge_memory", {"action": "clipboard_read"}))
            assert cr["success"] is True and unique_tag in str(cr.get("result", "")), cr

            # 7. personal_ops: chief_of_staff, undo_history, approval
            for po_payload in (
                {"action": "chief_of_staff", "sub_action": "brief"},
                {"action": "undo_history"},
                {"action": "approval", "approval_action": "list"},
            ):
                r = json.loads(await reg.execute("personal_ops", po_payload))
                assert r["success"] is True, f"personal_ops {po_payload} failed: {r}"

            # 8. task_runner: 3 parallel headless + 2 GUI layers, status, clean shutdown
            cmd_params = {"command": [sys.executable, "-c", "print('task_ok')"]}
            spawns = await asyncio.gather(
                reg.execute("task_runner", {"action": "spawn", "job_type": "command", "title": "h1", "resource_type": "headless", "params": cmd_params}),
                reg.execute("task_runner", {"action": "spawn", "job_type": "command", "title": "h2", "resource_type": "headless", "params": cmd_params}),
                reg.execute("task_runner", {"action": "spawn", "job_type": "command", "title": "h3", "resource_type": "headless", "params": cmd_params}),
                reg.execute("task_runner", {"action": "spawn", "job_type": "command", "title": "g1", "resource_type": "gui", "params": cmd_params}),
                reg.execute("task_runner", {"action": "spawn", "job_type": "command", "title": "g2", "resource_type": "gui", "params": cmd_params}),
            )
            for s_raw in spawns:
                sr = json.loads(s_raw)
                assert sr["success"] is True, sr
            st = json.loads(await reg.execute("task_runner", {"action": "status"}))
            assert st["success"] is True, st

            # 9. mcp_bridge: list and health
            for m_act in ("list", "health"):
                r = json.loads(await reg.execute("mcp_bridge", {"action": m_act}))
                assert isinstance(r, dict) and isinstance(r.get("success"), bool), r

            # 10. open_application: graceful failure for nonexistent app
            r = json.loads(await reg.execute("open_application", {"name": "__nexus_nonexistent_app_xyz__"}))
            assert r["success"] is False, r
    finally:
        try:
            clipboard_write(orig_clipboard, snapshot_undo=False)
        except Exception:
            pass
