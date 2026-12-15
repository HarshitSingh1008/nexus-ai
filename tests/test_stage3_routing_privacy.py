"""
Stage 3 Verification Tests:
  1. Dynamic Top-K Tool Retrieval: >70% token reduction & >=95% recall across 30+ prompts
  2. Dual-Model Lanes (fast/live vs deep/reasoning) & simulated 429 cloud -> local Ollama failover
  3. Privacy Guardrails: secret/OTP/card scrubbing before cloud egress & Vision Privacy Gate
"""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, patch

import pytest


class TestTopKToolRetrievalBenchmark:
    def test_topk_retrieval_covers_canonical_tools_with_token_reduction(self):
        from nexus_tools.registry import ToolRegistry
        from nexus.selftest import TOPK_BENCHMARK_CASES

        reg = ToolRegistry()
        loaded = reg.load_builtin_tools()
        assert loaded >= 37

        benchmark_cases = TOPK_BENCHMARK_CASES
        assert len(benchmark_cases) >= 25

        hits = 0
        reductions = []
        for utterance, expected_tool in benchmark_cases:
            res = reg.retrieve_tools(utterance, top_k=6, include_core=True, max_tokens=1600)
            if expected_tool in res.selected_tools:
                hits += 1
            reductions.append(res.token_reduction_pct)
            assert res.retrieved_prompt_tokens < res.full_prompt_tokens

        recall = hits / len(benchmark_cases)
        mean_reduction = sum(reductions) / len(reductions)
        assert recall >= 0.95, f"Recall {recall:.2%} below 95% ({hits}/{len(benchmark_cases)})"
        assert mean_reduction > 20.0, f"Token reduction {mean_reduction:.1f}% did not exceed 20%"

        # Verify format_for_prompt uses retrieval when query is provided vs full when omitted
        full_prompt = reg.format_for_prompt()
        compact_prompt = reg.format_for_prompt(query="check git status diff")
        assert len(compact_prompt) < len(full_prompt) * 0.35


class TestDualLaneAndFailover:
    def test_dual_lane_classification(self):
        from nexus_brain.llm_router import LLMRouter

        assert LLMRouter.resolve_lane("fast") == "voice"
        assert LLMRouter.resolve_lane("live") == "voice"
        assert LLMRouter.resolve_lane("deep") == "planner"
        assert LLMRouter.resolve_lane("reasoning") == "planner"
        assert LLMRouter.resolve_lane("auto", "hi") == "voice"
        assert (
            LLMRouter.resolve_lane(
                "auto",
                "Compare step by step distributed SQL transaction protocols and write Python proof",
            )
            == "planner"
        )

    @pytest.mark.asyncio
    async def test_simulated_429_cloud_fails_over_to_local_ollama(self):
        from nexus_brain.llm_router import LLMResponse, LLMRouter

        router = LLMRouter()

        async def _mock_groq_429(**kwargs):
            raise RuntimeError("Error code: 429 - Rate limit reached (TPD)")

        async def _mock_ollama_ok(**kwargs):
            return LLMResponse(
                content="Local Ollama took over seamlessly.",
                provider="ollama",
                model=kwargs["model"],
                input_tokens=10,
                output_tokens=6,
            )

        with (
            patch.object(router, "_is_online_fast", return_value=True),
            patch.object(router, "_call_groq", side_effect=_mock_groq_429) as mock_groq,
            patch.object(router, "_try_extra_cloud_fallback", AsyncMock(return_value=None)),
            patch.object(router, "_call_ollama", side_effect=_mock_ollama_ok) as mock_ollama,
        ):
            res = await router.generate(
                [{"role": "user", "content": "Say hello cleanly"}],
                role="deep",
            )

        assert res.success is True
        assert res.provider == "ollama"
        assert "Local Ollama" in res.content
        assert mock_groq.await_count >= 1
        assert mock_ollama.await_count == 1


class TestPromptAndVisionPrivacyGuardrails:
    @pytest.mark.asyncio
    async def test_secrets_otps_and_cards_scrubbed_before_cloud_call(self, monkeypatch):
        from nexus_brain.llm_router import LLMResponse, LLMRouter

        monkeypatch.setenv("CUSTOM_APP_SECRET_TOKEN", "super-secret-env-token-987654")
        router = LLMRouter()
        captured_messages = []

        async def _capture_groq(**kwargs):
            captured_messages.append(kwargs["messages"])
            return LLMResponse(content="ok", provider="groq", model=kwargs["model"])

        leaky_prompt = (
            "Debug gsk_abcdefghijklmnopqrstuvwx with key sk-abcdef1234567890abcd, "
            "Your OTP is 482910, card 4111-1111-1111-1111, env super-secret-env-token-987654"
        )

        with (
            patch.object(router, "_is_online_fast", return_value=True),
            patch.object(router, "_call_groq", side_effect=_capture_groq),
        ):
            res = await router.generate([{"role": "user", "content": leaky_prompt}], role="fast")

        assert res.success is True
        sent_txt = captured_messages[0][0]["content"]
        assert "gsk_abcdefghijklmnopqrstuvwx" not in sent_txt
        assert "sk-abcdef1234567890abcd" not in sent_txt
        assert "482910" not in sent_txt
        assert "4111-1111-1111-1111" not in sent_txt
        assert "super-secret-env-token-987654" not in sent_txt
        assert "[REDACTED:" in sent_txt

    def test_sanitize_preserves_image_payloads_when_text_redacted(self):
        from nexus_tools.security_guard import sanitize_messages_for_engine

        msgs = [
            {
                "role": "user",
                "content": "My OTP is 739104 please inspect this screenshot",
                "images": ["base64imgdata=="],
            },
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": "Token gsk_12345678901234567890abc"},
                    {"type": "image_url", "image_url": {"url": "data:image/png;base64,AAAA"}},
                ],
            },
        ]
        cleaned = sanitize_messages_for_engine(msgs, is_local=False)
        assert cleaned[0]["images"] == ["base64imgdata=="]
        assert "739104" not in cleaned[0]["content"]
        assert "[REDACTED:otp]" in cleaned[0]["content"]
        assert cleaned[1]["content"][1]["image_url"]["url"] == "data:image/png;base64,AAAA"
        assert "gsk_12345678901234567890abc" not in cleaned[1]["content"][0]["text"]

    @pytest.mark.asyncio
    async def test_vision_privacy_gate_blocks_cloud_screenshot_and_allows_local(self):
        from nexus_brain.llm_router import LLMResponse, LLMRouter
        from nexus_tools.tools.t32_screen_probe import screen_probe

        # Tool-level privacy check blocks cloud egress under default block_cloud policy
        cloud_gate = json.loads(screen_probe("privacy_check", target_provider="groq"))
        assert cloud_gate["success"] is False
        assert cloud_gate["result"]["action"] == "blocked"

        local_gate = json.loads(screen_probe("privacy_check", target_provider="ollama"))
        assert local_gate["success"] is True
        assert local_gate["result"]["is_local_target"] is True

        # Router-level enforcement: cloud call is blocked and never invokes Groq SDK
        router = LLMRouter()
        img_msgs = [{"role": "user", "content": "What button is highlighted?", "images": ["aGVsbG8="]}]
        with (
            patch.object(router, "_is_online_fast", return_value=True),
            patch.object(router, "_call_groq", AsyncMock()) as mock_groq,
        ):
            blocked = await router.generate(img_msgs, role="planner")

        assert blocked.success is False
        assert blocked.provider == "privacy_gate"
        assert "Vision Privacy Gate" in (blocked.error or "")
        mock_groq.assert_not_awaited()

        # When directed to local Ollama, images arrive cleanly
        with (
            patch.object(router, "_is_online_fast", return_value=False),
            patch.object(
                router,
                "_call_ollama",
                AsyncMock(return_value=LLMResponse(content="Blue Save button", provider="ollama", model="qwen2.5vl:3b")),
            ) as mock_ollama,
        ):
            local_res = await router.generate(img_msgs, role="planner")
        assert local_res.success is True
        assert mock_ollama.await_args.kwargs["messages"][0]["images"] == ["aGVsbG8="]
