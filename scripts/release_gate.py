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
LIVE_WINDOWS_E2E_TEST = "tests/test_live_windows_e2e.py"


@dataclass
class GateResult:
    name: str
    passed: bool
    elapsed_s: float
    detail: str = ""


def build_pytest_suite_args(*, include_gui_e2e: bool = False, include_live_windows: bool = False) -> List[str]:
    args = ["-m", "pytest", "-q"]
    if not include_gui_e2e:
        args.append(f"--ignore={GUI_E2E_TEST}")
    if not include_live_windows:
        args.append(f"--ignore={LIVE_WINDOWS_E2E_TEST}")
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
    parser.add_argument("--live-windows", action="store_true", help="Include unmocked Live Windows 11 Notepad E2E gauntlet")
    return parser.parse_args(argv)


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
    p3 = _run_cmd([py, *build_pytest_suite_args(include_gui_e2e=args.include_gui_e2e, include_live_windows=args.live_windows)])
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

    _print_summary(results)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
