"""v6.7 Phase 7 unit tests: ModelRegistry, ProviderFailoverRouter, CloudflareUtilityClient, and ODR."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch


def test_model_registry_loads_toml_and_env_override(tmp_path):
    from nexus_config.model_registry import ModelRegistry

    cfg_file = tmp_path / "nexus.toml"
    cfg_file.write_text(
        '[models.gemini]\nplanner = "gemini-custom-test"\n[routing]\ngui_planning = ["gemini:slot1", "nvidia:vision_agent"]\n',
        encoding="utf-8",
    )
    reg = ModelRegistry(config_path=cfg_file)
    assert reg.get_model("gemini", "planner") == "gemini-custom-test"
    assert reg.get_lane("gui_planning") == ["gemini:slot1", "nvidia:vision_agent"]

    with patch.dict("os.environ", {"NEXUS_MODEL_GEMINI_PLANNER": "gemini-env-override"}):
        assert reg.get_model("gemini", "planner") == "gemini-env-override"


def test_provider_failover_cooldown_and_missing_key_skip(monkeypatch):
    from nexus_brain.provider_failover import ProviderFailoverRouter

    monkeypatch.setenv("GEMINI_API_KEY", "k1")
    monkeypatch.delenv("GEMINI_API_KEY_2", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY_BACKUP", raising=False)
    monkeypatch.setenv("NVIDIA_API_KEY", "nv1")
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("SAMBANOVA_API_KEY", raising=False)

    router = ProviderFailoverRouter()
    candidates = router.resolve_candidates("gui_planning", has_images=True)
    assert candidates[0] == ("gemini", "slot1")
    assert ("nvidia", "vision_agent") in candidates
    assert all(c != ("gemini", "slot2") for c in candidates)

    router.mark_cooldown("gemini", "slot1", seconds=60.0, reason="429")
    after = router.resolve_candidates("gui_planning", has_images=True)
    assert after[0] == ("gemini", "fast_slot1")
    router.mark_cooldown("gemini", "fast_slot1", seconds=60.0, reason="429")
    after_fast = router.resolve_candidates("gui_planning", has_images=True)
    assert after_fast[0] == ("nvidia", "vision_agent")


def test_cloudflare_utility_client_returns_none_when_unconfigured(monkeypatch):
    from nexus_brain.cf_utility_client import CloudflareUtilityClient

    monkeypatch.delenv("CLOUDFLARE_ACCOUNT_ID", raising=False)
    monkeypatch.delenv("CLOUDFLARE_API_TOKEN", raising=False)
    monkeypatch.delenv("CLOUDFLARE_API_KEY", raising=False)
    client = CloudflareUtilityClient()
    assert not client.is_configured()
    assert client.embed_texts(["hello"]) is None
    assert client.rerank_passages("q", ["a", "b"]) is None
    assert client.transcribe_audio_bytes(b"RIFF") is None


def test_odr_discovery_absent_binary_returns_empty_fast():
    from nexus_mcp.odr_discovery import discover_windows_odr_servers

    with patch("shutil.which", return_value=None):
        assert discover_windows_odr_servers() == []


def test_new_phase7_modules_under_320_lines():
    for rel in (
        "nexus_config/model_registry.py",
        "nexus_brain/provider_failover.py",
        "nexus_brain/cf_utility_client.py",
        "nexus_mcp/odr_discovery.py",
    ):
        p = Path(rel)
        assert p.exists(), f"Missing {rel}"
        count = len(p.read_text(encoding="utf-8").splitlines())
        assert count <= 320, f"{rel} has {count} lines (> 320)"
