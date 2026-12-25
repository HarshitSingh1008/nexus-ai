"""Single-command production release gate for NEXUS AI v4.0.0."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Sequence

ROOT = Path(__file__).resolve().parent.parent
VENV_PYTHON = ROOT / "venv" / "Scripts" / "python.exe"
FROZEN_EXE = ROOT / "dist" / "NexusAI" / "NexusAI.exe"
GUI_E2E_TEST = "tests/test_e2e_windows_gauntlet.py"
LIVE_TOOLS_TEST = "tests/test_all_12_tools_live.py"
LIVE_WINDOWS_E2E_TEST = "tests/test_live_windows_e2e.py"
CHROME_GROUNDING_E2E_TEST = "tests/test_chrome_grounding_e2e.py"
PHASE3_GAUNTLET_TEST = "tests/test_phase3_gauntlet.py"
PHASE4_GAUNTLET_TEST = "tests/test_phase4_gauntlet.py"
LIVE_API_SOAK_TEST = "tests/test_live_api_soak.py"
TIER4_TEST = "tests/test_tier4_real_world.py"
OVERNIGHT_60_TEST = "tests/test_overnight_60_live.py"
BASELINE_15_TEST = "tests/test_osworld_win_baseline_15.py"
APEX_8_TEST = "tests/test_apex_8_live.py"


@dataclass
class GateResult:
    name: str
    passed: bool
    elapsed_s: float
    detail: str = ""


def build_pytest_suite_args(
    *,
    include_gui_e2e: bool = False,
    include_live_tools: bool = False,
    include_live_windows: bool = False,
    include_live_api: bool = False,
    include_tier4: bool = False,
) -> List[str]:
    args = ["-m", "pytest", "-q"]
    if not include_gui_e2e:
        args.append(f"--ignore={GUI_E2E_TEST}")
    if not include_live_tools:
        args.append(f"--ignore={LIVE_TOOLS_TEST}")
    if not include_live_windows:
        args.append(f"--ignore={LIVE_WINDOWS_E2E_TEST}")
        args.append(f"--ignore={CHROME_GROUNDING_E2E_TEST}")
        args.append(f"--ignore={PHASE3_GAUNTLET_TEST}")
        args.append(f"--ignore={PHASE4_GAUNTLET_TEST}")
    if not include_live_api:
        args.append(f"--ignore={LIVE_API_SOAK_TEST}")
    if not include_tier4:
        args.append(f"--ignore={TIER4_TEST}")
    args.append(f"--ignore={OVERNIGHT_60_TEST}")
    args.append(f"--ignore={BASELINE_15_TEST}")
    args.append(f"--ignore={APEX_8_TEST}")
    return args


def _frontend_needs_build(force: bool) -> bool:
    if force:
        return True
    dist_index = ROOT / "frontend" / "dist" / "index.html"
    if not dist_index.exists():
        return True
    dist_mtime = dist_index.stat().st_mtime
    src_dir = ROOT / "frontend" / "src"
    if not src_dir.exists():
        return False
    for path in src_dir.rglob("*"):
        if path.is_file() and path.stat().st_mtime > dist_mtime:
            return True
    return False


def _run_cmd(
    cmd: Sequence[str],
    *,
    cwd: Path = ROOT,
    shell: bool = False,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        list(cmd) if not shell else subprocess.list2cmdline(list(cmd)),
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        shell=shell,
    )


def _python_exe() -> str:
    return str(VENV_PYTHON if VENV_PYTHON.exists() else Path(sys.executable))


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="NEXUS AI v4.0.0 Production Release Gate")
    parser.add_argument("--skip-build", action="store_true", help="Skip PyInstaller executable build")
    parser.add_argument("--rebuild-frontend", action="store_true", help="Force frontend npm run build")
    parser.add_argument("--include-gui-e2e", action="store_true", help="Include GUI E2E gauntlet test")
    parser.add_argument("--live-tools", action="store_true", help="Run Gate 7: all 12 canonical tools live integration")
    parser.add_argument("--live-windows", action="store_true", help="Run Gate 8: unmocked Live Windows 11 OS & .exe gauntlet")
    parser.add_argument("--repeat", type=int, default=1, help="Repeat count for Gate 8 (--live-windows)")
    parser.add_argument("--live-api", action="store_true", help="Run Gate 9: 5-minute real Gemini Live endurance soak")
    parser.add_argument("--tier4", action="store_true", help="Run Gate 10: Tier 4 real-world hardening suite")
    parser.add_argument("--overnight-60", action="store_true", help="Run Gate 11: 60-scenario real Gemini Live mastery suite")
    parser.add_argument("--apex-8", action="store_true", help="Run Apex 8 end-to-end live suite")
    parser.add_argument("--full-ship", action="store_true", help="Run all 10 gates (--rebuild-frontend --live-tools --live-windows --repeat 5 --live-api --tier4)")
    parsed = parser.parse_args(argv)
    if parsed.full_ship:
        parsed.rebuild_frontend = True
        parsed.live_tools = True
        parsed.live_windows = True
        parsed.repeat = 5
        parsed.live_api = True
        parsed.tier4 = True
    return parsed


def _print_summary(results: List[GateResult]) -> None:
    print("\n" + "=" * 72)
    print(f"{'Gate':<38} {'Status':<8} {'Time':>8}  {'Detail'}")
    print("-" * 72)
    for r in results:
        status = "PASS" if r.passed else "FAIL"
        print(f"{r.name:<38} {status:<8} {r.elapsed_s:>6.2f}s  {r.detail}")
    print("=" * 72)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    py = _python_exe()
    results: List[GateResult] = []

    def fail_out(res: GateResult, proc: Optional[subprocess.CompletedProcess[str]] = None) -> int:
        results.append(res)
        if proc is not None:
            if proc.stdout:
                print(proc.stdout[-3000:])
            if proc.stderr:
                print(proc.stderr[-3000:], file=sys.stderr)
        _print_summary(results)
        return 1

    # Gate 1 — Static Lint
    t0 = time.perf_counter()
    p1 = _run_cmd([py, "-m", "ruff", "check", "."])
    if p1.returncode != 0:
        return fail_out(GateResult("1. Static Lint (ruff check .)", False, time.perf_counter() - t0, "ruff failed"), p1)
    results.append(GateResult("1. Static Lint (ruff check .)", True, time.perf_counter() - t0, "All checks passed"))

    # Gate 2 — Fast Core Contracts
    t0 = time.perf_counter()
    p2 = _run_cmd([
        py, "-m", "pytest",
        "tests/test_architecture_modularity.py",
        "tests/test_chaos_runtime.py",
        "tests/test_concurrency_stress.py",
        "tests/test_tool_contracts.py",
        "tests/test_win_driver.py",
        "tests/test_production_hardening.py",
        "tests/test_audit_fixes.py",
        "tests/test_release_gate.py",
        "-v",
    ])
    if p2.returncode != 0:
        return fail_out(GateResult("2. Fast Core Contracts", False, time.perf_counter() - t0, "contract tests failed"), p2)
    results.append(GateResult("2. Fast Core Contracts", True, time.perf_counter() - t0, "contracts passed"))

    # Gate 3 — Full Headless Regression Suite
    t0 = time.perf_counter()
    p3 = _run_cmd([
        py,
        *build_pytest_suite_args(
            include_gui_e2e=args.include_gui_e2e,
            include_live_tools=False,
            include_live_windows=False,
            include_live_api=False,
        ),
    ])
    last_line = next((ln.strip() for ln in reversed((p3.stdout or "").splitlines()) if ln.strip()), "")
    if p3.returncode != 0:
        return fail_out(GateResult("3. Full Headless Regression Suite", False, time.perf_counter() - t0, last_line), p3)
    results.append(GateResult("3. Full Headless Regression Suite", True, time.perf_counter() - t0, last_line))

    # Gate 4 — Frontend Freshness & Build
    t0 = time.perf_counter()
    if _frontend_needs_build(args.rebuild_frontend):
        npm_cmd = ["npm.cmd" if os.name == "nt" else "npm", "run", "build"]
        p4 = _run_cmd(npm_cmd, cwd=ROOT / "frontend", shell=(os.name == "nt"))
        if p4.returncode != 0:
            return fail_out(GateResult("4. Frontend Freshness & Build", False, time.perf_counter() - t0, "npm build failed"), p4)
        results.append(GateResult("4. Frontend Freshness & Build", True, time.perf_counter() - t0, "rebuilt frontend/dist"))
    else:
        results.append(GateResult("4. Frontend Freshness & Build", True, time.perf_counter() - t0, "frontend/dist fresh"))

    # Gate 5 — Frozen Executable Build
    t0 = time.perf_counter()
    if args.skip_build:
        results.append(GateResult("5. Frozen Executable Build", True, time.perf_counter() - t0, "skipped (--skip-build)"))
    else:
        p5 = _run_cmd([py, "-m", "PyInstaller", "--noconfirm", "NexusAI.spec"])
        if p5.returncode != 0:
            return fail_out(GateResult("5. Frozen Executable Build", False, time.perf_counter() - t0, "PyInstaller failed"), p5)
        size_mb = FROZEN_EXE.stat().st_size / (1024 * 1024) if FROZEN_EXE.exists() else 0.0
        results.append(GateResult("5. Frozen Executable Build", True, time.perf_counter() - t0, f"NexusAI.exe ({size_mb:.1f} MB)"))

    # Gate 6 — Frozen Binary Contract Verification
    t0 = time.perf_counter()
    if not FROZEN_EXE.exists():
        return fail_out(GateResult("6. Frozen Binary Verification", False, time.perf_counter() - t0, "NexusAI.exe missing"))
    p_help = _run_cmd([str(FROZEN_EXE), "--help"])
    if p_help.returncode != 0:
        return fail_out(GateResult("6. Frozen Binary Verification", False, time.perf_counter() - t0, "--help failed"), p_help)
    p_self = _run_cmd([str(FROZEN_EXE), "--selftest"])
    combined = (p_self.stdout or "") + "\n" + (p_self.stderr or "")
    checks = (
        p_self.returncode == 0,
        "Effective runtime config" in combined,
        "[FAIL]" not in combined,
        "ToolRegistry loaded 12 canonical tools" in combined,
        "[PASS] UIA screen_probe(action='foreground')" in combined,
        "Task was destroyed" not in combined,
    )
    if not all(checks):
        return fail_out(GateResult("6. Frozen Binary Verification", False, time.perf_counter() - t0, "--selftest contract failed"), p_self)
    results.append(GateResult("6. Frozen Binary Verification", True, time.perf_counter() - t0, "--help & --selftest PASS"))

    # Gate 7 — All 12 Canonical Tools Live Integration (optional)
    if args.live_tools:
        t0 = time.perf_counter()
        p7 = _run_cmd([py, "-m", "pytest", LIVE_TOOLS_TEST, "-v"])
        last7 = next((ln.strip() for ln in reversed((p7.stdout or "").splitlines()) if ln.strip()), "")
        if p7.returncode != 0:
            return fail_out(GateResult("7. All 12 Tools Live Integration", False, time.perf_counter() - t0, last7 or "failed"), p7)
        results.append(GateResult("7. All 12 Tools Live Integration", True, time.perf_counter() - t0, last7 or "PASS"))

    # Gate 8 — Unmocked Live Windows 11 OS, UWP/DPI & .exe Gauntlet (optional)
    if args.live_windows:
        t0 = time.perf_counter()
        repeats = max(1, int(args.repeat or 1))
        last8 = ""
        for idx in range(1, repeats + 1):
            p8 = _run_cmd([py, "-m", "pytest", LIVE_WINDOWS_E2E_TEST, CHROME_GROUNDING_E2E_TEST, "-v"])
            last8 = next((ln.strip() for ln in reversed((p8.stdout or "").splitlines()) if ln.strip()), "")
            if p8.returncode != 0:
                return fail_out(
                    GateResult(f"8. Live Windows 11 Gauntlet (x{repeats})", False, time.perf_counter() - t0, f"run {idx}/{repeats} failed: {last8}"),
                    p8,
                )
            if idx < repeats:
                time.sleep(1.5)
        results.append(GateResult(f"8. Live Windows 11 Gauntlet (x{repeats})", True, time.perf_counter() - t0, f"{repeats}x PASS ({last8})"))

    # Gate 9 — 5-Minute Real Gemini Live Endurance Soak (optional)
    if args.live_api:
        t0 = time.perf_counter()
        p9 = _run_cmd([py, "-m", "pytest", LIVE_API_SOAK_TEST, "-v", "-s"])
        last9 = next((ln.strip() for ln in reversed((p9.stdout or "").splitlines()) if ln.strip()), "")
        if p9.returncode != 0:
            return fail_out(GateResult("9. Gemini Live 5-Min Endurance Soak", False, time.perf_counter() - t0, last9 or "failed"), p9)
        results.append(GateResult("9. Gemini Live 5-Min Endurance Soak", True, time.perf_counter() - t0, last9 or "PASS"))

    # Gate 10 — Tier 4 Real-World Hardening (optional)
    if args.tier4:
        t0 = time.perf_counter()
        p10 = _run_cmd([py, "-m", "pytest", TIER4_TEST, "-v"])
        last10 = next((ln.strip() for ln in reversed((p10.stdout or "").splitlines()) if ln.strip()), "")
        if p10.returncode != 0:
            return fail_out(GateResult("10. Tier 4 Real-World Hardening", False, time.perf_counter() - t0, last10 or "failed"), p10)
        results.append(GateResult("10. Tier 4 Real-World Hardening", True, time.perf_counter() - t0, last10 or "PASS"))

    # Gate 11 — 60-Scenario Real Gemini Live Mastery Suite (optional)
    if args.overnight_60:
        t0 = time.perf_counter()
        p11 = _run_cmd([py, "-m", "pytest", OVERNIGHT_60_TEST, "-v", "-s"])
        last11 = next((ln.strip() for ln in reversed((p11.stdout or "").splitlines()) if ln.strip()), "")
        if p11.returncode != 0:
            return fail_out(GateResult("11. Overnight 60-Scenario Live", False, time.perf_counter() - t0, last11 or "failed"), p11)
        results.append(GateResult("11. Overnight 60-Scenario Live", True, time.perf_counter() - t0, last11 or "PASS"))

    if args.apex_8:
        t0 = time.perf_counter()
        p12 = _run_cmd([py, "-m", "pytest", APEX_8_TEST, "-v", "-s"])
        last12 = next((ln.strip() for ln in reversed((p12.stdout or "").splitlines()) if ln.strip()), "")
        if p12.returncode != 0:
            return fail_out(GateResult("Apex 8 Live Suite", False, time.perf_counter() - t0, last12 or "failed"), p12)
        results.append(GateResult("Apex 8 Live Suite", True, time.perf_counter() - t0, last12 or "PASS"))

    _print_summary(results)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
