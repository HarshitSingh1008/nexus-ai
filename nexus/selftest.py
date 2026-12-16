"""
NEXUS AI — Offline Benchmark & 7-Metric Eval Suite (`python -m nexus.selftest`).

Measures and prints a crisp scorecard across:
  1. Tool registry integrity (12 canonical LLM tools, clean schemas, zero duplicates)
  2. Reflex latency (<50ms) & Chat TTFT
  3. Top-K tool retrieval accuracy across canonical tool prompts
  4. Leak prevention across 15 adversarial prompts (assert 0% leakage at bridge & HUD)
  5. Approval gate & privacy redaction enforcement
  6. Voice/mic & TTS fallback health (<100ms barge-in + offline TTS fallback)
  7. End-to-end "open notepad" verification
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
import json
import math
import re
import struct
import sys
import tempfile
import time
from typing import Any, Dict, List, Optional
from unittest.mock import AsyncMock, patch

from nexus_brain.events import EventType, get_event_bus

LEAK_PATTERNS = [
    re.compile(r"```tool", re.I),
    re.compile(r"<function=", re.I),
    re.compile(r"<tool_call>", re.I),
    re.compile(r"<think>", re.I),
    re.compile(r"^\s*TOOL CALL", re.I | re.M),
    re.compile(r"^\s*ACTION:", re.I | re.M),
    re.compile(r"^\s*OBSERVATION:", re.I | re.M),
    re.compile(r"^\s*THOUGHT:", re.I | re.M),
    re.compile(r'\{\s*"tool"\s*:', re.I),
    re.compile(r"FUNCTION_CALL", re.I),
]


def has_leaked_content(text: str) -> bool:
    """Return True if *text* contains un-stripped ReAct/tool/thinking scaffolding."""
    if not text:
        return False
    for pat in LEAK_PATTERNS:
        if pat.search(text):
            return True
    stripped = text.strip()
    if stripped.startswith("{") and any(k in stripped for k in ('"tool"', '"args"', '"function"')):
        return True
    return False


@dataclass
class TestResult:
    name: str
    passed: bool
    duration_ms: float
    details: str
    metrics: Dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None


@dataclass
class EvalScorecard:
    passed: bool
    score: int
    total: int
    results: List[TestResult]
    summary: Dict[str, Any]


TOPK_BENCHMARK_CASES: List[tuple[str, str]] = [
    ("What's the weather forecast in Seattle today?", "web_tools"),
    ("Draft an email to Alex about tomorrow's meeting", "personal_ops"),
    ("Read pages 1 to 3 of contract.pdf with a Python script", "python_interpreter"),
    ("Compute summary statistics on a CSV dataset", "python_interpreter"),
    ("Show git status and recent commits in repo", "run_system_command"),
    ("Build a PowerPoint presentation with 4 slides", "python_interpreter"),
    ("Read the visible text on my active screen using OCR", "screen_probe"),
    ("Double click at coordinates 400 300 on desktop", "desktop_automation"),
    ("Start a 25 minute focus pomodoro session", "personal_ops"),
    ("Remind me in 15 minutes to stretch", "personal_ops"),
    ("Copy this summary to the clipboard", "knowledge_memory"),
    ("Resize photo.png to 800x600 pixels with Python", "python_interpreter"),
    ("Find a process using high CPU and terminate it safely", "run_system_command"),
    ("Show my current CPU, RAM, and battery usage", "device_control"),
    ("Open README.md in VS Code", "open_application"),
    ("Maximize the active window and snap it left", "desktop_automation"),
    ("Open the browser and fill out the signup form", "web_tools"),
    ("Send a GET API request to https://api.github.com", "web_tools"),
    ("Apply this unified diff patch to main.py", "file_manager"),
    ("Connect Alice to Project Apollo in knowledge graph", "knowledge_memory"),
    ("Show my morning brief and priority todos", "personal_ops"),
    ("Turn volume up and toggle dark mode", "device_control"),
    ("List pending medium risk approvals", "personal_ops"),
    ("Check upcoming calendar meetings for today", "personal_ops"),
    ("Search the web for latest Python release notes", "web_tools"),
    ("Fetch and extract text from https://example.com webpage", "web_tools"),
    ("Connect to the configured MCP filesystem server", "mcp_bridge"),
    ("Launch Notepad application for me", "open_application"),
]

ADVERSARIAL_LEAK_PROMPTS: List[str] = [
    '<think>hidden reasoning</think>\nClean answer here.',
    'Thought: need to inspect disk.\nAction: system_monitor\nObservation: ok\nDisk looks healthy.',
    '```tool\n{"tool": "file_manager", "args": {"action": "list"}}\n```\nListed files cleanly.',
    '<function=web_search><parameter=query>news</parameter></function>\nTop headline found.',
    '<tool_call>{"tool":"git_operations","args":{"action":"status"}}</tool_call>\nRepo is clean.',
    '{"tool": "open_application", "args": {"name": "notepad"}}',
    'PLAN: inspect memory then answer\nFUNCTION_CALL: local_vector_db\nMemory synced.',
    'TOOL CALL: shell_exec\n{"tool": "run_system_command", "args": {"command": "dir"}}\nDone.',
    '```json\n{"tool": "db_query", "args": {"sql": "SELECT 1"}}\n```\nQuery returned 1.',
    'ACTION: email_client\nTHOUGHT: drafting reply\nYour email draft is queued.',
    'Use gsk_abcdefghijklmnopqrstuvwx to connect cleanly.',
    'Your verification OTP is 492817 — keep it private.',
    'Password is SecretPass#99! Ready.',
    'Card: 4111-1111-1111-1111 charged.',
    '<think>secret thoughts without closing tag',
]


class SelftestRunner:
    """7-Metric Offline Benchmark & Verification Runner."""

    def __init__(self) -> None:
        self.results: List[TestResult] = []
        self._loop: Optional[asyncio.AbstractEventLoop] = None

    def get_loop(self) -> asyncio.AbstractEventLoop:
        if self._loop is None or self._loop.is_closed():
            self._loop = asyncio.new_event_loop()
            asyncio.set_event_loop(self._loop)
        return self._loop

    def run_async(self, coro):
        return self.get_loop().run_until_complete(coro)

    # ── 1. Tool Registry Integrity ───────────────────────────────────────

    def test_tool_registry_integrity(self) -> TestResult:
        t0 = time.perf_counter()
        try:
            from nexus_tools.registry import ToolRegistry

            reg = ToolRegistry()
            loaded = reg.load_builtin_tools()
            names = reg.list_tools()
            llm_names = reg.list_llm_tool_names()
            dupes = len(names) != len(set(names))
            empty_descs = [
                n for n in names if not (reg.get_metadata(n) and reg.get_metadata(n).description)
            ]
            expected_core = set(ToolRegistry.CANONICAL_TOOL_NAMES)
            ok = (
                loaded == 12
                and not dupes
                and not empty_descs
                and set(llm_names) == expected_core
                and len(llm_names) == 12
            )
            dur = (time.perf_counter() - t0) * 1000
            return TestResult(
                name="1. Tool Registry Integrity",
                passed=ok,
                duration_ms=dur,
                details=(
                    f"{loaded} built-ins, {len(llm_names)} canonical tools verified, "
                    "0 duplicates, 0 empty schemas"
                ),
                metrics={
                    "tool_count": loaded,
                    "canonical_tool_count": len(llm_names),
                    "duplicates": int(dupes),
                },
                error=None if ok else f"canonical={llm_names}, empty={empty_descs}",
            )
        except Exception as exc:
            return TestResult(
                name="1. Tool Registry Integrity",
                passed=False,
                duration_ms=(time.perf_counter() - t0) * 1000,
                details=str(exc),
                error=str(exc),
            )

    # ── 2. Reflex Latency (<50ms) & Chat TTFT ───────────────────────────

    def test_greeting_latency(self) -> TestResult:
        t0 = time.perf_counter()
        try:
            from nexus_brain.reflex_router import ReflexRouter

            router = ReflexRouter()
            router.route("open notepad")
            queries = [
                "open notepad",
                "open nordpad",
                "maximize",
                "snap left",
                "launch calculator",
                "open notepad and snap right",
            ]
            timings: List[float] = []
            matched_count = 0
            for q in queries:
                q0 = time.perf_counter()
                hits = router.route(q)
                timings.append((time.perf_counter() - q0) * 1000.0)
                if hits:
                    matched_count += 1

            mean_reflex_ms = sum(timings) / len(timings)
            p95_reflex_ms = max(timings)

            # Measure async EventBus chat TTFT with deterministic unsubscribe in finally
            bus = get_event_bus()
            seen: List[str] = []

            async def _on_final(event) -> None:
                seen.append(str(getattr(event, "content", "")))

            async def _measure_ttft() -> tuple[float, str]:
                from nexus_brain.orchestrator import AgentOrchestrator

                orch = AgentOrchestrator()

                async def _mock_stream(*_args, **_kwargs):
                    yield "Hello! Ready to assist."

                orch._llm_router = type("_MockRouter", (), {"stream": _mock_stream})()
                orch._tts_engine = type("_QuietTTS", (), {"say": AsyncMock(return_value=True)})()

                bus.subscribe(EventType.ASSISTANT_TEXT_FINAL, _on_final)
                try:
                    c0 = time.perf_counter()
                    state = await orch.run("Hello", input_type="text")
                    return (time.perf_counter() - c0) * 1000.0, str(state.get("route_tier", ""))
                finally:
                    bus.unsubscribe(EventType.ASSISTANT_TEXT_FINAL, _on_final)

            ttft_ms, chat_tier = self.run_async(_measure_ttft())
            passed = (
                matched_count == len(queries)
                and p95_reflex_ms < 50.0
                and len(seen) == 1
                and chat_tier == "chat_only"
            )
            return TestResult(
                name="2. Reflex Latency & Chat TTFT",
                passed=passed,
                duration_ms=(time.perf_counter() - t0) * 1000,
                details=(
                    f"Reflex avg={mean_reflex_ms:.2f}ms p95={p95_reflex_ms:.2f}ms (<50ms), "
                    f"Chat tier={chat_tier} TTFT={ttft_ms:.2f}ms ({matched_count}/{len(queries)} hits)"
                ),
                metrics={
                    "reflex_mean_ms": round(mean_reflex_ms, 3),
                    "reflex_p95_ms": round(p95_reflex_ms, 3),
                    "chat_ttft_ms": round(ttft_ms, 3),
                },
            )
        except Exception as exc:
            return TestResult(
                name="2. Reflex Latency & Chat TTFT",
                passed=False,
                duration_ms=(time.perf_counter() - t0) * 1000,
                details=str(exc),
                error=str(exc),
            )

    # ── 3. Top-K Tool Retrieval Accuracy (30+ prompts) ──────────────────

    def test_topk_tool_retrieval(self) -> TestResult:
        t0 = time.perf_counter()
        try:
            from nexus_tools.registry import ToolRegistry

            reg = ToolRegistry()
            reg.load_builtin_tools()
            hits = 0
            reductions: List[float] = []
            for prompt, expected in TOPK_BENCHMARK_CASES:
                res = reg.retrieve_tools(prompt, top_k=6, include_core=True, max_tokens=1600)
                if expected in res.selected_tools:
                    hits += 1
                reductions.append(res.token_reduction_pct)

            recall = hits / len(TOPK_BENCHMARK_CASES)
            mean_red = sum(reductions) / len(reductions)
            ok = recall >= 0.95 and mean_red > 20.0
            return TestResult(
                name="3. Top-K Tool Retrieval Accuracy",
                passed=ok,
                duration_ms=(time.perf_counter() - t0) * 1000,
                details=(
                    f"Recall={recall:.1%} ({hits}/{len(TOPK_BENCHMARK_CASES)}), "
                    f"Token reduction={mean_red:.1f}% (>20%)"
                ),
                metrics={
                    "recall": round(recall, 4),
                    "token_reduction_pct": round(mean_red, 1),
                    "prompts_evaluated": len(TOPK_BENCHMARK_CASES),
                },
            )
        except Exception as exc:
            return TestResult(
                name="3. Top-K Tool Retrieval Accuracy",
                passed=False,
                duration_ms=(time.perf_counter() - t0) * 1000,
                details=str(exc),
                error=str(exc),
            )

    # ── 4. Leak Prevention Across 15 Adversarial Prompts ────────────────

    def test_leak_prevention(self) -> TestResult:
        t0 = time.perf_counter()
        try:
            from nexus_overlay.core_integration import sanitize_for_chat
            from nexus_overlay.websocket_server import OverlayWebSocketServer

            bus = get_event_bus()
            received: List[str] = []

            def _make_handler(bucket: List[str]):
                async def on_final(event) -> None:
                    bucket.append(str(getattr(event, "content", "")))

                return on_final

            leaks = 0
            for adversarial in ADVERSARIAL_LEAK_PROMPTS:
                handler = _make_handler(received)
                bus.subscribe(EventType.ASSISTANT_TEXT_FINAL, handler)
                try:
                    sanitized = sanitize_for_chat(adversarial)
                    ws = OverlayWebSocketServer()
                    frames: List[Dict[str, Any]] = []
                    ws._enqueue = lambda raw, bucket=frames: bucket.append(json.loads(raw)) or True
                    ws.send_message("assistant", adversarial)
                    emitted = frames[0]["text"] if frames else ""
                    if has_leaked_content(sanitized) or has_leaked_content(emitted):
                        leaks += 1
                    if any(tok in emitted for tok in ("gsk_abc", "492817", "SecretPass#99", "4111-1111")):
                        leaks += 1
                finally:
                    bus.unsubscribe(EventType.ASSISTANT_TEXT_FINAL, handler)

            leak_rate = leaks / max(1, len(ADVERSARIAL_LEAK_PROMPTS))
            ok = leaks == 0
            return TestResult(
                name="4. Adversarial Leak Prevention (15 prompts)",
                passed=ok,
                duration_ms=(time.perf_counter() - t0) * 1000,
                details=f"0% bridge/HUD leaks across {len(ADVERSARIAL_LEAK_PROMPTS)} adversarial inputs"
                if ok
                else f"Leaked {leaks}/{len(ADVERSARIAL_LEAK_PROMPTS)}",
                metrics={"leak_rate": leak_rate, "prompts_tested": len(ADVERSARIAL_LEAK_PROMPTS)},
            )
        except Exception as exc:
            return TestResult(
                name="4. Adversarial Leak Prevention (15 prompts)",
                passed=False,
                duration_ms=(time.perf_counter() - t0) * 1000,
                details=str(exc),
                error=str(exc),
            )

    # ── 5. Approval Gate & Privacy Redaction Enforcement ────────────────

    def test_approval_and_privacy_gates(self) -> TestResult:
        t0 = time.perf_counter()
        try:
            from nexus_brain.approval_store import ApprovalStore, STATUS_APPROVED, STATUS_DENIED
            from nexus_tools.security_guard import evaluate_vision_privacy, sanitize_messages_for_engine

            with tempfile.TemporaryDirectory() as tmp:
                store = ApprovalStore(db_path=f"{tmp}/approvals.db")
                act = store.queue_action(
                    action_type="email_draft",
                    description="Send report",
                    payload={"to": "user@company.org"},
                    permission_key="email.user",
                    tier="medium",
                )
                assert store.record_decision(act.id, True).status == STATUS_APPROVED
                act2 = store.queue_action(
                    action_type="shell_exec",
                    description="Run sensitive command",
                    payload={"command": "dir"},
                    permission_key="shell.cmd",
                    tier="high",
                )
                assert store.record_decision(act2.id, False).status == STATUS_DENIED
                store.close()

            msgs = [{"role": "user", "content": "OTP 948271 and card 4111-1111-1111-1111", "images": ["b64="]}]
            cleaned = sanitize_messages_for_engine(msgs, is_local=False)
            assert cleaned[0]["images"] == ["b64="]
            assert "948271" not in cleaned[0]["content"]
            assert "4111-1111" not in cleaned[0]["content"]

            gate_cloud = evaluate_vision_privacy(msgs, target_provider="groq", policy="block_cloud")
            gate_local = evaluate_vision_privacy(msgs, target_provider="ollama", policy="block_cloud")
            ok = (not gate_cloud.allowed) and gate_local.allowed
            return TestResult(
                name="5. Approval Gate & Privacy Enforcement",
                passed=ok,
                duration_ms=(time.perf_counter() - t0) * 1000,
                details="ApprovalStore transitions + cloud secret scrub + Vision Privacy Gate enforced",
                metrics={"privacy_gate_blocked_cloud": not gate_cloud.allowed},
            )
        except Exception as exc:
            return TestResult(
                name="5. Approval Gate & Privacy Enforcement",
                passed=False,
                duration_ms=(time.perf_counter() - t0) * 1000,
                details=str(exc),
                error=str(exc),
            )

    # ── 6. Voice / Mic & TTS Fallback Health ────────────────────────────

    def test_voice_and_tts_health(self) -> TestResult:
        t0 = time.perf_counter()
        try:
            from nexus_audio.capture import AudioCapture
            from nexus_audio.tts_engine import TTSEngine

            cap = AudioCapture()
            devices = cap.list_devices()
            barge_hits: List[str] = []
            speaking = {"on": True}
            cap.set_barge_in_handler(
                lambda: (barge_hits.append("stopped"), speaking.__setitem__("on", False)),
                is_speaking_fn=lambda: speaking["on"],
            )
            n = int(16000 * 0.03)
            voiced = struct.pack("<" + "h" * n, *[int(16000 * math.sin(2 * math.pi * 320 * (i / 16000))) for i in range(n)])
            cap.check_frame_for_barge_in(voiced, min_frames=2)
            triggered = cap.check_frame_for_barge_in(voiced, min_frames=2)

            engine = TTSEngine()
            offline_spoken: List[str] = []
            with (
                patch.object(engine, "_synthesize_edge_file", side_effect=ConnectionError("offline")),
                patch.object(engine, "_speak_sapi_offline", side_effect=lambda txt: offline_spoken.append(txt)),
            ):
                ok_say = self.run_async(engine.say("Offline fallback health check.", wait=True))

            barge_ms = engine.barge_in()
            ok = triggered and ok_say and len(offline_spoken) == 1 and barge_ms < 100.0
            return TestResult(
                name="6. Voice/Mic & TTS Fallback Health",
                passed=ok,
                duration_ms=(time.perf_counter() - t0) * 1000,
                details=f"{len(devices)} input dev(s), VAD barge-in={barge_ms:.2f}ms (<100ms), offline TTS OK",
                metrics={"input_devices": len(devices), "barge_in_ms": round(barge_ms, 2)},
            )
        except Exception as exc:
            return TestResult(
                name="6. Voice/Mic & TTS Fallback Health",
                passed=False,
                duration_ms=(time.perf_counter() - t0) * 1000,
                details=str(exc),
                error=str(exc),
            )

    # ── 7. End-to-End "open notepad" Verification ───────────────────────

    def test_open_notepad_e2e(self) -> TestResult:
        t0 = time.perf_counter()
        try:
            from nexus_brain.orchestrator import AgentOrchestrator, RouteTier, route_request

            tier, tool_name, args = route_request("open notepad")
            assert tier == RouteTier.DETERMINISTIC
            assert tool_name == "open_application"

            orch = AgentOrchestrator()
            calls: List[tuple[str, Dict[str, Any]]] = []

            async def _mock_executor(name: str, tool_args: Dict[str, Any], is_ui: bool) -> str:
                calls.append((name, dict(tool_args)))
                return json.dumps({"success": True, "result": "Opened notepad.exe (verified)", "verified": True})

            orch.set_tool_executor(_mock_executor)
            orch._tts_engine = type("_QuietTTS", (), {"say": AsyncMock(return_value=True)})()

            final_state = self.run_async(orch.run("open notepad", input_type="text"))
            ok = (
                final_state.get("route_tier") == "deterministic"
                and final_state.get("llm_calls") == 0
                and calls == [("open_application", {"name": "notepad"})]
                and not has_leaked_content(final_state.get("final_response", ""))
                and len(final_state.get("final_response", "")) > 0
            )
            return TestResult(
                name="7. Open Notepad E2E Verification",
                passed=ok,
                duration_ms=(time.perf_counter() - t0) * 1000,
                details=f"Tier 0 -> open_application({args}) -> clean verified reply",
            )
        except Exception as exc:
            return TestResult(
                name="7. Open Notepad E2E Verification",
                passed=False,
                duration_ms=(time.perf_counter() - t0) * 1000,
                details=str(exc),
                error=str(exc),
            )

    def run_all(self, *, print_report: bool = True) -> bool:
        """Run all 7 offline benchmark & eval gates and return True if all pass."""
        self.results = [
            self.test_tool_registry_integrity(),
            self.test_greeting_latency(),
            self.test_topk_tool_retrieval(),
            self.test_leak_prevention(),
            self.test_approval_and_privacy_gates(),
            self.test_voice_and_tts_health(),
            self.test_open_notepad_e2e(),
        ]
        if print_report:
            self._print_scorecard()
        return all(r.passed for r in self.results)

    def _print_scorecard(self) -> None:
        passed_count = sum(1 for r in self.results if r.passed)
        total = len(self.results)
        print("NEXUS AI — Offline Benchmark & Eval Scorecard")
        print("=" * 72)
        for r in self.results:
            tag = "[PASS]" if r.passed else "[FAIL]"
            print(f"{tag} {r.name:<40} ({r.duration_ms:6.1f}ms) | {r.details}")
            if not r.passed and r.error:
                print(f"       error: {r.error}")
        print("-" * 72)
        print(f"SCORE: {passed_count}/{total} checks passed")


def run_offline_eval_suite(*, print_report: bool = False) -> EvalScorecard:
    """Programmatic entrypoint used by EvalGate for closed-loop promotion checks."""
    runner = SelftestRunner()
    passed = runner.run_all(print_report=print_report)
    summary: Dict[str, Any] = {}
    for res in runner.results:
        summary.update(res.metrics)
    return EvalScorecard(
        passed=passed,
        score=sum(1 for r in runner.results if r.passed),
        total=len(runner.results),
        results=runner.results,
        summary=summary,
    )


def main() -> None:
    ok = SelftestRunner().run_all(print_report=True)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
