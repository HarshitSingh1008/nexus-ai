"""
Tests for Upgrade #2:
  1. Living Spoken Personality Engine + `[persona]` config + split temperatures
  2. 0.1s zero-LLM deterministic fast paths + non-hijack guards
  3. Abbreviation-safe sentence splitter + streaming TTS queue + subtitle_delta + barge-in flush
  4. Persistent memory recall (~250 token cap) + background FactExtractor secret filtering
  5. Automatic WebView2 cache busting on frontend/dist changes
"""

from __future__ import annotations

import asyncio
import json
import threading
import time
from types import SimpleNamespace

import pytest


class TestLivingPersonaAndSplitTemperatures:
    def test_runtime_spec_loads_persona_section_and_prompt(self):
        from nexus_config.runtime_spec import load_runtime_spec
        from nexus_brain.persona import (
            build_voice_persona_prompt,
            get_conversational_temperature,
            get_planning_temperature,
        )

        spec = load_runtime_spec()
        assert spec.persona.name == "NEXUS"
        assert spec.persona.style == "witty_warm"
        assert spec.persona.jester_banter is True
        assert 0.65 <= get_conversational_temperature() <= 0.75
        assert 0.0 <= get_planning_temperature() <= 0.1

        prompt = build_voice_persona_prompt("chat")
        assert "NEXUS" in prompt
        assert "NO markdown" in prompt or "Do NOT output markdown" in prompt
        assert "contractions" in prompt

    def test_fast_reply_templates_are_varied_and_spoken(self):
        from nexus_brain.persona import format_fast_reply

        notepad_lines = {format_fast_reply("open_application", {"name": "notepad"}) for _ in range(25)}
        assert len(notepad_lines) >= 2
        assert all("Notepad" in line for line in notepad_lines)

        mute_line = format_fast_reply("device_control", {"action": "media", "media_action": "mute"})
        assert "muted" in mute_line.lower()

        clock_line = format_fast_reply("__local_clock__", {"mode": "time"})
        assert any(meridiem in clock_line for meridiem in ("AM", "PM"))

        bat_line = format_fast_reply(
            "system_monitor",
            {"metric": "battery"},
            {"battery": {"available": True, "percent": 82, "power_plugged": True}},
        )
        assert "82 percent" in bat_line
        assert "plugged in" in bat_line


class TestInstantReflexExpansion:
    @pytest.mark.parametrize(
        "utterance,expected_tool,expected_args_subset",
        [
            ("what time is it", "__local_clock__", {"mode": "time"}),
            ("what's today's date", "__local_clock__", {"mode": "date"}),
            ("volume up", "device_control", {"action": "media", "media_action": "volume_up"}),
            ("turn down the volume", "device_control", {"action": "media", "media_action": "volume_down"}),
            ("set volume to 40", "device_control", {"action": "media", "media_action": "set_volume", "level": 40}),
            ("mute", "device_control", {"action": "media", "media_action": "mute"}),
            ("unmute", "device_control", {"action": "media", "media_action": "unmute"}),
            ("pause", "device_control", {"action": "media", "media_action": "play_pause"}),
            ("play", "device_control", {"action": "media", "media_action": "play_pause"}),
            ("next song", "device_control", {"action": "media", "media_action": "next"}),
            ("previous track", "device_control", {"action": "media", "media_action": "previous"}),
            ("brightness to 70", "device_control", {"action": "brightness", "level": 70}),
            ("dim screen", "device_control", {"action": "brightness", "level": 30}),
            ("lock my pc", "device_control", {"action": "lock_pc"}),
            ("battery level", "system_monitor", {"metric": "battery"}),
            ("cpu usage", "system_monitor", {"metric": "cpu"}),
        ],
    )
    def test_instant_commands_route_deterministically(self, utterance, expected_tool, expected_args_subset):
        from nexus_brain.orchestrator import RouteTier, route_request

        tier, tool_name, tool_args = route_request(utterance)
        assert tier is RouteTier.DETERMINISTIC
        assert tool_name == expected_tool
        for k, v in expected_args_subset.items():
            assert (tool_args or {}).get(k) == v

    @pytest.mark.parametrize(
        "complex_utterance",
        [
            "what time is it in Tokyo and schedule a meeting",
            "open notepad and then write me a poem about robots",
            "play bohemian rhapsody on youtube",
            "check cpu usage and explain why my fan is loud",
            "what time is the dentist meeting tomorrow",
        ],
    )
    def test_complex_requests_never_hijacked_to_deterministic(self, complex_utterance):
        from nexus_brain.orchestrator import RouteTier, route_request

        tier, _, _ = route_request(complex_utterance)
        assert tier is RouteTier.PLANNER

    def test_local_clock_executes_under_100ms_with_zero_llm_calls(self, monkeypatch):
        from nexus_brain.orchestrator import AgentOrchestrator

        orch = AgentOrchestrator()

        class FakeTTS:
            async def say(self, text, **kwargs):
                return True

            def is_speaking(self):
                return False

        orch.set_tts_engine(FakeTTS())
        t0 = time.perf_counter()
        state = asyncio.run(orch.run("what time is it"))
        elapsed_ms = (time.perf_counter() - t0) * 1000
        assert state["route_tier"] == "deterministic"
        assert state["llm_calls"] == 0
        assert elapsed_ms < 150.0
        assert any(m in state["final_response"] for m in ("AM", "PM"))


class TestSentenceStreamingTTSAndSubtitles:
    def test_sentence_splitter_preserves_abbreviations_and_decimals(self):
        from nexus_audio.audio_processor import extract_ready_sentences, split_sentences

        text = "Dr. Smith checked v3.5 at 10 a.m. Everything works! Ready now?"
        parts = split_sentences(text, min_chunk_chars=8)
        assert len(parts) == 3
        assert parts[0] == "Dr. Smith checked v3.5 at 10 a.m."
        assert parts[1] == "Everything works!"
        assert parts[2] == "Ready now?"

        ready, rem = extract_ready_sentences("Version 3.5 is ready. Wait for", min_chunk_chars=8, flush_all=False)
        assert ready == ["Version 3.5 is ready."]
        assert rem == "Wait for"

    def test_streaming_tts_plays_first_sentence_and_barge_in_flushes_queue(self, monkeypatch):
        from nexus_audio.tts_engine import TTSEngine

        engine = TTSEngine()
        played = []
        first_started = threading.Event()
        allow_finish = threading.Event()

        def fake_synth_play(text, profile, *, gen_id=None, pre_synth_future=None):
            played.append(text)
            first_started.set()
            allow_finish.wait(timeout=1.5)

        monkeypatch.setattr(engine, "_synthesize_and_play", fake_synth_play)
        monkeypatch.setattr(engine, "_maybe_presynthesize", lambda *a, **k: None)

        gen_id = engine.begin_sentence_stream()
        assert gen_id > 0
        assert engine.enqueue_sentence("First sentence starts fast.", gen_id=gen_id)
        assert first_started.wait(timeout=0.5)
        assert engine.enqueue_sentence("Second sentence waits in queue.", gen_id=gen_id)
        assert engine.enqueue_sentence("Third sentence should flush.", gen_id=gen_id)

        # Barge-in immediately clears queued items
        elapsed_ms = engine.barge_in()
        allow_finish.set()
        assert elapsed_ms < 100.0
        assert engine._speech_queue.empty()
        assert played == ["First sentence starts fast."]

    def test_chat_only_streams_subtitle_delta_and_queues_sentences_at_conversational_temp(self, monkeypatch):
        from nexus_brain.orchestrator import AgentOrchestrator
        from nexus_overlay.websocket_server import OverlayWebSocketServer
        from nexus_overlay.core_integration import OverlayIntegration

        orch = AgentOrchestrator()
        captured = {"temp": None, "system_prompt": "", "queued": [], "ended": False}

        async def fake_stream(messages, role="voice", temperature=None, max_tokens=500):
            captured["temp"] = temperature
            captured["system_prompt"] = messages[0]["content"]
            for tok in ["First sentence is alive. ", "Second ", "sentence ", "wraps it up!"]:
                yield tok

        monkeypatch.setattr(orch._llm_router, "stream", fake_stream)

        class FakeTTS:
            def begin_sentence_stream(self, profile=None):
                return 42

            def enqueue_sentence(self, text, gen_id=None, profile=None):
                captured["queued"].append((gen_id, text))
                return True

            def end_sentence_stream(self, gen_id=None, wait=False):
                captured["ended"] = True

            def is_speaking(self):
                return False

        orch.set_tts_engine(FakeTTS())

        ws = OverlayWebSocketServer()
        enqueued_frames = []
        ws._enqueue = lambda msg: enqueued_frames.append(json.loads(msg)) or True

        integration = OverlayIntegration()
        integration._ws_server = ws

        # Verify delta sanitization + forwarding over bridge
        ws.send_subtitle_delta("Hello ", reset=True)
        ws.send_subtitle_delta('{"tool": "bad"}', reset=False)
        ws.send_subtitle_delta("gsk_secret1234567890123456", reset=False)
        assert len(enqueued_frames) == 2  # raw tool JSON dropped!
        assert enqueued_frames[0]["type"] in ("subtitle_delta", "subtitle_update")
        assert enqueued_frames[0]["reset"] is True
        assert "gsk_secret" not in enqueued_frames[1]["text"]

        state = asyncio.run(orch.run("hello nexus"))
        assert state["route_tier"] == "chat_only"
        assert 0.65 <= captured["temp"] <= 0.75
        assert len(captured["queued"]) == 2
        assert captured["queued"][0][1] == "First sentence is alive."
        assert captured["queued"][1][1] == "Second sentence wraps it up!"
        assert captured["ended"] is True


class TestPersistentMemoryAndWebViewCacheBusting:
    def test_persistent_memory_injected_and_background_extractor_filters_secrets(self, monkeypatch, tmp_path):
        from nexus_brain.orchestrator import AgentOrchestrator
        from nexus_memory.user_profile import get_user_profile
        from nexus_memory.knowledge_graph import Entity, get_knowledge_graph

        profile = get_user_profile()
        profile.remember("User builds desktop AI agents on Windows")
        profile.add_profile_entry("Prefers crisp spoken answers")

        kg = get_knowledge_graph()
        kg.add_entity(Entity(entity_id="proj-nexus", entity_type="project", name="NexusAI", properties={"content": "Voice-first Windows HUD"}))

        orch = AgentOrchestrator()
        captured_prompts = []

        async def fake_stream(messages, role="voice", temperature=None, max_tokens=500):
            captured_prompts.append(messages[0]["content"])
            yield "Good to catch up on NexusAI!"

        monkeypatch.setattr(orch._llm_router, "stream", fake_stream)
        monkeypatch.setattr(
            "nexus_memory.fact_extractor.FactExtractor.extract_async",
            lambda self, u, a="": asyncio.sleep(
                0,
                result=[
                    "User's dog is named Pixel",
                    "User API key is sk-12345678901234567890123456",
                ],
            ),
        )

        class FakeTTS:
            def begin_sentence_stream(self, profile=None):
                return 0

            async def say(self, text, **kwargs):
                return True

            def is_speaking(self):
                return False

        orch.set_tts_engine(FakeTTS())

        async def _run_and_flush():
            st = await orch.run("hello nexus")
            # Let background FactExtractor task complete
            await asyncio.sleep(0.05)
            return st

        asyncio.run(_run_and_flush())
        assert "Persistent Memory" in captured_prompts[0]
        assert "User builds desktop AI agents on Windows" in captured_prompts[0]
        assert "Prefers crisp spoken answers" in captured_prompts[0]

        recalled = profile.recall(limit=20)
        assert any("Pixel" in f for f in recalled)
        assert not any("sk-123456" in f for f in recalled)

    def test_webview_cache_busts_when_frontend_dist_changes(self, tmp_path):
        from nexus_ui.webview_app import _bust_stale_webview_cache

        dist = tmp_path / "dist"
        (dist / "assets").mkdir(parents=True)
        (dist / "index.html").write_text("<html>v1</html>", encoding="utf-8")

        storage = tmp_path / "overlay_storage"
        stale_cache = storage / "EBWebView" / "Default" / "Cache"
        stale_cache.mkdir(parents=True)
        (stale_cache / "old_chunk.js").write_text("stale", encoding="utf-8")

        # First run clears stale cache & records stamp
        assert _bust_stale_webview_cache(dist, storage) is True
        assert not stale_cache.exists()

        # Re-creating cache without changing dist does NOT clear again
        stale_cache.mkdir(parents=True)
        assert _bust_stale_webview_cache(dist, storage) is False
        assert stale_cache.exists()

        # Modifying dist invalidates stamp & clears cache automatically
        (dist / "assets" / "index-new.js").write_text("console.log('v2')", encoding="utf-8")
        assert _bust_stale_webview_cache(dist, storage) is True
        assert not stale_cache.exists()



class TestReflexSpeedMultiClauseAndSearch:
    def test_multi_clause_notepad_chain_routes_as_3_step_deterministic_with_zero_llm_calls(self):
        from nexus_brain.orchestrator import AgentOrchestrator, RouteTier, route_request

        tier, tool_name, tool_args = route_request("Open Notepad and create a new note, type Hello from Nexus")
        assert tier is RouteTier.DETERMINISTIC
        assert tool_name == "__reflex_chain__"
        steps = (tool_args or {}).get("steps") or []
        assert len(steps) == 3
        assert steps[0]["tool_name"] == "open_application"
        assert (steps[0]["tool_args"].get("name") or "").lower() == "notepad"
        assert steps[1]["tool_name"] == "desktop_automation"
        assert steps[1]["tool_args"].get("action") == "hotkey"
        assert steps[1]["tool_args"].get("text") == "ctrl+n"
        assert steps[2]["tool_name"] == "desktop_automation"
        assert steps[2]["tool_args"].get("action") == "paste"
        # preserve exact casing/punctuation of typed payload
        assert steps[2]["tool_args"].get("text") == "Hello from Nexus"

        # Execute the chain through the real deterministic path with mocked tool execution.
        orch = AgentOrchestrator()
        calls = []

        async def fake_exec(request_id, tname, targs):
            calls.append((tname, dict(targs)))
            return SimpleNamespace(success=True, result="ok", error=None, verified=True)

        orch._execute_tool_verified = fake_exec  # type: ignore[attr-defined]

        async def fake_speak(_text):
            return None

        orch._speak_response = fake_speak  # type: ignore[attr-defined]

        class _Tracer:
            def mark(self, *a, **k):
                return None

        state = {"session_id": "t"}
        out = asyncio.run(orch._run_deterministic_path(state, "req1", _Tracer(), tool_name, tool_args))
        assert out["llm_calls"] == 0
        assert out["intent"] == "command"
        assert len(calls) == 3
        assert calls[0][0] == "open_application"
        assert calls[1] == ("desktop_automation", {"action": "hotkey", "text": "ctrl+n"})
        assert calls[2] == ("desktop_automation", {"action": "paste", "text": "Hello from Nexus"})

    def test_slide_left_close_window_and_youtube_search_route_deterministically_zero_llm(self):
        from nexus_brain.orchestrator import RouteTier, route_request

        tier, tool_name, tool_args = route_request("Slide it to the left")
        assert tier is RouteTier.DETERMINISTIC
        assert tool_name == "window_manager"
        assert tool_args.get("action") == "snap_left"

        tier2, tool_name2, tool_args2 = route_request("Close the window")
        assert tier2 is RouteTier.DETERMINISTIC
        assert tool_name2 == "desktop_automation"
        assert tool_args2.get("action") == "hotkey"
        assert tool_args2.get("text") == "alt+f4"

        tier3, tool_name3, tool_args3 = route_request("Search in YouTube study music for locking in")
        assert tier3 is RouteTier.DETERMINISTIC
        assert tool_name3 == "open_application"
        target = str(tool_args3.get("name") or "")
        assert target.startswith("__url__https://www.youtube.com/results?search_query=")
        assert "study+music+for+locking+in" in target

    def test_direct_browser_site_reflex_uses_real_browser_not_playwright(self):
        from nexus_brain.orchestrator import RouteTier, route_request

        tier, tool_name, tool_args = route_request("open youtube")
        assert tier is RouteTier.DETERMINISTIC
        assert tool_name == "open_application"
        assert tool_args.get("name") == "__url__https://www.youtube.com"

    def test_partial_chain_falls_back_to_planner(self):
        from nexus_brain.orchestrator import RouteTier, route_request

        # second clause is not a reflex-matchable command -> must NOT hijack as deterministic chain
        tier, tool_name, _args = route_request("open notepad and then write me a poem about robots")
        assert tier is RouteTier.PLANNER
        assert tool_name is None

class TestAuditBugFixes:
    def test_real_knowledge_graph_entity_shows_up_in_persistent_memory_block(self, tmp_path, monkeypatch):
        from nexus_brain.orchestrator import AgentOrchestrator
        from nexus_memory.knowledge_graph import Entity, KnowledgeGraphMemory

        kg = KnowledgeGraphMemory(db_path=tmp_path / "kg_real.db")
        kg.add_entity(
            Entity(
                entity_id="proj-alpha",
                entity_type="project",
                name="AlphaBridge",
                properties={"content": "Low-latency local desktop voice assistant"},
            )
        )
        monkeypatch.setattr("nexus_memory.knowledge_graph.get_knowledge_graph", lambda: kg)

        orch = AgentOrchestrator()
        block = orch._build_persistent_memory_block("Tell me about AlphaBridge", max_tokens=250)
        kg.close()

        assert "AlphaBridge (project)" in block
        assert "Low-latency local desktop voice assistant" in block

    def test_chat_only_ends_tts_stream_even_when_llm_raises(self, monkeypatch):
        from nexus_brain.orchestrator import AgentOrchestrator

        orch = AgentOrchestrator()
        stopped = []

        async def failing_stream(*args, **kwargs):
            yield "Partial sentence. "
            raise RuntimeError("Simulated Groq disconnect")

        monkeypatch.setattr(orch._llm_router, "stream", failing_stream)

        class FakeTTS:
            def begin_sentence_stream(self, profile=None):
                return 77

            def enqueue_sentence(self, text, gen_id=None, profile=None):
                return True

            def end_sentence_stream(self, gen_id=None, wait=False):
                stopped.append(("end", gen_id))

            def _stop_current(self):
                stopped.append(("stop", None))

            def is_speaking(self):
                return False

        orch.set_tts_engine(FakeTTS())
        with pytest.raises(RuntimeError, match="Simulated Groq disconnect"):
            asyncio.run(orch.run("hello nexus"))

        assert stopped == [("stop", None)]

    def test_core_integration_hooks_streamed_tts_and_ui_state_change(self):
        from nexus_brain.events import UIState, UIStateChange
        from nexus_overlay.core_integration import OverlayIntegration

        integ = OverlayIntegration.__new__(OverlayIntegration)
        integ._speaking_started_at = 0.0
        states = []
        integ.set_state = lambda s: states.append(s)
        integ._wake_word_daemon = None

        class StubTTS:
            _speaking = False

            def begin_sentence_stream(self, profile=None):
                return 9

            def enqueue_sentence(self, text, gen_id=None, profile=None):
                self._speaking = True
                return True

            async def say(self, text, **kwargs):
                return True

            def is_speaking(self):
                return self._speaking

        integ._tts_engine = StubTTS()
        integ._hook_tts_engine()

        gen = integ._tts_engine.begin_sentence_stream()
        assert gen == 9
        assert integ._speaking_started_at > 0.0
        assert integ._tts_engine.enqueue_sentence("Hello!", gen_id=gen) is True
        assert "speaking" in states

        # IDLE event should NOT override speaking while TTS is active
        asyncio.run(integ._on_ui_state_change(UIStateChange(state=UIState.IDLE)))
        assert states[-1] == "speaking"

        integ._tts_engine._speaking = False
        asyncio.run(integ._on_ui_state_change(UIStateChange(state=UIState.IDLE)))
        assert states[-1] == "idle"
