"""Unit tests for scripts/release_gate.py CLI flags and headless defaults."""

from __future__ import annotations

import pytest


def test_release_gate_flags_and_headless_default():
    from scripts import release_gate

    args_default = release_gate.parse_args([])
    assert args_default.skip_build is False
    assert args_default.rebuild_frontend is False
    assert args_default.include_gui_e2e is False

    suite_args = release_gate.build_pytest_suite_args(include_gui_e2e=args_default.include_gui_e2e)
    assert "--ignore=tests/test_e2e_windows_gauntlet.py" in suite_args

    args_skip = release_gate.parse_args(["--skip-build", "--rebuild-frontend"])
    assert args_skip.skip_build is True
    assert args_skip.rebuild_frontend is True

    suite_gui = release_gate.build_pytest_suite_args(include_gui_e2e=True)
    assert "--ignore=tests/test_e2e_windows_gauntlet.py" not in suite_gui

    with pytest.raises(SystemExit) as exc_info:
        release_gate.parse_args(["--help"])
    assert exc_info.value.code == 0
