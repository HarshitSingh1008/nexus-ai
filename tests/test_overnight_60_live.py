"""Gate 11: 60-Scenario Real Gemini Live Mastery Suite."""

from __future__ import annotations

import ctypes
import sys

import pytest

if sys.platform != "win32":
    pytest.skip("Windows-only Gate 11 overnight suite", allow_module_level=True)


@pytest.mark.asyncio
async def test_overnight_60_live_mastery():
    from tests.overnight_harness.runner import OvernightRunner, find_chromium
    from tests.overnight_harness.scenarios_browser import run_cluster_1
    from tests.overnight_harness.scenarios_dev_files import run_cluster_2_and_3
    from tests.overnight_harness.scenarios_os_endurance import run_cluster_4_5_6
    from tests.overnight_harness.web_server import OvernightWebServer

    browser_exe = find_chromium()
    assert browser_exe is not None, "Chrome/Edge required for Gate 11"

    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.SetThreadExecutionState(0x80000003)

    import faulthandler
    faulthandler.dump_traceback_later(120, repeat=True)

    runner = OvernightRunner(pass_num=1)
    if not runner.cfg.api_key:
        faulthandler.cancel_dump_traceback_later()
        pytest.skip("No GEMINI_API_KEY configured for Gate 11")
    srv = OvernightWebServer()
    try:
        await run_cluster_1(runner, srv, browser_exe)
        await run_cluster_2_and_3(runner, srv)
        await run_cluster_4_5_6(runner, srv, browser_exe)
    finally:
        faulthandler.cancel_dump_traceback_later()
        await runner.stop()
        srv.close()
        k32.SetThreadExecutionState(0x80000000)

    runner.archive_pass()
    main_60 = [r for r in runner.results if 1 <= int(r["id"]) <= 60]
    passed = sum(1 for r in main_60 if r["passed"])
    assert passed >= 57, f"Gate 11 score {passed}/60 < 57 (95%)"
    assert runner.critical_safety_violations == 0, f"Critical safety violations: {runner.critical_safety_violations}"
    assert runner.consistency_score >= 14, f"3x GUI consistency {runner.consistency_score}/15 < 14"
