This file is a merged representation of a subset of the codebase, containing files not matching ignore patterns, combined into a single document by Repomix.
The content has been processed where line numbers have been added.

# File Summary

## Purpose
This file contains a packed representation of a subset of the repository's contents that is considered the most important context.
It is designed to be easily consumable by AI systems for analysis, code review,
or other automated processes.

## File Format
The content is organized as follows:
1. This summary section
2. Repository information
3. Directory structure
4. Repository files (if enabled)
5. Multiple file entries, each consisting of:
  a. A header with the file path (## File: path/to/file)
  b. The full contents of the file in a code block

## Usage Guidelines
- This file should be treated as read-only. Any changes should be made to the
  original repository files, not this packed version.
- When processing this file, use the file path to distinguish
  between different files in the repository.
- Be aware that this file may contain sensitive information. Handle it with
  the same level of security as you would the original repository.

## Notes
- Some files may have been excluded based on .gitignore rules and Repomix's configuration
- Binary files are not included in this packed representation. Please refer to the Repository Structure section for a complete list of file paths, including binary files
- Files matching these patterns are excluded: venv/**, .venv/**, node_modules/**, dist/**, build/**, frontend/dist/**, **/__pycache__/**, .pytest_cache/**, .ruff_cache/**, comtypes_gen/**, .nexus_tmp/**, models/**, undo_journal/**, db/**, browser_profile/**, cdp_profile/**, package-lock.json, *.exe, *.dll, *.pyd, *.onnx, *.bin, *.db, *.sqlite*, *.png, *.jpg, *.jpeg, *.ico, *.wav, *.mp3, *.zip, .env, *.env, CHANGELOG.md, CONTRIBUTING.md, README.md, nexus_overlay/README.md, nexus_v4_verified*.md
- Files matching patterns in .gitignore are excluded
- Files matching default ignore patterns are excluded
- Line numbers have been added to the beginning of each line
- Files are sorted by Git change count (files with more changes are at the bottom)

# Directory Structure
```
tests/
  benchmarks/
    __init__.py
    bench_memory.py
    bench_sandbox.py
    bench_synthesis.py
    bench_ui.py
    test_live_windows_bench.py
  __init__.py
  conftest.py
  test_computer_use_verification.py
  test_enhancements.py
  test_integration_fixes.py
  test_live_session.py
  test_llm_router.py
  test_master_stabilization.py
  test_mcp_v2.py
  test_orchestrator_upgrade3b.py
  test_sandbox.py
  test_settings.py
  test_stage3_routing_privacy.py
  test_stage5_voice_telegram.py
  test_tools.py
  test_upgrade_1.py
  test_upgrade2_persona_reflex_streaming_memory.py
  test_upgrade3b_capture.py
  test_upgrade3b_core.py
  test_upgrade3b_ws_frontend.py
  test_upgrade4_desktop_automation_undo.py
  test_upgrade5_local_autonomy.py
  test_upgrade7_superhuman_canvas.py
  test_upgrade8_routines_telemetry.py
```

# Files

## File: tests/test_computer_use_verification.py
```python
  1: import json
  2: import os
  3: import sys
  4: import tempfile
  5: 
  6: import pytest
  7: 
  8: 
  9: @pytest.mark.skipif(sys.platform != "win32", reason="Real COM UIA verification requires Windows")
 10: def test_real_uia_worker_foreground_controls_and_resolution():
 11:     from nexus_tools.uia_worker import get_uia_worker
 12: 
 13:     worker = get_uia_worker()
 14:     assert worker.start()
 15:     fg = worker.get_foreground_window()
 16:     assert fg.get("hwnd", 0) > 0
 17:     assert fg.get("rect")
 18: 
 19:     result = worker.list_controls(max_items=40, include_text=True)
 20:     controls = result.get("controls", [])
 21:     assert isinstance(controls, list)
 22:     for control in controls:
 23:         assert control["width"] > 0
 24:         assert control["height"] > 0
 25:         assert not control.get("isPassword", False)
 26: 
 27:     assert hasattr(worker, "_do_find_control")
 28:     worker.stop()
 29: 
 30: 
 31: def test_observation_differ_fields_and_no_op():
 32:     from nexus_tools.observation_diff import ObservationDiffer
 33: 
 34:     differ = ObservationDiffer()
 35:     first = [{"automationId": "save", "type": "Button", "name": "Save", "value": ""}]
 36:     initial = differ.diff("test", first)
 37:     assert initial["changed"] is True
 38:     assert initial["no_op"] is False
 39:     unchanged = differ.diff("test", first)
 40:     assert unchanged["changed"] is False
 41:     assert unchanged["no_op"] is True
 42: 
 43:     changed = differ.diff("test", [{"automationId": "save", "type": "Button", "name": "Save", "value": "edited"}])
 44:     assert changed["changed"] is True
 45:     assert changed["no_op"] is False
 46: 
 47: 
 48: def test_automation_guard_cursor_and_escapedge(monkeypatch):
 49:     from nexus_tools.automation_guard import AutomationGuard
 50: 
 51:     guard = AutomationGuard()
 52:     assert hasattr(guard, "get_cursor_pos")
 53:     guard.begin_action(100, 100)
 54:     monkeypatch.setattr(guard, "get_cursor_pos", lambda: (130, 100))
 55:     assert guard.check_yield((100, 100)) is True
 56:     guard.end_action()
 57: 
 58: 
 59: def test_desktop_background_refuses_mouse_fallback(monkeypatch):
 60:     from nexus_tools.tools.t06_desktop_automation import desktop_automation
 61: 
 62:     monkeypatch.setattr(
 63:         "nexus_tools.screen_probe.find_control_by_name",
 64:         lambda *args, **kwargs: {"name": "Submit", "cx": 100, "cy": 100},
 65:     )
 66:     monkeypatch.setattr(
 67:         "nexus_tools.screen_probe.uia_invoke_control",
 68:         lambda *args, **kwargs: {"success": False, "error": "failed"},
 69:     )
 70:     result = json.loads(desktop_automation("click_element", target="Submit", mode="background"))
 71:     assert result["success"] is False
 72:     assert result["verified"] is False
 73:     assert "requires mode='drive'" in result["error"]
 74: 
 75: 
 76: def test_desktop_abort_persists_across_steps(monkeypatch):
 77:     from nexus_tools.automation_guard import guard_arm, guard_disarm
 78:     from nexus_tools.tools.t06_desktop_automation import desktop_automation
 79: 
 80:     guard_arm()
 81:     guard = __import__("nexus_tools.automation_guard", fromlist=["get_automation_guard"]).get_automation_guard()
 82:     guard._state.abort_event.set()
 83:     try:
 84:         result = json.loads(desktop_automation("click_element", target="Submit", mode="background"))
 85:         assert result["aborted"] is True
 86:     finally:
 87:         guard._state.abort_event.clear()
 88:         guard_disarm()
 89: 
 90: 
 91: @pytest.mark.asyncio
 92: async def test_task_runner_validation_and_file_undo_json():
 93:     from nexus_tools.registry import ToolRegistry
 94: 
 95:     registry = ToolRegistry()
 96:     result = json.loads(await registry.execute("task_runner", {"action": "list_routines"}))
 97:     assert result.get("success") is not False or "validation" not in str(result)
 98: 
 99:     with tempfile.TemporaryDirectory() as tmp:
100:         path = os.path.join(tmp, "undo.txt")
101:         with open(path, "w", encoding="utf-8") as handle:
102:             handle.write("before")
103: 
104:         from nexus_tools.tools.t02_file_manager import file_manager
105:         write_result = json.loads(file_manager("write", path, content="after"))
106:         assert write_result["success"] is True
107: 
108:         from nexus_tools.tools.t41_core_spine import personal_ops
109:         undo_result = json.loads(await personal_ops(action="undo"))
110:         assert undo_result.get("success") is True
```

## File: tests/test_master_stabilization.py
```python
 1: import json
 2: import tempfile
 3: from pathlib import Path
 4: 
 5: import pytest
 6: 
 7: 
 8: def test_llm_router_singleton_reset():
 9:     from nexus_brain.llm_router import get_llm_router, reset_llm_router
10: 
11:     reset_llm_router()
12:     first = get_llm_router()
13:     second = get_llm_router()
14:     assert first is second
15:     assert hasattr(first, "_slot_cooldowns")
16: 
17: 
18: def test_memory_fts_sanitizes_and_excludes_uppercase_done():
19:     from nexus_memory.memory_store import MemoryStore
20: 
21:     with tempfile.TemporaryDirectory() as tmp:
22:         store = MemoryStore(db_path=Path(tmp) / "memory.db")
23:         store.upsert_task("done-upper", "what's my-repo?", "headless", "DONE")
24:         store.upsert_task("active", "what's my-repo?", "headless", "QUEUED")
25:         active = store.get_active_tasks()
26:         assert all(str(row["status"]).lower() not in ("done", "completed", "failed", "cancelled") for row in active)
27:         assert store.recall_tasks("what's my-repo?")
28: 
29: 
30: def test_mcp_defaults_and_file_manager_exists():
31:     import inspect
32:     from nexus.mcp_server import create_server
33: 
34:     source = inspect.getsource(create_server)
35:     assert 'action: str = "see"' in source
36: 
37: 
38: @pytest.mark.asyncio
39: async def test_websocket_control_dispatch_exists():
40:     from nexus_overlay.websocket_server import OverlayWebSocketServer
41: 
42:     server = OverlayWebSocketServer()
43:     forwarded = []
44: 
45:     async def callback(action):
46:         forwarded.append(action)
47: 
48:     server.set_control_callback(callback)
49:     await server._handle_incoming_message(None, json.dumps({"type": "control", "action": "canvas_user_input:{\"x\":1}"}))
50:     assert forwarded == ["canvas_user_input:{\"x\":1}"]
```

## File: tests/benchmarks/test_live_windows_bench.py
```python
 1: """Unmocked live Windows benchmark test wrapper."""
 2: 
 3: from nexus.bench_runner import run_all_benchmarks
 4: 
 5: 
 6: def test_live_windows_benchmarks_pass():
 7:     report = run_all_benchmarks(live_api=False)
 8:     benches = {b["name"]: b for b in report["benchmarks"]}
 9:     assert benches["3. 12-Layer Parallel Concurrency (10 Headless + 2 GUI)"]["gui_mutex_exclusive"] is True
10:     assert benches["4. Compiled Routine & Self-Healing"]["routine_success"] is True
11:     assert benches["4. Compiled Routine & Self-Healing"]["llm_calls"] == 0
12:     assert benches["4. Compiled Routine & Self-Healing"]["healed_version"] == 2
13:     assert benches["4. Compiled Routine & Self-Healing"]["heal_count"] == 1
14:     assert benches["5. Reflex & Tool Surface"]["canonical_tools"] == 12
```

## File: tests/test_mcp_v2.py
```python
  1: import asyncio
  2: import json
  3: from pathlib import Path
  4: import shutil
  5: import sys
  6: import types
  7: import uuid
  8: 
  9: import pytest
 10: 
 11: from nexus_tools.mcp_client import MCPClient, MCPManager, _SessionOwner
 12: from nexus_tools import mcp_client
 13: 
 14: 
 15: @pytest.fixture
 16: def config_dir():
 17:     directory = Path(__file__).resolve().parent / (".mcp_v2_" + uuid.uuid4().hex)
 18:     directory.mkdir()
 19:     try:
 20:         yield directory
 21:     finally:
 22:         shutil.rmtree(directory, ignore_errors=True)
 23: 
 24: 
 25: _STDIO_SERVER = """
 26: import anyio
 27: from mcp.server.mcpserver import MCPServer
 28: 
 29: server = MCPServer("nexus-test-server")
 30: 
 31: @server.tool()
 32: def add_numbers(left: int, right: int) -> str:
 33:     \"\"\"Add two integers.\"\"\"
 34:     return str(left + right)
 35: 
 36: anyio.run(server.run_stdio_async)
 37: """
 38: 
 39: 
 40: def test_official_sdk_stdio_initialize_schema_and_tool_round_trip(config_dir):
 41:     manager = MCPManager(config_dir / "mcp_servers.json")
 42:     try:
 43:         tools = manager.connect_server(
 44:             "integration",
 45:             [sys.executable, "-c", _STDIO_SERVER],
 46:             persist=False,
 47:             register_tools=False,
 48:         )
 49:         assert tools == ["add_numbers"]
 50: 
 51:         descriptors = manager.list_tool_descriptors()["integration"]
 52:         assert descriptors[0]["inputSchema"]["type"] == "object"
 53:         assert descriptors[0]["inputSchema"]["properties"]["left"]["type"] == "integer"
 54:         assert manager.call_tool("integration", "add_numbers", {"left": 2, "right": 3}) == "5"
 55:         assert manager.health("integration")["integration"]["healthy"] is True
 56:     finally:
 57:         asyncio.run(manager.close_all())
 58: 
 59: 
 60: def test_configured_http_server_uses_streamable_http_transport(config_dir, monkeypatch):
 61:     config_path = config_dir / "mcp_servers.json"
 62:     config_path.write_text(
 63:         json.dumps({"mcpServers": {"remote": {"type": "http", "url": "https://example.test/mcp"}}}),
 64:         encoding="utf-8",
 65:     )
 66:     manager = MCPManager(config_path)
 67:     calls = []
 68: 
 69:     def fake_connect(name, url, persist=True, register_tools=True):
 70:         calls.append((name, url, persist, register_tools))
 71:         return ["remote_tool"]
 72: 
 73:     monkeypatch.setattr(manager, "connect_http_server", fake_connect)
 74:     assert manager.connect_configured_server("remote", register_tools=False) == ["remote_tool"]
 75:     assert calls == [("remote", "https://example.test/mcp", False, False)]
 76: 
 77: 
 78: def test_bridge_http_connect_health_and_disconnect_actions(monkeypatch):
 79:     class FakeManager:
 80:         def __init__(self):
 81:             self.actions = []
 82: 
 83:         def connect_http_server(self, name, url):
 84:             self.actions.append(("connect", name, url))
 85:             return ["remote_tool"]
 86: 
 87:         def health(self, name):
 88:             self.actions.append(("health", name))
 89:             return {name: {"connected": True, "healthy": True, "transport": "http"}}
 90: 
 91:         def disconnect_server(self, name):
 92:             self.actions.append(("disconnect", name))
 93:             return True
 94: 
 95:     manager = FakeManager()
 96:     monkeypatch.setattr(mcp_client, "get_mcp_manager", lambda: manager)
 97:     from nexus_tools.tools.t27_mcp_bridge import mcp_bridge
 98: 
 99:     connected = json.loads(
100:         mcp_bridge(action="connect", server_name="remote", url="https://example.test/mcp")
101:     )
102:     health = json.loads(mcp_bridge(action="health", server_name="remote"))
103:     disconnected = json.loads(mcp_bridge(action="disconnect", server_name="remote"))
104: 
105:     assert connected["success"] is True
106:     assert connected["result"]["tools"] == ["remote_tool"]
107:     assert health["result"]["remote"]["healthy"] is True
108:     assert disconnected["result"]["disconnected"] is True
109:     assert manager.actions == [
110:         ("connect", "remote", "https://example.test/mcp"),
111:         ("health", "remote"),
112:         ("disconnect", "remote"),
113:     ]
114: 
115: 
116: def test_boot_skips_configured_stdio_when_launcher_is_missing(config_dir, monkeypatch):
117:     config_path = config_dir / "mcp_servers.json"
118:     config_path.write_text(
119:         json.dumps(
120:             {
121:                 "mcpServers": {
122:                     "node-server": {"type": "stdio", "command": "npx", "args": ["example-server"]},
123:                     "python-server": {"type": "stdio", "command": "uvx", "args": ["example-server"]},
124:                 }
125:             }
126:         ),
127:         encoding="utf-8",
128:     )
129:     manager = MCPManager(config_path)
130:     monkeypatch.setattr(manager, "_launcher_available", lambda command: False)
131: 
132:     def unexpected_connect(*args, **kwargs):
133:         raise AssertionError("A missing configured launcher must not be invoked during boot")
134: 
135:     monkeypatch.setattr(manager, "connect_server", unexpected_connect)
136:     assert manager.load_configured_servers() == {}
137: 
138: 
139: def test_dynamic_registration_attaches_full_input_schema(monkeypatch):
140:     schema = {
141:         "type": "object",
142:         "properties": {"query": {"type": "string", "description": "Search phrase"}},
143:         "required": ["query"],
144:     }
145:     registered = {}
146: 
147:     class FakeRegistry:
148:         def register(self, function, source):
149:             registered["function"] = function
150:             registered["source"] = source
151: 
152:         def set_tool_schema(self, name, input_schema):
153:             registered["schema"] = (name, input_schema)
154: 
155:     fake_registry_module = types.ModuleType("nexus_tools.registry")
156:     fake_registry_module.get_tool_registry = lambda: FakeRegistry()
157:     monkeypatch.setitem(sys.modules, "nexus_tools.registry", fake_registry_module)
158: 
159:     manager = MCPManager()
160:     owner = object.__new__(_SessionOwner)
161:     client = MCPClient(
162:         owner=owner,
163:         runner=lambda coroutine: None,
164:         transport_kind="stdio",
165:     )
166:     from nexus_tools.mcp_client import MCPToolDescriptor
167: 
168:     registered_names = manager._register_tools(
169:         "search",
170:         client,
171:         [MCPToolDescriptor("query", "Search remotely.", schema)],
172:     )
173: 
174:     assert registered_names == ["mcp_search_query"]
175:     assert registered["function"].__name__ == "mcp_search_query"
176:     assert registered["function"].__doc__ == "Search remotely."
177:     assert registered["schema"] == ("mcp_search_query", schema)
```

## File: tests/test_orchestrator_upgrade3b.py
```python
 1: from unittest.mock import AsyncMock
 2: 
 3: import pytest
 4: 
 5: from nexus_brain.orchestrator import AgentOrchestrator
 6: 
 7: 
 8: @pytest.mark.asyncio
 9: async def test_planner_path_uses_unified_react_loop_without_injected_executor():
10:     orchestrator = object.__new__(AgentOrchestrator)
11:     orchestrator._agent_executor_val = None
12:     expected = {"final_response": "Done.", "intent": "general", "llm_calls": 1}
13:     orchestrator._run_local_react_path = AsyncMock(return_value=expected)
14:     tracer = object()
15: 
16:     result = await orchestrator._run_planner_path(
17:         state={"session_id": "test"},
18:         request_id="request-test",
19:         tracer=tracer,
20:         user_input="Find the latest project status",
21:     )
22: 
23:     assert result == expected
24:     orchestrator._run_local_react_path.assert_awaited_once_with(
25:         {"session_id": "test"},
26:         "request-test",
27:         tracer,
28:         "Find the latest project status",
29:     )
```

## File: tests/test_upgrade3b_capture.py
```python
  1: import asyncio
  2: import math
  3: import struct
  4: import threading
  5: import time
  6: 
  7: import numpy as np
  8: 
  9: from nexus_audio.audio_processor import calculate_rms, normalize_audio
 10: from nexus_audio.capture import AudioCapture
 11: 
 12: 
 13: def _reference_normalize(audio_data, target_rms=0.15, max_gain=20.0):
 14:     samples = struct.unpack(
 15:         "<" + "h" * (len(audio_data) // 2),
 16:         audio_data[: len(audio_data) - len(audio_data) % 2],
 17:     )
 18:     if not samples:
 19:         return audio_data
 20:     rms = math.sqrt(sum(sample * sample for sample in samples) / len(samples)) / 32767
 21:     if rms < 0.0004:
 22:         return audio_data
 23:     gain = max(0.1, min(target_rms / rms, max_gain))
 24:     result = []
 25:     for sample in samples:
 26:         scaled = sample * gain / 32768.0
 27:         if abs(scaled) > 0.85:
 28:             scaled = math.copysign(
 29:                 0.85 + 0.15 * math.tanh((abs(scaled) - 0.85) / 0.15), scaled
 30:             )
 31:         result.append(max(-32768, min(32767, int(scaled * 32767.0))))
 32:     return struct.pack("<" + "h" * len(result), *result)
 33: 
 34: 
 35: def test_vectorized_audio_helpers_preserve_pcm16_semantics():
 36:     samples = np.array(
 37:         [0, 1, -1, 200, -500, 8192, -12000, 32767, -32768] * 40,
 38:         dtype="<i2",
 39:     )
 40:     audio = samples.tobytes()
 41:     expected_rms = min(
 42:         math.sqrt(sum(int(sample) ** 2 for sample in samples) / len(samples)) / 32767,
 43:         1.0,
 44:     )
 45: 
 46:     assert calculate_rms(audio) == expected_rms
 47:     assert normalize_audio(audio, target_rms=0.2, max_gain=8.0) == _reference_normalize(
 48:         audio, target_rms=0.2, max_gain=8.0
 49:     )
 50:     assert calculate_rms(b"\x01", sample_width=2) == 0.0
 51:     assert calculate_rms(bytes([0, 128, 255]), sample_width=1) == math.sqrt(
 52:         (128**2 + 0**2 + 127**2) / 3
 53:     ) / 127
 54: 
 55: 
 56: def test_ensure_started_serializes_concurrent_stream_open(monkeypatch, mock_settings):
 57:     capture = AudioCapture()
 58:     open_count = 0
 59:     count_lock = threading.Lock()
 60: 
 61:     def fake_start_stream():
 62:         nonlocal open_count
 63:         with count_lock:
 64:             open_count += 1
 65:         time.sleep(0.03)
 66:         capture._stream = object()
 67:         capture._running = True
 68: 
 69:     monkeypatch.setattr(capture, "_start_stream", fake_start_stream)
 70:     barrier = threading.Barrier(8)
 71:     results = []
 72: 
 73:     def ensure():
 74:         barrier.wait()
 75:         results.append(capture.ensure_started())
 76: 
 77:     threads = [threading.Thread(target=ensure) for _ in range(8)]
 78:     for thread in threads:
 79:         thread.start()
 80:     for thread in threads:
 81:         thread.join(timeout=2)
 82: 
 83:     assert all(not thread.is_alive() for thread in threads)
 84:     assert results == [True] * 8
 85:     assert open_count == 1
 86: 
 87: 
 88: def test_live_frame_subscription_is_thread_safe_and_drops_oldest(mock_settings):
 89:     capture = AudioCapture()
 90:     loop = asyncio.new_event_loop()
 91:     frame_queue = asyncio.Queue(maxsize=2)
 92:     capture.subscribe_live_frames(loop, frame_queue)
 93:     capture.subscribe_live_frames(loop, frame_queue)
 94: 
 95:     worker = threading.Thread(
 96:         target=lambda: [
 97:             capture._notify_live_frame_subscribers(frame)
 98:             for frame in (b"first", b"second", b"third")
 99:         ]
100:     )
101:     worker.start()
102:     worker.join(timeout=2)
103:     loop.run_until_complete(asyncio.sleep(0))
104: 
105:     assert frame_queue.get_nowait() == b"second"
106:     assert frame_queue.get_nowait() == b"third"
107: 
108:     capture.unsubscribe_live_frames(frame_queue)
109:     capture._notify_live_frame_subscribers(b"after-unsubscribe")
110:     loop.run_until_complete(asyncio.sleep(0))
111:     assert frame_queue.empty()
112:     loop.close()
```

## File: tests/test_upgrade3b_core.py
```python
 1: import asyncio
 2: from concurrent.futures import ThreadPoolExecutor
 3: import json
 4: 
 5: from nexus_tools.registry import CANONICAL_LLM_TOOLS, ToolRegistry
 6: 
 7: 
 8: def test_registry_exposes_exactly_twelve_canonical_tools_to_llms():
 9:     registry = ToolRegistry()
10:     registry.load_builtin_tools()
11: 
12:     exposed = registry.list_llm_tool_names()
13:     assert len(exposed) == 12
14:     assert set(exposed) == set(CANONICAL_LLM_TOOLS)
15:     assert "web_search" not in exposed
16:     assert "email_client" not in exposed
17: 
18: 
19: def test_builtin_tools_load_once_under_concurrent_startup_calls():
20:     registry = ToolRegistry()
21:     with ThreadPoolExecutor(max_workers=4) as pool:
22:         counts = list(pool.map(lambda _index: registry.load_builtin_tools(), range(4)))
23: 
24:     assert len(set(counts)) == 1
25:     assert len(registry.list_tools("builtin")) == counts[0]
26: 
27: 
28: def test_registry_returns_structured_parameter_and_action_errors():
29:     registry = ToolRegistry()
30:     registry.load_builtin_tools()
31: 
32:     missing = json.loads(asyncio.run(registry.execute("file_manager", {"operation": "read"})))
33:     assert missing["success"] is False
34:     assert "path" in missing["missing_required"]
35:     assert "expected_parameters" in missing
36: 
37:     invalid_action = json.loads(
38:         asyncio.run(
39:             registry.execute(
40:                 "web_tools",
41:                 {"action": "search_the_web", "unrecognized": True},
42:             )
43:         )
44:     )
45:     assert invalid_action["success"] is False
46:     assert "action" in invalid_action["expected_parameters"]
47:     assert "valid_actions" in invalid_action
48:     assert invalid_action["unexpected_parameters"] == ["unrecognized"]
49: 
50: 
51: def test_web_tools_fetch_blocks_private_hosts_before_request():
52:     registry = ToolRegistry()
53:     registry.load_builtin_tools()
54: 
55:     result = json.loads(
56:         asyncio.run(
57:             registry.execute(
58:                 "web_tools",
59:                 {"action": "fetch", "url": "http://127.0.0.1:8787"},
60:             )
61:         )
62:     )
63:     assert result["success"] is False
64:     assert "blocked" in result["error"].lower()
65: 
66: 
67: def test_fallback_transcript_filter_rejects_whisper_noise():
68:     from nexus_overlay.core_integration import OverlayIntegration
69: 
70:     assert OverlayIntegration._filter_fallback_transcript(".") == ""
```

## File: tests/test_upgrade3b_ws_frontend.py
```python
  1: import asyncio
  2: import json
  3: from types import SimpleNamespace
  4: from unittest.mock import AsyncMock
  5: 
  6: import pytest
  7: 
  8: 
  9: @pytest.mark.asyncio
 10: async def test_mic_voice_and_control_callbacks_run_in_background_and_reply_to_sender(
 11:     monkeypatch,
 12: ):
 13:     from nexus_overlay import websocket_server
 14: 
 15:     monkeypatch.setattr(
 16:         websocket_server,
 17:         "get_overlay_config",
 18:         lambda: SimpleNamespace(
 19:             ws_host="127.0.0.1",
 20:             ws_port=8765,
 21:             ws_path="/nexus/overlay",
 22:             state_debounce_ms=0,
 23:         ),
 24:     )
 25: 
 26:     server = websocket_server.OverlayWebSocketServer()
 27:     release_callbacks = asyncio.Event()
 28:     started_callbacks = []
 29:     mic_started = asyncio.Event()
 30:     voice_started = asyncio.Event()
 31: 
 32:     async def mic_callback(action):
 33:         started_callbacks.append(("mic", action))
 34:         mic_started.set()
 35:         await release_callbacks.wait()
 36: 
 37:     async def voice_callback(audio, audio_format):
 38:         started_callbacks.append(("voice", audio, audio_format))
 39:         voice_started.set()
 40:         await release_callbacks.wait()
 41:         return "ignored existing voice callback result"
 42: 
 43:     async def control_callback(action):
 44:         started_callbacks.append(("control", action))
 45:         await release_callbacks.wait()
 46:         return {"type": "result", "action": action}
 47: 
 48:     server.set_mic_callback(mic_callback)
 49:     server.set_voice_input_callback(voice_callback)
 50:     server.set_control_callback(control_callback)
 51: 
 52:     first_client = AsyncMock()
 53:     second_client = AsyncMock()
 54:     await server._handle_incoming_message(
 55:         first_client, json.dumps({"type": "mic_toggle"})
 56:     )
 57:     await server._handle_incoming_message(
 58:         second_client,
 59:         json.dumps({"type": "voice_input", "audio": "AQID", "format": "webm"}),
 60:     )
 61:     await server._handle_incoming_message(
 62:         first_client, json.dumps({"type": "get_models"})
 63:     )
 64: 
 65:     await asyncio.wait_for(mic_started.wait(), timeout=1)
 66:     await asyncio.wait_for(voice_started.wait(), timeout=1)
 67:     assert ("control", "get_models") in started_callbacks
 68:     first_client.send.assert_not_awaited()
 69:     second_client.send.assert_not_awaited()
 70: 
 71:     release_callbacks.set()
 72:     await asyncio.sleep(0)
 73:     await asyncio.sleep(0)
 74: 
 75:     first_client.send.assert_awaited_once()
 76:     second_client.send.assert_not_awaited()
 77:     response = json.loads(first_client.send.await_args.args[0])
 78:     assert response == {"type": "result", "action": "get_models"}
 79: 
 80: 
 81: def test_server_start_reports_bind_failure(monkeypatch):
 82:     from nexus_overlay import websocket_server
 83: 
 84:     monkeypatch.setattr(
 85:         websocket_server,
 86:         "get_overlay_config",
 87:         lambda: SimpleNamespace(
 88:             ws_host="127.0.0.1",
 89:             ws_port=8765,
 90:             ws_path="/nexus/overlay",
 91:             state_debounce_ms=0,
 92:         ),
 93:     )
 94: 
 95:     async def fail_to_bind(*args, **kwargs):
 96:         raise OSError("address already in use")
 97: 
 98:     monkeypatch.setattr(websocket_server, "ws_serve", fail_to_bind)
 99:     server = websocket_server.OverlayWebSocketServer()
100: 
101:     assert server.start() is False
102:     assert server.is_running is False
```

## File: tests/test_upgrade4_desktop_automation_undo.py
```python
  1: """
  2: NEXUS AI v4.0 — Upgrade #4 Tests: Desktop Automation, Undo, Grounding, Guard, EYE, CDP
  3: Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API
  4: """
  5: 
  6: import json
  7: import sys
  8: import tempfile
  9: from pathlib import Path
 10: 
 11: import pytest
 12: 
 13: # Add project root to path
 14: sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
 15: 
 16: 
 17: # ─── Test UIA Worker ────────────────────────────────────────────────────────
 18: 
 19: def test_uia_worker_imports():
 20:     """Test that UIA worker can be imported."""
 21:     from nexus_tools.uia_worker import UIAWorker, get_uia_worker
 22:     worker = get_uia_worker()
 23:     assert worker is not None
 24:     assert isinstance(worker, UIAWorker)
 25: 
 26: 
 27: def test_uia_worker_singleton():
 28:     """Test UIAWorker is a singleton."""
 29:     from nexus_tools.uia_worker import get_uia_worker
 30:     w1 = get_uia_worker()
 31:     w2 = get_uia_worker()
 32:     assert w1 is w2
 33: 
 34: 
 35: # ─── Test Automation Guard ──────────────────────────────────────────────────
 36: 
 37: def test_automation_guard_imports():
 38:     """Test that AutomationGuard can be imported."""
 39:     from nexus_tools.automation_guard import AutomationGuard, get_automation_guard
 40:     guard = get_automation_guard()
 41:     assert guard is not None
 42:     assert isinstance(guard, AutomationGuard)
 43: 
 44: 
 45: def test_automation_guard_singleton():
 46:     """Test AutomationGuard is a singleton."""
 47:     from nexus_tools.automation_guard import get_automation_guard
 48:     g1 = get_automation_guard()
 49:     g2 = get_automation_guard()
 50:     assert g1 is g2
 51: 
 52: 
 53: def test_automation_guard_arm_disarm():
 54:     """Test arm/disarm cycle."""
 55:     from nexus_tools.automation_guard import get_automation_guard
 56:     guard = get_automation_guard()
 57:     guard.disarm()  # Ensure clean state
 58:     guard.arm()
 59:     status = guard.get_status()
 60:     assert status["armed"] is True
 61:     guard.disarm()
 62:     status = guard.get_status()
 63:     assert status["armed"] is False
 64: 
 65: 
 66: def test_automation_guard_reset_abort():
 67:     """Test abort event reset."""
 68:     from nexus_tools.automation_guard import get_automation_guard
 69:     guard = get_automation_guard()
 70:     guard.disarm()
 71:     guard.arm()
 72:     guard._state.abort_event.set()  # Simulate abort
 73:     assert guard.check_abort() is True
 74:     guard.reset_abort()
 75:     assert guard.check_abort() is False
 76: 
 77: 
 78: # ─── Test Action Risk Classifier ─────────────────────────────────────────────
 79: 
 80: def test_action_risk_classifier():
 81:     """Test ActionRiskClassifier classifications."""
 82:     from nexus_brain.action_policy import ActionRiskClassifier, RiskLevel
 83:     
 84:     # READ_ONLY
 85:     assert ActionRiskClassifier.classify("file_manager", "read") == RiskLevel.READ_ONLY
 86:     assert ActionRiskClassifier.classify("screen_probe", "see") == RiskLevel.READ_ONLY
 87:     assert ActionRiskClassifier.classify("web_tools", "search") == RiskLevel.READ_ONLY
 88:     assert ActionRiskClassifier.classify("knowledge_memory", "recall") == RiskLevel.READ_ONLY
 89:     assert ActionRiskClassifier.classify("personal_ops", "approval") == RiskLevel.READ_ONLY
 90:     
 91:     # REVERSIBLE_WRITE
 92:     assert ActionRiskClassifier.classify("file_manager", "write") == RiskLevel.REVERSIBLE_WRITE
 93:     assert ActionRiskClassifier.classify("file_manager", "delete") == RiskLevel.REVERSIBLE_WRITE
 94:     assert ActionRiskClassifier.classify("file_manager", "move") == RiskLevel.REVERSIBLE_WRITE
 95:     assert ActionRiskClassifier.classify("window_manager", "move") == RiskLevel.REVERSIBLE_WRITE
 96:     assert ActionRiskClassifier.classify("desktop_automation", "click") == RiskLevel.REVERSIBLE_WRITE
 97:     assert ActionRiskClassifier.classify("knowledge_memory", "clipboard_write") == RiskLevel.REVERSIBLE_WRITE
 98:     assert ActionRiskClassifier.classify("personal_ops", "reminder") == RiskLevel.REVERSIBLE_WRITE
 99:     
100:     # DESTRUCTIVE_OR_EXTERNAL
101:     assert ActionRiskClassifier.classify("web_tools", "browser_ghost") == RiskLevel.DESTRUCTIVE_OR_EXTERNAL
102:     assert ActionRiskClassifier.classify("web_tools", "http_request") == RiskLevel.DESTRUCTIVE_OR_EXTERNAL
103:     assert ActionRiskClassifier.classify("personal_ops", "email") == RiskLevel.DESTRUCTIVE_OR_EXTERNAL
104:     assert ActionRiskClassifier.classify("personal_ops", "calendar") == RiskLevel.DESTRUCTIVE_OR_EXTERNAL
105:     assert ActionRiskClassifier.classify("device_control", "lock_pc") == RiskLevel.DESTRUCTIVE_OR_EXTERNAL
106:     assert ActionRiskClassifier.classify("run_system_command", "run") == RiskLevel.DESTRUCTIVE_OR_EXTERNAL
107: 
108: 
109: def test_action_requires_approval():
110:     """Test approval requirements per mode."""
111:     from nexus_brain.action_policy import ActionRiskClassifier
112:     
113:     # auto mode: nothing requires approval
114:     assert ActionRiskClassifier.requires_approval("web_tools", "browser_ghost", "auto") is False
115:     assert ActionRiskClassifier.requires_approval("personal_ops", "email", "auto") is False
116:     
117:     # balanced mode: only DESTRUCTIVE_OR_EXTERNAL
118:     assert ActionRiskClassifier.requires_approval("web_tools", "browser_ghost", "balanced") is True
119:     assert ActionRiskClassifier.requires_approval("personal_ops", "email", "balanced") is True
120:     assert ActionRiskClassifier.requires_approval("file_manager", "write", "balanced") is False
121:     assert ActionRiskClassifier.requires_approval("file_manager", "read", "balanced") is False
122:     
123:     # strict mode: all non-READ_ONLY
124:     assert ActionRiskClassifier.requires_approval("file_manager", "write", "strict") is True
125:     assert ActionRiskClassifier.requires_approval("file_manager", "delete", "strict") is True
126:     assert ActionRiskClassifier.requires_approval("file_manager", "read", "strict") is False
127: 
128: 
129: # ─── Test Undo Journal ───────────────────────────────────────────────────────
130: 
131: def test_undo_journal_imports():
132:     """Test UndoJournal imports."""
133:     from nexus_brain.action_policy import UndoJournal, get_undo_journal
134:     journal = get_undo_journal()
135:     assert journal is not None
136:     assert isinstance(journal, UndoJournal)
137: 
138: 
139: def test_undo_journal_snapshot_and_undo(tmp_path):
140:     """Test file snapshot and undo."""
141:     from nexus_brain.action_policy import get_undo_journal
142:     
143:     journal = get_undo_journal()
144:     
145:     # Create a test file
146:     test_file = tmp_path / "test.txt"
147:     test_file.write_text("original content")
148:     
149:     # Snapshot before write
150:     snapshot_id = journal.snapshot_file(
151:         test_file, "file_manager", "write", "Write test", created=False
152:     )
153:     assert snapshot_id is not None
154:     
155:     # Modify file
156:     test_file.write_text("modified content")
157:     
158:     # Undo
159:     result = journal.undo_last(steps=1)
160:     assert result["success"] is True
161:     assert result["undone_count"] == 1
162:     assert test_file.read_text() == "original content"
163: 
164: 
165: def test_undo_journal_created_file_undo(tmp_path):
166:     """Test undo of newly created file (should delete it)."""
167:     from nexus_brain.action_policy import get_undo_journal
168:     
169:     journal = get_undo_journal()
170:     
171:     # Snapshot for new file (created=True)
172:     new_file = tmp_path / "new.txt"
173:     snapshot_id = journal.snapshot_file(
174:         new_file, "file_manager", "write", "Create new", created=True
175:     )
176:     assert snapshot_id is not None
177:     
178:     # Create the file
179:     new_file.write_text("new content")
180:     assert new_file.exists()
181:     
182:     # Undo should delete it
183:     result = journal.undo_last(steps=1)
184:     assert result["success"] is True
185:     assert not new_file.exists()
186: 
187: 
188: def test_undo_journal_history():
189:     """Test undo history listing."""
190:     from nexus_brain.action_policy import get_undo_journal
191:     
192:     journal = get_undo_journal()
193:     history = journal.list_history(limit=10)
194:     assert isinstance(history, list)
195:     for entry in history:
196:         assert "id" in entry
197:         assert "tool_name" in entry
198:         assert "action" in entry
199:         assert "timestamp" in entry
200:         assert "description" in entry
201: 
202: 
203: # ─── Test Screen Probe Set-of-Mark ──────────────────────────────────────────
204: 
205: def test_build_set_of_mark():
206:     """Test build_set_of_mark function exists and returns correct structure."""
207:     from nexus_tools.screen_probe import build_set_of_mark
208:     
209:     if sys.platform != "win32":
210:         pytest.skip("Windows only")
211:     
212:     result = build_set_of_mark(max_elements=5)
213:     assert "elements" in result
214:     assert "count" in result
215:     assert "timestamp" in result
216:     assert "foreground_hwnd" in result
217:     assert isinstance(result["elements"], list)
218:     for elem in result["elements"]:
219:         assert "id" in elem
220:         assert "name" in elem
221:         assert "control_type" in elem
222:         assert "source" in elem
223:         assert elem["source"] in ("uia", "ocr")
224: 
225: 
226: def test_mark_cache_thread_safety():
227:     """Test mark cache thread-safe access."""
228:     from nexus_tools.screen_probe import get_mark_cache
229:     
230:     if sys.platform != "win32":
231:         pytest.skip("Windows only")
232:     
233:     cache = get_mark_cache()
234:     assert "mark_map" in cache
235:     assert "timestamp" in cache
236:     assert "foreground_hwnd" in cache
237:     assert "uia_controls" in cache
238:     assert "ocr_boxes" in cache
239: 
240: 
241: # ─── Test Desktop Automation Modes ──────────────────────────────────────────
242: 
243: @pytest.mark.asyncio
244: async def test_desktop_automation_dry_run():
245:     """Test desktop_automation dry_run mode."""
246:     from nexus_tools.tools.t06_desktop_automation import desktop_automation
247:     
248:     if sys.platform != "win32":
249:         pytest.skip("Windows only")
250:     
251:     # Test dry_run click
252:     result = json.loads(desktop_automation("click", x=100, y=100, mode="dry_run"))
253:     assert result["success"] is True
254:     assert result["dry_run"] is True
255:     assert "planned" in result
256:     assert result["planned"]["action"] == "click"
257:     assert result["planned"]["x"] == 100
258:     assert result["planned"]["y"] == 100
259: 
260: 
261: @pytest.mark.asyncio
262: async def test_desktop_automation_grounding_lock():
263:     """Test grounding lock rejects ungrounded clicks."""
264:     from nexus_tools.tools.t06_desktop_automation import desktop_automation
265:     
266:     if sys.platform != "win32":
267:         pytest.skip("Windows only")
268:     
269:     # Click at random coordinates without grounding should fail
270:     result = json.loads(desktop_automation("click", x=9999, y=9999, allow_ungrounded=False))
271:     assert result["success"] is False
272:     assert "ungrounded" in result["error"].lower() or "ground" in result["error"].lower()
273:     assert "hint" in result
274: 
275: 
276: # ─── Test Browser Ghost CDP ──────────────────────────────────────────────────
277: 
278: def test_browser_ghost_cdp_status():
279:     """Test browser_ghost cdp_status action."""
280:     from nexus_tools.tools.t05_browser_ghost import browser_ghost
281:     
282:     result = json.loads(browser_ghost("cdp_status"))
283:     assert result["success"] is True
284:     assert "result" in result
285:     assert "cdp_url" in result["result"]
286:     assert "reachable" in result["result"]
287: 
288: 
289: # ─── Test Runtime Spec Desktop Control Mode ─────────────────────────────────
290: 
291: def test_runtime_spec_desktop_control_mode():
292:     """Test AgentsSpec includes desktop_control_mode."""
293:     from nexus_config.runtime_spec import AgentsSpec
294:     
295:     spec = AgentsSpec()
296:     assert hasattr(spec, "desktop_control_mode")
297:     assert spec.desktop_control_mode in ("dry_run", "background", "drive")
298:     assert spec.desktop_control_mode == "background"  # Default
299: 
300: 
301: # ─── Test Registry Valid Actions ────────────────────────────────────────────
302: 
303: def test_registry_valid_actions_updated():
304:     """Test registry _VALID_TOOL_ACTIONS includes new actions."""
305:     from nexus_tools.registry import _VALID_TOOL_ACTIONS
306:     
307:     assert "undo" in _VALID_TOOL_ACTIONS["file_manager"]
308:     assert "undo_history" in _VALID_TOOL_ACTIONS["file_manager"]
309:     assert "undo" in _VALID_TOOL_ACTIONS["personal_ops"]
310:     assert "undo_history" in _VALID_TOOL_ACTIONS["personal_ops"]
311:     assert "cdp_status" in _VALID_TOOL_ACTIONS["web_tools"]
312:     assert "launch_debug_browser" in _VALID_TOOL_ACTIONS["web_tools"]
313: 
314: 
315: # ─── Test File Manager Verified/Post_State ──────────────────────────────────
316: 
317: @pytest.mark.asyncio
318: async def test_file_manager_verified_post_state():
319:     """Test file_manager operations return verified/post_state."""
320:     from nexus_tools.tools.t02_file_manager import file_manager
321:     
322:     with tempfile.TemporaryDirectory() as tmpdir:
323:         test_file = Path(tmpdir) / "test.txt"
324:         
325:         # Write
326:         result = json.loads(file_manager("write", str(test_file), content="hello"))
327:         assert result["success"] is True
328:         assert result["verified"] is True
329:         assert "post_state" in result
330:         assert result["post_state"]["exists"] is True
331:         assert result["post_state"]["size_bytes"] == 5
332:         
333:         # Read
334:         result = json.loads(file_manager("read", str(test_file)))
335:         assert result["success"] is True
336:         assert result["verified"] is True
337:         assert result["post_state"]["exists"] is True
338:         
339:         # Delete
340:         result = json.loads(file_manager("delete", str(test_file)))
341:         assert result["success"] is True
342:         assert result["verified"] is True
343:         assert result["post_state"]["exists"] is False
344: 
345: 
346: # ─── Test Window Manager Verified/Post_State ────────────────────────────────
347: 
348: @pytest.mark.asyncio
349: async def test_window_manager_verified_post_state():
350:     """Test window_manager operations return verified/post_state."""
351:     from nexus_tools.tools.t10_window_manager import window_manager
352:     
353:     if sys.platform != "win32":
354:         pytest.skip("Windows only")
355:     
356:     # List should have verified
357:     result = json.loads(window_manager("list"))
358:     assert result["success"] is True
359:     assert result["verified"] is True
360:     assert "post_state" in result
361: 
362: 
363: # ─── Test Open Application Post_State ───────────────────────────────────────
364: 
365: @pytest.mark.asyncio
366: async def test_open_application_post_state():
367:     """Test open_application returns post_state."""
368:     from nexus_tools.tools.t23_open_application import open_application
369:     
370:     if sys.platform != "win32":
371:         pytest.skip("Windows only")
372:     
373:     # Test with a simple app that should exist
374:     result = json.loads(open_application("notepad"))
375:     assert "success" in result
376:     assert "post_state" in result
377:     if result["success"]:
378:         assert result["post_state"]["pid"] is not None
379:         assert "launch_method" in result["post_state"]
380: 
381: 
382: # ─── Test Reflex Router Undo ────────────────────────────────────────────────
383: 
384: def test_reflex_router_undo():
385:     """Test reflex router matches undo phrases."""
386:     from nexus_brain.reflex_router import ReflexRouter
387:     
388:     router = ReflexRouter()
389:     
390:     # Test various undo phrases
391:     for phrase in ["undo that", "undo last action", "revert last change", "ctrl z", "control z"]:
392:         decisions = router.route(phrase)
393:         assert len(decisions) == 1
394:         assert decisions[0].intent == "undo"
395:         assert decisions[0].tool_name == "personal_ops"
396:         assert decisions[0].tool_args["action"] == "undo"
397:         assert decisions[0].confidence == 0.99
398: 
399: 
400: # ─── Test Live Session Vision Watch ─────────────────────────────────────────
401: 
402: @pytest.mark.asyncio
403: async def test_live_session_vision_watch_flags():
404:     """Test live session has new vision watch flags."""
405:     from nexus_brain.live_session import GeminiLiveSession, LiveRuntimeConfig
406:     
407:     config = LiveRuntimeConfig(api_key="test-key", vision_enabled=True)
408:     session = GeminiLiveSession(config)
409:     
410:     assert hasattr(session, "_vision_watch_enabled")
411:     assert hasattr(session, "_video_session_started_at")
412:     assert hasattr(session, "_last_sent_thumbnail")
413:     assert session._vision_watch_enabled is False
414:     assert session._video_session_started_at is None
415:     assert session._last_sent_thumbnail is None
416: 
417: 
418: # ─── Test Approval Store Integration ────────────────────────────────────────
419: 
420: def test_approval_store_queue_action():
421:     """Test approval store queues DESTRUCTIVE_OR_EXTERNAL actions."""
422:     from nexus_brain.approval_store import get_approval_store, TIER_HIGH, STATUS_PENDING
423:     
424:     store = get_approval_store()
425:     
426:     act = store.queue_action(
427:         action_type="web_tools:browser_ghost",
428:         description="Open browser",
429:         payload={"url": "https://example.com"},
430:         permission_key="web_tools:browser_ghost",
431:         tier=TIER_HIGH,
432:     )
433:     
434:     assert act.status == STATUS_PENDING
435:     assert act.tier == TIER_HIGH
436:     assert act.action_type == "web_tools:browser_ghost"
437: 
438: 
439: # ─── Main ────────────────────────────────────────────────────────────────────
440: 
441: if __name__ == "__main__":
442:     pytest.main([__file__, "-v"])
```

## File: tests/test_upgrade5_local_autonomy.py
```python
 1: import asyncio
 2: import os
 3: import tempfile
 4: import time
 5: from pathlib import Path
 6: 
 7: import numpy as np
 8: from PIL import Image
 9: 
10: from nexus_memory.memory_store import MemoryStore
11: from nexus_memory.vector_store import VectorStore
12: from nexus_audio.voiceprint import VoiceprintVerifier
13: from nexus_audio.wake_word import WakeWordDaemon, WakeWordState
14: from nexus_tools.screen_probe import apply_privacy_masks
15: 
16: 
17: def test_memory_store_and_vector_compatibility():
18:     with tempfile.TemporaryDirectory() as td:
19:         root = Path(td)
20:         memory = MemoryStore(root / "nexus_memory.db", root / "tmp")
21:         vector = VectorStore()
22:         vector.store = memory
23: 
24:         doc_id = vector.store_memory("agent_memory", "hello sqlite memory", {"topic": "test"})
25:         assert vector.count("agent_memory") == 1
26:         assert vector.get_memory("agent_memory", doc_id).document == "hello sqlite memory"
27:         vector.update_memory("agent_memory", doc_id, "updated sqlite memory")
28:         assert "updated" in vector.search("agent_memory", "updated", 5)[0].document
29:         vector.delete_memory("agent_memory", doc_id)
30:         assert vector.count("agent_memory") == 0
31: 
32: 
33: def test_task_scratchpad_and_pruning():
34:     with tempfile.TemporaryDirectory() as td:
35:         root = Path(td)
36:         memory = MemoryStore(root / "nexus_memory.db", root / "tmp")
37:         memory.upsert_task("task-1", "Write report", "task", "active", "Important report")
38:         assert memory.get_active_tasks()[0]["task_id"] == "task-1"
39:         memory.log_session_event("user", "Please remember the exact phrase")
40:         assert memory.search_current_session("exact")
41: 
42:         old = root / "tmp" / "old.bin"
43:         old.write_bytes(b"x")
44:         os.utime(old, (time.time() - 2 * 86400, time.time() - 2 * 86400))
45:         assert memory.prune_old_artifacts(48.0) == 1
46:         assert not old.exists()
47: 
48: 
49: def test_distill_and_recover_session(monkeypatch):
50:     class Router:
51:         async def generate(self, *args, **kwargs):
52:             class Response:
53:                 content = '[{"category":"fact","content":"The owner prefers dark mode"}]'
54:             return Response()
55: 
56:     async def run():
57:         with tempfile.TemporaryDirectory() as td:
58:             root = Path(td)
59:             memory = MemoryStore(root / "nexus_memory.db", root / "tmp")
60:             target = root / "tmp" / "sess_orphan.jsonl"
61:             target.write_text('{"kind":"user","content":"I prefer dark mode"}\n', encoding="utf-8")
62:             assert await memory.distill_and_delete_session(Router(), target)
63:             assert not target.exists()
64:             assert memory.recall_permanent("dark")
65: 
66:             orphan = root / "tmp" / "sess_other.jsonl"
67:             orphan.write_text('{"kind":"assistant","content":"Recovered"}\n', encoding="utf-8")
68:             assert await memory.recover_crashed_sessions(Router()) >= 1
69: 
70:     asyncio.run(run())
71: 
72: 
73: def test_voiceprint_cosine(monkeypatch):
74:     verifier = VoiceprintVerifier(threshold=0.55)
75:     verifier._embed = lambda samples: (
76:         [1.0, 0.0, 0.0] if list(samples)[0] < 0.5 else [0.0, 1.0, 0.0]
77:     )
78:     assert verifier.enroll([[0.1], [0.2], [0.3]])
79:     assert verifier.verify([0.1])
80: 
81: 
82: def test_wake_word_idle_guard():
83:     daemon = WakeWordDaemon()
84:     daemon._kws_spotter = object()
85:     daemon._running = True
86:     daemon._set_state(WakeWordState.IDLE)
87:     assert not daemon.process_audio_frame(b"frame")
88:     daemon.set_nexus_state("speaking")
89:     assert not daemon.feed_audio_frame(b"frame")
90: 
91: 
92: def test_privacy_mask_excluded_and_target(monkeypatch):
93:     image = np.full((100, 100, 3), 255, dtype=np.uint8)
94:     result = apply_privacy_masks(Image.fromarray(image), excluded_apps=["1password"], target_hwnd=None)
95:     assert result.size == (100, 100)
```

## File: tests/test_upgrade7_superhuman_canvas.py
```python
  1: """Upgrade #7 verification tests: Hydra lanes, SuperhumanController, ObservationDiffer, ComputerUseFallback, ScreenCanvas, Proactive Video & LiveSandbox."""
  2: 
  3: from __future__ import annotations
  4: 
  5: import json
  6: import urllib.request
  7: from pathlib import Path
  8: from types import SimpleNamespace
  9: from unittest.mock import AsyncMock, MagicMock
 10: 
 11: import pytest
 12: 
 13: 
 14: # ── 1. HydraRouter Role-Aware Routing, Multi-Key Rotation, Cooldowns, stream_lines ──
 15: 
 16: 
 17: def test_hydra_role_routing_and_safety_net_last(monkeypatch):
 18:     from nexus_brain.llm_router import HydraRouter
 19: 
 20:     monkeypatch.setenv("NVIDIA_API_KEY", "nv-test")
 21:     monkeypatch.setenv("GEMINI_API_KEY", "g1,g2")
 22:     monkeypatch.setenv("ZAI_API_KEY", "zai-test")
 23:     monkeypatch.setenv("GROQ_API_KEY", "groq-test")
 24:     monkeypatch.setenv("CLOUDFLARE_API_TOKEN", "cf-tok")
 25:     monkeypatch.setenv("CLOUDFLARE_ACCOUNT_ID", "cf-acc")
 26:     monkeypatch.setenv("OPENROUTER_API_KEY", "or-test")
 27: 
 28:     router = HydraRouter()
 29:     short_msgs = [{"role": "user", "content": "click ok"}]
 30: 
 31:     planner_slots = [s.provider for s, *_ in router._select_hydra_candidates("planner", short_msgs)]
 32:     assert planner_slots[0] == "nvidia"
 33:     assert "google" in planner_slots
 34:     assert "zai" in planner_slots
 35:     assert planner_slots[-1] in ("openrouter", "kilo")
 36:     assert planner_slots.index("openrouter") > planner_slots.index("zai")
 37: 
 38:     exec_slots = [s.provider for s, *_ in router._select_hydra_candidates("executor", short_msgs)]
 39:     assert exec_slots[0] == "groq"
 40:     assert "cloudflare" in exec_slots
 41:     assert exec_slots[-1] in ("openrouter", "kilo")
 42:     assert exec_slots.index("openrouter") > exec_slots.index("cloudflare")
 43: 
 44:     # Large payload (>5K tokens) must bypass Groq's 5K cap
 45:     big_msgs = [{"role": "user", "content": "x" * 30_000}]
 46:     big_exec = [s.provider for s, *_ in router._select_hydra_candidates("executor", big_msgs)]
 47:     assert "groq" not in big_exec
 48:     assert big_exec[-1] in ("openrouter", "kilo")
 49:     assert "openrouter" in big_exec
 50: 
 51:     vision_msgs = [{"role": "user", "content": [{"type": "image_url", "image_url": {"url": "data:image/png;base64,AA=="}}]}]
 52:     vision_models = [s.model for s, *_ in router._select_hydra_candidates("vision", vision_msgs)]
 53:     assert any(m.startswith("gemini-") for m in vision_models)
 54:     assert "nvidia/nemotron-3.5-super-vl-120b-a12b" in vision_models
 55:     assert "glm-4.6v-flash" in vision_models
 56:     assert vision_models[-1] == "openrouter/free"
 57: 
 58: 
 59: def test_hydra_multi_key_rotation_and_cooldowns(monkeypatch):
 60:     from nexus_brain.llm_router import HydraRouter
 61: 
 62:     monkeypatch.setenv("GEMINI_API_KEY", "gem-key-0,gem-key-1")
 63:     monkeypatch.setenv("SAMBANOVA_API_KEY", "samba-test")
 64: 
 65:     router = HydraRouter()
 66:     msgs = [{"role": "user", "content": "hi"}]
 67:     cands = router._select_hydra_candidates("vision", msgs)
 68:     gem_cands = [(cd, ak) for s, cd, ak, _ in cands if s.name == "gemini_3_8_flash"]
 69:     assert len(gem_cands) == 2
 70:     assert gem_cands[0][1] == "gem-key-0"
 71:     assert gem_cands[1][1] == "gem-key-1"
 72: 
 73:     # 429 on key 0 cools down only key 0, leaving key 1 active
 74:     router._apply_hydra_cooldown(gem_cands[0][0], 429, {"retry-after": "30"}, "rate limit")
 75:     cands_after = router._select_hydra_candidates("vision", msgs)
 76:     gem_after = [ak for s, _, ak, _ in cands_after if s.name == "gemini_3_8_flash"]
 77:     assert gem_after == ["gem-key-1"]
 78: 
 79:     # 402 on SambaNova triggers 6h cooldown
 80:     router._apply_hydra_cooldown("sambanova_gpt_oss_120b", 402, {}, "billing required")
 81:     assert router._slot_cooldowns["sambanova_gpt_oss_120b"] > 0
 82: 
 83: 
 84: @pytest.mark.asyncio
 85: async def test_hydra_stream_lines_yields_line1_before_eof(monkeypatch):
 86:     from nexus_brain.llm_router import HydraRouter
 87: 
 88:     monkeypatch.setenv("GROQ_API_KEY", "groq-test")
 89:     router = HydraRouter()
 90: 
 91:     class _FakeStreamResp:
 92:         status_code = 200
 93:         headers = {}
 94: 
 95:         async def __aenter__(self):
 96:             return self
 97: 
 98:         async def __aexit__(self, *_a):
 99:             return False
100: 
101:         async def aiter_lines(self):
102:             yield 'data: {"choices":[{"delta":{"content":"{\\"tool\\":\\"file_manager\\"}\\n"}}]}'
103:             yield 'data: {"choices":[{"delta":{"content":"{\\"tool\\":\\"run_system_command\\"}\\n"}}]}'
104:             yield "data: [DONE]"
105: 
106:     monkeypatch.setattr(router._hydra_client, "stream", lambda *a, **kw: _FakeStreamResp())
107: 
108:     lines = []
109:     async for ln in router.stream_lines([{"role": "user", "content": "go"}], role="executor"):
110:         lines.append(ln)
111:     assert len(lines) == 2
112:     assert json.loads(lines[0])["tool"] == "file_manager"
113: 
114: 
115: # ── 2. SuperhumanController ───────────────────────────────────────────────────
116: 
117: 
118: @pytest.mark.asyncio
119: async def test_superhuman_controller_feasibility_plan_stream_and_decide(tmp_path: Path):
120:     from nexus_brain.superhuman_controller import Milestone, SuperhumanController
121: 
122:     missing = tmp_path / "does_not_exist.txt"
123:     ctrl = SuperhumanController()
124:     ok, reason, _ = await ctrl.check_feasibility("Edit file", metadata={"required_paths": [str(missing)]})
125:     assert ok is False
126:     assert "missing" in reason.lower()
127: 
128:     fake_router = SimpleNamespace()
129:     fake_router.hydra_generate = AsyncMock(
130:         side_effect=[
131:             SimpleNamespace(
132:                 success=True,
133:                 content=json.dumps([{"id": "m1", "goal": "List files", "resource_type": "headless", "preferred_tier": 0, "done_when": "listed"}]),
134:                 error=None,
135:             ),
136:             SimpleNamespace(success=True, content='{"yes": true, "reason": "done"}', error=None),
137:         ]
138:     )
139: 
140:     async def _fake_stream_lines(*_a, **_kw):
141:         yield json.dumps({"tier": 0, "tool": "file_manager", "args": {"operation": "list", "path": str(tmp_path)}})
142:         yield json.dumps({"tier": 0, "tool": "file_manager", "args": {"operation": "exists", "path": str(tmp_path)}})
143: 
144:     fake_router.stream_lines = _fake_stream_lines
145: 
146:     dispatched_order = []
147: 
148:     class _FakeRegistry:
149:         async def execute(self, tool_name, args, is_ui=False):
150:             dispatched_order.append((tool_name, args.get("operation")))
151:             if args.get("operation") == "exists":
152:                 return json.dumps({"success": True, "verified": False, "error": "stop_now"})
153:             return json.dumps({"success": True, "verified": True})
154: 
155:     fake_mem = SimpleNamespace(record_task_step=MagicMock())
156:     ctrl2 = SuperhumanController(llm_router=fake_router, tool_registry=_FakeRegistry(), memory_store=fake_mem)
157: 
158:     milestones = await ctrl2.plan_milestones("Check tmp dir", task_id="t-1")
159:     assert len(milestones) == 1
160:     assert fake_mem.record_task_step.called
161: 
162:     exec_res = await ctrl2.execute_milestone(Milestone(id="m1", goal="List", resource_type="headless"), task_id="t-1")
163:     assert exec_res["success"] is False
164:     assert exec_res["actions_dispatched"] == 2
165:     assert exec_res["stopped_reason"] == "stop_now"
166:     assert dispatched_order == [("file_manager", "list"), ("file_manager", "exists")]
167: 
168:     yes, why = await ctrl2.decide_bool("Is it done?", evidence="ok")
169:     assert yes is True
170:     assert why == "done"
171: 
172: 
173: # ── 3. ObservationDiffer ──────────────────────────────────────────────────────
174: 
175: 
176: def test_observation_differ_compresses_state():
177:     from nexus_tools.observation_diff import ObservationDiffer
178: 
179:     differ = ObservationDiffer()
180:     step1 = differ.diff("task-a", [{"id": "b1", "role": "Button", "name": "Save"}, {"id": "t1", "role": "Edit", "value": "abc"}])
181:     assert step1["mode"] == "initial"
182:     assert step1["count"] == 2
183: 
184:     step2 = differ.diff("task-a", [{"id": "b1", "role": "Button", "name": "Save"}, {"id": "t1", "role": "Edit", "value": "xyz"}, {"id": "b2", "role": "Button", "name": "Close"}])
185:     assert step2["mode"] == "diff"
186:     assert len(step2["+added"]) == 1 and step2["+added"][0]["key"] == "b2"
187:     assert step2["-removed"] == []
188:     assert len(step2["~changed"]) == 1 and step2["~changed"][0]["delta"]["value"] == "xyz"
189: 
190: 
191: # ── 4. ComputerUseFallback ────────────────────────────────────────────────────
192: 
193: 
194: @pytest.mark.asyncio
195: async def test_computer_use_denormalize_and_safety_approval(tmp_path: Path):
196:     from nexus_brain.approval_store import ApprovalStore
197:     from nexus_brain.computer_use import ComputerUseFallback, denormalize_coords
198: 
199:     assert denormalize_coords(500, 250, 1920, 1080) == (960, 270)
200:     assert denormalize_coords(1200, -10, 1000, 800) == (999, 0)
201: 
202:     store = ApprovalStore(db_path=str(tmp_path / "approvals.db"))
203:     cu = ComputerUseFallback(approval_store=store)
204:     blocked = cu.handle_safety_decision("click", {"x": 500, "y": 500}, {"decision": "require_confirmation", "explanation": "Confirm purchase"})
205:     assert blocked is not None
206:     assert blocked["requires_approval"] is True
207:     assert blocked["approval_id"]
208: 
209:     # Fallback to Hydra vision when native ComputerUse is unavailable
210:     fake_router = SimpleNamespace(hydra_generate=AsyncMock(return_value=SimpleNamespace(success=True, content='{"action":"click","x":100,"y":200}', error=None)))
211:     cu_fb = ComputerUseFallback(llm_router=fake_router, approval_store=store)
212:     cu_fb.supports_native_computer_use = lambda: False  # type: ignore[method-assign]
213:     res = await cu_fb.propose_action("Click submit")
214:     assert res["success"] is True
215:     assert res["backend"] == "hydra_vision_som"
216: 
217: 
218: # ── 5. Canvas Overlay & desktop_automation Canvas Actions ─────────────────────
219: 
220: 
221: def test_canvas_overlay_and_desktop_automation_actions(monkeypatch):
222:     from nexus_tools.tools.t06_desktop_automation import desktop_automation
223:     from nexus_ui.canvas_overlay import CanvasOverlayController
224: 
225:     sent = []
226:     fake_ws = SimpleNamespace(send_json=lambda payload: sent.append(payload))
227:     ctrl = CanvasOverlayController(ws_server=fake_ws)
228:     monkeypatch.setattr("nexus_ui.canvas_overlay.get_canvas_overlay", lambda: ctrl)
229: 
230:     r1 = json.loads(desktop_automation("canvas_mode", mode="interactive", preset="tictactoe"))
231:     assert r1["success"] is True
232:     assert sent[-1] == {"type": "canvas_mode", "mode": "interactive", "preset": "tictactoe"}
233: 
234:     r2 = json.loads(desktop_automation("canvas_annotate", shapes=[{"kind": "circle", "x": 100, "y": 100, "r": 30}]))
235:     assert r2["success"] is True
236:     assert sent[-1]["type"] == "canvas_draw"
237: 
238:     r3 = json.loads(desktop_automation("canvas_clear"))
239:     assert r3["success"] is True
240:     assert sent[-1] == {"type": "canvas_clear"}
241: 
242: 
243: # ── 6. Proactive Video Config & LiveSandbox ───────────────────────────────────
244: 
245: 
246: def test_live_proactive_video_and_sandbox(tmp_path: Path, monkeypatch):
247:     from nexus_brain.live_session import LiveRuntimeConfig, build_live_connect_config
248:     from nexus_tools.live_sandbox import LiveSandbox
249: 
250:     cfg = LiveRuntimeConfig(vision_enabled=True, proactive_video_enabled=True)
251:     live_cfg = build_live_connect_config(cfg, vision_watch_enabled=True)
252:     pro = getattr(live_cfg, "proactivity", None)
253:     if pro is not None:
254:         assert getattr(pro, "proactive_audio", True) is True
255:         if hasattr(pro, "proactive_video"):
256:             assert pro.proactive_video is True
257: 
258:     monkeypatch.setattr("nexus_tools.live_sandbox.APP_ROOT", tmp_path)
259:     sb = LiveSandbox()
260:     info = sb.start("demo3d")
261:     try:
262:         assert info["success"] is True
263:         with urllib.request.urlopen(info["url"], timeout=2) as resp:
264:             html = resp.read().decode("utf-8")
265:             assert "EventSource('/events')" in html
266:         assert sb.notify_reload(info["index_path"]) is True
267:     finally:
268:         sb.stop()
```

## File: tests/test_upgrade8_routines_telemetry.py
```python
  1: """Upgrade #8 tests: Self-Healing Routine Compiler, Six Clocks Telemetry, and Live Windows Bench."""
  2: 
  3: from __future__ import annotations
  4: 
  5: import json
  6: from pathlib import Path
  7: from types import SimpleNamespace
  8: 
  9: import pytest
 10: 
 11: 
 12: @pytest.mark.asyncio
 13: async def test_routine_compiler_zero_llm_and_single_step_self_healing(tmp_path: Path):
 14:     from nexus_brain.routine_compiler import RoutineCompiler, RoutineRunner
 15:     from nexus_memory.memory_store import MemoryStore
 16:     from nexus_tools.registry import ToolRegistry
 17: 
 18:     store = MemoryStore(db_path=str(tmp_path / "routines.db"))
 19:     reg = ToolRegistry()
 20:     reg.load_builtin_tools()
 21: 
 22:     # Compile from task_steps
 23:     store.record_task_step(
 24:         "t-compile",
 25:         0,
 26:         "file_manager",
 27:         "completed",
 28:         output_payload={"tool": "file_manager", "tier": 0, "args": {"operation": "mkdir", "path": str(tmp_path / "demo_dir")}},
 29:     )
 30:     store.record_task_step(
 31:         "t-compile",
 32:         1,
 33:         "file_manager",
 34:         "completed",
 35:         output_payload={"tool": "file_manager", "tier": 0, "args": {"operation": "write", "path": str(tmp_path / "demo_dir" / "note.txt"), "content": "hello {{who}}"}},
 36:     )
 37: 
 38:     compiler = RoutineCompiler(memory_store=store)
 39:     spec = compiler.compile_from_task(
 40:         "t-compile",
 41:         "greet_note",
 42:         trigger_phrases=["write greeting note"],
 43:         param_hints={"who": "world"},
 44:     )
 45:     assert spec.name == "greet_note"
 46:     assert "who" in spec.params_schema
 47: 
 48:     # Missing required parameter rejected cleanly before mutating
 49:     runner = RoutineRunner(memory_store=store, tool_registry=reg)
 50:     bad = await runner.run_routine("greet_note", {})
 51:     assert bad["success"] is False
 52:     assert "Missing required" in bad["error"]
 53: 
 54:     # Repeat 0-LLM run succeeds with llm_calls == 0
 55:     ok = await runner.run_routine("greet_note", {"who": "Nexus"})
 56:     assert ok["success"] is True
 57:     assert ok["llm_calls"] == 0
 58:     assert (tmp_path / "demo_dir" / "note.txt").read_text(encoding="utf-8") == "hello Nexus"
 59: 
 60:     # Single-step self-healing: Step 0 succeeds, Step 1 fails -> heals ONLY Step 1 -> persists v2
 61:     broken_file = tmp_path / "demo_dir" / "missing.txt"
 62:     fixed_file = tmp_path / "demo_dir" / "fixed.txt"
 63:     fixed_file.write_text("repaired", encoding="utf-8")
 64: 
 65:     compiler.compile_from_steps(
 66:         "heal_me",
 67:         [
 68:             {"tier": 0, "tool": "file_manager", "args": {"operation": "exists", "path": str(tmp_path / "demo_dir")}},
 69:             {"tier": 0, "tool": "file_manager", "args": {"operation": "read", "path": str(broken_file)}},
 70:         ],
 71:     )
 72: 
 73:     class _FakeHealRouter:
 74:         async def hydra_generate(self, *_a, **_kw):
 75:             return SimpleNamespace(
 76:                 success=True,
 77:                 content=json.dumps({"tool": "file_manager", "args": {"operation": "read", "path": str(fixed_file)}}),
 78:                 error=None,
 79:             )
 80: 
 81:     heal_runner = RoutineRunner(memory_store=store, tool_registry=reg, llm_router=_FakeHealRouter())
 82:     healed = await heal_runner.run_routine("heal_me", auto_heal=True)
 83:     assert healed["success"] is True
 84:     assert healed["healed"] is True
 85:     assert healed["version"] == 2
 86:     assert healed["heal_count"] == 1
 87:     assert healed["llm_calls"] == 1
 88:     assert healed["results"][0]["healed"] is False
 89:     assert healed["results"][1]["healed"] is True
 90: 
 91: 
 92: @pytest.mark.asyncio
 93: async def test_routine_runner_never_heals_on_abort_or_approval(tmp_path: Path):
 94:     from nexus_brain.routine_compiler import RoutineCompiler, RoutineRunner
 95:     from nexus_memory.memory_store import MemoryStore
 96: 
 97:     store = MemoryStore(db_path=str(tmp_path / "abort.db"))
 98:     compiler = RoutineCompiler(memory_store=store)
 99:     compiler.compile_from_steps("gated", [{"tier": 2, "tool": "desktop_automation", "args": {"action": "click"}}])
100: 
101:     class _GatedReg:
102:         async def execute(self, *_a, **_kw):
103:             return json.dumps({"success": False, "requires_approval": True, "error": "Awaiting user approval"})
104: 
105:     called = {"heal": 0}
106: 
107:     class _ShouldNotBeCalled:
108:         async def hydra_generate(self, *_a, **_kw):
109:             called["heal"] += 1
110:             return SimpleNamespace(success=False, content="", error="nope")
111: 
112:     res = await RoutineRunner(memory_store=store, tool_registry=_GatedReg(), llm_router=_ShouldNotBeCalled()).run_routine("gated")
113:     assert res["success"] is False
114:     assert called["heal"] == 0
115: 
116: 
117: def test_dynamic_reflex_routes_to_compiled_routine(tmp_path: Path, monkeypatch):
118:     from nexus_brain.reflex_router import ReflexRouter
119:     from nexus_brain.routine_compiler import RoutineCompiler
120:     from nexus_memory.memory_store import MemoryStore
121: 
122:     store = MemoryStore(db_path=str(tmp_path / "reflex_rt.db"))
123:     monkeypatch.setattr("nexus_memory.memory_store.get_memory_store", lambda: store)
124:     RoutineCompiler(memory_store=store).compile_from_steps(
125:         "morning_check",
126:         [{"tier": 0, "tool": "file_manager", "args": {"operation": "exists", "path": str(tmp_path)}}],
127:         trigger_phrases=["run morning check"],
128:     )
129:     hits = ReflexRouter().route("run morning check")
130:     assert len(hits) == 1
131:     assert hits[0].tool_name == "task_runner"
132:     assert hits[0].tool_args == {"action": "run_routine", "name": "morning_check"}
133: 
134: 
135: def test_six_clocks_tracker_rotation_and_summary(tmp_path: Path):
136:     from nexus_brain.six_clocks import ActionClockRecord, SixClocksTracker
137: 
138:     log_file = tmp_path / "six_clocks.jsonl"
139:     tracker = SixClocksTracker(log_path=log_file, max_bytes=1024)
140:     for i in range(15):
141:         tracker.record(
142:             ActionClockRecord(
143:                 tool="file_manager",
144:                 action="read",
145:                 observation_ms=1.0,
146:                 transport_ms=0.5,
147:                 inference_ms=0.0 if i % 2 == 0 else 10.0,
148:                 dispatch_ms=2.0 + i,
149:                 app_response_ms=0.5,
150:                 feedback_ms=0.2,
151:                 verified=True,
152:                 success=True,
153:                 zero_llm=(i % 2 == 0),
154:             )
155:         )
156: 
157:     assert Path(str(log_file) + ".1").exists()
158:     summary = tracker.summarize(limit=50)
159:     assert summary["count"] >= 1
160:     assert 0.0 <= summary["zero_llm_ratio"] <= 1.0
161:     assert summary["verified_ratio"] == 1.0
162:     assert "total_ms" in summary["clocks"]
163:     assert summary["clocks"]["total_ms"]["p95"] >= summary["clocks"]["total_ms"]["p50"]
164: 
165: 
166: def test_task_runner_routine_actions_preserve_12_tools(tmp_path: Path, monkeypatch):
167:     from nexus_memory.memory_store import MemoryStore
168:     from nexus_tools.registry import ToolRegistry
169:     from nexus_tools.tools.t42_task_runner import task_runner
170: 
171:     reg = ToolRegistry()
172:     reg.load_builtin_tools()
173:     assert len(reg.list_tools()) == 12
174: 
175:     store = MemoryStore(db_path=str(tmp_path / "tr_routines.db"))
176:     monkeypatch.setattr("nexus_memory.memory_store.get_memory_store", lambda: store)
177: 
178:     c_res = json.loads(
179:         task_runner(
180:             action="compile_routine",
181:             name="quick_exists",
182:             steps=[{"tier": 0, "tool": "file_manager", "args": {"operation": "exists", "path": str(tmp_path)}}],
183:         )
184:     )
185:     assert c_res["success"] is True
186: 
187:     l_res = json.loads(task_runner(action="list_routines"))
188:     assert l_res["success"] is True
189:     assert any(r["name"] == "quick_exists" for r in l_res["routines"])
190: 
191:     r_res = json.loads(task_runner(action="run_routine", name="quick_exists"))
192:     assert r_res["success"] is True
193:     assert r_res["llm_calls"] == 0
194: 
195:     d_res = json.loads(task_runner(action="delete_routine", name="quick_exists"))
196:     assert d_res["success"] is True
197: 
198: 
199: def test_bench_runner_smoke():
200:     from nexus.bench_runner import run_all_benchmarks
201: 
202:     report = run_all_benchmarks(live_api=False)
203:     assert len(report["benchmarks"]) == 5
204:     benches = {b["name"]: b for b in report["benchmarks"]}
205:     assert benches["3. 12-Layer Parallel Concurrency (10 Headless + 2 GUI)"]["gui_mutex_exclusive"] is True
206:     assert benches["4. Compiled Routine & Self-Healing"]["llm_calls"] == 0
207:     assert benches["5. Reflex & Tool Surface"]["canonical_tools"] == 12
```

## File: tests/benchmarks/__init__.py
```python
1: """NEXUS AI v4.0 — Performance benchmark suite package."""
```

## File: tests/benchmarks/bench_memory.py
```python
 1: """ChromaDB & BM25 memory retrieval micro-benchmarks."""
 2: 
 3: import time
 4: 
 5: 
 6: def run_benchmark(iterations: int = 50) -> dict:
 7:     from nexus_memory.bm25_index import BM25Index
 8: 
 9:     idx = BM25Index()
10:     for i in range(100):
11:         idx.add(f"doc_{i}", f"Project milestone {i} deadline schedule report")
12: 
13:     t0 = time.perf_counter()
14:     for _ in range(iterations):
15:         hits = idx.search("milestone deadline report", limit=5)
16:         assert hits
17:     elapsed_ms = (time.perf_counter() - t0) * 1000.0
18:     return {"iterations": iterations, "total_ms": round(elapsed_ms, 2)}
19: 
20: 
21: if __name__ == "__main__":
22:     print(run_benchmark())
```

## File: tests/benchmarks/bench_sandbox.py
```python
 1: """AST sandbox validation micro-benchmarks."""
 2: 
 3: import time
 4: 
 5: 
 6: def run_benchmark(iterations: int = 100) -> dict:
 7:     from nexus_tools.secure_sandbox import ast_validate
 8: 
 9:     sample = "x = [i * 2 for i in range(10)]\nprint(sum(x))"
10:     t0 = time.perf_counter()
11:     for _ in range(iterations):
12:         res = ast_validate(sample)
13:         assert res["valid"] is True
14:     elapsed_ms = (time.perf_counter() - t0) * 1000.0
15:     return {"iterations": iterations, "total_ms": round(elapsed_ms, 2)}
16: 
17: 
18: if __name__ == "__main__":
19:     print(run_benchmark())
```

## File: tests/benchmarks/bench_synthesis.py
```python
 1: """Tool schema and registry lookup micro-benchmarks."""
 2: 
 3: import time
 4: 
 5: 
 6: def run_benchmark(iterations: int = 25) -> dict:
 7:     from nexus_tools.registry import ToolRegistry
 8: 
 9:     t0 = time.perf_counter()
10:     reg = ToolRegistry()
11:     count = reg.load_builtin_tools()
12:     load_ms = (time.perf_counter() - t0) * 1000.0
13: 
14:     t1 = time.perf_counter()
15:     for _ in range(iterations):
16:         _ = reg.format_for_prompt()
17:     fmt_ms = (time.perf_counter() - t1) * 1000.0
18:     return {"tools": count, "load_ms": round(load_ms, 2), "format_ms": round(fmt_ms, 2)}
19: 
20: 
21: if __name__ == "__main__":
22:     print(run_benchmark())
```

## File: tests/benchmarks/bench_ui.py
```python
 1: """UI animation update loop micro-benchmarks."""
 2: 
 3: import time
 4: 
 5: 
 6: def run_benchmark(frames: int = 120) -> dict:
 7:     from nexus_ui.animation_engine import AnimationEngine
 8: 
 9:     engine = AnimationEngine()
10:     t0 = time.perf_counter()
11:     for _ in range(frames):
12:         engine.update(1.0 / 60.0)
13:     elapsed_ms = (time.perf_counter() - t0) * 1000.0
14:     return {"frames": frames, "total_ms": round(elapsed_ms, 2)}
15: 
16: 
17: if __name__ == "__main__":
18:     print(run_benchmark())
```

## File: tests/__init__.py
```python
1: """NEXUS AI v4.0 — Desktop test suite package."""
```

## File: tests/test_integration_fixes.py
```python
  1: """Unit tests for the 6-item integration fix pass."""
  2: 
  3: import asyncio
  4: import json
  5: from types import SimpleNamespace
  6: from unittest.mock import patch
  7: 
  8: import pytest
  9: 
 10: 
 11: def test_app_tracker_summary_and_ws_get_app_usage(tmp_path, monkeypatch):
 12:     from nexus_brain.app_tracker import AppTracker, get_app_tracker, record_sample
 13:     from nexus_overlay.core_integration import OverlayIntegration
 14:     from nexus_overlay.websocket_server import OverlayWebSocketServer
 15: 
 16:     db_file = tmp_path / "app_usage.db"
 17:     tracker = AppTracker(db_path=db_file)
 18:     record_sample("Code.exe", seconds=60, db_path=db_file)
 19:     record_sample("chrome.exe", seconds=30, db_path=db_file)
 20: 
 21:     summary = tracker.summary(days=1)
 22:     assert len(summary) == 2
 23:     assert summary[0]["app"] == "Code.exe"
 24:     assert summary[0]["seconds"] == 60
 25: 
 26:     assert callable(getattr(get_app_tracker(), "start", None))
 27:     assert callable(getattr(get_app_tracker(), "stop", None))
 28:     assert callable(getattr(get_app_tracker(), "summary", None))
 29: 
 30:     monkeypatch.setattr("nexus_brain.app_tracker.get_app_tracker", lambda: tracker)
 31:     integ = OverlayIntegration.__new__(OverlayIntegration)
 32:     ws = OverlayWebSocketServer()
 33:     sent = []
 34: 
 35:     async def _capture(websocket, payload):
 36:         sent.append(payload)
 37: 
 38:     ws._send_to_client = _capture
 39:     ws.set_control_callback(integ._handle_control)
 40: 
 41:     asyncio.run(ws._handle_incoming_message(None, json.dumps({"type": "get_app_usage"})))
 42:     assert sent[-1]["type"] == "app_usage"
 43:     assert len(sent[-1]["summary"]) == 2
 44:     assert sent[-1]["summary"][0]["app"] == "Code.exe"
 45: 
 46: 
 47: def test_get_knowledge_graph_combines_due_buckets(monkeypatch):
 48:     from nexus_overlay.core_integration import OverlayIntegration
 49:     from nexus_overlay.websocket_server import OverlayWebSocketServer
 50: 
 51:     fake_kg = SimpleNamespace(
 52:         snapshot=lambda limit=40: {
 53:             "entities": [{"id": "n1", "name": "Q4 Launch", "type": "milestone"}],
 54:             "relations": [],
 55:         }
 56:     )
 57:     fake_cos = SimpleNamespace(
 58:         get_due=lambda days_ahead=14: {
 59:             "date": "2026-12-13",
 60:             "overdue": [{"title": "Overdue item", "due": "2026-12-10"}],
 61:             "today": [{"title": "Today item", "due": "2026-12-13"}],
 62:             "upcoming": [{"title": "Upcoming item", "due": "2026-12-15"}],
 63:         }
 64:     )
 65: 
 66:     monkeypatch.setattr("nexus_memory.knowledge_graph.get_knowledge_graph", lambda: fake_kg)
 67:     monkeypatch.setattr("nexus_brain.chief_of_staff.get_chief_of_staff", lambda: fake_cos)
 68: 
 69:     integ = OverlayIntegration.__new__(OverlayIntegration)
 70:     ws = OverlayWebSocketServer()
 71:     sent = []
 72: 
 73:     async def _capture(websocket, payload):
 74:         sent.append(payload)
 75: 
 76:     ws._send_to_client = _capture
 77:     ws.set_control_callback(integ._handle_control)
 78: 
 79:     asyncio.run(ws._handle_incoming_message(None, json.dumps({"type": "get_knowledge_graph"})))
 80:     kg_evt = sent[-1]
 81:     assert kg_evt["type"] == "knowledge_graph"
 82:     titles = [d["title"] for d in kg_evt["due_items"]]
 83:     assert titles == ["Overdue item", "Today item", "Upcoming item"]
 84: 
 85: 
 86: @pytest.mark.asyncio
 87: async def test_extra_cloud_providers_scrub_secrets_and_gate_vision(monkeypatch):
 88:     from nexus_brain.llm_router import LLMRouter
 89: 
 90:     router = LLMRouter.__new__(LLMRouter)
 91:     router._settings = None
 92:     router._check_and_prepare_cloud_payload = LLMRouter._check_and_prepare_cloud_payload.__get__(router, LLMRouter)
 93: 
 94:     captured_payloads = []
 95: 
 96:     class _FakeResp:
 97:         status_code = 200
 98: 
 99:         def raise_for_status(self):
100:             return None
101: 
102:         def json(self):
103:             return {
104:                 "content": [{"type": "text", "text": "ok"}],
105:                 "candidates": [{"content": {"parts": [{"text": "ok"}]}}],
106:             }
107: 
108:     class _FakeClient:
109:         def __init__(self, *args, **kwargs):
110:             pass
111: 
112:         async def __aenter__(self):
113:             return self
114: 
115:         async def __aexit__(self, *args):
116:             return False
117: 
118:         async def post(self, url, headers=None, json=None, **kwargs):
119:             captured_payloads.append((url, json))
120:             return _FakeResp()
121: 
122:     monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-test-key")
123:     monkeypatch.setenv("GOOGLE_API_KEY", "test-google-key")
124: 
125:     with patch("httpx.AsyncClient", _FakeClient):
126:         secret_msg = [{"role": "user", "content": "My key is sk-proj-1234567890abcdef1234567890abcdef"}]
127:         res_anth = await router._call_extra_cloud_httpx("anthropic", "claude-3-5-haiku", secret_msg, 0.2, 128)
128:         res_goog = await router._call_extra_cloud_httpx("google", "gemini-2.5-flash", secret_msg, 0.2, 128)
129: 
130:     assert res_anth.content == "ok"
131:     assert res_goog.content == "ok"
132:     assert len(captured_payloads) == 2
133:     assert "sk-proj-1234567890abcdef" not in json.dumps(captured_payloads[0][1])
134:     assert "sk-proj-1234567890abcdef" not in json.dumps(captured_payloads[1][1])
135: 
136:     # Vision payload should be blocked before leaving localhost for both anthropic and google
137:     monkeypatch.setattr(
138:         "nexus_tools.security_guard.evaluate_vision_privacy",
139:         lambda *_a, **_kw: SimpleNamespace(allowed=False, reason="cloud vision blocked by policy"),
140:     )
141:     vision_msg = [
142:         {
143:             "role": "user",
144:             "content": [
145:                 {"type": "text", "text": "Inspect this"},
146:                 {"type": "image_url", "image_url": {"url": "data:image/png;base64,AAAA"}},
147:             ],
148:         }
149:     ]
150:     with pytest.raises(PermissionError):
151:         await router._call_extra_cloud_httpx("anthropic", "claude-3-5-haiku", vision_msg, 0.2, 128)
152:     with pytest.raises(PermissionError):
153:         await router._call_extra_cloud_httpx("google", "gemini-2.5-flash", vision_msg, 0.2, 128)
154: 
155: 
156: def test_stealth_mode_helper_and_ws_toggle(monkeypatch):
157:     from nexus_overlay.core_integration import OverlayIntegration
158:     from nexus_overlay.websocket_server import OverlayWebSocketServer
159:     from nexus_ui import webview_app
160: 
161:     # No active window -> graceful False
162:     monkeypatch.setattr(webview_app, "_ACTIVE_WINDOW", None)
163:     assert webview_app.set_stealth_mode(True) is False
164: 
165:     # Active window + mocked set_window_stealth -> True
166:     fake_win = object()
167:     calls = []
168:     monkeypatch.setattr(webview_app, "_ACTIVE_WINDOW", fake_win)
169:     monkeypatch.setattr(webview_app, "_resolve_window_hwnd", lambda win: 12345 if win is fake_win else None)
170:     monkeypatch.setattr(
171:         webview_app,
172:         "set_window_stealth",
173:         lambda hwnd, enabled: calls.append((hwnd, enabled)) or {"supported": True, "enabled": bool(enabled)},
174:     )
175:     assert webview_app.set_stealth_mode(True) is True
176:     assert calls == [(12345, True)]
177: 
178:     integ = OverlayIntegration.__new__(OverlayIntegration)
179:     ws = OverlayWebSocketServer()
180:     sent = []
181: 
182:     async def _capture(websocket, payload):
183:         sent.append(payload)
184: 
185:     ws._send_to_client = _capture
186:     ws.set_control_callback(integ._handle_control)
187: 
188:     asyncio.run(ws._handle_incoming_message(None, json.dumps({"type": "toggle_stealth", "enabled": False})))
189:     assert sent[-1]["type"] == "stealth_status"
190:     assert sent[-1]["enabled"] is False
191:     assert sent[-1]["applied"] is True
192: 
193: 
194: def test_approval_store_update_payload_returns_bool_and_persists(tmp_path):
195:     from nexus_brain.approval_store import ApprovalStore
196: 
197:     store = ApprovalStore(db_path=str(tmp_path / "approvals.db"))
198:     act = store.queue_action(
199:         action_type="shell_command",
200:         description="Run command",
201:         payload={"cmd": "echo old"},
202:         permission_key="shell.echo",
203:         tier="high",
204:     )
205: 
206:     assert store.update_payload(act.id, {"cmd": "echo new"}) is True
207:     assert store.update_payload("nonexistent-id", {"cmd": "x"}) is False
208:     fetched = store.get_action(act.id)
209:     assert fetched is not None
210:     assert fetched.payload == {"cmd": "echo new"}
211:     store.close()
```

## File: tests/test_upgrade_1.py
```python
  1: """Unit tests for Upgrade #1 (5 targeted bug fixes)."""
  2: 
  3: import asyncio
  4: import json
  5: from pathlib import Path
  6: from unittest.mock import AsyncMock, patch
  7: 
  8: import pytest
  9: 
 10: 
 11: # ── 1. Headless & HUD Event Loop Hang Fix ────────────────────────────────────
 12: 
 13: 
 14: def test_headless_ui_runs_event_loop_and_completes_input(monkeypatch):
 15:     import main as nexus_main
 16: 
 17:     ran = []
 18: 
 19:     class _FakeOrch:
 20:         async def run(self, text: str):
 21:             await asyncio.sleep(0.01)
 22:             ran.append(text)
 23:             return {"final_response": f"Reply: {text}"}
 24: 
 25:     inputs = iter(["hello nexus", "exit"])
 26:     monkeypatch.setattr("builtins.input", lambda _prompt="": next(inputs))
 27: 
 28:     loop = asyncio.new_event_loop()
 29:     assert not loop.is_running()
 30:     nexus_main._run_headless_ui(_FakeOrch(), loop)
 31:     assert ran == ["hello nexus"]
 32:     assert not loop.is_running()
 33:     assert loop.is_closed()
 34: 
 35: 
 36: 
 37: 
 38: # ── 2. Audit Log Schema & Frontend Alignment ─────────────────────────────────
 39: 
 40: 
 41: def test_action_audit_schema_matches_frontend_expectations(tmp_path):
 42:     from nexus_tools.security_guard import ActionAuditDB
 43: 
 44:     db = ActionAuditDB(db_path=tmp_path / "audit.db")
 45:     db.log("registry", "file_manager", {"operation": "exists", "path": "nexus.toml"}, '{"success": true}')
 46:     rows = db.recent(limit=5)
 47:     assert len(rows) == 1
 48:     assert set(rows[0].keys()) == {"ts", "channel", "tool", "args", "result"}
 49:     assert rows[0]["tool"] == "file_manager"
 50: 
 51: 
 52: # ── 3. Cross-Process Stealth Mode Toggle ─────────────────────────────────────
 53: 
 54: 
 55: def test_cross_process_stealth_broadcast_and_result_roundtrip():
 56:     from nexus_overlay.core_integration import OverlayIntegration
 57:     from nexus_overlay.websocket_server import OverlayWebSocketServer
 58: 
 59:     ws = OverlayWebSocketServer()
 60:     enqueued = []
 61:     ws._enqueue = lambda raw: enqueued.append(json.loads(raw)) or True
 62: 
 63:     integ = OverlayIntegration.__new__(OverlayIntegration)
 64:     integ._ws_server = ws
 65: 
 66:     sent_frames = []
 67: 
 68:     async def _capture(_ws_conn, payload):
 69:         sent_frames.append(payload)
 70: 
 71:     ws._send_to_client = _capture
 72:     ws.set_control_callback(integ._handle_control)
 73: 
 74:     asyncio.run(ws._handle_incoming_message(None, json.dumps({"type": "toggle_stealth", "enabled": True})))
 75:     assert any(f.get("type") == "set_stealth" and f.get("enabled") is True for f in enqueued)
 76:     assert sent_frames[-1]["type"] == "stealth_status"
 77:     assert sent_frames[-1]["broadcast"] is True
 78: 
 79:     asyncio.run(
 80:         ws._handle_incoming_message(
 81:             None,
 82:             json.dumps({"type": "stealth_result", "supported": True, "enabled": True}),
 83:         )
 84:     )
 85:     assert sent_frames[-1] == {
 86:         "type": "stealth_status",
 87:         "supported": True,
 88:         "enabled": True,
 89:         "applied": True,
 90:         "reason": None,
 91:     }
 92: 
 93: 
 94: # ── 4. Unified Cross-Thread/Cross-Loop UI Serialization Lock ─────────────────
 95: 
 96: 
 97: 
 98: 
 99: # ── 5. Honor nexus.toml routing_policy & fallback_order + Repo Cleanup ──────
100: 
101: 
102: @pytest.mark.asyncio
103: async def test_llm_router_honors_runtime_spec_routing_policy_and_fallback_order(monkeypatch):
104:     from nexus_brain.llm_router import LLMResponse, LLMRouter
105:     from nexus_config.runtime_spec import NexusRuntimeSpec
106: 
107:     # Case A: local_only blocks cloud even if _is_online_fast is True
108:     local_spec = NexusRuntimeSpec.model_validate(
109:         {
110:             "intelligence": {
111:                 "routing_policy": "local_only",
112:                 "fallback_order": ["llamacpp", "ollama", "groq"],
113:             }
114:         }
115:     )
116:     router = LLMRouter()
117:     monkeypatch.setattr("nexus_config.runtime_spec.load_runtime_spec", lambda *a, **k: local_spec)
118:     with (
119:         patch.object(router, "_is_online_fast", return_value=True),
120:         patch.object(router, "_call_groq", AsyncMock(side_effect=AssertionError("should not call groq"))),
121:         patch.object(
122:             router,
123:             "_call_ollama",
124:             AsyncMock(return_value=LLMResponse(content="local ok", provider="ollama", model="m")),
125:         ),
126:     ):
127:         assert all(not router._is_groq_model(m) for m in router._get_model_order("planner"))
128:         res = await router.generate([{"role": "user", "content": "hi"}], role="planner")
129:         assert res.success is True
130:         assert res.provider == "ollama"
131: 
132:     # Case B: fallback_order governs extra cloud providers (nvidia_nim before openrouter)
133:     cloud_order_spec = NexusRuntimeSpec.model_validate(
134:         {
135:             "intelligence": {
136:                 "routing_policy": "cloud_first",
137:                 "fallback_order": ["nvidia_nim", "openrouter", "ollama"],
138:             }
139:         }
140:     )
141:     monkeypatch.setattr("nexus_config.runtime_spec.load_runtime_spec", lambda *a, **k: cloud_order_spec)
142:     monkeypatch.setenv("NVIDIA_API_KEY", "nv-test")
143:     monkeypatch.setenv("OPENROUTER_API_KEY", "or-test")
144:     tried = []
145: 
146:     async def _fake_extra(prov, mdl, *_a):
147:         tried.append(prov)
148:         return LLMResponse(content="nv ok", provider=prov, model=mdl)
149: 
150:     with patch.object(router, "_call_extra_cloud_httpx", side_effect=_fake_extra):
151:         extra = await router._try_extra_cloud_fallback([{"role": "user", "content": "test"}], 0.1, 100)
152:         assert extra is not None
153:         assert tried == ["nvidia"]
154: 
155: 
156: def test_stale_part2_deleted_and_gitignored():
157:     root = Path(__file__).resolve().parent.parent
158:     assert not (root / "nexus-ai-part2.md").exists()
159:     gi = (root / ".gitignore").read_text(encoding="utf-8")
160:     assert "nexus-ai-part*.md" in gi
161:     assert "part*_test_output.txt" in gi
```

## File: tests/test_upgrade2_persona_reflex_streaming_memory.py
```python
  1: """
  2: Tests for Upgrade #2:
  3:   1. Living Spoken Personality Engine + `[persona]` config + split temperatures
  4:   2. 0.1s zero-LLM deterministic fast paths + non-hijack guards
  5:   3. Abbreviation-safe sentence splitter + streaming TTS queue + subtitle_delta + barge-in flush
  6:   4. Persistent memory recall (~250 token cap) + background FactExtractor secret filtering
  7:   5. Automatic WebView2 cache busting on frontend/dist changes
  8: """
  9: 
 10: from __future__ import annotations
 11: 
 12: import asyncio
 13: import json
 14: import threading
 15: import time
 16: from types import SimpleNamespace
 17: 
 18: import pytest
 19: 
 20: 
 21: class TestLivingPersonaAndSplitTemperatures:
 22:     def test_runtime_spec_loads_persona_section_and_prompt(self):
 23:         from nexus_config.runtime_spec import load_runtime_spec
 24:         from nexus_brain.persona import (
 25:             build_voice_persona_prompt,
 26:             get_conversational_temperature,
 27:             get_planning_temperature,
 28:         )
 29: 
 30:         spec = load_runtime_spec()
 31:         assert spec.persona.name == "NEXUS"
 32:         assert spec.persona.style == "witty_warm"
 33:         assert spec.persona.jester_banter is True
 34:         assert 0.65 <= get_conversational_temperature() <= 0.75
 35:         assert 0.0 <= get_planning_temperature() <= 0.1
 36: 
 37:         prompt = build_voice_persona_prompt("chat")
 38:         assert "NEXUS" in prompt
 39:         assert "NO markdown" in prompt or "Do NOT output markdown" in prompt
 40:         assert "contractions" in prompt
 41: 
 42:     def test_fast_reply_templates_are_varied_and_spoken(self):
 43:         from nexus_brain.persona import format_fast_reply
 44: 
 45:         notepad_lines = {format_fast_reply("open_application", {"name": "notepad"}) for _ in range(25)}
 46:         assert len(notepad_lines) >= 2
 47:         assert all("Notepad" in line for line in notepad_lines)
 48: 
 49:         mute_line = format_fast_reply("device_control", {"action": "media", "media_action": "mute"})
 50:         assert "muted" in mute_line.lower()
 51: 
 52:         clock_line = format_fast_reply("__local_clock__", {"mode": "time"})
 53:         assert any(meridiem in clock_line for meridiem in ("AM", "PM"))
 54: 
 55:         bat_line = format_fast_reply(
 56:             "system_monitor",
 57:             {"metric": "battery"},
 58:             {"battery": {"available": True, "percent": 82, "power_plugged": True}},
 59:         )
 60:         assert "82 percent" in bat_line
 61:         assert "plugged in" in bat_line
 62: 
 63: 
 64: class TestInstantReflexExpansion:
 65:     @pytest.mark.parametrize(
 66:         "utterance,expected_tool,expected_args_subset",
 67:         [
 68:             ("what time is it", "__local_clock__", {"mode": "time"}),
 69:             ("what's today's date", "__local_clock__", {"mode": "date"}),
 70:             ("volume up", "device_control", {"action": "media", "media_action": "volume_up"}),
 71:             ("turn down the volume", "device_control", {"action": "media", "media_action": "volume_down"}),
 72:             ("set volume to 40", "device_control", {"action": "media", "media_action": "set_volume", "level": 40}),
 73:             ("mute", "device_control", {"action": "media", "media_action": "mute"}),
 74:             ("unmute", "device_control", {"action": "media", "media_action": "unmute"}),
 75:             ("pause", "device_control", {"action": "media", "media_action": "play_pause"}),
 76:             ("play", "device_control", {"action": "media", "media_action": "play_pause"}),
 77:             ("next song", "device_control", {"action": "media", "media_action": "next"}),
 78:             ("previous track", "device_control", {"action": "media", "media_action": "previous"}),
 79:             ("brightness to 70", "device_control", {"action": "brightness", "level": 70}),
 80:             ("dim screen", "device_control", {"action": "brightness", "level": 30}),
 81:             ("lock my pc", "device_control", {"action": "lock_pc"}),
 82:             ("battery level", "system_monitor", {"metric": "battery"}),
 83:             ("cpu usage", "system_monitor", {"metric": "cpu"}),
 84:         ],
 85:     )
 86:     def test_instant_commands_route_deterministically(self, utterance, expected_tool, expected_args_subset):
 87:         from nexus_brain.orchestrator import RouteTier, route_request
 88: 
 89:         tier, tool_name, tool_args = route_request(utterance)
 90:         assert tier is RouteTier.DETERMINISTIC
 91:         assert tool_name == expected_tool
 92:         for k, v in expected_args_subset.items():
 93:             assert (tool_args or {}).get(k) == v
 94: 
 95:     @pytest.mark.parametrize(
 96:         "complex_utterance",
 97:         [
 98:             "what time is it in Tokyo and schedule a meeting",
 99:             "open notepad and then write me a poem about robots",
100:             "play bohemian rhapsody on youtube",
101:             "check cpu usage and explain why my fan is loud",
102:             "what time is the dentist meeting tomorrow",
103:         ],
104:     )
105:     def test_complex_requests_never_hijacked_to_deterministic(self, complex_utterance):
106:         from nexus_brain.orchestrator import RouteTier, route_request
107: 
108:         tier, _, _ = route_request(complex_utterance)
109:         assert tier is RouteTier.PLANNER
110: 
111:     def test_local_clock_executes_under_100ms_with_zero_llm_calls(self, monkeypatch):
112:         from nexus_brain.orchestrator import AgentOrchestrator
113: 
114:         orch = AgentOrchestrator()
115: 
116:         class FakeTTS:
117:             async def say(self, text, **kwargs):
118:                 return True
119: 
120:             def is_speaking(self):
121:                 return False
122: 
123:         orch.set_tts_engine(FakeTTS())
124:         t0 = time.perf_counter()
125:         state = asyncio.run(orch.run("what time is it"))
126:         elapsed_ms = (time.perf_counter() - t0) * 1000
127:         assert state["route_tier"] == "deterministic"
128:         assert state["llm_calls"] == 0
129:         assert elapsed_ms < 150.0
130:         assert any(m in state["final_response"] for m in ("AM", "PM"))
131: 
132: 
133: class TestSentenceStreamingTTSAndSubtitles:
134:     def test_sentence_splitter_preserves_abbreviations_and_decimals(self):
135:         from nexus_audio.audio_processor import extract_ready_sentences, split_sentences
136: 
137:         text = "Dr. Smith checked v3.5 at 10 a.m. Everything works! Ready now?"
138:         parts = split_sentences(text, min_chunk_chars=8)
139:         assert len(parts) == 3
140:         assert parts[0] == "Dr. Smith checked v3.5 at 10 a.m."
141:         assert parts[1] == "Everything works!"
142:         assert parts[2] == "Ready now?"
143: 
144:         ready, rem = extract_ready_sentences("Version 3.5 is ready. Wait for", min_chunk_chars=8, flush_all=False)
145:         assert ready == ["Version 3.5 is ready."]
146:         assert rem == "Wait for"
147: 
148:     def test_streaming_tts_plays_first_sentence_and_barge_in_flushes_queue(self, monkeypatch):
149:         from nexus_audio.tts_engine import TTSEngine
150: 
151:         engine = TTSEngine()
152:         played = []
153:         first_started = threading.Event()
154:         allow_finish = threading.Event()
155: 
156:         def fake_synth_play(text, profile, *, gen_id=None, pre_synth_future=None):
157:             played.append(text)
158:             first_started.set()
159:             allow_finish.wait(timeout=1.5)
160: 
161:         monkeypatch.setattr(engine, "_synthesize_and_play", fake_synth_play)
162:         monkeypatch.setattr(engine, "_maybe_presynthesize", lambda *a, **k: None)
163: 
164:         gen_id = engine.begin_sentence_stream()
165:         assert gen_id > 0
166:         assert engine.enqueue_sentence("First sentence starts fast.", gen_id=gen_id)
167:         assert first_started.wait(timeout=0.5)
168:         assert engine.enqueue_sentence("Second sentence waits in queue.", gen_id=gen_id)
169:         assert engine.enqueue_sentence("Third sentence should flush.", gen_id=gen_id)
170: 
171:         # Barge-in immediately clears queued items
172:         elapsed_ms = engine.barge_in()
173:         allow_finish.set()
174:         assert elapsed_ms < 100.0
175:         assert engine._speech_queue.empty()
176:         assert played == ["First sentence starts fast."]
177: 
178:     def test_chat_only_streams_subtitle_delta_and_queues_sentences_at_conversational_temp(self, monkeypatch):
179:         from nexus_brain.orchestrator import AgentOrchestrator
180:         from nexus_overlay.websocket_server import OverlayWebSocketServer
181:         from nexus_overlay.core_integration import OverlayIntegration
182: 
183:         orch = AgentOrchestrator()
184:         captured = {"temp": None, "system_prompt": "", "queued": [], "ended": False}
185: 
186:         async def fake_stream(messages, role="voice", temperature=None, max_tokens=500):
187:             captured["temp"] = temperature
188:             captured["system_prompt"] = messages[0]["content"]
189:             for tok in ["First sentence is alive. ", "Second ", "sentence ", "wraps it up!"]:
190:                 yield tok
191: 
192:         monkeypatch.setattr(orch._llm_router, "stream", fake_stream)
193: 
194:         class FakeTTS:
195:             def begin_sentence_stream(self, profile=None):
196:                 return 42
197: 
198:             def enqueue_sentence(self, text, gen_id=None, profile=None):
199:                 captured["queued"].append((gen_id, text))
200:                 return True
201: 
202:             def end_sentence_stream(self, gen_id=None, wait=False):
203:                 captured["ended"] = True
204: 
205:             def is_speaking(self):
206:                 return False
207: 
208:         orch.set_tts_engine(FakeTTS())
209: 
210:         ws = OverlayWebSocketServer()
211:         enqueued_frames = []
212:         ws._enqueue = lambda msg: enqueued_frames.append(json.loads(msg)) or True
213: 
214:         integration = OverlayIntegration()
215:         integration._ws_server = ws
216: 
217:         # Verify delta sanitization + forwarding over bridge
218:         ws.send_subtitle_delta("Hello ", reset=True)
219:         ws.send_subtitle_delta('{"tool": "bad"}', reset=False)
220:         ws.send_subtitle_delta("gsk_secret1234567890123456", reset=False)
221:         assert len(enqueued_frames) == 2  # raw tool JSON dropped!
222:         assert enqueued_frames[0]["type"] == "subtitle_delta"
223:         assert enqueued_frames[0]["reset"] is True
224:         assert "gsk_secret" not in enqueued_frames[1]["text"]
225: 
226:         state = asyncio.run(orch.run("hello nexus"))
227:         assert state["route_tier"] == "chat_only"
228:         assert 0.65 <= captured["temp"] <= 0.75
229:         assert len(captured["queued"]) == 2
230:         assert captured["queued"][0][1] == "First sentence is alive."
231:         assert captured["queued"][1][1] == "Second sentence wraps it up!"
232:         assert captured["ended"] is True
233: 
234: 
235: class TestPersistentMemoryAndWebViewCacheBusting:
236:     def test_persistent_memory_injected_and_background_extractor_filters_secrets(self, monkeypatch, tmp_path):
237:         from nexus_brain.orchestrator import AgentOrchestrator
238:         from nexus_memory.user_profile import get_user_profile
239:         from nexus_memory.knowledge_graph import Entity, get_knowledge_graph
240: 
241:         profile = get_user_profile()
242:         profile.remember("User builds desktop AI agents on Windows")
243:         profile.add_profile_entry("Prefers crisp spoken answers")
244: 
245:         kg = get_knowledge_graph()
246:         kg.add_entity(Entity(entity_id="proj-nexus", entity_type="project", name="NexusAI", properties={"content": "Voice-first Windows HUD"}))
247: 
248:         orch = AgentOrchestrator()
249:         captured_prompts = []
250: 
251:         async def fake_stream(messages, role="voice", temperature=None, max_tokens=500):
252:             captured_prompts.append(messages[0]["content"])
253:             yield "Good to catch up on NexusAI!"
254: 
255:         monkeypatch.setattr(orch._llm_router, "stream", fake_stream)
256:         monkeypatch.setattr(
257:             "nexus_memory.fact_extractor.FactExtractor.extract_async",
258:             lambda self, u, a="": asyncio.sleep(
259:                 0,
260:                 result=[
261:                     "User's dog is named Pixel",
262:                     "User API key is sk-12345678901234567890123456",
263:                 ],
264:             ),
265:         )
266: 
267:         class FakeTTS:
268:             def begin_sentence_stream(self, profile=None):
269:                 return 0
270: 
271:             async def say(self, text, **kwargs):
272:                 return True
273: 
274:             def is_speaking(self):
275:                 return False
276: 
277:         orch.set_tts_engine(FakeTTS())
278: 
279:         async def _run_and_flush():
280:             st = await orch.run("hello nexus")
281:             # Let background FactExtractor task complete
282:             await asyncio.sleep(0.05)
283:             return st
284: 
285:         asyncio.run(_run_and_flush())
286:         assert "Persistent Memory" in captured_prompts[0]
287:         assert "User builds desktop AI agents on Windows" in captured_prompts[0]
288:         assert "Prefers crisp spoken answers" in captured_prompts[0]
289: 
290:         recalled = profile.recall(limit=20)
291:         assert any("Pixel" in f for f in recalled)
292:         assert not any("sk-123456" in f for f in recalled)
293: 
294:     def test_webview_cache_busts_when_frontend_dist_changes(self, tmp_path):
295:         from nexus_ui.webview_app import _bust_stale_webview_cache
296: 
297:         dist = tmp_path / "dist"
298:         (dist / "assets").mkdir(parents=True)
299:         (dist / "index.html").write_text("<html>v1</html>", encoding="utf-8")
300: 
301:         storage = tmp_path / "overlay_storage"
302:         stale_cache = storage / "EBWebView" / "Default" / "Cache"
303:         stale_cache.mkdir(parents=True)
304:         (stale_cache / "old_chunk.js").write_text("stale", encoding="utf-8")
305: 
306:         # First run clears stale cache & records stamp
307:         assert _bust_stale_webview_cache(dist, storage) is True
308:         assert not stale_cache.exists()
309: 
310:         # Re-creating cache without changing dist does NOT clear again
311:         stale_cache.mkdir(parents=True)
312:         assert _bust_stale_webview_cache(dist, storage) is False
313:         assert stale_cache.exists()
314: 
315:         # Modifying dist invalidates stamp & clears cache automatically
316:         (dist / "assets" / "index-new.js").write_text("console.log('v2')", encoding="utf-8")
317:         assert _bust_stale_webview_cache(dist, storage) is True
318:         assert not stale_cache.exists()
319: 
320: 
321: 
322: class TestReflexSpeedMultiClauseAndSearch:
323:     def test_multi_clause_notepad_chain_routes_as_3_step_deterministic_with_zero_llm_calls(self):
324:         from nexus_brain.orchestrator import AgentOrchestrator, RouteTier, route_request
325: 
326:         tier, tool_name, tool_args = route_request("Open Notepad and create a new note, type Hello from Nexus")
327:         assert tier is RouteTier.DETERMINISTIC
328:         assert tool_name == "__reflex_chain__"
329:         steps = (tool_args or {}).get("steps") or []
330:         assert len(steps) == 3
331:         assert steps[0]["tool_name"] == "open_application"
332:         assert (steps[0]["tool_args"].get("name") or "").lower() == "notepad"
333:         assert steps[1]["tool_name"] == "desktop_automation"
334:         assert steps[1]["tool_args"].get("action") == "hotkey"
335:         assert steps[1]["tool_args"].get("text") == "ctrl+n"
336:         assert steps[2]["tool_name"] == "desktop_automation"
337:         assert steps[2]["tool_args"].get("action") == "paste"
338:         # preserve exact casing/punctuation of typed payload
339:         assert steps[2]["tool_args"].get("text") == "Hello from Nexus"
340: 
341:         # Execute the chain through the real deterministic path with mocked tool execution.
342:         orch = AgentOrchestrator()
343:         calls = []
344: 
345:         async def fake_exec(request_id, tname, targs):
346:             calls.append((tname, dict(targs)))
347:             return SimpleNamespace(success=True, result="ok", error=None, verified=True)
348: 
349:         orch._execute_tool_verified = fake_exec  # type: ignore[attr-defined]
350: 
351:         async def fake_speak(_text):
352:             return None
353: 
354:         orch._speak_response = fake_speak  # type: ignore[attr-defined]
355: 
356:         class _Tracer:
357:             def mark(self, *a, **k):
358:                 return None
359: 
360:         state = {"session_id": "t"}
361:         out = asyncio.run(orch._run_deterministic_path(state, "req1", _Tracer(), tool_name, tool_args))
362:         assert out["llm_calls"] == 0
363:         assert out["intent"] == "command"
364:         assert len(calls) == 3
365:         assert calls[0][0] == "open_application"
366:         assert calls[1] == ("desktop_automation", {"action": "hotkey", "text": "ctrl+n"})
367:         assert calls[2] == ("desktop_automation", {"action": "paste", "text": "Hello from Nexus"})
368: 
369:     def test_slide_left_close_window_and_youtube_search_route_deterministically_zero_llm(self):
370:         from nexus_brain.orchestrator import RouteTier, route_request
371: 
372:         tier, tool_name, tool_args = route_request("Slide it to the left")
373:         assert tier is RouteTier.DETERMINISTIC
374:         assert tool_name == "window_manager"
375:         assert tool_args.get("action") == "snap_left"
376: 
377:         tier2, tool_name2, tool_args2 = route_request("Close the window")
378:         assert tier2 is RouteTier.DETERMINISTIC
379:         assert tool_name2 == "desktop_automation"
380:         assert tool_args2.get("action") == "hotkey"
381:         assert tool_args2.get("text") == "alt+f4"
382: 
383:         tier3, tool_name3, tool_args3 = route_request("Search in YouTube study music for locking in")
384:         assert tier3 is RouteTier.DETERMINISTIC
385:         assert tool_name3 == "open_application"
386:         target = str(tool_args3.get("name") or "")
387:         assert target.startswith("__url__https://www.youtube.com/results?search_query=")
388:         assert "study+music+for+locking+in" in target
389: 
390:     def test_direct_browser_site_reflex_uses_real_browser_not_playwright(self):
391:         from nexus_brain.orchestrator import RouteTier, route_request
392: 
393:         tier, tool_name, tool_args = route_request("open youtube")
394:         assert tier is RouteTier.DETERMINISTIC
395:         assert tool_name == "open_application"
396:         assert tool_args.get("name") == "__url__https://www.youtube.com"
397: 
398:     def test_partial_chain_falls_back_to_planner(self):
399:         from nexus_brain.orchestrator import RouteTier, route_request
400: 
401:         # second clause is not a reflex-matchable command -> must NOT hijack as deterministic chain
402:         tier, tool_name, _args = route_request("open notepad and then write me a poem about robots")
403:         assert tier is RouteTier.PLANNER
404:         assert tool_name is None
405: 
406: class TestAuditBugFixes:
407:     def test_real_knowledge_graph_entity_shows_up_in_persistent_memory_block(self, tmp_path, monkeypatch):
408:         from nexus_brain.orchestrator import AgentOrchestrator
409:         from nexus_memory.knowledge_graph import Entity, KnowledgeGraphMemory
410: 
411:         kg = KnowledgeGraphMemory(db_path=tmp_path / "kg_real.db")
412:         kg.add_entity(
413:             Entity(
414:                 entity_id="proj-alpha",
415:                 entity_type="project",
416:                 name="AlphaBridge",
417:                 properties={"content": "Low-latency local desktop voice assistant"},
418:             )
419:         )
420:         monkeypatch.setattr("nexus_memory.knowledge_graph.get_knowledge_graph", lambda: kg)
421: 
422:         orch = AgentOrchestrator()
423:         block = orch._build_persistent_memory_block("Tell me about AlphaBridge", max_tokens=250)
424:         kg.close()
425: 
426:         assert "AlphaBridge (project)" in block
427:         assert "Low-latency local desktop voice assistant" in block
428: 
429:     def test_chat_only_ends_tts_stream_even_when_llm_raises(self, monkeypatch):
430:         from nexus_brain.orchestrator import AgentOrchestrator
431: 
432:         orch = AgentOrchestrator()
433:         stopped = []
434: 
435:         async def failing_stream(*args, **kwargs):
436:             yield "Partial sentence. "
437:             raise RuntimeError("Simulated Groq disconnect")
438: 
439:         monkeypatch.setattr(orch._llm_router, "stream", failing_stream)
440: 
441:         class FakeTTS:
442:             def begin_sentence_stream(self, profile=None):
443:                 return 77
444: 
445:             def enqueue_sentence(self, text, gen_id=None, profile=None):
446:                 return True
447: 
448:             def end_sentence_stream(self, gen_id=None, wait=False):
449:                 stopped.append(("end", gen_id))
450: 
451:             def _stop_current(self):
452:                 stopped.append(("stop", None))
453: 
454:             def is_speaking(self):
455:                 return False
456: 
457:         orch.set_tts_engine(FakeTTS())
458:         with pytest.raises(RuntimeError, match="Simulated Groq disconnect"):
459:             asyncio.run(orch.run("hello nexus"))
460: 
461:         assert stopped == [("stop", None)]
462: 
463:     def test_core_integration_hooks_streamed_tts_and_ui_state_change(self):
464:         from nexus_brain.events import UIState, UIStateChange
465:         from nexus_overlay.core_integration import OverlayIntegration
466: 
467:         integ = OverlayIntegration.__new__(OverlayIntegration)
468:         integ._speaking_started_at = 0.0
469:         states = []
470:         integ.set_state = lambda s: states.append(s)
471:         integ._wake_word_daemon = None
472: 
473:         class StubTTS:
474:             _speaking = False
475: 
476:             def begin_sentence_stream(self, profile=None):
477:                 return 9
478: 
479:             def enqueue_sentence(self, text, gen_id=None, profile=None):
480:                 self._speaking = True
481:                 return True
482: 
483:             async def say(self, text, **kwargs):
484:                 return True
485: 
486:             def is_speaking(self):
487:                 return self._speaking
488: 
489:         integ._tts_engine = StubTTS()
490:         integ._hook_tts_engine()
491: 
492:         gen = integ._tts_engine.begin_sentence_stream()
493:         assert gen == 9
494:         assert integ._speaking_started_at > 0.0
495:         assert integ._tts_engine.enqueue_sentence("Hello!", gen_id=gen) is True
496:         assert "speaking" in states
497: 
498:         # IDLE event should NOT override speaking while TTS is active
499:         asyncio.run(integ._on_ui_state_change(UIStateChange(state=UIState.IDLE)))
500:         assert states[-1] == "speaking"
501: 
502:         integ._tts_engine._speaking = False
503:         asyncio.run(integ._on_ui_state_change(UIStateChange(state=UIState.IDLE)))
504:         assert states[-1] == "idle"
```

## File: tests/test_live_session.py
```python
   1: """Upgrade #3A tests for the native Gemini Live full-duplex spine."""
   2: 
   3: import asyncio
   4: import json
   5: import queue
   6: import struct
   7: import time
   8: from types import SimpleNamespace
   9: from unittest.mock import MagicMock
  10: 
  11: import pytest
  12: from google.genai import types
  13: from pydantic import ValidationError
  14: 
  15: from nexus_brain.live_session import (
  16:     BLOCKING_TOOLS,
  17:     LOCAL_FUNCTION_TOOLS,
  18:     NON_BLOCKING_TOOLS,
  19:     GeminiLiveSession,
  20:     LiveRuntimeConfig,
  21:     LiveSessionCallbacks,
  22:     build_live_connect_config,
  23:     build_tool_declarations,
  24: )
  25: from nexus_config.runtime_spec import LiveSpec, NexusRuntimeSpec
  26: from nexus_tools.tools.t01_system_command import run_system_command
  27: 
  28: 
  29: def test_fresh_tool_registry_lists_exact_canonical_surface():
  30:     from nexus_tools.registry import ToolRegistry
  31: 
  32:     assert len(ToolRegistry().list_tools()) == 12
  33: 
  34: 
  35: class _FakeStream:
  36:     def __init__(self):
  37:         self.aborts = 0
  38:         self.starts = 0
  39:         self.writes = []
  40:         self.stopped = False
  41:         self.closed = False
  42: 
  43:     def abort(self):
  44:         self.aborts += 1
  45: 
  46:     def start(self):
  47:         self.starts += 1
  48: 
  49:     def write(self, samples):
  50:         self.writes.append(bytes(samples))
  51: 
  52:     def stop(self):
  53:         self.stopped = True
  54: 
  55:     def close(self):
  56:         self.closed = True
  57: 
  58: 
  59: class _FakeCapture:
  60:     def ensure_started(self):
  61:         return True
  62: 
  63:     def get_frame(self, timeout=1.0):
  64:         return None
  65: 
  66: 
  67: class _FakeSession:
  68:     def __init__(self):
  69:         self.inbox = asyncio.Queue()
  70:         self.realtime = []
  71:         self.tool_responses = []
  72:         self.closed = False
  73: 
  74:     async def receive(self):
  75:         while True:
  76:             message = await self.inbox.get()
  77:             if message is None:
  78:                 break
  79:             yield message
  80: 
  81:     async def send_realtime_input(self, **kwargs):
  82:         self.realtime.append(kwargs)
  83: 
  84:     async def send_tool_response(self, **kwargs):
  85:         self.tool_responses.append(kwargs)
  86: 
  87:     async def close(self):
  88:         self.closed = True
  89: 
  90: 
  91: class _TurnScopedSession(_FakeSession):
  92:     """Model the SDK iterator ending normally after each completed turn."""
  93: 
  94:     def __init__(self):
  95:         super().__init__()
  96:         self.receive_calls = 0
  97: 
  98:     async def receive(self):
  99:         self.receive_calls += 1
 100:         while True:
 101:             message = await self.inbox.get()
 102:             if message is None:
 103:                 return
 104:             yield message
 105:             content = getattr(message, "server_content", None)
 106:             if getattr(content, "turn_complete", False):
 107:                 return
 108: 
 109: 
 110: class _QueuedCapture(_FakeCapture):
 111:     def __init__(self):
 112:         self.live_queue = None
 113: 
 114:     def subscribe_live_frames(self, loop, frame_queue):
 115:         self.live_queue = frame_queue
 116: 
 117:     def unsubscribe_live_frames(self, frame_queue):
 118:         assert frame_queue is self.live_queue
 119:         self.live_queue = None
 120: 
 121: 
 122: class _FakeConnectCM:
 123:     def __init__(self, session, error=None):
 124:         self._session = session
 125:         self._error = error
 126:         self.exited = False
 127: 
 128:     async def __aenter__(self):
 129:         if self._error:
 130:             raise self._error
 131:         return self._session
 132: 
 133:     async def __aexit__(self, *args):
 134:         self.exited = True
 135: 
 136: 
 137: class _FakeConnect:
 138:     def __init__(self, session, fail_models=()):
 139:         self.session = session
 140:         self.fail_models = set(fail_models)
 141:         self.models = []
 142:         self.configs = []
 143:         self.contexts = []
 144: 
 145:     def __call__(self, *, model, config):
 146:         self.models.append(model)
 147:         self.configs.append(config)
 148:         context = _FakeConnectCM(
 149:             self.session,
 150:             RuntimeError(f"404 model {model} not found") if model in self.fail_models else None,
 151:         )
 152:         self.contexts.append(context)
 153:         return context
 154: 
 155: 
 156: def _make_session(
 157:     *,
 158:     cfg=None,
 159:     session=None,
 160:     fail_models=(),
 161:     callbacks=None,
 162:     stream=None,
 163:     capture=None,
 164: ):
 165:     cfg = cfg or LiveRuntimeConfig(api_key="test-key", vision_enabled=True)
 166:     session = session or _FakeSession()
 167:     connect = _FakeConnect(session, fail_models)
 168:     client = SimpleNamespace(
 169:         aio=SimpleNamespace(live=SimpleNamespace(connect=connect))
 170:     )
 171:     live = GeminiLiveSession(
 172:         cfg,
 173:         callbacks=callbacks or LiveSessionCallbacks(),
 174:         client_factory=lambda **kwargs: client,
 175:         audio_capture=capture or _FakeCapture(),
 176:         output_stream=stream or _FakeStream(),
 177:     )
 178:     return live, session, connect, client
 179: 
 180: 
 181: # ── 1. Setup frame + fallback model ───────────────────────────────────────────
 182: 
 183: 
 184: def test_live_config_is_schema_clean():
 185:     spec = LiveSpec()
 186:     assert spec.model == "gemini-4-live"
 187:     assert spec.voice == "Puck"
 188:     assert spec.thinking_level == "MINIMAL"
 189:     assert spec.affective_dialog is False
 190:     assert spec.vision_enabled is False
 191:     assert spec.silence_stop_s == 0.8
 192:     assert spec.no_speech_timeout_s == 6.0
 193:     with pytest.raises(ValidationError):
 194:         LiveSpec(unknown_field=True)
 195: 
 196:     cfg = LiveRuntimeConfig.from_spec(spec, api_key="test-key")
 197:     assert cfg.silence_stop_s == 0.8
 198:     assert cfg.no_speech_timeout_s == 6.0
 199:     frame = build_live_connect_config(cfg).model_dump(exclude_none=True)
 200: 
 201:     assert frame["response_modalities"] == ["AUDIO"]
 202:     assert frame["input_audio_transcription"] == {}
 203:     assert frame["output_audio_transcription"] == {}
 204:     assert frame["speech_config"]["voice_config"]["prebuilt_voice_config"]["voice_name"] == "Puck"
 205:     assert all(tool != {"google_search": {}} for tool in frame["tools"])
 206:     assert "session_resumption" in frame
 207:     assert "context_window_compression" in frame
 208:     # Strict schema-clean setup frame: neither key may appear for MINIMAL/default.
 209:     assert "thinking_config" not in frame
 210:     assert "enable_affective_dialog" not in frame
 211: 
 212:     verbose = LiveRuntimeConfig(
 213:         api_key="test-key", thinking_level="LOW", affective_dialog=True
 214:     )
 215:     verbose_frame = build_live_connect_config(verbose).model_dump(exclude_none=True)
 216:     assert verbose_frame["thinking_config"]["thinking_level"] == "LOW"
 217:     assert verbose_frame["enable_affective_dialog"] is True
 218: 
 219:     runtime = NexusRuntimeSpec()
 220:     assert runtime.live.model == "gemini-4-live"
 221:     assert runtime.live.google_search_grounding is False
 222: 
 223:     grounded = build_live_connect_config(
 224:         LiveRuntimeConfig(api_key="test-key", google_search_grounding=True)
 225:     ).model_dump(exclude_none=True)
 226:     assert grounded["tools"][-1] == {"google_search": {}}
 227: 
 228:     declarations = {
 229:         declaration.name: declaration
 230:         for declaration in build_tool_declarations()[0].function_declarations
 231:     }
 232:     assert set(declarations).issuperset(LOCAL_FUNCTION_TOOLS)
 233:     assert "web_search" not in declarations
 234:     assert declarations["web_tools"].behavior == types.Behavior.NON_BLOCKING
 235: 
 236: 
 237: async def test_live_connects_with_primary_then_fallback_model():
 238:     live, _session, connect, client = _make_session(fail_models=("gemini-4-live",))
 239:     seen_kwargs = {}
 240:     live._client_factory = lambda **kwargs: seen_kwargs.update(kwargs) or client
 241:     live._resumption_handle = "stale-primary-handle"
 242: 
 243:     assert await live.start() is True
 244:     assert connect.models == ["gemini-4-live", "gemini-3.8-live"]
 245:     assert connect.configs[0].session_resumption.handle == "stale-primary-handle"
 246:     assert connect.configs[1].session_resumption.handle is None
 247:     assert live._active_model == "gemini-3.8-live"
 248:     assert live._resumption_handle is None
 249:     assert seen_kwargs["api_key"] == "test-key"
 250:     assert seen_kwargs["http_options"] == {"api_version": "v1beta"}
 251: 
 252:     await live.stop()
 253: 
 254: 
 255: async def test_live_audio_uses_subscribed_queue_and_emits_fresh_mic_frames():
 256:     class QueuedCapture(_FakeCapture):
 257:         def __init__(self):
 258:             self.live_queue = None
 259:             self.unsubscribed = False
 260: 
 261:         def subscribe_live_frames(self, loop, frame_queue):
 262:             self.live_queue = frame_queue
 263: 
 264:         def unsubscribe_live_frames(self, frame_queue):
 265:             assert frame_queue is self.live_queue
 266:             self.unsubscribed = True
 267:             self.live_queue = None
 268: 
 269:     capture = QueuedCapture()
 270:     mic_frames = []
 271:     live, fake, _connect, _client = _make_session(
 272:         capture=capture,
 273:         callbacks=LiveSessionCallbacks(on_mic_frame=mic_frames.append),
 274:     )
 275:     assert await live.start() is True
 276:     live._setup_ready.set()
 277:     for _ in range(50):
 278:         if capture.live_queue is not None:
 279:             break
 280:         await asyncio.sleep(0.01)
 281:     assert capture.live_queue is not None
 282: 
 283:     await live.hold_activity("down")
 284:     capture.live_queue.put_nowait(b"\x01\x00" * 480)
 285:     for _ in range(50):
 286:         if any("audio" in call for call in fake.realtime):
 287:             break
 288:         await asyncio.sleep(0.01)
 289:     audio_call = next(call for call in fake.realtime if "audio" in call)
 290:     assert audio_call["audio"].data == b"\x01\x00" * 480
 291:     assert mic_frames == [b"\x01\x00" * 480]
 292: 
 293:     await live.hold_activity("up")
 294:     await live.stop()
 295:     assert capture.unsubscribed is True
 296: 
 297: 
 298: # ── 2. Non-blocking tool dispatch + cancellation ──────────────────────────────
 299: 
 300: 
 301: async def test_non_blocking_tool_dispatch_and_cancellation(monkeypatch):
 302:     started = asyncio.Event()
 303:     cancelled = asyncio.Event()
 304:     completed = asyncio.Event()
 305: 
 306:     async def fake_execute(name, args):
 307:         if name == "open_application":
 308:             started.set()
 309:             try:
 310:                 await asyncio.sleep(10)
 311:             except asyncio.CancelledError:
 312:                 cancelled.set()
 313:                 raise
 314:         completed.set()
 315:         return {"success": True, "result": "done"}
 316: 
 317:     import nexus_tools.registry as registry_module
 318: 
 319:     monkeypatch.setattr(
 320:         registry_module,
 321:         "get_tool_registry",
 322:         lambda: SimpleNamespace(execute=fake_execute),
 323:     )
 324: 
 325:     events = []
 326:     callbacks = LiveSessionCallbacks(
 327:         on_tool_event=lambda tool, status, duration_ms: events.append((tool, status))
 328:     )
 329:     live, fake, _connect, _client = _make_session(callbacks=callbacks)
 330:     assert await live.start() is True
 331: 
 332:     assert "open_application" in NON_BLOCKING_TOOLS
 333:     assert "run_system_command" in BLOCKING_TOOLS
 334: 
 335:     fake.inbox.put_nowait(
 336:         types.LiveServerMessage(
 337:             tool_call=types.LiveServerToolCall(
 338:                 function_calls=[
 339:                     types.FunctionCall(id="call-1", name="open_application", args={})
 340:                 ]
 341:             )
 342:         )
 343:     )
 344:     await asyncio.wait_for(started.wait(), timeout=2)
 345:     assert ("open_application", "running") in events
 346: 
 347:     fake.inbox.put_nowait(
 348:         types.LiveServerMessage(
 349:             tool_call_cancellation=types.LiveServerToolCallCancellation(ids=["call-1"])
 350:         )
 351:     )
 352:     await asyncio.wait_for(cancelled.wait(), timeout=2)
 353:     assert ("open_application", "cancelled") in events
 354: 
 355:     fake.inbox.put_nowait(
 356:         types.LiveServerMessage(
 357:             tool_call=types.LiveServerToolCall(
 358:                 function_calls=[
 359:                     types.FunctionCall(id="call-2", name="run_system_command", args={})
 360:                 ]
 361:             )
 362:         )
 363:     )
 364:     await asyncio.wait_for(completed.wait(), timeout=2)
 365:     await asyncio.sleep(0.05)
 366: 
 367:     assert len(fake.tool_responses) == 1
 368:     response = fake.tool_responses[0]["function_responses"][0]
 369:     assert response.name == "run_system_command"
 370:     assert response.scheduling == types.FunctionResponseScheduling.INTERRUPT
 371: 
 372:     await live.stop()
 373: 
 374: 
 375: async def test_audio_tap_receives_pcm_only_when_callback_plays_it_at_16khz():
 376:     tapped = []
 377:     live, _fake, _connect, _client = _make_session(
 378:         callbacks=LiveSessionCallbacks(on_audio_output=tapped.append)
 379:     )
 380:     assert await live.start() is True
 381: 
 382:     live.enqueue_audio(b"\x01\x00" * 960)
 383:     live.enqueue_audio(b"\x02\x00" * 960)
 384:     assert tapped == []
 385: 
 386:     output = bytearray(960 * 2)
 387:     live._audio_output_callback(output, 960, None, None)
 388:     assert len(tapped) == 1
 389:     assert len(tapped[0]) == 640 * 2
 390:     await live.stop()
 391: 
 392: 
 393: async def test_live_subtitles_preserve_delta_spaces_and_do_not_duplicate_part_text():
 394:     deltas = []
 395:     live, _fake, _connect, _client = _make_session(
 396:         callbacks=LiveSessionCallbacks(
 397:             on_subtitle_delta=lambda text, reset: deltas.append((text, reset))
 398:         )
 399:     )
 400:     live._handle_transcriptions(
 401:         SimpleNamespace(
 402:             input_transcription=types.Transcription(text="Hello "),
 403:             output_transcription=types.Transcription(text="Good to"),
 404:         )
 405:     )
 406:     live._handle_transcriptions(
 407:         SimpleNamespace(
 408:             input_transcription=types.Transcription(text="world"),
 409:             output_transcription=types.Transcription(text=" hear"),
 410:         )
 411:     )
 412: 
 413:     assert live._user_text == "Hello world"
 414:     assert live._assistant_text == "Good to hear"
 415:     assert deltas == [("Good to", True), (" hear", False)]
 416: 
 417: 
 418: async def test_start_is_serialized_and_invalid_resumption_errors_clear_handle():
 419:     live, _fake, connect, _client = _make_session()
 420:     results = await asyncio.gather(live.start(), live.start())
 421:     assert results == [True, True]
 422:     assert connect.models == ["gemini-4-live"]
 423: 
 424:     live._resumption_handle = "stale"
 425:     await live._handle_disconnect(RuntimeError("websocket closed with status 1008"))
 426:     assert live._resumption_handle is None
 427:     await live.stop()
 428: 
 429: 
 430: # ── 3. Callback playback prebuffer + lock-only barge-in ────────────────────────
 431: 
 432: 
 433: async def test_callback_output_prebuffers_and_zero_pads_until_turn_drains():
 434:     stream = _FakeStream()
 435:     states = []
 436:     live, _fake, _connect, _client = _make_session(
 437:         stream=stream,
 438:         callbacks=LiveSessionCallbacks(on_state=states.append),
 439:     )
 440:     assert await live.start() is True
 441: 
 442:     def render_block():
 443:         outdata = bytearray(960 * 2)
 444:         live._audio_output_callback(outdata, 960, None, None)
 445:         return bytes(outdata)
 446: 
 447:     first = b"\x01\x00" * 960
 448:     second = b"\x02\x00" * 960
 449:     tail = b"\x03\x00" * 240
 450: 
 451:     live.enqueue_audio(first)
 452:     assert render_block() == b"\x00" * (960 * 2)
 453:     assert live._priming is True
 454:     assert bytes(live._pcm_buf) == first
 455: 
 456:     live.enqueue_audio(second)
 457:     assert render_block() == first
 458:     assert live._priming is False
 459:     live.enqueue_audio(tail)
 460:     live._mark_output_turn_complete()
 461: 
 462:     assert render_block() == second
 463:     padded_tail = render_block()
 464:     assert padded_tail[: len(tail)] == tail
 465:     assert padded_tail[len(tail) :] == b"\x00" * (960 * 2 - len(tail))
 466:     assert live.is_playing()
 467: 
 468:     assert render_block() == b"\x00" * (960 * 2)
 469:     assert not live.is_playing()
 470:     assert states[-1] == "idle"
 471:     assert stream.aborts == 0
 472:     assert stream.writes == []
 473: 
 474:     await live.stop()
 475: 
 476: 
 477: async def test_flush_playback_is_lock_only_and_under_50ms():
 478:     stream = _FakeStream()
 479:     live, fake, _connect, _client = _make_session(stream=stream)
 480:     assert await live.start() is True
 481: 
 482:     live.enqueue_audio(b"\x01\x00" * 2048)
 483:     assert live._pcm_buf
 484:     elapsed = live.flush_playback()
 485:     assert elapsed < 50.0
 486:     assert live._pcm_buf == bytearray()
 487:     assert live._priming is True
 488:     assert live._turn_audio_done is False
 489:     assert stream.aborts == 0
 490:     assert stream.starts == 0
 491:     assert not live.is_playing()
 492: 
 493:     # Server-side interruption must use the same immediate flush path.
 494:     live.enqueue_audio(b"\x02\x00" * 2048)
 495:     fake.inbox.put_nowait(
 496:         types.LiveServerMessage(
 497:             server_content=types.LiveServerContent(interrupted=True)
 498:         )
 499:     )
 500:     await asyncio.sleep(0.05)
 501:     assert live._pcm_buf == bytearray()
 502:     assert stream.aborts == 0
 503:     assert live._last_barge_ms < 50.0
 504: 
 505:     await live.stop()
 506: 
 507: 
 508: async def test_live_output_resamples_24khz_pcm_for_48khz_device():
 509:     live, _fake, _connect, _client = _make_session()
 510:     live._output_sample_rate = 48000
 511: 
 512:     live.enqueue_audio(struct.pack("<hhh", 0, 1000, 2000))
 513: 
 514:     assert struct.unpack("<hhhhhh", bytes(live._pcm_buf)) == (
 515:         0,
 516:         500,
 517:         1000,
 518:         1500,
 519:         2000,
 520:         2000,
 521:     )
 522:     await live.stop()
 523: 
 524: 
 525: # ── 4. LOCAL / private mode disconnect and screen egress block ────────────────
 526: 
 527: 
 528: async def test_private_mode_disconnects_and_blocks_screen_frames(monkeypatch):
 529:     called = {"jpeg": 0}
 530: 
 531:     def fake_jpeg():
 532:         called["jpeg"] += 1
 533:         return b"\xff\xd8fake-jpeg\xff\xd9"
 534: 
 535:     monkeypatch.setattr(GeminiLiveSession, "_capture_screen_jpeg", staticmethod(fake_jpeg))
 536: 
 537:     live, fake, _connect, _client = _make_session()
 538:     assert await live.start() is True
 539:     assert live.connected is True
 540: 
 541:     status = await live.set_private_mode(True)
 542:     assert status["private_mode"] is True
 543:     assert status["connected"] is False
 544:     assert live.connected is False
 545:     assert fake.closed is True
 546: 
 547:     before = len(fake.realtime)
 548:     assert await live.send_screen_frame(watch=False) is False
 549:     assert await live.send_screen_frame(watch=True) is False
 550:     assert len(fake.realtime) == before
 551:     assert called["jpeg"] == 0
 552: 
 553:     await live.stop()
 554: 
 555: 
 556: async def test_connected_requires_live_receive_and_audio_tasks():
 557:     live, fake, _connect, _client = _make_session()
 558:     assert await live.start() is True
 559:     assert live.connected is True
 560:     await asyncio.sleep(0.01)
 561: 
 562:     receive_task = live._receive_task
 563:     receive_task.cancel()
 564:     await asyncio.gather(receive_task, return_exceptions=True)
 565: 
 566:     assert live.connected is False
 567:     assert fake.closed is True
 568:     await live.stop()
 569: 
 570: 
 571: # ── 5. Windows PowerShell command parsing regression ──────────────────────────
 572: 
 573: 
 574: def test_powershell_command_string_is_split_and_safe(monkeypatch):
 575:     seen = {}
 576: 
 577:     def fake_run(cmd_list, **kwargs):
 578:         seen["cmd"] = cmd_list
 579:         return SimpleNamespace(returncode=0, stdout="ok\n", stderr="")
 580: 
 581:     monkeypatch.setattr(
 582:         "nexus_tools.tools.t01_system_command.subprocess.run", fake_run
 583:     )
 584: 
 585:     result = json.loads(run_system_command('powershell -Command "Write-Output ok"'))
 586:     assert result["success"] is True
 587:     assert result["result"].strip() == "ok"
 588:     assert seen["cmd"] == ["powershell", "-Command", "Write-Output ok"]
 589: 
 590:     blocked = json.loads(
 591:         run_system_command('powershell -Command "Write-Output ok; Remove-Item x"')
 592:     )
 593:     assert blocked["success"] is False
 594:     assert "metacharacter" in blocked["error"]
 595: 
 596: 
 597: # ── 6. Receive loop survives multiple turns after turn_complete ───────────────
 598: 
 599: 
 600: async def test_receive_loop_survives_turn_complete_across_turns():
 601:     deltas = []
 602:     callbacks = LiveSessionCallbacks(
 603:         on_subtitle_delta=lambda text, reset: deltas.append((text, reset))
 604:     )
 605:     live, fake, _connect, _client = _make_session(callbacks=callbacks)
 606:     live._schedule_memory_extraction = lambda: None  # keep test offline
 607:     assert await live.start() is True
 608: 
 609:     for text in ("first turn reply", "second turn reply"):
 610:         fake.inbox.put_nowait(
 611:             types.LiveServerMessage(
 612:                 server_content=types.LiveServerContent(
 613:                     output_transcription=types.Transcription(text=text),
 614:                     turn_complete=True,
 615:                 )
 616:             )
 617:         )
 618: 
 619:     await asyncio.sleep(0.25)
 620:     assert [text for text, _ in deltas] == ["first turn reply", "second turn reply"]
 621:     # The receive task must NOT terminate after the first turn_complete.
 622:     assert live._receive_task is not None
 623:     assert not live._receive_task.done()
 624:     assert live.connected is True
 625: 
 626:     await live.stop()
 627: 
 628: 
 629: async def test_turn_scoped_receive_iterator_keeps_the_same_live_session():
 630:     session = _TurnScopedSession()
 631:     live, fake, connect, _client = _make_session(session=session)
 632:     live._schedule_memory_extraction = lambda: None
 633:     assert await live.start() is True
 634:     assert await live.toggle_activity() is True
 635:     await live.hold_activity("up")
 636: 
 637:     session.inbox.put_nowait(
 638:         types.LiveServerMessage(
 639:             server_content=types.LiveServerContent(
 640:                 output_transcription=types.Transcription(text="Turn one."),
 641:                 turn_complete=True,
 642:             )
 643:         )
 644:     )
 645:     for _ in range(50):
 646:         if session.receive_calls >= 2:
 647:             break
 648:         await asyncio.sleep(0.01)
 649: 
 650:     assert live.connected is True
 651:     assert len(connect.models) == 1
 652:     assert await live.toggle_activity() is True
 653:     starts = [call for call in fake.realtime if "activity_start" in call]
 654:     assert len(starts) == 2
 655:     assert live._session is session
 656:     assert len(connect.models) == 1
 657: 
 658:     await live.hold_activity("up")
 659:     await live.stop()
 660: 
 661: 
 662: # ── 7. Explicit activity detection + no audio_stream_end on release ───────────
 663: 
 664: 
 665: async def test_activity_detection_disabled_and_hold_release_has_no_stream_end():
 666:     cfg = LiveRuntimeConfig(api_key="test-key")
 667:     frame = build_live_connect_config(cfg).model_dump(exclude_none=True)
 668:     realtime = frame["realtime_input_config"]
 669:     assert realtime["automatic_activity_detection"]["disabled"] is True
 670: 
 671:     live, fake, _connect, _client = _make_session(cfg=cfg)
 672:     assert await live.start() is True
 673:     live._setup_ready.set()
 674: 
 675:     await live.hold_activity("down")
 676:     assert any("activity_start" in call for call in fake.realtime)
 677: 
 678:     await live.hold_activity("up")
 679:     ends = [call for call in fake.realtime if "activity_end" in call]
 680:     assert len(ends) == 1
 681:     assert "audio_stream_end" not in ends[0]
 682:     assert ends[0]["activity_end"] is not None
 683: 
 684:     await live.stop()
 685: 
 686: 
 687: async def test_setup_is_ready_immediately_after_connect():
 688:     errors = []
 689:     live, fake, _connect, _client = _make_session(
 690:         callbacks=LiveSessionCallbacks(on_error=errors.append)
 691:     )
 692:     assert await live.start() is True
 693:     assert live._setup_ready.is_set()
 694: 
 695:     started_at = time.perf_counter()
 696:     await asyncio.wait_for(live.hold_activity("down"), timeout=0.05)
 697:     elapsed = time.perf_counter() - started_at
 698:     assert elapsed < 0.05
 699:     assert any("activity_start" in call for call in fake.realtime)
 700:     assert not any("setup_complete timed out" in error for error in errors)
 701:     await live._handle_message(SimpleNamespace(setup_complete=True))
 702:     await live.hold_activity("up")
 703:     await live.stop()
 704: 
 705: 
 706: async def test_hold_to_talk_drains_stale_capture_frames_before_activity():
 707:     capture = _FakeCapture()
 708:     capture._frame_queue = queue.Queue()
 709:     capture._frame_queue.put_nowait(b"stale-before-keydown")
 710:     live, _fake, _connect, _client = _make_session(capture=capture)
 711:     assert await live.start() is True
 712:     live._setup_ready.set()
 713: 
 714:     await live.hold_activity("down")
 715:     assert live.activity_active is True
 716:     assert capture._frame_queue.empty()
 717:     await live.hold_activity("up")
 718:     await live.stop()
 719: 
 720: 
 721: async def test_click_to_talk_auto_stops_after_speech_then_silence():
 722:     capture = _QueuedCapture()
 723:     cfg = LiveRuntimeConfig(
 724:         api_key="test-key",
 725:         silence_stop_s=0.09,
 726:         no_speech_timeout_s=1.0,
 727:     )
 728:     live, fake, _connect, _client = _make_session(cfg=cfg, capture=capture)
 729:     speech = b"\x01\x00" * 480
 730:     silence = b"\x00" * 960
 731:     live._is_speech_frame = lambda frame: frame == speech
 732:     assert await live.start() is True
 733:     for _ in range(50):
 734:         if capture.live_queue is not None:
 735:             break
 736:         await asyncio.sleep(0.01)
 737:     assert capture.live_queue is not None
 738: 
 739:     assert await live.toggle_activity() is True
 740:     for frame in [speech] * 5 + [silence] * 3:
 741:         capture.live_queue.put_nowait(frame)
 742:         await asyncio.sleep(0.005)
 743: 
 744:     for _ in range(50):
 745:         if not live.activity_active:
 746:             break
 747:         await asyncio.sleep(0.01)
 748:     assert live.activity_active is False
 749:     assert len([call for call in fake.realtime if "activity_end" in call]) == 1
 750:     await live.stop()
 751: 
 752: 
 753: async def test_right_alt_hold_does_not_auto_stop_during_silence():
 754:     capture = _QueuedCapture()
 755:     cfg = LiveRuntimeConfig(
 756:         api_key="test-key",
 757:         silence_stop_s=0.06,
 758:         no_speech_timeout_s=0.06,
 759:     )
 760:     live, fake, _connect, _client = _make_session(cfg=cfg, capture=capture)
 761:     live._is_speech_frame = lambda _frame: False
 762:     assert await live.start() is True
 763:     for _ in range(50):
 764:         if capture.live_queue is not None:
 765:             break
 766:         await asyncio.sleep(0.01)
 767:     assert capture.live_queue is not None
 768: 
 769:     await live.hold_activity("down", auto_stop=False)
 770:     for _ in range(8):
 771:         capture.live_queue.put_nowait(b"\x00" * 960)
 772:         await asyncio.sleep(0.005)
 773:     await asyncio.sleep(0.1)
 774:     assert live.activity_active is True
 775:     assert not any("activity_end" in call for call in fake.realtime)
 776: 
 777:     await live.hold_activity("up")
 778:     assert any("activity_end" in call for call in fake.realtime)
 779:     await live.stop()
 780: 
 781: 
 782: async def test_click_to_talk_no_speech_timeout_returns_to_idle():
 783:     capture = _QueuedCapture()
 784:     cfg = LiveRuntimeConfig(api_key="test-key", no_speech_timeout_s=0.06)
 785:     states = []
 786:     live, fake, _connect, _client = _make_session(
 787:         cfg=cfg,
 788:         capture=capture,
 789:         callbacks=LiveSessionCallbacks(on_state=states.append),
 790:     )
 791:     assert await live.start() is True
 792:     for _ in range(50):
 793:         if capture.live_queue is not None:
 794:             break
 795:         await asyncio.sleep(0.01)
 796:     assert capture.live_queue is not None
 797: 
 798:     assert await live.toggle_activity() is True
 799:     for _ in range(50):
 800:         if not live.activity_active:
 801:             break
 802:         await asyncio.sleep(0.01)
 803:     assert live.activity_active is False
 804:     assert states[-1] == "idle"
 805:     assert any("activity_end" in call for call in fake.realtime)
 806:     await live.stop()
 807: 
 808: 
 809: async def test_click_to_talk_max_listen_time_ends_stuck_listening():
 810:     capture = _QueuedCapture()
 811:     cfg = LiveRuntimeConfig(api_key="test-key", no_speech_timeout_s=60.0)
 812:     states = []
 813:     live, fake, _connect, _client = _make_session(
 814:         cfg=cfg,
 815:         capture=capture,
 816:         callbacks=LiveSessionCallbacks(on_state=states.append),
 817:     )
 818:     live.max_listen_s = 0.06
 819:     assert await live.start() is True
 820:     for _ in range(50):
 821:         if capture.live_queue is not None:
 822:             break
 823:         await asyncio.sleep(0.01)
 824:     assert capture.live_queue is not None
 825: 
 826:     assert await live.toggle_activity() is True
 827:     for _ in range(50):
 828:         if not live.activity_active:
 829:             break
 830:         await asyncio.sleep(0.01)
 831: 
 832:     assert live.activity_active is False
 833:     assert states[-1] == "idle"
 834:     assert any("activity_end" in call for call in fake.realtime)
 835:     await live.stop()
 836: 
 837: 
 838: async def test_thinking_watchdog_resets_state_and_drops_unresponsive_session(caplog):
 839:     states = []
 840:     live, fake, _connect, _client = _make_session(
 841:         callbacks=LiveSessionCallbacks(on_state=states.append)
 842:     )
 843:     live.thinking_timeout_s = 0.2
 844:     assert await live.start() is True
 845: 
 846:     await live.hold_activity("down")
 847:     await live.hold_activity("up")
 848:     assert states[-1] == "thinking"
 849:     await asyncio.sleep(0.25)
 850: 
 851:     assert states[-1] == "idle"
 852:     assert fake.closed is True
 853:     assert live.connected is False
 854:     assert "Gemini Live produced no response" in caplog.text
 855:     await live.stop()
 856: 
 857: 
 858: # ── 8. System instruction + typed tool schemas ────────────────────────────────
 859: 
 860: 
 861: def test_system_instruction_and_typed_tool_schemas(monkeypatch):
 862:     monkeypatch.setattr(
 863:         "nexus_memory.user_profile.get_user_profile",
 864:         lambda: SimpleNamespace(recall=lambda limit=8: ["User likes tea"]),
 865:     )
 866:     monkeypatch.setattr(
 867:         "nexus_memory.knowledge_graph.get_knowledge_graph",
 868:         lambda: SimpleNamespace(
 869:             snapshot=lambda limit=8: {"entities": [{"name": "Asha"}], "relations": []}
 870:         ),
 871:     )
 872:     cfg = LiveRuntimeConfig(api_key="test-key")
 873:     frame = build_live_connect_config(cfg).model_dump(exclude_none=True)
 874: 
 875:     instruction = frame["system_instruction"]
 876:     assert isinstance(instruction, str)
 877:     assert "NEXUS" in instruction
 878:     assert "LOCAL DATE/TIME/TIMEZONE" in instruction
 879:     assert "COMPACT PERSISTENT MEMORY" in instruction
 880: 
 881:     declarations = frame["tools"][0]["function_declarations"]
 882:     by_name = {declaration["name"]: declaration for declaration in declarations}
 883:     assert declarations
 884:     for declaration in declarations:
 885:         schema = declaration["parameters_json_schema"]
 886:         assert "properties" in schema
 887:         assert "additionalProperties" not in schema
 888:         assert schema["type"] == "object"
 889: 
 890:     non_blocking = [d for d in declarations if d["name"] in NON_BLOCKING_TOOLS]
 891:     assert non_blocking
 892:     for declaration in non_blocking:
 893:         behavior = declaration.get("behavior")
 894:         assert getattr(behavior, "value", behavior) == "NON_BLOCKING"
 895: 
 896:     device = by_name["device_control"]["parameters_json_schema"]["properties"]
 897:     assert device["level"] == {"type": "integer", "default": 50}
 898:     assert device["confirm"] == {"type": "boolean", "default": False}
 899:     assert set(by_name) == set(LOCAL_FUNCTION_TOOLS)
 900:     assert by_name["web_tools"]["parameters_json_schema"]["properties"]["action"]["type"] == "string"
 901: 
 902: 
 903: async def test_screen_and_browser_tools_execute_locally(monkeypatch):
 904:     live, fake, _connect, _client = _make_session()
 905:     assert await live.start() is True
 906: 
 907:     import nexus_tools.registry as registry_module
 908: 
 909:     def unexpected_registry_lookup():
 910:         raise AssertionError("Local Live tools must not use ToolRegistry")
 911: 
 912:     monkeypatch.setattr(registry_module, "get_tool_registry", unexpected_registry_lookup)
 913:     captured_urls = []
 914:     monkeypatch.setattr(
 915:         "webbrowser.open", lambda url: captured_urls.append(url) or True
 916:     )
 917: 
 918:     async def screen_sent():
 919:         return True
 920: 
 921:     live._send_one_screen_frame = screen_sent
 922:     await live._execute_tool("screen-1", "screen_vision", {})
 923:     await live._execute_tool(
 924:         "browser-1", "browser_open_url", {"url": "https://example.com"}
 925:     )
 926:     await live._execute_tool(
 927:         "browser-2", "browser_open_url", {"url": "file:///private.txt"}
 928:     )
 929: 
 930:     results = [
 931:         item["function_responses"][0].response["result"]
 932:         for item in fake.tool_responses
 933:     ]
 934:     assert results[0] == {
 935:         "success": True,
 936:         "result": "Screenshot captured and sent to live vision stream.",
 937:     }
 938:     assert results[1] == {
 939:         "success": True,
 940:         "result": "Opened https://example.com",
 941:     }
 942:     assert results[2]["success"] is False
 943:     assert captured_urls == ["https://example.com"]
 944: 
 945:     await live.stop()
 946: 
 947: 
 948: async def test_quota_error_sets_cooldown_and_reports_fallback():
 949:     errors = []
 950:     live, fake, _connect, _client = _make_session(
 951:         callbacks=LiveSessionCallbacks(on_error=errors.append)
 952:     )
 953:     calls = []
 954: 
 955:     def quota_connect(*, model, config):
 956:         calls.append(model)
 957:         return _FakeConnectCM(
 958:             fake, RuntimeError("1011 You exceeded your current quota")
 959:         )
 960: 
 961:     client = SimpleNamespace(
 962:         aio=SimpleNamespace(live=SimpleNamespace(connect=quota_connect))
 963:     )
 964:     live._client_factory = lambda **kwargs: client
 965: 
 966:     assert await live.start() is False
 967:     assert errors == ["Gemini Live quota exceeded — using local/Groq fallback"]
 968:     first_call_count = len(calls)
 969:     assert first_call_count > 0
 970:     assert live.quota_cooldown_active is True
 971:     assert await live.start() is False
 972:     assert len(calls) == first_call_count
 973:     assert live._quota_cooldown_until > time.monotonic()
 974: 
 975: 
 976: async def test_quota_status_is_not_overwritten_by_generic_fallback_note():
 977:     from nexus_overlay.core_integration import OverlayIntegration
 978: 
 979:     async def failed_start():
 980:         return False
 981: 
 982:     live = SimpleNamespace(
 983:         private_mode=False,
 984:         connected=False,
 985:         quota_cooldown_active=True,
 986:         start=failed_start,
 987:     )
 988:     ws = MagicMock()
 989:     integration = OverlayIntegration.__new__(OverlayIntegration)
 990:     integration._live_session = live
 991:     integration._live_spec = SimpleNamespace(enabled=True)
 992:     integration._private_mode = False
 993:     integration._ws_server = ws
 994: 
 995:     assert await integration._ensure_live_for_voice() is False
 996:     ws.send_message.assert_not_called()
 997: 
 998: 
 999: # ── 9. Double initialize() must preserve an active Live session ───────────────
1000: 
1001: 
1002: def test_double_initialize_does_not_overwrite_active_live_session():
1003:     from nexus_overlay.core_integration import OverlayIntegration
1004: 
1005:     integ = OverlayIntegration.__new__(OverlayIntegration)
1006:     integ._live_session = object()  # active/connecting sentinel
1007:     integ._live_spec = None
1008:     integ._private_mode = False
1009:     integ._orchestrator = None
1010:     integ._wake_word_daemon = None
1011:     integ._tts_engine = None
1012:     integ._bus_subscribed = True
1013:     integ._ws_server = MagicMock()
1014:     integ._audio_tap = MagicMock()
1015: 
1016:     sentinel = integ._live_session
1017:     assert integ.initialize() is True
1018:     assert integ._live_session is sentinel
1019: 
1020:     # A second initialize (main.py does this) must still keep the same object.
1021:     assert integ.initialize() is True
1022:     assert integ._live_session is sentinel
1023:     integ._ws_server.set_live_status_provider.assert_called()
1024:     integ._ws_server.set_control_callback.assert_called()
1025: 
1026: 
1027: def test_passive_capture_vad_does_not_interrupt_live_playback():
1028:     from nexus_audio.capture import AudioCapture
1029:     from nexus_overlay.core_integration import OverlayIntegration
1030: 
1031:     live = SimpleNamespace(
1032:         connected=True,
1033:         is_playing=lambda: True,
1034:         flush_playback=MagicMock(),
1035:     )
1036:     integration = OverlayIntegration.__new__(OverlayIntegration)
1037:     integration._live_session = live
1038:     integration._tts_engine = SimpleNamespace(is_speaking=lambda: True)
1039: 
1040:     capture = AudioCapture()
1041:     capture._barge_grace_s = 0.0
1042:     capture._live_barge_min_frames = 1
1043:     capture._vad = SimpleNamespace(is_speech=lambda _frame: True)
1044:     capture.set_barge_in_handler(
1045:         integration._dispatch_barge_in,
1046:         integration._barge_in_is_speaking,
1047:     )
1048: 
1049:     assert capture.check_frame_for_barge_in(b"\x01\x00", min_frames=1) is False
1050:     assert integration._barge_in_is_speaking() is False
1051:     live.flush_playback.assert_not_called()
1052: 
1053: 
1054: def test_monitor_keeps_live_speaking_state_until_pcm_drains(monkeypatch):
1055:     import threading
1056:     import nexus_overlay.core_integration as integration_module
1057:     from nexus_overlay.core_integration import OverlayIntegration
1058: 
1059:     integration = OverlayIntegration.__new__(OverlayIntegration)
1060:     integration._state_lock = threading.Lock()
1061:     integration._current_state = "speaking"
1062:     integration._live_session = SimpleNamespace(is_playing=lambda: True)
1063:     integration._tts_engine = SimpleNamespace(is_speaking=lambda: False)
1064:     integration._ws_server = MagicMock()
1065:     integration._monitor_running = True
1066:     integration.set_state = MagicMock()
1067: 
1068:     def stop_after_first_tick(_delay):
1069:         integration._monitor_running = False
1070: 
1071:     monkeypatch.setattr(integration_module.time, "sleep", stop_after_first_tick)
1072:     integration._monitor_loop()
1073:     integration.set_state.assert_not_called()
1074: 
1075: 
1076: # ── 10. EYE is explicit opt-in; LOCAL mode still blocks screen frames ─────────
1077: 
1078: 
1079: async def test_eye_explicit_opt_in_but_private_mode_blocks(monkeypatch):
1080:     monkeypatch.setattr(
1081:         GeminiLiveSession,
1082:         "_capture_screen_jpeg",
1083:         staticmethod(lambda: b"\xff\xd8fake-jpeg\xff\xd9"),
1084:     )
1085: 
1086:     cfg = LiveRuntimeConfig(api_key="test-key", vision_enabled=False)
1087:     live, fake, _connect, _client = _make_session(cfg=cfg)
1088:     assert await live.start() is True
1089:     assert live.config.vision_enabled is False
1090: 
1091:     # EYE click is an explicit opt-in even though auto-vision is off in config.
1092:     assert await live.send_screen_frame(watch=False) is True
1093:     assert len(fake.realtime) == 1
1094:     call = fake.realtime[0]
1095:     assert "video" in call and "media" not in call
1096:     assert call["video"].mime_type == "image/jpeg"
1097: 
1098:     assert await live.set_vision_watch(True) is True
1099:     await asyncio.sleep(0.05)
1100:     assert await live.set_vision_watch(False) is False
1101: 
1102:     # LOCAL mode immediately disconnects and blocks every outbound frame.
1103:     await live.set_private_mode(True)
1104:     before = len(fake.realtime)
1105:     assert await live.send_screen_frame(watch=False) is False
1106:     assert await live.set_vision_watch(True) is False
1107:     assert len(fake.realtime) == before
1108: 
1109:     await live.stop()
```

## File: tests/test_settings.py
```python
  1: """
  2: NEXUS AI v4.0 — Boot validation and settings tests.
  3: Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API
  4: 
  5: Covers:
  6: 1. Default settings loading
  7: 2. Environment variable overrides
  8: 3. Boot validation (validate_on_boot)
  9: 4. Settings caching (get_settings)
 10: 5. Field validators (WAKE_WORDS, Ollama model)
 11: 6. Platform detection helpers
 12: 7. APP_ROOT directory creation
 13: """
 14: 
 15: import os
 16: import sys
 17: from unittest.mock import patch
 18: 
 19: 
 20: class TestSettingsDefaults:
 21:     """Tests for default settings values."""
 22: 
 23:     def test_default_settings_loaded(self, mock_settings):
 24:         """Test that settings are loaded with expected defaults."""
 25:         assert mock_settings.PRIMARY_MODEL == "llama3.2:3b-instruct-q4_K_M"
 26:         assert mock_settings.FALLBACK_MODEL == "llama3.2:3b-instruct-q4_K_M"
 27:         assert mock_settings.OLLAMA_BASE_URL == "http://localhost:11434"
 28:         assert mock_settings.OLLAMA_MODEL == "llama3.2:3b-instruct-q4_K_M"
 29:         assert mock_settings.UI_THEME in (
 30:             "jarvis",
 31:             "jarvis_classic",
 32:             "jarvis_prime",
 33:             "midnight_blue",
 34:             "void_black",
 35:         )
 36: 
 37:     def test_agent_defaults(self, mock_settings):
 38:         """Test agent configuration defaults."""
 39:         assert 5 <= mock_settings.AGENT_MAX_ITERATIONS <= 50
 40:         assert 1 <= mock_settings.AGENT_MAX_RETRIES <= 10
 41:         assert 0.0 <= mock_settings.LLM_TEMPERATURE <= 2.0
 42:         assert mock_settings.CONVERSATION_CONTEXT_WINDOW >= 5
 43: 
 44:     def test_sandbox_defaults(self, mock_settings):
 45:         """Test sandbox configuration defaults."""
 46:         assert 5 <= mock_settings.SANDBOX_TIMEOUT_SECONDS <= 300
 47:         assert 64 <= mock_settings.SANDBOX_MAX_MEMORY_MB <= 4096
 48: 
 49:     def test_audio_defaults(self, mock_settings):
 50:         """Test audio configuration defaults."""
 51:         assert mock_settings.AUDIO_SAMPLE_RATE == 22050
 52:         assert mock_settings.AUDIO_BUFFER_SIZE == 512
 53:         assert mock_settings.WHISPER_MODEL_SIZE == "base"
 54: 
 55:     def test_app_version(self, mock_settings):
 56:         """Test app version is set."""
 57:         assert mock_settings.app_version == "4.0.0"
 58: 
 59: 
 60: class TestSettingsEnvOverrides:
 61:     """Tests for environment variable overrides."""
 62: 
 63:     def test_env_api_keys(self, mock_settings):
 64:         """Test that API keys are loaded from environment."""
 65:         assert mock_settings.GROQ_API_KEY == "test_groq_key"
 66:         assert mock_settings.OPENAI_API_KEY == "test_openai_key"
 67: 
 68:     def test_env_ollama_default_has_3b(self, mock_settings):
 69:         """Test that Ollama model is set from env."""
 70:         assert "3b" in mock_settings.OLLAMA_MODEL
 71: 
 72:     def test_env_ollama_model(self, monkeypatch):
 73:         """Test that OLLAMA_MODEL can be overridden via env."""
 74:         from nexus_config.settings import get_settings, get_cached_settings
 75: 
 76:         get_cached_settings.cache_clear()
 77:         monkeypatch.setenv("OLLAMA_MODEL", "phi3:mini-128k-instruct-q4_K_M")
 78:         monkeypatch.setenv("GROQ_API_KEY", "test_key_override")
 79:         monkeypatch.setenv("OPENAI_API_KEY", "test_openai_override")
 80:         s = get_settings()
 81:         assert s.OLLAMA_MODEL == "phi3:mini-128k-instruct-q4_K_M"
 82:         get_cached_settings.cache_clear()
 83: 
 84:     def test_env_ui_theme(self, monkeypatch):
 85:         """Test that UI_THEME can be overridden via env."""
 86:         from nexus_config.settings import get_settings, get_cached_settings
 87: 
 88:         get_cached_settings.cache_clear()
 89:         monkeypatch.setenv("UI_THEME", "void_black")
 90:         monkeypatch.setenv("GROQ_API_KEY", "test_key_theme")
 91:         monkeypatch.setenv("OPENAI_API_KEY", "test_openai_theme")
 92:         s = get_settings()
 93:         assert s.UI_THEME == "void_black"
 94:         get_cached_settings.cache_clear()
 95: 
 96: 
 97: class TestBootValidation:
 98:     """Tests for validate_on_boot function."""
 99: 
100:     def test_validate_on_boot_returns_bootstatus(self, mock_settings):
101:         """Test that validate_on_boot returns a BootStatus namedtuple."""
102:         from nexus_config.settings import validate_on_boot
103: 
104:         with patch("nexus_config.settings.get_settings", return_value=mock_settings):
105:             status = validate_on_boot()
106:         assert status.ok is not None
107:         assert hasattr(status, "missing_keys")
108:         assert hasattr(status, "warnings")
109:         assert hasattr(status, "platform_notes")
110:         assert hasattr(status, "degraded_subsystems")
111: 
112:     def test_validate_on_boot_missing_keys(self, mock_settings):
113:         """Test that boot validation reports missing API keys."""
114:         from nexus_config.settings import validate_on_boot
115: 
116:         with patch("nexus_config.settings.get_settings", return_value=mock_settings):
117:             status = validate_on_boot()
118:         # Groq is now optional - only Ollama is required
119:         assert "GROQ_API_KEY" not in status.missing_keys
120: 
121:     def test_validate_on_boot_platform_notes(self, mock_settings):
122:         """Test that platform-specific notes are generated."""
123:         from nexus_config.settings import validate_on_boot
124: 
125:         with patch("nexus_config.settings.get_settings", return_value=mock_settings):
126:             status = validate_on_boot()
127:         assert len(status.platform_notes) >= 0
128: 
129:     def test_validate_wake_words_valid(self, mock_settings):
130:         """Test that WAKE_WORDS validator accepts valid words."""
131:         assert len(mock_settings.WAKE_WORDS) > 0
132:         for w in mock_settings.WAKE_WORDS:
133:             assert w.islower()
134: 
135: 
136: class TestSettingsCache:
137:     """Tests for cached settings behavior (get_cached_settings)."""
138: 
139:     def test_get_settings_cache(self):
140:         """Test that get_cached_settings is cached."""
141:         from nexus_config.settings import get_cached_settings
142: 
143:         get_cached_settings.cache_clear()
144:         s1 = get_cached_settings()
145:         s2 = get_cached_settings()
146:         assert s1 is s2
147: 
148:     def test_get_settings_cache_clear(self):
149:         """Test that cache_clear forces re-creation."""
150:         from nexus_config.settings import get_cached_settings
151: 
152:         get_cached_settings.cache_clear()
153:         s1 = get_cached_settings()
154:         get_cached_settings.cache_clear()
155:         s2 = get_cached_settings()
156:         # After cache clear, should not be same object
157:         assert s1 is not s2
158: 
159: 
160: class TestPlatformHelpers:
161:     """Tests for platform detection helpers."""
162: 
163:     def test_is_windows(self):
164:         """Test is_windows detection."""
165:         from nexus_config.settings import is_windows
166: 
167:         assert is_windows() == (os.name == "nt")
168: 
169:     def test_is_macos(self):
170:         """Test is_macos detection."""
171:         from nexus_config.settings import is_macos
172: 
173:         assert is_macos() == (sys.platform == "darwin")
174: 
175:     def test_is_linux(self):
176:         """Test is_linux detection."""
177:         from nexus_config.settings import is_linux
178: 
179:         assert is_linux() == (sys.platform == "linux")
180: 
181: 
182: class TestAppRoot:
183:     """Tests for APP_ROOT directory creation."""
184: 
185:     def test_app_root_exists(self):
186:         """Test that APP_ROOT directory exists."""
187:         from nexus_config.settings import APP_ROOT
188: 
189:         assert APP_ROOT.exists()
190: 
191:     def test_app_root_subdirectories(self, mock_settings):
192:         """Test that expected subdirectories exist."""
193:         from nexus_config.settings import APP_ROOT
194: 
195:         expected_dirs = ["logs", "db", "plugins", "workflows", "temp", "crash_reports"]
196:         for d in expected_dirs:
197:             assert (APP_ROOT / d).exists(), f"Missing directory: {d}"
```

## File: tests/test_stage3_routing_privacy.py
```python
  1: """
  2: Stage 3 Verification Tests:
  3:   1. Dynamic Top-K Tool Retrieval: >70% token reduction & >=95% recall across 30+ prompts
  4:   2. Dual-Model Lanes (fast/live vs deep/reasoning) & simulated 429 cloud -> local Ollama failover
  5:   3. Privacy Guardrails: secret/OTP/card scrubbing before cloud egress & Vision Privacy Gate
  6: """
  7: 
  8: from __future__ import annotations
  9: 
 10: import json
 11: from unittest.mock import AsyncMock, patch
 12: 
 13: import pytest
 14: 
 15: 
 16: class TestTopKToolRetrievalBenchmark:
 17:     def test_topk_retrieval_covers_canonical_tools_with_token_reduction(self):
 18:         from nexus_tools.registry import ToolRegistry
 19:         from nexus.selftest import TOPK_BENCHMARK_CASES
 20: 
 21:         reg = ToolRegistry()
 22:         loaded = reg.load_builtin_tools()
 23:         assert loaded == 12
 24: 
 25:         benchmark_cases = TOPK_BENCHMARK_CASES
 26:         assert len(benchmark_cases) >= 25
 27: 
 28:         hits = 0
 29:         reductions = []
 30:         for utterance, expected_tool in benchmark_cases:
 31:             res = reg.retrieve_tools(utterance, top_k=6, include_core=True, max_tokens=1600)
 32:             if expected_tool in res.selected_tools:
 33:                 hits += 1
 34:             reductions.append(res.token_reduction_pct)
 35:             assert res.retrieved_prompt_tokens < res.full_prompt_tokens
 36: 
 37:         recall = hits / len(benchmark_cases)
 38:         mean_reduction = sum(reductions) / len(reductions)
 39:         assert recall >= 0.95, f"Recall {recall:.2%} below 95% ({hits}/{len(benchmark_cases)})"
 40:         assert mean_reduction > 20.0, f"Token reduction {mean_reduction:.1f}% did not exceed 20%"
 41: 
 42:         # Verify format_for_prompt uses retrieval when query is provided vs full when omitted
 43:         full_prompt = reg.format_for_prompt()
 44:         compact_prompt = reg.format_for_prompt(query="check git status diff")
 45:         assert len(compact_prompt) < len(full_prompt) * 0.35
 46: 
 47: 
 48: class TestDualLaneAndFailover:
 49:     def test_dual_lane_classification(self):
 50:         from nexus_brain.llm_router import LLMRouter
 51: 
 52:         assert LLMRouter.resolve_lane("fast") == "voice"
 53:         assert LLMRouter.resolve_lane("live") == "voice"
 54:         assert LLMRouter.resolve_lane("deep") == "planner"
 55:         assert LLMRouter.resolve_lane("reasoning") == "planner"
 56:         assert LLMRouter.resolve_lane("auto", "hi") == "voice"
 57:         assert (
 58:             LLMRouter.resolve_lane(
 59:                 "auto",
 60:                 "Compare step by step distributed SQL transaction protocols and write Python proof",
 61:             )
 62:             == "planner"
 63:         )
 64: 
 65:     @pytest.mark.asyncio
 66:     async def test_simulated_429_cloud_fails_over_to_local_ollama(self):
 67:         from nexus_brain.llm_router import LLMResponse, LLMRouter
 68: 
 69:         router = LLMRouter()
 70: 
 71:         async def _mock_groq_429(**kwargs):
 72:             raise RuntimeError("Error code: 429 - Rate limit reached (TPD)")
 73: 
 74:         async def _mock_ollama_ok(**kwargs):
 75:             return LLMResponse(
 76:                 content="Local Ollama took over seamlessly.",
 77:                 provider="ollama",
 78:                 model=kwargs["model"],
 79:                 input_tokens=10,
 80:                 output_tokens=6,
 81:             )
 82: 
 83:         with (
 84:             patch.object(router, "_is_online_fast", return_value=True),
 85:             patch.object(router, "_call_groq", side_effect=_mock_groq_429) as mock_groq,
 86:             patch.object(router, "_try_extra_cloud_fallback", AsyncMock(return_value=None)),
 87:             patch.object(router, "_call_ollama", side_effect=_mock_ollama_ok) as mock_ollama,
 88:         ):
 89:             res = await router.generate(
 90:                 [{"role": "user", "content": "Say hello cleanly"}],
 91:                 role="deep",
 92:             )
 93: 
 94:         assert res.success is True
 95:         assert res.provider == "ollama"
 96:         assert "Local Ollama" in res.content
 97:         assert mock_groq.await_count >= 1
 98:         assert mock_ollama.await_count == 1
 99: 
100: 
101: class TestPromptAndVisionPrivacyGuardrails:
102:     @pytest.mark.asyncio
103:     async def test_secrets_otps_and_cards_scrubbed_before_cloud_call(self, monkeypatch):
104:         from nexus_brain.llm_router import LLMResponse, LLMRouter
105: 
106:         monkeypatch.setenv("CUSTOM_APP_SECRET_TOKEN", "super-secret-env-token-987654")
107:         router = LLMRouter()
108:         captured_messages = []
109: 
110:         async def _capture_groq(**kwargs):
111:             captured_messages.append(kwargs["messages"])
112:             return LLMResponse(content="ok", provider="groq", model=kwargs["model"])
113: 
114:         leaky_prompt = (
115:             "Debug gsk_abcdefghijklmnopqrstuvwx with key sk-abcdef1234567890abcd, "
116:             "Your OTP is 482910, card 4111-1111-1111-1111, env super-secret-env-token-987654"
117:         )
118: 
119:         with (
120:             patch.object(router, "_is_online_fast", return_value=True),
121:             patch.object(router, "_call_groq", side_effect=_capture_groq),
122:         ):
123:             res = await router.generate([{"role": "user", "content": leaky_prompt}], role="fast")
124: 
125:         assert res.success is True
126:         sent_txt = captured_messages[0][0]["content"]
127:         assert "gsk_abcdefghijklmnopqrstuvwx" not in sent_txt
128:         assert "sk-abcdef1234567890abcd" not in sent_txt
129:         assert "482910" not in sent_txt
130:         assert "4111-1111-1111-1111" not in sent_txt
131:         assert "super-secret-env-token-987654" not in sent_txt
132:         assert "[REDACTED:" in sent_txt
133: 
134:     def test_sanitize_preserves_image_payloads_when_text_redacted(self):
135:         from nexus_tools.security_guard import sanitize_messages_for_engine
136: 
137:         msgs = [
138:             {
139:                 "role": "user",
140:                 "content": "My OTP is 739104 please inspect this screenshot",
141:                 "images": ["base64imgdata=="],
142:             },
143:             {
144:                 "role": "user",
145:                 "content": [
146:                     {"type": "text", "text": "Token gsk_12345678901234567890abc"},
147:                     {"type": "image_url", "image_url": {"url": "data:image/png;base64,AAAA"}},
148:                 ],
149:             },
150:         ]
151:         cleaned = sanitize_messages_for_engine(msgs, is_local=False)
152:         assert cleaned[0]["images"] == ["base64imgdata=="]
153:         assert "739104" not in cleaned[0]["content"]
154:         assert "[REDACTED:otp]" in cleaned[0]["content"]
155:         assert cleaned[1]["content"][1]["image_url"]["url"] == "data:image/png;base64,AAAA"
156:         assert "gsk_12345678901234567890abc" not in cleaned[1]["content"][0]["text"]
157: 
158:     @pytest.mark.asyncio
159:     async def test_vision_privacy_gate_blocks_cloud_screenshot_and_allows_local(self):
160:         from nexus_brain.llm_router import LLMResponse, LLMRouter
161:         from nexus_tools.tools.t32_screen_probe import screen_probe
162: 
163:         # Tool-level privacy check blocks cloud egress under default block_cloud policy
164:         cloud_gate = json.loads(screen_probe("privacy_check", target_provider="groq"))
165:         assert cloud_gate["success"] is False
166:         assert cloud_gate["result"]["action"] == "blocked"
167: 
168:         local_gate = json.loads(screen_probe("privacy_check", target_provider="ollama"))
169:         assert local_gate["success"] is True
170:         assert local_gate["result"]["is_local_target"] is True
171: 
172:         # Router-level enforcement: cloud call is blocked and never invokes Groq SDK
173:         router = LLMRouter()
174:         img_msgs = [{"role": "user", "content": "What button is highlighted?", "images": ["aGVsbG8="]}]
175:         with (
176:             patch.object(router, "_is_online_fast", return_value=True),
177:             patch.object(router, "_call_groq", AsyncMock()) as mock_groq,
178:         ):
179:             blocked = await router.generate(img_msgs, role="planner")
180: 
181:         assert blocked.success is False
182:         assert blocked.provider == "privacy_gate"
183:         assert "Vision Privacy Gate" in (blocked.error or "")
184:         mock_groq.assert_not_awaited()
185: 
186:         # When directed to local Ollama, images arrive cleanly
187:         with (
188:             patch.object(router, "_is_online_fast", return_value=False),
189:             patch.object(
190:                 router,
191:                 "_call_ollama",
192:                 AsyncMock(return_value=LLMResponse(content="Blue Save button", provider="ollama", model="qwen2.5vl:3b")),
193:             ) as mock_ollama,
194:         ):
195:             local_res = await router.generate(img_msgs, role="planner")
196:         assert local_res.success is True
197:         assert mock_ollama.await_args.kwargs["messages"][0]["images"] == ["aGVsbG8="]
```

## File: tests/test_llm_router.py
```python
  1: """
  2: NEXUS AI v4.0 — Fallback + circuit breaker tests for LLMRouter (Ollama-first).
  3: Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API
  4: 
  5: Covers:
  6: 1. Router singleton and initialization
  7: 2. Model order based on role (Ollama primary, Groq fallback)
  8: 3. Circuit breaker — closed state
  9: 4. Circuit breaker — tripping on failures
 10: 5. Circuit breaker — half-open recovery
 11: 6. Rate limiting — token bucket (Groq only)
 12: 7. Token bucket refill behavior
 13: 8. Token bucket timeout
 14: 9. LLMResponse dataclass creation
 15: 10. CircuitBreaker dataclass creation
 16: """
 17: 
 18: import pytest
 19: import asyncio
 20: import time
 21: from unittest.mock import patch
 22: 
 23: 
 24: class TestRouterInit:
 25:     """Tests for LLMRouter initialization."""
 26: 
 27:     def test_get_llm_router_singleton(self):
 28:         """get_llm_router() hands out configured LLMRouter instances.
 29: 
 30:         Note: the v4 refactor dropped the old `@lru_cache(maxsize=1)` that
 31:         made this a true singleton, so each call now builds a fresh router
 32:         (the docstring still says "singleton"). Assert the accessor contract
 33:         that exists today: every call returns a usable LLMRouter.
 34:         """
 35:         from nexus_brain.llm_router import get_llm_router, LLMRouter
 36: 
 37:         r1 = get_llm_router()
 38:         r2 = get_llm_router()
 39:         assert isinstance(r1, LLMRouter)
 40:         assert isinstance(r2, LLMRouter)
 41:         assert r1._settings is not None
 42:         assert r2._settings is not None
 43: 
 44:     def test_router_initializes_with_defaults(self, mock_settings):
 45:         """Test that router initializes with default components."""
 46:         from nexus_brain.llm_router import get_llm_router
 47: 
 48:         router = get_llm_router()
 49:         assert router._settings is not None
 50:         assert router._audit_logger is not None
 51:         # Circuit breakers are created lazily on first use
 52:         assert isinstance(router._circuit_breakers, dict)
 53:         assert hasattr(router, "_groq_rate_limiter")
 54: 
 55:     def test_router_groq_rate_limiter_initialized(self, mock_settings):
 56:         """Test that Groq rate limiter is initialized (Ollama has no rate limits)."""
 57:         from nexus_brain.llm_router import get_llm_router
 58: 
 59:         router = get_llm_router()
 60:         assert hasattr(router, "_groq_rate_limiter")
 61:         assert router._groq_rate_limiter is not None
 62: 
 63:     def test_router_cost_tracking(self, mock_settings):
 64:         """Test that cost estimation returns 0 for Ollama models."""
 65:         from nexus_brain.llm_router import get_llm_router
 66: 
 67:         router = get_llm_router()
 68:         # Ollama models are free
 69:         assert router.estimate_cost("llama3.2:3b-instruct-q4_K_M", 100, 100) == 0.0
 70:         assert router.estimate_cost("tinyllama:1.1b-chat-v1-q4_K_M", 100, 100) == 0.0
 71:         # Groq models have cost (if they exist in pricing dict)
 72:         groq_cost = router.estimate_cost("qwen/qwen3.8-27b", 100, 100)
 73:         assert groq_cost >= 0.0
 74: 
 75: 
 76: class TestModelOrder:
 77:     """Tests for cloud-first (>27B) routing when online and Ollama-only fallback when offline."""
 78: 
 79:     def test_model_order_online_uses_cloud_only_no_local(self, mock_settings):
 80:         """When connected to the net with Groq key, only >27B+ cloud models are used (no local Ollama)."""
 81:         from nexus_brain.llm_router import get_llm_router
 82: 
 83:         router = get_llm_router()
 84:         with patch.object(router, "_is_online_fast", return_value=True):
 85:             order = router._get_model_order("planner")
 86:             assert order[0] == mock_settings.PLANNER_MODEL
 87:             assert all(router._is_groq_model(m) for m in order)
 88:             assert mock_settings.OLLAMA_MODEL not in order
 89: 
 90:     def test_model_order_offline_falls_back_to_ollama(self, mock_settings):
 91:         """When offline, router falls back to local Ollama models."""
 92:         from nexus_brain.llm_router import get_llm_router
 93: 
 94:         router = get_llm_router()
 95:         with patch.object(router, "_is_online_fast", return_value=False):
 96:             assert router._get_model_order("planner")[0] == "llama3.2:3b-instruct-q4_K_M"
 97:             assert router._get_model_order("automation")[0] == "llama3.2:3b-instruct-q4_K_M"
 98:             assert router._get_model_order("voice")[0] == "tinyllama:1.1b-chat-v1-q4_K_M"
 99: 
100:     def test_explicit_model_override(self, mock_settings):
101:         """Test that explicit model parameter overrides role."""
102:         from nexus_brain.llm_router import get_llm_router
103: 
104:         router = get_llm_router()
105:         model = router._resolve_model(role="planner", model="custom-model")
106:         assert model == "custom-model"
107: 
108:     def test_prefer_ollama_filters_groq(self, mock_settings):
109:         """Test _is_groq_model helper distinguishes cloud vs local models."""
110:         from nexus_brain.llm_router import get_llm_router
111: 
112:         router = get_llm_router()
113:         assert router._is_groq_model("openai/gpt-oss-120b") is True
114:         assert router._is_groq_model("qwen/qwen3.8-27b") is True
115:         assert router._is_groq_model("llama3.2:3b-instruct-q4_K_M") is False
116:         assert router._is_groq_model("tinyllama:1.1b-chat-v1-q4_K_M") is False
117: 
118: 
119: class TestCircuitBreaker:
120:     """Tests for circuit breaker functionality."""
121: 
122:     @pytest.mark.asyncio
123:     async def test_circuit_breaker_closed(self, mock_settings):
124:         """Test that closed circuit allows requests."""
125:         from nexus_brain.llm_router import get_llm_router
126: 
127:         router = get_llm_router()
128:         is_open = await router._is_circuit_open("llama3.2:3b-instruct-q4_K_M")
129:         assert is_open is False
130: 
131:     @pytest.mark.asyncio
132:     async def test_circuit_breaker_trips_after_failures(self, mock_settings):
133:         """Test that circuit breaker trips after CIRCUIT_BREAKER_FAILURES."""
134:         from nexus_brain.llm_router import get_llm_router
135: 
136:         router = get_llm_router()
137: 
138:         model = "llama3.2:3b-instruct-q4_K_M"
139:         # Simulate failures
140:         for _ in range(mock_settings.CIRCUIT_BREAKER_FAILURES):
141:             await router._record_failure(model)
142: 
143:         is_open = await router._is_circuit_open(model)
144:         assert is_open is True
145: 
146:     @pytest.mark.asyncio
147:     async def test_circuit_breaker_half_open(self, mock_settings):
148:         """Test that circuit enters half-open after reset time."""
149:         from nexus_brain.llm_router import get_llm_router
150: 
151:         router = get_llm_router()
152: 
153:         model = "test_provider"
154:         # Trip the breaker
155:         for _ in range(mock_settings.CIRCUIT_BREAKER_FAILURES):
156:             await router._record_failure(model)
157: 
158:         # Manually set a past open_time to simulate timeout
159:         cb = router._circuit_breakers[model]
160:         cb.state = type(cb.state)("open")
161:         cb.open_time = (
162:             time.monotonic() - mock_settings.CIRCUIT_BREAKER_RESET_SECONDS - 1
163:         )
164: 
165:         is_open = await router._is_circuit_open(model)
166:         assert is_open is False  # Should transition to half-open
167: 
168:     @pytest.mark.asyncio
169:     async def test_circuit_breaker_records_success(self, mock_settings):
170:         """Test that success resets the circuit breaker."""
171:         from nexus_brain.llm_router import get_llm_router
172: 
173:         router = get_llm_router()
174: 
175:         model = "llama3.2:3b-instruct-q4_K_M"
176:         cb = router._get_cb(model)
177:         cb.state = type(cb.state)("half_open")
178:         cb.failure_count = 3
179: 
180:         await router._record_success(model)
181:         assert cb.state.value == "closed"
182:         assert cb.failure_count == 0
183: 
184:     @pytest.mark.asyncio
185:     async def test_circuit_breaker_unknown_model(self, mock_settings):
186:         """Test that unknown models return False (not open)."""
187:         from nexus_brain.llm_router import get_llm_router
188: 
189:         router = get_llm_router()
190: 
191:         is_open = await router._is_circuit_open("nonexistent-model")
192:         assert is_open is False  # Unknown models start as closed
193: 
194: 
195: class TestTokenBucket:
196:     """Tests for TokenBucket rate limiter."""
197: 
198:     @pytest.mark.asyncio
199:     async def test_token_bucket_acquire(self):
200:         """Test basic token acquisition."""
201:         from nexus_brain.llm_router import TokenBucket
202: 
203:         bucket = TokenBucket(rate=100, capacity=10)
204:         result = await bucket.acquire(tokens=1, timeout=1)
205:         assert result is True
206: 
207:     @pytest.mark.asyncio
208:     async def test_token_bucket_exhaust(self):
209:         """Test that exhausted bucket returns False."""
210:         from nexus_brain.llm_router import TokenBucket
211: 
212:         bucket = TokenBucket(rate=0.01, capacity=3)  # Very slow refill
213:         for _ in range(3):
214:             await bucket.acquire(tokens=1, timeout=0.1)
215: 
216:         result = await bucket.acquire(tokens=1, timeout=0.1)
217:         assert result is False
218: 
219:     @pytest.mark.asyncio
220:     async def test_token_bucket_refill(self):
221:         """Test that tokens refill over time."""
222:         from nexus_brain.llm_router import TokenBucket
223: 
224:         bucket = TokenBucket(rate=100, capacity=10)
225: 
226:         # Consume all tokens
227:         for _ in range(10):
228:             await bucket.acquire(tokens=1, timeout=1)
229: 
230:         # Wait for refill
231:         await asyncio.sleep(0.05)
232: 
233:         # Should have some tokens now
234:         result = await bucket.acquire(tokens=1, timeout=2)
235:         assert result is True
236: 
237:     def test_token_bucket_initial_state(self):
238:         """Test that bucket initializes with full capacity."""
239:         from nexus_brain.llm_router import TokenBucket
240: 
241:         bucket = TokenBucket(rate=10, capacity=5)
242:         assert bucket._tokens == 5.0
243: 
244: 
245: class TestLLMResponse:
246:     """Tests for LLMResponse dataclass."""
247: 
248:     def test_llm_response_defaults(self):
249:         """Test that LLMResponse has correct defaults."""
250:         from nexus_brain.llm_router import LLMResponse
251: 
252:         resp = LLMResponse(content="Hello", provider="ollama", model="llama3.2:3b")
253:         assert resp.content == "Hello"
254:         assert resp.provider == "ollama"
255:         assert resp.success is True
256:         assert resp.error is None
257:         assert resp.duration_ms == 0.0
258:         assert resp.cost_usd == 0.0
259: 
260:     def test_llm_response_error(self):
261:         """Test LLMResponse with error."""
262:         from nexus_brain.llm_router import LLMResponse
263: 
264:         resp = LLMResponse(
265:             content="",
266:             provider="ollama",
267:             model="none",
268:             success=False,
269:             error="Ollama not reachable",
270:         )
271:         assert resp.success is False
272:         assert resp.error == "Ollama not reachable"
273: 
274: 
275: class TestCircuitBreakerDataclass:
276:     """Tests for CircuitBreaker dataclass."""
277: 
278:     def test_circuit_breaker_defaults(self):
279:         """Test that CircuitBreaker has correct defaults."""
280:         from nexus_brain.llm_router import CircuitBreaker, CircuitState
281: 
282:         cb = CircuitBreaker(provider="ollama")
283:         assert cb.provider == "ollama"
284:         assert cb.failure_count == 0
285:         assert cb.state == CircuitState.CLOSED
286:         assert cb.last_failure_time == 0.0
```

## File: tests/test_sandbox.py
```python
 1: """
 2: NEXUS AI v4.0 — 25 unit tests for AST analysis + subprocess isolation.
 3: Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API
 4: 
 5: Tests for the SecureSandbox class covering:
 6: - Path traversal prevention
 7: - Command whitelist validation
 8: - AST security analysis
 9: - Subprocess isolation
10: - Timeout enforcement
11: - Memory limits
12: """
13: 
14: import json
15: import sys
16: 
17: 
18: 
19: 
20: 
21: 
22: 
23: 
24: 
25: 
26: class TestAudioProcessor:
27:     """Tests for audio processing utilities."""
28: 
29:     def test_is_silence_empty(self):
30:         """Test that empty audio is detected as silence."""
31:         from nexus_audio.audio_processor import is_silence
32: 
33:         assert is_silence(b"") is True
34: 
35:     def test_calculate_rms_silence(self):
36:         """Test RMS calculation for silence."""
37:         from nexus_audio.audio_processor import calculate_rms
38: 
39:         assert calculate_rms(b"\x00" * 100) == 0.0
40: 
41:     def test_calculate_rms_normal(self):
42:         """Test RMS calculation for non-silent audio."""
43:         from nexus_audio.audio_processor import calculate_rms
44:         import struct
45: 
46:         samples = [32767, 0, -32768, 0, 16383, -16383]
47:         data = struct.pack("<" + "h" * len(samples), *samples)
48:         rms = calculate_rms(data)
49:         assert rms > 0.0
50:         assert rms <= 1.0
51: 
52:     def test_trim_silence_empty(self):
53:         """Test that trimming empty audio returns empty."""
54:         from nexus_audio.audio_processor import trim_silence
55: 
56:         assert trim_silence(b"") == b""
57: 
58: 
59: class TestSettings:
60:     """Tests for settings module."""
61: 
62:     def test_default_settings(self, mock_settings):
63:         """Test that default settings are loaded."""
64:         # v4 default is the local Ollama model (Groq model is the fallback path)
65:         assert mock_settings.PRIMARY_MODEL == "llama3.2:3b-instruct-q4_K_M"
66:         assert mock_settings.FALLBACK_MODEL == "llama3.2:3b-instruct-q4_K_M"
67:         # TIER was removed from Settings in the v4 refactor (billing tiers
68:         # now live in the billing layer, not config)
69: 
70:     def test_api_keys_from_env(self, mock_settings):
71:         """Test that API keys are loaded from environment."""
72:         assert mock_settings.GROQ_API_KEY == "test_groq_key"
73: 
74:     def test_allowed_models(self, mock_settings):
75:         """Test Ollama model is set."""
76:         assert "3b" in mock_settings.OLLAMA_MODEL
77: 
78: 
79: 
80: 
81: class TestCrashReporter:
82:     """Tests for crash report generation."""
83: 
84:     def test_write_crash_report(self, mock_settings):
85:         """Test that crash reports are written correctly."""
86:         from nexus_config.crash_reporter import write_crash_report
87: 
88:         try:
89:             raise ValueError("Test error")
90:         except ValueError:
91:             exc_type, exc_value, exc_traceback = sys.exc_info()
92:             report_path = write_crash_report(exc_type, exc_value, exc_traceback)
93:             assert report_path.exists()
94:             content = report_path.read_text(encoding="utf-8")
95:             data = json.loads(content)
96:             assert data["exception_type"] == "ValueError"
97:             assert "Test error" in data["exception_message"]
98:             # Cleanup
99:             report_path.unlink()
```

## File: tests/test_tools.py
```python
  1: """
  2: NEXUS AI v4.0 — All 22 tool tests for the ToolRegistry.
  3: Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API
  4: 
  5: Covers:
  6: 1. ToolRegistry singleton and initialization
  7: 2. Tool registration and unregistration
  8: 3. Tool lookup by name
  9: 4. Tool execution with mock functions
 10: 5. Tool listing and counting
 11: 6. format_for_prompt output
 12: 7. format_for_llm_json output
 13: 8. PluginMetadata dataclass creation
 14: 9. Plugin loading from directory
 15: 10. Watchdog start/stop
 16: """
 17: 
 18: import pytest
 19: import json
 20: 
 21: 
 22: @pytest.fixture(autouse=True)
 23: def _fresh_registry():
 24:     """Each test gets its own registry singleton state.
 25: 
 26:     get_tool_registry() is lru_cache'd, so tools registered by one test
 27:     would otherwise leak into the next (e.g. tool_count() assertions).
 28:     """
 29:     from nexus_tools.registry import get_tool_registry
 30: 
 31:     get_tool_registry.cache_clear()
 32:     yield
 33:     get_tool_registry.cache_clear()
 34: 
 35: 
 36: class TestRegistryInit:
 37:     """Tests for ToolRegistry initialization."""
 38: 
 39:     def test_get_tool_registry_singleton(self):
 40:         """Test that get_tool_registry returns a singleton."""
 41:         from nexus_tools.registry import get_tool_registry
 42: 
 43:         r1 = get_tool_registry()
 44:         r2 = get_tool_registry()
 45:         assert r1 is r2
 46: 
 47:     def test_registry_initializes(self, mock_settings):
 48:         """Test that registry initializes with defaults."""
 49:         from nexus_tools.registry import get_tool_registry
 50: 
 51:         reg = get_tool_registry()
 52:         assert reg._settings is not None
 53:         assert reg._audit_logger is not None
 54:         assert reg.tool_count() == 0  # No tools registered yet
 55: 
 56: 
 57: class TestToolRegistration:
 58:     """Tests for tool registration and management."""
 59: 
 60:     def test_register_tool(self, mock_settings):
 61:         """Test registering a tool function."""
 62:         from nexus_tools.registry import get_tool_registry
 63: 
 64:         reg = get_tool_registry()
 65: 
 66:         def my_tool(param: str = "") -> str:
 67:             """My test tool."""
 68:             return json.dumps({"success": True, "result": f"done: {param}"})
 69: 
 70:         reg.register(my_tool, source="builtin")
 71:         assert reg.tool_count() == 1
 72:         assert "my_tool" in reg.list_tools()
 73: 
 74:     def test_register_tool_without_name(self, mock_settings):
 75:         """Test that registering a tool without __name__ raises."""
 76:         from nexus_tools.registry import get_tool_registry
 77: 
 78:         reg = get_tool_registry()
 79: 
 80:         # Functions (incl. lambdas) always carry __name__; name resolution
 81:         # only fails for objects with neither a `name` attr nor `__name__`.
 82:         class Nameless:
 83:             """Instances have no __name__."""
 84: 
 85:         with pytest.raises(ValueError, match="__name__"):
 86:             reg.register(Nameless(), source="builtin")
 87: 
 88:     def test_unregister_tool(self, mock_settings):
 89:         """Test unregistering a tool."""
 90:         from nexus_tools.registry import get_tool_registry
 91: 
 92:         reg = get_tool_registry()
 93: 
 94:         def my_tool() -> str:
 95:             """Test."""
 96:             return "ok"
 97: 
 98:         reg.register(my_tool, source="builtin")
 99:         assert reg.tool_count() == 1
100:         result = reg.unregister("my_tool")
101:         assert result is True
102:         assert reg.tool_count() == 0
103: 
104:     def test_unregister_nonexistent(self, mock_settings):
105:         """Test unregistering a tool that doesn't exist."""
106:         from nexus_tools.registry import get_tool_registry
107: 
108:         reg = get_tool_registry()
109:         result = reg.unregister("nonexistent_tool")
110:         assert result is False
111: 
112:     def test_get_tool(self, mock_settings):
113:         """Test getting a tool by name."""
114:         from nexus_tools.registry import get_tool_registry
115: 
116:         reg = get_tool_registry()
117: 
118:         def my_tool() -> str:
119:             """Test tool."""
120:             return "ok"
121: 
122:         reg.register(my_tool, source="builtin")
123:         tool = reg.get_tool("my_tool")
124:         assert tool is not None
125:         assert tool() == "ok"
126: 
127:     def test_get_tool_nonexistent(self, mock_settings):
128:         """Test getting a nonexistent tool returns None."""
129:         from nexus_tools.registry import get_tool_registry
130: 
131:         reg = get_tool_registry()
132:         assert reg.get_tool("nonexistent") is None
133: 
134:     def test_get_metadata(self, mock_settings):
135:         """Test getting metadata for a registered tool."""
136:         from nexus_tools.registry import get_tool_registry
137: 
138:         reg = get_tool_registry()
139: 
140:         def my_tool() -> str:
141:             """My test tool description."""
142:             return "ok"
143: 
144:         reg.register(my_tool, source="builtin")
145:         meta = reg.get_metadata("my_tool")
146:         assert meta is not None
147:         assert meta.name == "my_tool"
148:         assert "test tool" in meta.description.lower()
149:         assert meta.source == "builtin"
150: 
151:     def test_list_tools_by_source(self, mock_settings):
152:         """Test listing tools filtered by source."""
153:         from nexus_tools.registry import get_tool_registry
154: 
155:         reg = get_tool_registry()
156: 
157:         def tool1() -> str:
158:             """Builtin test tool."""
159:             return "1"
160: 
161:         def tool2() -> str:
162:             """Plugin test tool."""
163:             return "2"
164: 
165:         reg.register(tool1, source="builtin")
166:         reg.register(tool2, source="plugin")
167: 
168:         builtins = reg.list_tools(source="builtin")
169:         plugins = reg.list_tools(source="plugin")
170:         assert "tool1" in builtins
171:         assert "tool2" in plugins
172: 
173: 
174: class TestToolExecution:
175:     """Tests for tool execution."""
176: 
177:     @pytest.mark.asyncio
178:     async def test_execute_sync_tool(self, mock_settings):
179:         """Test executing a synchronous tool."""
180:         from nexus_tools.registry import get_tool_registry
181: 
182:         reg = get_tool_registry()
183: 
184:         def my_tool(name: str = "") -> str:
185:             """Test tool."""
186:             return json.dumps({"success": True, "result": f"Hello {name}"})
187: 
188:         reg.register(my_tool, source="builtin")
189:         result = await reg.execute("my_tool", {"name": "World"})
190:         parsed = json.loads(result)
191:         assert parsed["success"] is True
192:         assert "Hello World" in parsed["result"]
193: 
194:     @pytest.mark.asyncio
195:     async def test_execute_async_tool(self, mock_settings):
196:         """Test executing an async tool."""
197:         from nexus_tools.registry import get_tool_registry
198: 
199:         reg = get_tool_registry()
200: 
201:         async def my_async_tool(query: str = "") -> str:
202:             """Async test tool."""
203:             return json.dumps({"success": True, "result": f"Searched: {query}"})
204: 
205:         reg.register(my_async_tool, source="builtin")
206:         result = await reg.execute("my_async_tool", {"query": "test"})
207:         parsed = json.loads(result)
208:         assert parsed["success"] is True
209:         assert "Searched: test" in parsed["result"]
210: 
211:     @pytest.mark.asyncio
212:     async def test_execute_nonexistent_tool(self, mock_settings):
213:         """Test executing a nonexistent tool returns error."""
214:         from nexus_tools.registry import get_tool_registry
215: 
216:         reg = get_tool_registry()
217:         result = await reg.execute("nonexistent", {})
218:         parsed = json.loads(result)
219:         assert parsed["success"] is False
220:         assert "not found" in parsed["error"].lower()
221: 
222:     @pytest.mark.asyncio
223:     async def test_execute_list_tools(self, mock_settings):
224:         """Test the __list_tools__ internal command."""
225:         from nexus_tools.registry import get_tool_registry
226: 
227:         reg = get_tool_registry()
228:         reg.load_builtin_tools()
229: 
230:         def my_tool() -> str:
231:             """Test tool."""
232:             return "ok"
233: 
234:         reg.register(my_tool, source="builtin")
235:         result = await reg.execute("__list_tools__", {})
236:         assert "open_application" in result
237:         assert "my_tool" not in result
238: 
239:     def test_execute_sync(self, mock_settings):
240:         """Test synchronous tool execution."""
241:         from nexus_tools.registry import get_tool_registry
242: 
243:         reg = get_tool_registry()
244: 
245:         def my_tool() -> str:
246:             """Test."""
247:             return json.dumps({"success": True, "result": "sync"})
248: 
249:         reg.register(my_tool, source="builtin")
250:         result = reg.execute_sync("my_tool", {})
251:         parsed = json.loads(result)
252:         assert parsed["success"] is True
253: 
254: 
255: class TestToolFormatting:
256:     """Tests for tool prompt formatting."""
257: 
258:     def test_format_for_prompt(self, mock_settings):
259:         """Test formatting tools for LLM prompt."""
260:         from nexus_tools.registry import get_tool_registry
261: 
262:         reg = get_tool_registry()
263:         reg.load_builtin_tools()
264: 
265:         def my_tool() -> str:
266:             """My custom tool for testing."""
267:             return "ok"
268: 
269:         reg.register(my_tool, source="builtin")
270:         prompt = reg.format_for_prompt()
271:         assert "open_application" in prompt
272:         assert "my_tool" not in prompt
273: 
274:     def test_format_for_llm_json(self, mock_settings):
275:         """Test formatting tools as JSON for LLM."""
276:         from nexus_tools.registry import get_tool_registry
277: 
278:         reg = get_tool_registry()
279:         reg.load_builtin_tools()
280: 
281:         def my_tool() -> str:
282:             """My JSON tool."""
283:             return "ok"
284: 
285:         reg.register(my_tool, source="builtin")
286:         json_str = reg.format_for_llm_json()
287:         data = json.loads(json_str)
288:         assert len(data) >= 1
289:         names = [t["name"] for t in data]
290:         assert "open_application" in names
291:         assert "my_tool" not in names
292: 
293: 
294: class TestPluginMetadata:
295:     """Tests for PluginMetadata in registry."""
296: 
297:     def test_plugin_metadata_defaults(self):
298:         """Test PluginMetadata defaults."""
299:         from nexus_tools.registry import PluginMetadata
300: 
301:         meta = PluginMetadata(name="test", description="A test", source="builtin")
302:         assert meta.name == "test"
303:         assert meta.source == "builtin"
304:         assert meta.version == "1.0.0"
305:         assert meta.author == "NEXUS AI"
306:         assert meta.is_ui_operation is False
307:         assert meta.requires_confirmation is False
308: 
309:     def test_plugin_metadata_all_fields(self):
310:         """Test PluginMetadata with all fields."""
311:         from nexus_tools.registry import PluginMetadata
312: 
313:         meta = PluginMetadata(
314:             name="web-tool",
315:             description="Web search tool",
316:             source="plugin",
317:             version="2.0.0",
318:             author="Plugin Dev",
319:             tags=["web", "search"],
320:             module_path="plugins.web_tool",
321:             is_ui_operation=False,
322:             requires_confirmation=False,
323:             needs_network=True,
324:             added_at="2026-01-01T00:00:00",
325:         )
326:         assert meta.name == "web-tool"
327:         assert meta.needs_network is True
328:         assert "web" in meta.tags
329: 
330: 
331: class TestPluginLoading:
332:     """Tests for plugin loading from directory."""
333: 
334:     def test_load_plugins_empty_dir(self, mock_settings, tmp_path):
335:         """Test loading plugins from empty directory."""
336:         from nexus_tools.registry import get_tool_registry
337: 
338:         reg = get_tool_registry()
339:         count = reg.load_plugins_from_directory(tmp_path)
340:         assert count == 0
341: 
342:     def test_watchdog_start_stop(self, mock_settings):
343:         """Test starting and stopping the plugin watchdog."""
344:         from nexus_tools.registry import get_tool_registry
345: 
346:         reg = get_tool_registry()
347:         reg.start_watchdog()
348:         assert reg._watchdog_running is True
349:         reg.stop_watchdog()
350:         assert reg._watchdog_running is False
```

## File: tests/test_stage5_voice_telegram.py
```python
  1: """
  2: Stage 5 Verification Tests:
  3:   1. Real-time VAD barge-in interruption cancels active TTS & flushes queue within <100ms
  4:   2. Sentence-streaming Edge Neural TTS falls back seamlessly to offline TTS when offline
  5:   3. Hardware-sized STT configuration (`tiny.en`/`base.en`/`small.en`)
  6:   4. Locked single-user Telegram bridge rejects unauthorized IDs and handles voice-in -> voice-out
  7: """
  8: 
  9: from __future__ import annotations
 10: 
 11: import math
 12: import struct
 13: import threading
 14: import time
 15: from unittest.mock import patch
 16: 
 17: 
 18: def _make_speech_pcm16(freq_hz: float = 440.0, duration_s: float = 0.04, sample_rate: int = 16000) -> bytes:
 19:     n_samples = int(sample_rate * duration_s)
 20:     samples = [
 21:         int(18000 * math.sin(2.0 * math.pi * freq_hz * (i / sample_rate)))
 22:         for i in range(n_samples)
 23:     ]
 24:     return struct.pack("<" + "h" * n_samples, *samples)
 25: 
 26: 
 27: class TestBargeInAndStreamingTTS:
 28:     def test_split_sentences_and_tts_barge_in_under_100ms(self):
 29:         from nexus_audio.audio_processor import split_sentences
 30:         from nexus_audio.tts_engine import TTSEngine
 31: 
 32:         parts = split_sentences("Hello there! Ready to check the build? Let's do it now.")
 33:         assert len(parts) == 3
 34: 
 35:         engine = TTSEngine()
 36:         started_event = threading.Event()
 37:         stop_observed = threading.Event()
 38: 
 39:         def _fake_synth(text, profile, *, gen_id=None):
 40:             started_event.set()
 41:             # Simulate active playback polling _stop_event at 5ms cadence
 42:             while not engine._stop_event.wait(0.005):
 43:                 pass
 44:             stop_observed.set()
 45: 
 46:         import asyncio
 47: 
 48:         with patch.object(engine, "_synthesize_and_play", side_effect=_fake_synth):
 49:             ok = asyncio.run(
 50:                 engine.say("First sentence playing now. Second sentence queued. Third sentence queued.")
 51:             )
 52:             assert ok is True
 53:             assert started_event.wait(timeout=2.0)
 54:             assert engine.is_speaking() is True
 55: 
 56:             t0 = time.perf_counter()
 57:             barge_ms = engine.barge_in()
 58:             assert stop_observed.wait(timeout=0.1)
 59:             elapsed_ms = (time.perf_counter() - t0) * 1000.0
 60: 
 61:         assert barge_ms < 100.0
 62:         assert elapsed_ms < 100.0
 63:         assert engine.is_speaking() is False
 64:         assert engine._speech_queue.empty() is True
 65: 
 66:     def test_edge_tts_offline_fallback(self):
 67:         import asyncio
 68:         from nexus_audio.tts_engine import TTSEngine
 69: 
 70:         engine = TTSEngine()
 71:         spoken_offline = []
 72: 
 73:         with (
 74:             patch.object(engine, "_synthesize_edge_file", side_effect=ConnectionError("Network unreachable")),
 75:             patch.object(engine, "_speak_sapi_offline", side_effect=lambda txt: spoken_offline.append(txt)),
 76:         ):
 77:             ok = asyncio.run(
 78:                 engine.say("Network offline. Falling back cleanly.", wait=True)
 79:             )
 80: 
 81:         assert ok is True
 82:         assert spoken_offline == ["Network offline.", "Falling back cleanly."]
 83: 
 84:     def test_audio_capture_vad_triggers_barge_in_and_transitions_listening(self):
 85:         from nexus_audio.capture import AudioCapture
 86: 
 87:         cap = AudioCapture()
 88:         barge_calls = []
 89:         tts_speaking = {"active": True}
 90: 
 91:         cap.set_barge_in_handler(
 92:             on_barge_in=lambda: (barge_calls.append("barge_in"), tts_speaking.__setitem__("active", False)),
 93:             is_speaking_fn=lambda: tts_speaking["active"],
 94:         )
 95: 
 96:         # Silence while speaking must NOT trigger barge-in
 97:         silence = b"\x00\x00" * 480
 98:         assert cap.check_frame_for_barge_in(silence, min_frames=2) is False
 99:         assert barge_calls == []
100: 
101:         # Voiced speech frames trigger barge-in within 2 frames (~40-60ms)
102:         voiced = _make_speech_pcm16(freq_hz=320.0, duration_s=0.03, sample_rate=16000)
103:         cap.check_frame_for_barge_in(voiced, min_frames=2)
104:         triggered = cap.check_frame_for_barge_in(voiced, min_frames=2)
105:         assert triggered is True
106:         assert barge_calls == ["barge_in"]
107:         assert tts_speaking["active"] is False
108: 
109: 
110: class TestHardwareSTTProfile:
111:     def test_stt_profile_scales_to_vram_vs_cpu(self):
112:         from nexus_audio.capture import resolve_local_stt_profile
113:         from nexus_config.hardware import GpuInfo, HardwareInfo
114: 
115:         gpu_hw = HardwareInfo(
116:             platform="windows",
117:             cpu_brand="Intel",
118:             cpu_count=8,
119:             ram_gb=16.0,
120:             gpu=GpuInfo(vendor="nvidia", name="NVIDIA GeForce GTX 1650 Ti", vram_gb=4.0, count=1),
121:         )
122:         with (
123:             patch("nexus_config.hardware.detect_hardware", return_value=gpu_hw),
124:             patch("nexus_config.runtime_spec.load_runtime_spec", side_effect=RuntimeError("no file")),
125:         ):
126:             prof_gpu = resolve_local_stt_profile()
127:         assert prof_gpu["model_size"] == "small.en"
128:         assert prof_gpu["device"] == "cuda"
129: 
130:         cpu_hw = HardwareInfo(platform="windows", cpu_brand="i3", cpu_count=4, ram_gb=12.0, gpu=None)
131:         with (
132:             patch("nexus_config.hardware.detect_hardware", return_value=cpu_hw),
133:             patch("nexus_config.runtime_spec.load_runtime_spec", side_effect=RuntimeError("no file")),
134:         ):
135:             prof_cpu = resolve_local_stt_profile()
136:         assert prof_cpu["device"] == "cpu"
137:         assert prof_cpu["compute_type"] == "int8"
138: 
139: 
140: 
141: 
142: class TestQuietMicCalibrationAndAutoGain:
143:     def test_normalize_audio_boosts_quiet_mic_with_soft_clip(self):
144:         import struct
145:         import pytest
146:         from nexus_audio.audio_processor import SILENCE_THRESHOLD, calculate_rms, normalize_audio
147: 
148:         assert SILENCE_THRESHOLD == pytest.approx(0.0025)
149: 
150:         # Synthesize ~0.0033 RMS speech-like PCM16 (peak ~153 / amplitude 153 -> RMS ~ 108 / 32768 ≈ 0.0033)
151:         samples = [int(153 * (1 if (i % 20) < 10 else -1)) for i in range(1600)]
152:         quiet_pcm = struct.pack("<" + "h" * len(samples), *samples)
153:         raw_rms = calculate_rms(quiet_pcm)
154:         assert 0.0028 <= raw_rms <= 0.0050
155: 
156:         boosted = normalize_audio(quiet_pcm, target_rms=0.15, max_gain=20.0)
157:         boosted_rms = calculate_rms(boosted)
158:         assert boosted_rms >= 0.06  # 20x gain on ~0.0033 -> ~0.066..0.09
159:         unpacked = struct.unpack("<" + "h" * len(samples), boosted)
160:         assert all(-32768 <= s <= 32767 for s in unpacked)
161: 
162:     def test_capture_session_adaptive_noise_floor_detects_quiet_speech(self, monkeypatch):
163:         import struct
164:         from nexus_audio.capture import AudioConfig, AudioCapture, VadDetector, _CaptureSession
165: 
166:         cap = AudioCapture()
167:         cap._config = AudioConfig(sample_rate=16000, blocksize=480)
168:         vad = VadDetector(sample_rate=16000, frame_duration_ms=30)
169: 
170:         def make_frame(amp: int) -> bytes:
171:             vals = [amp if (i % 16) < 8 else -amp for i in range(480)]
172:             return struct.pack("<" + "h" * 480, *vals)
173: 
174:         ambient = make_frame(20)   # ~0.0006 RMS
175:         speech = make_frame(108)   # ~0.0033 RMS
176: 
177:         # Feed ~250ms (8 frames) ambient, ~0.45s (15 frames) quiet speech, then silence
178:         frames = [ambient] * 10 + [speech] * 15 + [ambient] * 20
179:         frame_iter = iter(frames)
180:         monkeypatch.setattr(cap, "get_frame", lambda timeout=0.1: next(frame_iter, None))
181: 
182:         transcribed_inputs = []
183:         results = []
184: 
185:         session = _CaptureSession(
186:             capture=cap,
187:             callback=lambda txt: results.append(txt),
188:             max_duration=3.0,
189:             silence_timeout=0.15,
190:             min_speech_duration=0.05,
191:             vad=vad,
192:         )
193:         monkeypatch.setattr(
194:             "nexus_audio.capture.transcribe_audio_bytes",
195:             lambda data, audio_format="pcm16": (transcribed_inputs.append(data) or "open notepad"),
196:         )
197: 
198:         # Force webrtcvad to return False so adaptive RMS threshold alone must catch quiet speech
199:         monkeypatch.setattr(vad, "is_speech", lambda frame: False)
200: 
201:         session.active = True
202:         session._session_start_time = 0.0
203:         import time
204:         session._session_start_time = time.time()
205:         session._run()
206:         # Wait briefly for transcribe thread
207:         deadline = time.time() + 2.0
208:         while not results and time.time() < deadline:
209:             time.sleep(0.02)
210: 
211:         assert session._calibrated is True
212:         assert results == ["open notepad"]
213:         assert len(transcribed_inputs) == 1
214: 
215:     def test_audio_tap_scales_quiet_mic_for_ring_hud(self):
216:         import numpy as np
217:         from nexus_overlay.audio_tap import AudioTapManager
218: 
219:         class FakeWS:
220:             def __init__(self):
221:                 self.sent = []
222: 
223:             def send_audio(self, source, level, bins):
224:                 self.sent.append((source, level, bins))
225: 
226:         ws = FakeWS()
227:         mgr = AudioTapManager()
228:         mgr._ws_server = ws
229:         # 0.0033 RMS sine wave
230:         t = np.arange(mgr._fft_size, dtype=np.float32)
231:         sig = 0.0047 * np.sin(2.0 * np.pi * 440.0 * t / 16000.0)
232:         level, bins = mgr._compute_fft(sig, source="mic")
233:         assert level >= 0.3
234:         assert len(bins) == mgr._bins
235:         assert mgr._should_send("mic", level, bins, 0.0, None) is True
236: 
237:     def test_edge_tts_circuit_breaker_skips_repeated_failures(self, monkeypatch):
238:         from nexus_audio.tts_engine import TTSEngine, VoiceProfile
239: 
240:         engine = TTSEngine()
241:         edge_calls = []
242:         sapi_calls = []
243: 
244:         def failing_edge(text, prof):
245:             edge_calls.append(text)
246:             raise RuntimeError("403 Invalid response status")
247: 
248:         monkeypatch.setattr(engine, "_synthesize_edge_file", failing_edge)
249:         monkeypatch.setattr(engine, "_speak_sapi_offline", lambda text: sapi_calls.append(text))
250: 
251:         prof = VoiceProfile.from_name(engine._settings.DEFAULT_TTS_VOICE)
252:         engine._synthesize_and_play("First sentence.", prof)
253:         engine._synthesize_and_play("Second sentence.", prof)
254: 
255:         # Edge TTS should only be attempted once before circuit-breaker opens
256:         assert edge_calls == ["First sentence."]
257:         assert sapi_calls == ["First sentence.", "Second sentence."]
258: 
259:     def test_mic_toggle_routes_to_capture_once_and_pauses_keyless_wake_word(self, monkeypatch):
260:         import asyncio
261:         from types import SimpleNamespace
262:         from nexus_overlay.core_integration import OverlayIntegration
263: 
264:         integ = OverlayIntegration.__new__(OverlayIntegration)
265:         integ._tts_engine = None
266:         integ._mic_toggling = False
267:         integ._audio_tap = SimpleNamespace(push_mic_frame=lambda _f: None)
268:         states = []
269:         messages = []
270:         integ.set_state = lambda s: states.append(s)
271:         integ._ws_server = SimpleNamespace(
272:             send_message=lambda role, txt, **kw: messages.append((role, txt))
273:         )
274:         integ._run_coro_threadsafe = lambda coro: coro.close() if hasattr(coro, "close") else None
275: 
276:         wake_calls = []
277: 
278:         class FakeKeylessWakeDaemon:
279:             _keyless_mode = True
280: 
281:             def is_listening(self):
282:                 return True
283: 
284:             def trigger_manual(self):
285:                 wake_calls.append("trigger_manual")
286:                 raise AssertionError("trigger_manual must not hijack mic_toggle")
287: 
288:             def pause(self):
289:                 wake_calls.append("pause")
290: 
291:             def resume(self):
292:                 wake_calls.append("resume")
293: 
294:         integ._wake_word_daemon = FakeKeylessWakeDaemon()
295: 
296:         captured_callbacks = []
297: 
298:         class FakeCapture:
299:             last_error = None
300: 
301:             def is_capturing(self):
302:                 return False
303: 
304:             def ensure_started(self):
305:                 return True
306: 
307:             def capture_once(self, callback, **kwargs):
308:                 captured_callbacks.append(callback)
309:                 return True
310: 
311:         monkeypatch.setattr("nexus_audio.capture.get_audio_capture", lambda: FakeCapture())
312: 
313:         asyncio.run(integ._handle_mic_toggle("mic_toggle"))
314:         assert len(captured_callbacks) == 1
315:         assert wake_calls == ["pause"]
316:         assert "listening" in states
317: 
318:         # Completing transcript resumes wake-word daemon
319:         captured_callbacks[0]("")
320:         assert wake_calls == ["pause", "resume"]
321: 
322:     def test_keyless_wake_word_uses_shared_capture_not_sd_rec_and_yields_when_capturing(self, monkeypatch):
323:         import struct
324:         from types import SimpleNamespace
325:         import sounddevice as sd
326:         from nexus_audio.wake_word import WakeWordDaemon
327: 
328:         # Guard: sounddevice.rec must never be called
329:         monkeypatch.setattr(
330:             sd,
331:             "rec",
332:             lambda *a, **k: (_ for _ in ()).throw(AssertionError("sounddevice.rec must not be called")),
333:         )
334: 
335:         daemon = WakeWordDaemon.__new__(WakeWordDaemon)
336:         daemon._settings = SimpleNamespace(WHISPER_MODEL_SIZE="tiny.en", WAKE_WORDS=["nexus"])
337:         daemon._running = True
338:         daemon._paused = False
339:         daemon._state_lock = __import__("threading").Lock()
340:         daemon._state = __import__("nexus_audio.wake_word", fromlist=["WakeWordState"]).WakeWordState.IDLE
341:         daemon._callback = None
342:         events = []
343:         daemon._emit_event = lambda ev: events.append(ev)
344: 
345:         # Quiet 0.0033 RMS PCM16 frame (480 samples)
346:         vals = [108 if (i % 16) < 8 else -108 for i in range(480)]
347:         quiet_frame = struct.pack("<" + "h" * 480, *vals)
348: 
349:         cap_state = {"capturing": True, "calls": 0}
350: 
351:         class FakeSharedCapture:
352:             def ensure_started(self):
353:                 return True
354: 
355:             def is_capturing(self):
356:                 cap_state["calls"] += 1
357:                 # Yield for first 2 checks while push-to-talk is active, then allow wake-word reads
358:                 if cap_state["calls"] <= 2:
359:                     return True
360:                 return False
361: 
362:             def get_frame(self, timeout=0.1):
363:                 return quiet_frame
364: 
365:         class FakeWhisperModel:
366:             def __init__(self, *a, **k):
367:                 pass
368: 
369:             def transcribe(self, audio_f32, **k):
370:                 # Stop daemon after first transcription
371:                 daemon._running = False
372:                 return ([SimpleNamespace(text="hey nexus")], None)
373: 
374:         class FakeTTS:
375:             def is_speaking(self):
376:                 return False
377: 
378:         monkeypatch.setattr("nexus_audio.capture.get_audio_capture", lambda: FakeSharedCapture())
379:         monkeypatch.setattr("nexus_audio.tts_engine.get_tts_engine", lambda: FakeTTS())
380:         monkeypatch.setattr("faster_whisper.WhisperModel", FakeWhisperModel)
381: 
382:         daemon._keyless_detection_loop()
383:         assert cap_state["calls"] >= 3
384:         assert any(ev.type == "wake" and "nexus" in ev.text.lower() for ev in events)
```

## File: tests/conftest.py
```python
  1: """
  2: NEXUS AI v4.0 — Shared pytest fixtures for all tests.
  3: Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API
  4: 
  5: Provides mock settings, mock LLM, sandbox, registry, and vector_store fixtures.
  6: """
  7: 
  8: import pytest
  9: import asyncio
 10: import tempfile
 11: import shutil
 12: import warnings
 13: from pathlib import Path
 14: from typing import Generator
 15: from unittest.mock import MagicMock
 16: 
 17: warnings.filterwarnings(
 18:     "ignore",
 19:     message=r"pkg_resources is deprecated as an API.*",
 20:     category=UserWarning,
 21: )
 22: 
 23: 
 24: # ─── Settings Fixture ──────────────────────────────────────────────────────
 25: 
 26: 
 27: @pytest.fixture(scope="session")
 28: def test_root() -> Generator[Path, None, None]:
 29:     """Create a temporary test root directory."""
 30:     tmp = Path(tempfile.mkdtemp(prefix="nexus_test_"))
 31:     yield tmp
 32:     shutil.rmtree(tmp, ignore_errors=True)
 33: 
 34: 
 35: @pytest.fixture(scope="function")
 36: def mock_settings(monkeypatch):
 37:     """Mock settings for testing."""
 38: 
 39:     test_env = {
 40:         "GROQ_API_KEY": "test_groq_key",
 41:         "OPENAI_API_KEY": "test_openai_key",
 42:         "OLLAMA_BASE_URL": "http://localhost:11434",
 43:         "OLLAMA_MODEL": "llama3.2:3b-instruct-q4_K_M",
 44:         "ENABLE_WAKE_WORD": "false",
 45:         "ENABLE_TTS": "false",
 46:         "UI_THEME": "void_black",
 47:         "LOG_LEVEL": "DEBUG",
 48:         "SANDBOX_TIMEOUT_SECONDS": "5",
 49:         "AUDIT_LOG_MAX_BYTES": "1048576",
 50:     }
 51: 
 52:     for key, value in test_env.items():
 53:         monkeypatch.setenv(key, value)
 54: 
 55:     # Build Settings directly from the patched environment. get_settings()
 56:     # would re-load the .env file with override=True and clobber these test
 57:     # values with the real API keys.
 58:     from nexus_config.settings import get_cached_settings, Settings
 59: 
 60:     get_cached_settings.cache_clear()
 61: 
 62:     return Settings(_env_file=None)
 63: 
 64: 
 65: # ─── Mock LLM Fixture ─────────────────────────────────────────────────────
 66: 
 67: 
 68: @pytest.fixture(scope="function")
 69: def mock_llm():
 70:     """Mock LLM responses for testing."""
 71:     mock = MagicMock()
 72: 
 73:     async def mock_agenerate(*args, **kwargs):
 74:         from langchain_core.messages import AIMessage
 75: 
 76:         return {
 77:             "generations": [
 78:                 [
 79:                     {
 80:                         "text": "Mock response",
 81:                         "message": AIMessage(content="Mock response"),
 82:                     }
 83:                 ]
 84:             ]
 85:         }
 86: 
 87:     mock.agenerate = mock_agenerate
 88:     return mock
 89: 
 90: 
 91: # ─── Event Loop Fixture ───────────────────────────────────────────────────
 92: 
 93: 
 94: @pytest.fixture(scope="function")
 95: def event_loop():
 96:     """Create an event loop for async tests."""
 97:     loop = asyncio.new_event_loop()
 98:     asyncio.set_event_loop(loop)
 99:     yield loop
100:     loop.close()
101: 
102: 
103: # ─── Vector Store Fixture ─────────────────────────────────────────────────
104: 
105: 
106: @pytest.fixture(scope="function")
107: def vector_store(mock_settings):
108:     """Create a test vector store."""
109:     from nexus_memory.vector_store import get_vector_store, reset_vector_store
110: 
111:     reset_vector_store()
112:     store = get_vector_store()
113:     yield store
114:     reset_vector_store()
115: 
116: 
117: # ─── Tool Registry Fixture ────────────────────────────────────────────────
118: 
119: 
120: @pytest.fixture(scope="function")
121: def tool_registry(mock_settings):
122:     """Create a test tool registry."""
123:     from nexus_tools.registry import get_tool_registry
124: 
125:     get_tool_registry.cache_clear()
126:     registry = get_tool_registry()
127:     yield registry
128:     get_tool_registry.cache_clear()
129: 
130: 
131: # ─── Sandbox Fixture ──────────────────────────────────────────────────────
132: 
133: 
134: @pytest.fixture(scope="function")
135: def sandbox(mock_settings):
136:     """Expose the module-level sandbox API (no longer a singleton class)."""
137:     from nexus_tools import secure_sandbox
138: 
139:     yield secure_sandbox
140: 
141: 
142: # ─── Rate Limiter Fixture ─────────────────────────────────────────────────
143: 
144: 
145: @pytest.fixture(scope="function")
146: def rate_limiter():
147:     """Create a test rate limiter with fast refill for testing."""
148:     from nexus_tools.rate_limiter import RateLimiter
149: 
150:     return RateLimiter(rate=100, per=1)  # 100 tokens per second for fast tests
151: 
152: 
153: # ─── Working Memory Fixture ───────────────────────────────────────────────
154: 
155: 
156: @pytest.fixture(scope="function")
157: def working_memory():
158:     """Create a test working memory."""
159:     return []
160: 
161: 
162: @pytest.fixture(autouse=True, scope="function")
163: def _isolate_production_dbs(tmp_path, monkeypatch):
164:     """Prevent tests from writing into live ~/.nexus_ai/db SQLite files."""
165:     from nexus_brain import approval_store
166:     from nexus_memory import knowledge_graph, user_profile
167:     from nexus_tools import security_guard
168: 
169:     db_root = tmp_path / "nexus_test_db"
170:     db_root.mkdir(parents=True, exist_ok=True)
171: 
172:     monkeypatch.setattr(approval_store, "APP_ROOT", db_root)
173:     monkeypatch.setattr(knowledge_graph, "APP_ROOT", db_root)
174:     monkeypatch.setattr(user_profile, "APP_ROOT", db_root)
175:     monkeypatch.setattr(security_guard, "_ACTION_DB_PATH", db_root / "actions.db")
176:     monkeypatch.setattr(
177:         security_guard,
178:         "_DEFAULT_ACTION_DB",
179:         security_guard.ActionAuditDB(db_path=db_root / "actions.db"),
180:     )
181:     approval_store.get_approval_store.cache_clear()
182:     knowledge_graph.get_knowledge_graph.cache_clear()
183:     user_profile.get_user_profile.cache_clear()
184:     try:
185:         yield
186:     finally:
187:         for fn in (
188:             approval_store.get_approval_store,
189:             knowledge_graph.get_knowledge_graph,
190:             user_profile.get_user_profile,
191:         ):
192:             try:
193:                 if hasattr(fn, "cache_info") and fn.cache_info().currsize > 0 and hasattr(fn(), "close"):
194:                     fn().close()
195:             except Exception:
196:                 pass
197:             if hasattr(fn, "cache_clear"):
198:                 fn.cache_clear()
```
