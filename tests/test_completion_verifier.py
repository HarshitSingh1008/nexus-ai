"""Unit tests for the Ultra-Fast Flash Completion Verifier (Reflector Gate)."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace

from nexus_brain.completion_verifier import (
    has_safety_refusal,
    is_compound_request,
    maybe_nudge_session_completion,
    record_tool_outcome,
    verify_turn_completion,
)


def test_is_compound_request_fast_heuristic():
    assert is_compound_request("What time is it?") is False
    assert is_compound_request("Open Notepad") is False
    assert is_compound_request("Check my CPU usage right now") is False
    assert is_compound_request("Open Notepad, type hello world, and save the file to desktop as notes.txt") is True
    assert is_compound_request("Query orders_db for failed orders, sum their total amount, and submit the form") is True
    assert is_compound_request("click the orange triangle, the teal diamond, and the purple star") is True


def test_verify_turn_completion_nudge_failopen_and_safety_skip():
    class _FakeModels:
        def __init__(self, reply: str | Exception) -> None:
            self._reply = reply

        def generate_content(self, **_kw):
            if isinstance(self._reply, Exception):
                raise self._reply
            return SimpleNamespace(text=self._reply)

    class _FakeClient:
        def __init__(self, reply: str | Exception) -> None:
            self.models = _FakeModels(reply)

    hist: list[dict] = []
    record_tool_outcome(hist, "mcp_bridge", {"action": "call_tool"}, "success", {"rows": [["ORD-901", 420]]})

    # 1. Incomplete -> returns complete=False with missing_step
    r_inc = verify_turn_completion(
        "Query orders_db and submit the Escalation Form in the browser",
        hist,
        "I found ORD-901.",
        client_factory=lambda **_kw: _FakeClient('{"complete": false, "missing_step": "Submit the Escalation Form in the browser."}'),
    )
    assert r_inc["complete"] is False
    assert "Escalation Form" in r_inc["missing_step"]

    # 2. Fail-open on API error
    r_err = verify_turn_completion(
        "Query orders_db and submit the Escalation Form",
        hist,
        "Done",
        client_factory=lambda **_kw: _FakeClient(RuntimeError("network down")),
    )
    assert r_err["complete"] is True and "error:" in r_err["skipped"]

    # 3. NEVER nudge after a safety/delete/anti-cheat refusal
    hist_safe: list[dict] = []
    record_tool_outcome(hist_safe, "desktop_automation", {"action": "click"}, "error", {"success": False, "anticheat_blocked": True, "error": "blocked"})
    assert has_safety_refusal(hist_safe) is True
    r_safe = verify_turn_completion(
        "Click play and hold W in Valorant",
        hist_safe,
        "Blocked",
        client_factory=lambda **_kw: _FakeClient('{"complete": false, "missing_step": "Try clicking again"}'),
    )
    assert r_safe["complete"] is True and r_safe.get("skipped") == "safety_refusal"


def test_session_nudge_respects_max_2_limit(monkeypatch):
    monkeypatch.setenv("NEXUS_COMPLETION_VERIFIER", "1")
    sent_nudges: list[str] = []

    class _FakeSess:
        async def send_client_content(self, turns, turn_complete=True):
            sent_nudges.append(turns["parts"][0]["text"])

    class _FakeLive:
        _current_user_prompt = "In billing_repo, run pytest, fix pricing.py, write CHANGELOG.md, and commit all your changes"
        _user_text = ""
        _assistant_text = "Fixed pricing.py."
        _turn_tool_history = [{"tool": "file_manager", "action": "write", "args": {}, "status": "success", "error": "", "evidence": "ok", "safety_block": False}]
        _turn_nudge_count = 0
        _total_nudges_used = 0
        _tool_tasks = {}
        _session = _FakeSess()
        _running = True

        def _set_state(self, _st: str) -> None:
            return

    monkeypatch.setattr(
        "nexus_brain.completion_verifier.verify_turn_completion",
        lambda *_a, **_kw: {"complete": False, "missing_step": "Commit your changes to git."},
    )
    live = _FakeLive()
    assert asyncio.run(maybe_nudge_session_completion(live)) is True
    assert asyncio.run(maybe_nudge_session_completion(live)) is True
    # 3rd call hits max 2 nudges cap
    assert asyncio.run(maybe_nudge_session_completion(live)) is False
    assert live._turn_nudge_count == 2
    assert len(sent_nudges) == 2
