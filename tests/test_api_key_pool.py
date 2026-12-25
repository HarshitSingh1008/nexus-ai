"""Unit tests for shared Gemini API key failover pool."""

from __future__ import annotations

import logging
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from nexus_brain.api_key_pool import ApiKeyPool, reset_api_key_pool
from nexus_brain.thinking_executor import ThinkingExecutor


@pytest.fixture(autouse=True)
def _restore_api_key_pool():
    yield
    reset_api_key_pool()


def test_primary_perday_rotates_to_slot2_on_same_model():
    pool = reset_api_key_pool([
        ("GEMINI_API_KEY", "secret-key-alpha-1111"),
        ("GEMINI_API_KEY_BACKUP", "secret-key-beta-2222"),
    ])

    seen_keys: list[str] = []

    def fake_factory(api_key: str):
        seen_keys.append(api_key)
        client = MagicMock()
        if api_key == "secret-key-alpha-1111":
            client.models.generate_content.side_effect = RuntimeError("429 RESOURCE_EXHAUSTED GenerateRequestsPerDay")
        else:
            client.models.generate_content.return_value = SimpleNamespace(text="ok-from-slot-2")
        return client

    slot, resp = pool.run_with_key_failover(
        lambda _s, c: c.models.generate_content(model="gemini-2.5-flash", contents="hi"),
        client_factory=fake_factory,
    )
    assert slot == 2
    assert resp.text == "ok-from-slot-2"
    assert seen_keys == ["secret-key-alpha-1111", "secret-key-beta-2222"]
    # Subsequent call skips cooling slot 1
    next_slot, next_key = pool.get_active_key()
    assert next_slot == 2
    assert next_key == "secret-key-beta-2222"


@pytest.mark.asyncio
async def test_thinking_executor_rotates_slot2_before_fallback_or_live():
    reset_api_key_pool([
        ("GEMINI_API_KEY", "secret-key-alpha-1111"),
        ("GEMINI_API_KEY_BACKUP", "secret-key-beta-2222"),
    ])
    models_called: list[tuple[str, str]] = []

    def fake_factory(api_key: str):
        client = MagicMock()

        def gen(model: str, **_kwargs):
            models_called.append((api_key, model))
            if api_key == "secret-key-alpha-1111":
                raise RuntimeError("429 PerDay quota exceeded")
            part = SimpleNamespace(function_call=None, text="done on primary model")
            cand = SimpleNamespace(content=SimpleNamespace(parts=[part]))
            return SimpleNamespace(candidates=[cand])

        client.models.generate_content.side_effect = gen
        return client

    ex = ThinkingExecutor(client_factory=fake_factory)
    out = await ex.run("test prompt", vision_enabled=False)
    assert out["success"] is True
    assert out["key_slot"] == 2
    assert models_called == [
        ("secret-key-alpha-1111", "gemini-2.5-flash"),
        ("secret-key-beta-2222", "gemini-2.5-flash"),
    ]


@pytest.mark.asyncio
async def test_all_slots_exhausted_triggers_clean_failure_for_live_fallback():
    reset_api_key_pool([
        ("GEMINI_API_KEY", "secret-key-alpha-1111"),
        ("GEMINI_API_KEY_BACKUP", "secret-key-beta-2222"),
    ])

    def fake_factory(api_key: str):
        client = MagicMock()
        client.models.generate_content.side_effect = RuntimeError("429 RESOURCE_EXHAUSTED PerDay")
        return client

    ex = ThinkingExecutor(client_factory=fake_factory)
    out = await ex.run("test prompt", vision_enabled=False)
    assert out["success"] is False
    assert out["tool_calls"] == 0


def test_zero_raw_keys_in_logs_or_errors(caplog):
    raw_secret = "AIzaSySecretTestKeyDoNotLog12345"
    pool = ApiKeyPool([("GEMINI_API_KEY", raw_secret)])
    with caplog.at_level(logging.WARNING, logger="nexus.api_key_pool"):
        pool.mark_rate_limited(1, is_daily=True)
    assert "key_slot=1" in caplog.text
    assert raw_secret not in caplog.text
    assert pool.detected_env_names() == ["GEMINI_API_KEY"]


def test_cooled_down_slot_model_is_never_retried():
    pool = reset_api_key_pool([("GEMINI_API_KEY", "secret-key-alpha-1111")])
    calls = 0

    def fake_factory(api_key: str):
        nonlocal calls
        calls += 1
        client = MagicMock()
        client.models.generate_content.side_effect = RuntimeError("429 RESOURCE_EXHAUSTED PerDay")
        return client

    with pytest.raises(RuntimeError):
        pool.run_with_key_failover(
            lambda _s, c: c.models.generate_content(model="gemini-2.5-flash", contents="hi"),
            model="gemini-2.5-flash",
            client_factory=fake_factory,
        )
    assert calls == 1
    assert not pool.is_slot_model_available(1, "gemini-2.5-flash")

    # Second call during cooldown must skip slot 1 completely (0 factory calls)
    with pytest.raises(RuntimeError, match="cooled down"):
        pool.run_with_key_failover(
            lambda _s, c: c.models.generate_content(model="gemini-2.5-flash", contents="hi"),
            model="gemini-2.5-flash",
            client_factory=fake_factory,
        )
    assert calls == 1
