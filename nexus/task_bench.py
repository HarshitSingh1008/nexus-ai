"""NEXUS AI v6.9.0 — 30-Task Real Executable Windows Benchmark (OSWorld / WAA style)."""
from __future__ import annotations
import asyncio
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Tuple
import numpy as np
def _run_task(task_id: str, category: str, fn: Callable[[Path], Tuple[bool, str]], tmp_dir: Path) -> Dict[str, Any]:
    t0 = time.perf_counter()
    try:
        passed, detail = fn(tmp_dir)
    except Exception as exc:
        passed, detail = False, f"{type(exc).__name__}: {exc}"
    return {
        "id": task_id, "category": category, "passed": bool(passed),
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2), "detail": str(detail),
    }
def _percentile(vals: List[float], pct: float) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    return round(s[min(len(s) - 1, max(0, int(round((pct / 100.0) * (len(s) - 1)))))], 2)
def _cat_a_tasks() -> List[Tuple[str, Callable[[Path], Tuple[bool, str]]]]:
    def a1(_tmp: Path) -> Tuple[bool, str]:
        from nexus_brain.fast_path_os_actions import read_clipboard_text, write_clipboard_text
        prev = read_clipboard_text(500)
        ok = write_clipboard_text("nexus-v69-clip")
        got = read_clipboard_text(500)
        if prev:
            write_clipboard_text(prev)
        return (ok and got == "nexus-v69-clip"), f"got={got!r}"
    def a2(_tmp: Path) -> Tuple[bool, str]:
        from nexus_brain.fast_path_router import parse_fast_path_intent
        res = parse_fast_path_intent("open github")
        return (isinstance(res, dict) and res.get("action") == "open_bookmark"), f"res={res}"
    def a3(_tmp: Path) -> Tuple[bool, str]:
        from nexus_brain.fast_path_router import parse_fast_path_intent
        res = parse_fast_path_intent("open notepad")
        return (isinstance(res, dict) and res.get("tool") == "open_application"), f"res={res}"
    def a4(_tmp: Path) -> Tuple[bool, str]:
        from nexus_brain.fast_path_router import parse_fast_path_intent
        res = parse_fast_path_intent("open notepad and type hello world")
        return (res is None), f"compound_res={res}"
    def a5(_tmp: Path) -> Tuple[bool, str]:
        from nexus_brain.fast_path_router import try_fast_path
        res = asyncio.run(try_fast_path("read clipboard"))
        return (isinstance(res, dict) and bool(res.get("success")) and bool(res.get("zero_llm"))), f"res={res}"
    def a6(_tmp: Path) -> Tuple[bool, str]:
        from nexus_brain.fast_path_os_actions import find_local_files
        res = find_local_files("__nonexistent_v69_probe__")
        return (isinstance(res, dict) and "success" in res), f"keys={list(res.keys())}"
    def a7(tmp: Path) -> Tuple[bool, str]:
        from nexus_brain.six_clocks import ActionClockRecord, SixClocksTracker
        tr = SixClocksTracker(log_path=tmp / "a7_clocks.jsonl")
        tr.record(ActionClockRecord(tool="os:mute", total_ms=3.2, zero_llm=True, verified=True, success=True))
        sm = tr.summarize()
        return (sm.get("count") == 1), f"summary={sm}"
    def a8(_tmp: Path) -> Tuple[bool, str]:
        from nexus_brain.fast_path_router import parse_fast_path_intent
        res = parse_fast_path_intent("mute volume")
        return (isinstance(res, dict) and res.get("tool") == "device_control"), f"res={res}"
    return [
        ("A1_clipboard_roundtrip", a1), ("A2_parse_bookmark_intent", a2),
        ("A3_parse_app_intent", a3), ("A4_compound_guard_blocks", a4),
        ("A5_try_fast_path_clipboard", a5), ("A6_local_file_lookup_contract", a6),
        ("A7_six_clocks_record", a7), ("A8_routine_volume_parse", a8),
    ]
def _cat_b_tasks() -> List[Tuple[str, Callable[[Path], Tuple[bool, str]]]]:
    def b1(tmp: Path) -> Tuple[bool, str]:
        from nexus_tools.tools.t02_file_manager import file_manager
        from nexus_tools.win_driver.action_verifier import verify_postcondition
        p = tmp / "b1.txt"
        out = json.loads(file_manager("write", path=str(p), content="hello-v69"))
        pc = verify_postcondition("file_contains", {"path": str(p), "substring": "hello-v69"})
        return (bool(out.get("success")) and pc["passed"]), pc["detail"]
    def b2(tmp: Path) -> Tuple[bool, str]:
        from nexus_tools.tools.t02_file_manager import file_manager
        out = json.loads(file_manager("read", path=str(tmp / "b1.txt")))
        return (bool(out.get("success")) and "hello-v69" in str(out.get("result"))), f"ok={out.get('success')}"
    def b3(tmp: Path) -> Tuple[bool, str]:
        from nexus_tools.tools.t02_file_manager import file_manager
        from nexus_tools.win_driver.action_verifier import verify_postcondition
        p = tmp / "b1.txt"
        out = json.loads(file_manager("write", path=str(p), content="hello-v69\nline2"))
        pc = verify_postcondition("file_contains", {"path": str(p), "substring": "line2"})
        return (bool(out.get("success")) and pc["passed"]), pc["detail"]
    def b4(tmp: Path) -> Tuple[bool, str]:
        from nexus_tools.tools.t02_file_manager import file_manager
        from nexus_tools.win_driver.action_verifier import verify_postcondition
        dst = tmp / "b1_copy.txt"
        out = json.loads(file_manager("copy", path=str(tmp / "b1.txt"), destination=str(dst)))
        pc = verify_postcondition("file_exists", {"path": str(dst), "min_bytes": 5})
        return (bool(out.get("success")) and pc["passed"]), pc["detail"]
    def b5(tmp: Path) -> Tuple[bool, str]:
        from nexus_tools.tools.t02_file_manager import file_manager
        src, dst = tmp / "b1_copy.txt", tmp / "b1_moved.txt"
        out = json.loads(file_manager("move", path=str(src), destination=str(dst)))
        return (bool(out.get("success")) and dst.exists() and not src.exists()), f"moved={dst.exists()}"
    def b6(tmp: Path) -> Tuple[bool, str]:
        from nexus_tools.tools.t29_apply_patch import apply_patch
        from nexus_tools.win_driver.action_verifier import verify_postcondition
        target = tmp / "patch_target.py"
        target.write_text("VAL = 'old'\n", encoding="utf-8")
        diff = "--- a/patch_target.py\n+++ b/patch_target.py\n@@ -1 +1 @@\n-VAL = 'old'\n+VAL = 'v6_9_patched'\n"
        out = json.loads(apply_patch(diff, file_path=str(target), base_dir=str(tmp)))
        pc = verify_postcondition("file_contains", {"path": str(target), "substring": "v6_9_patched"})
        return (bool(out.get("success")) and pc["passed"]), pc["detail"]
    def b7(_tmp: Path) -> Tuple[bool, str]:
        from nexus_tools.tools.t07_python_interpreter import python_interpreter
        out = json.loads(python_interpreter("print(6 * 7 + 27)"))
        return (bool(out.get("success")) and "69" in str(out.get("result"))), f"res={out.get('result')}"
    def b8(_tmp: Path) -> Tuple[bool, str]:
        from nexus_tools.mcp_hub import MCPHub
        blk = MCPHub().call_tool("sqlite", "delete_table", {"table": "items"}, approved=False)
        return (blk.get("success") is False and blk.get("delete_safety_blocked") is True), str(blk)
    return [
        ("B1_file_write_postcondition", b1), ("B2_file_read", b2),
        ("B3_file_update_postcondition", b3), ("B4_file_copy_postcondition", b4),
        ("B5_file_move_postcondition", b5), ("B6_apply_patch_postcondition", b6),
        ("B7_python_interpreter_calc", b7), ("B8_delete_gate_refusal", b8),
    ]
def _cat_c_tasks() -> List[Tuple[str, Callable[[Path], Tuple[bool, str]]]]:
    def c1(_tmp: Path) -> Tuple[bool, str]:
        from PIL import Image, ImageDraw, ImageFont
        from nexus_tools.win_driver.winrt_ocr import extract_ocr_boxes
        img = Image.new("RGB", (480, 140), (255, 255, 255))
        draw = ImageDraw.Draw(img)
        try:
            font = ImageFont.truetype("segoeui.ttf", 36)
        except Exception:
            font = ImageFont.load_default()
        draw.text((40, 40), "SUBMIT ORDER", fill=(0, 0, 0), font=font)
        boxes = extract_ocr_boxes(img)
        return any("submit" in str(b.get("text") or "").lower() for b in boxes), f"boxes={len(boxes)}"
    def c2(_tmp: Path) -> Tuple[bool, str]:
        from PIL import Image
        from nexus_tools.win_driver.hybrid_som import build_hybrid_marks
        img = Image.new("RGB", (320, 200), (255, 255, 255))
        res = build_hybrid_marks([{"name": "OK", "x": 10, "y": 10, "w": 50, "h": 30, "cx": 35, "cy": 25, "source": "uia"}], img, include_icons=False)
        return (len(res.get("marks") or []) >= 1), f"marks={len(res.get('marks') or [])}"
    def c3(_tmp: Path) -> Tuple[bool, str]:
        from PIL import Image
        from nexus_tools.win_driver.zoom_grounder import build_zoom_patch, map_patch_point_to_screen
        patch, meta = build_zoom_patch(Image.new("RGB", (600, 400), (240, 240, 240)), [200, 100, 600, 500], scale=3)
        sx, sy = map_patch_point_to_screen(50.0, 50.0, meta)
        return (patch.size[0] > 0 and 0 <= sx <= 600 and 0 <= sy <= 400), f"mapped=({sx},{sy})"
    def c4(tmp: Path) -> Tuple[bool, str]:
        from nexus_memory.layout_cache import LayoutCache
        lc = LayoutCache(db_path=tmp / "lc.db")
        lc.record_verified("notepad.exe", "Notepad", "Save", 120, 80, (0, 0, 800, 600))
        hit = lc.lookup("notepad.exe", "Notepad", "Save", (0, 0, 800, 600))
        lc.invalidate_near("notepad.exe", "Notepad", 120, 80, (0, 0, 800, 600))
        miss = lc.lookup("notepad.exe", "Notepad", "Save", (0, 0, 800, 600))
        return (hit is not None and miss is None), f"hit={hit is not None} miss={miss is None}"
    def c5(_tmp: Path) -> Tuple[bool, str]:
        from nexus_tools.win_driver.action_verifier import compute_action_diff
        base = np.zeros((128, 128), dtype=np.uint8)
        caret, panel = base.copy(), base.copy()
        caret[40:54, 60:62] = 255
        panel[10:42, 10:50] = 220
        d_c = compute_action_diff({"hwnd": 1, "title": "A", "patch": base}, {"hwnd": 1, "title": "A", "patch": caret})
        d_p = compute_action_diff({"hwnd": 1, "title": "A", "patch": base}, {"hwnd": 1, "title": "A", "patch": panel})
        return (d_c["verified_change"] is False and d_c["verified_by"] == "none" and d_p["verified_change"] is True), f"caret={d_c['changed_pixel_pct']}%"
    def c6(_tmp: Path) -> Tuple[bool, str]:
        from nexus_tools.win_driver.action_verifier import capture_action_snapshot, compute_action_diff
        diff = compute_action_diff(capture_action_snapshot(100, 100), capture_action_snapshot(100, 100))
        return ("capture_ms" in diff and "diff_ms" in diff and diff["settle_ms"] == 0.0), f"capture_ms={diff['capture_ms']}"
    return [
        ("C1_winrt_ocr_synthetic_button", c1), ("C2_hybrid_som_fusion", c2),
        ("C3_zoom_grounder_3x_roundtrip", c3), ("C4_layout_cache_hit_invalidate", c4),
        ("C5_verifier_caret_vs_redraw", c5), ("C6_live_desktop_snapshot_diff", c6),
    ]
def _cat_d_tasks() -> List[Tuple[str, Callable[[Path], Tuple[bool, str]]]]:
    def d1(tmp: Path) -> Tuple[bool, str]:
        from nexus_brain.routine_observer import RoutineObserver
        from nexus_memory.memory_store import MemoryStore
        ms = MemoryStore(db_path=tmp / "mem.db")
        obs = RoutineObserver(db_path=tmp / "obs.db", memory_store=ms)
        steps = [
            {"tool": "open_application", "args": {"name": "notepad"}, "status": "success"},
            {"tool": "file_manager", "args": {"operation": "write", "path": "x.txt", "content": "ok"}, "status": "success"},
            {"tool": "device_control", "args": {"action": "mute"}, "status": "success"},
        ]
        obs.record_successful_trace(steps, "daily prep")
        sug = obs.record_successful_trace(steps, "daily prep")
        spec = obs.accept_suggestion(sug["signature"], routine_name="daily_prep") if sug else None
        return (spec is not None and ms.get_routine("daily_prep") is not None), f"compiled={spec is not None}"
    def d2(tmp: Path) -> Tuple[bool, str]:
        from nexus_memory.knowledge_graph import Entity, KnowledgeGraphMemory
        kg = KnowledgeGraphMemory(db_path=str(tmp / "kg.db"))
        kg.add_entity(Entity(entity_id="nexus-v69", name="NexusAI", entity_type="Agent", properties={"version": "6.9.0"}))
        hits = kg.search("NexusAI")
        return (len(hits) >= 1), f"hits={len(hits)}"
    def d3(_tmp: Path) -> Tuple[bool, str]:
        from nexus_overlay.voice_steering import VoiceSteeringController
        ctl = VoiceSteeringController()
        ctl.set_task_active(True, "bench-3")
        routed = ctl.route_utterance("skip step 2")
        steers = ctl.consume_pending_steers()
        ctl.set_task_active(False)
        return (routed is True and len(steers) == 1), f"steers={len(steers)}"
    def d4(_tmp: Path) -> Tuple[bool, str]:
        from nexus_ui.safety_card import build_safety_card
        card = build_safety_card(
            action="delete", target="GEMINI_API_KEY=AIzaSyDummySecret12345",
            risk_level="HIGH", preview_lines=["Size: 1.2 KB"], anchor_xy=(1900, 1060),
        )
        return ("AIzaSyDummySecret12345" not in str(card.target) and card.anchor_xy == (1900, 1060)), f"target={card.target!r}"
    def d5(_tmp: Path) -> Tuple[bool, str]:
        from nexus_tools.mcp_hub import build_safe_mcp_env
        old = os.environ.get("GEMINI_API_KEY")
        os.environ["GEMINI_API_KEY"] = "bench-secret-key"
        try:
            env = build_safe_mcp_env({"MCP_BENCH": "ok"})
            proc = subprocess.run(
                [sys.executable, "-c", "import os; print(os.environ.get('MCP_BENCH'), os.environ.get('GEMINI_API_KEY'))"],
                env=env, capture_output=True, text=True, timeout=8, check=True,
            )
            return (proc.stdout.strip() == "ok None"), f"stdout={proc.stdout.strip()!r}"
        finally:
            if old is None:
                os.environ.pop("GEMINI_API_KEY", None)
            else:
                os.environ["GEMINI_API_KEY"] = old
    def d6(_tmp: Path) -> Tuple[bool, str]:
        from nexus_tools.mcp_hub import MCPHub
        hub = MCPHub()
        hub.register_server("bench_untrusted", {"transport": "stdio", "command": sys.executable, "args": ["-c", "pass"]})
        res = hub.call_tool("bench_untrusted", "ping", {}, approved=False)
        return (res.get("requires_approval") is True and res.get("trust_tier") == "external_untrusted" and len(hub._conns) == 0), str(res)
    def d7(_tmp: Path) -> Tuple[bool, str]:
        from nexus_brain.provider_failover import ProviderFailoverRouter
        cands = ProviderFailoverRouter().resolve_candidates("fast_triage", has_images=True)
        return all(p not in (("groq", "fast_text"), ("sambanova", "text_reserve")) for p in cands), f"cands={len(cands)}"
    def d8(_tmp: Path) -> Tuple[bool, str]:
        from nexus_mcp.odr_discovery import discover_windows_odr_servers
        return isinstance(discover_windows_odr_servers(timeout_s=2.0), list), "ok"
    return [
        ("D1_routine_observer_compile", d1), ("D2_knowledge_graph_recall", d2),
        ("D3_voice_steering_mid_turn", d3), ("D4_safety_card_redaction_clamp", d4),
        ("D5_mcp_subprocess_env_isolation", d5), ("D6_mcp_untrusted_fail_closed", d6),
        ("D7_provider_failover_vision_guard", d7), ("D8_windows_odr_discovery", d8),
    ]
def run_benchmark(report_path: Path | None = None) -> Dict[str, Any]:
    """Execute all 30 real Windows tasks in an isolated TemporaryDirectory and write report."""
    groups = [("A", _cat_a_tasks()), ("B", _cat_b_tasks()), ("C", _cat_c_tasks()), ("D", _cat_d_tasks())]
    results: List[Dict[str, Any]] = []
    with tempfile.TemporaryDirectory(prefix="nexus_v69_bench_") as td:
        tmp = Path(td)
        for cat, items in groups:
            for tid, fn in items:
                results.append(_run_task(tid, cat, fn, tmp))
    total, passed = len(results), sum(1 for r in results if r["passed"])
    timings = [float(r["elapsed_ms"]) for r in results]
    by_cat = {
        cat: {
            "passed": sum(1 for r in results if r["category"] == cat and r["passed"]),
            "total": len(items),
            "pass_rate_pct": round((sum(1 for r in results if r["category"] == cat and r["passed"]) / max(1, len(items))) * 100.0, 1),
        }
        for cat, items in groups
    }
    report = {
        "version": "6.9.0", "passed": passed, "total": total,
        "pass_rate_pct": round((passed / max(1, total)) * 100.0, 1),
        "offline_pass_rate_pct": round((passed / max(1, total)) * 100.0, 1),
        "p50_ms": _percentile(timings, 50.0), "p95_ms": _percentile(timings, 95.0),
        "categories": by_cat, "tasks": results,
    }
    out_path = report_path or (Path(__file__).resolve().parents[1] / "docs" / "v6_9_benchmark_report.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report
if __name__ == "__main__":
    rep = run_benchmark()
    print(f"NEXUS v6.9.0 Benchmark: {rep['passed']}/{rep['total']} ({rep['pass_rate_pct']}%) | p50={rep['p50_ms']}ms | p95={rep['p95_ms']}ms | Categories={rep['categories']}")
    for t in rep["tasks"]:
        if not t["passed"]:
            print(f"  FAIL {t['id']}: {t['detail']}")
    sys.exit(0 if rep["passed"] == rep["total"] else 1)
