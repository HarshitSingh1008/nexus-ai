"""NEXUS AI v6.0-M1 — Brain Upgrade unit tests (gemini-helium + gemini-live-1)."""

from __future__ import annotations

from nexus_brain.live_config import LiveRuntimeConfig
from nexus_brain.thinking_executor import select_thinking_level, thinking_model_chain
from nexus_config.runtime_spec import LiveSpec


def test_v6_live_defaults_use_gemini_live_1_with_4_live_fallback():
    """LiveSpec and LiveRuntimeConfig default to gemini-live-1 with gemini-4-live fallback."""
    spec = LiveSpec()
    assert spec.model == "gemini-live-1"
    assert spec.fallback_model == "gemini-4-live"

    cfg = LiveRuntimeConfig.from_spec(spec, api_key="test-key")
    assert cfg.model == "gemini-live-1"
    assert cfg.fallback_model == "gemini-4-live"


def test_v6_thinking_model_chain_uses_gemini_helium_and_lite_only(monkeypatch):
    """ThinkingExecutor defaults to gemini-helium -> gemini-3.5-flash-lite (no paid neon by default)."""
    monkeypatch.delenv("NEXUS_THINKING_MODEL", raising=False)
    monkeypatch.delenv("NEXUS_PAID_TIER", raising=False)

    chain = thinking_model_chain()
    assert chain[0] == "gemini-helium"
    assert "gemini-3.5-flash-lite" in chain
    assert "gemini-2.5-flash" not in chain
    assert "gemini-4-neon" not in chain

    monkeypatch.setenv("NEXUS_PAID_TIER", "1")
    paid_chain = thinking_model_chain()
    assert "gemini-4-neon" in paid_chain


def test_v6_adaptive_thinking_level_tiers():
    """Adaptive thinking_level selects minimal for search/fast, low for standard, medium for complex, high on retry."""
    assert select_thinking_level(mode="search") == "minimal"
    assert select_thinking_level(mode="fast") == "minimal"
    assert select_thinking_level(mode="standard", retry_count=0) == "low"
    assert select_thinking_level(mode="complex", retry_count=0) == "medium"
    assert select_thinking_level(mode="standard", retry_count=1) == "high"
    assert select_thinking_level(mode="deep") == "xhigh"


def test_v6_web_search_grounding_uses_gemini_helium(monkeypatch):
    """_gemini_grounded_search uses gemini-helium (with minimal thinking) and falls back to lite."""
    import nexus_tools.tools.t03_web_search as ws_mod
    import nexus_brain.api_key_pool as pool_mod

    called_models = []

    class _FakePool:
        def run_with_key_failover(self, *args, **kwargs):
            # Support both (model, fn) and (fn, model=...) signatures
            model = kwargs.get("model") or (args[0] if isinstance(args[0], str) else "unknown")
            called_models.append(model)
            return (1, [{"title": "T", "url": "https://example.com", "snippet": "S"}])

    monkeypatch.setattr(pool_mod, "get_api_key_pool", lambda: _FakePool())
    hits = ws_mod._gemini_grounded_search("python 3.12 release", max_results=3)
    assert hits
    assert called_models[0] == "gemini-helium"
