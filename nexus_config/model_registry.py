"""Single-source-of-truth model & routing registry backed by nexus.toml."""

from __future__ import annotations

import copy
import os
import tomllib
from pathlib import Path
from typing import Any, Dict, List, Optional

DEFAULT_MODELS: Dict[str, Dict[str, Any]] = {
    "gemini": {
        "planner": "gemini-helium",
        "fast": "gemini-3.5-flash-lite",
        "live": "gemini-live-1",
        "live_fallback": "gemini-4-live",
        "duplex": "gemini-live-duplex-1",
        "paid_escalation": "gemini-4-neon",
    },
    "nvidia": {
        "base_url": "https://integrate.api.nvidia.com/v1",
        "vision_agent": "nvidia/nemotron-3.5-super-vl-120b-a12b",
        "coding_vlm": "qwen/qwen4-35b-a3b",
        "deep_coding": "moonshotai/kimi-k3.1-pro",
    },
    "openrouter": {
        "base_url": "https://openrouter.ai/api/v1",
        "auto_free": "openrouter/free",
    },
    "groq": {
        "base_url": "https://api.groq.com/openai/v1",
        "fast_text": "qwen/qwen3.8-27b",
        "fast_small": "openai/gpt-oss-20b",
        "heavy_text": "openai/gpt-oss-120b",
        "stt": "whisper-large-v3-turbo",
    },
    "sambanova": {
        "base_url": "https://api.sambanova.ai/v1",
        "vision_reserve": "gemma-4-31B-it",
        "text_reserve": "gpt-oss-120b",
    },
    "cloudflare": {
        "base_url": "https://api.cloudflare.com/client/v4",
        "embeddings": "@cf/baai/bge-m3",
        "reranker": "@cf/baai/bge-reranker-base",
        "stt": "@cf/openai/whisper",
    },
}

DEFAULT_ROUTING: Dict[str, List[str]] = {
    "gui_planning": ["gemini:slot1", "gemini:slot2", "gemini:fast", "nvidia:vision_agent", "openrouter:auto_free", "sambanova:vision_reserve"],
    "background_subagent": ["nvidia:vision_agent", "nvidia:coding_vlm", "gemini:slot1", "gemini:slot2", "groq:heavy_text", "openrouter:auto_free"],
    "fast_triage": ["groq:fast_text", "nvidia:coding_vlm", "gemini:fast", "sambanova:text_reserve"],
    "web_search": ["gemini:slot1", "gemini:slot2"],
    "stt_backup": ["groq:stt", "cloudflare:stt"],
    "memory_utility": ["cloudflare:embeddings", "cloudflare:reranker"],
}

VISION_CAPABLE_ROLES = {
    ("gemini", "slot1"),
    ("gemini", "slot2"),
    ("gemini", "planner"),
    ("gemini", "fast"),
    ("gemini", "fast_slot1"),
    ("gemini", "fast_slot2"),
    ("gemini", "paid_escalation"),
    ("nvidia", "vision_agent"),
    ("nvidia", "coding_vlm"),
    ("openrouter", "auto_free"),
    ("sambanova", "vision_reserve"),
}


class ModelRegistry:
    """Loads [models] and [routing] from nexus.toml with safe defaults and env overrides."""

    def __init__(self, config_path: Optional[Path] = None) -> None:
        self._config_path = config_path
        self._models: Dict[str, Dict[str, Any]] = copy.deepcopy(DEFAULT_MODELS)
        self._routing: Dict[str, List[str]] = copy.deepcopy(DEFAULT_ROUTING)
        self.reload()

    def reload(self) -> None:
        self._models = copy.deepcopy(DEFAULT_MODELS)
        self._routing = copy.deepcopy(DEFAULT_ROUTING)
        target = self._resolve_path()
        if target is None or not target.is_file():
            return
        try:
            with open(target, "rb") as fh:
                raw = tomllib.load(fh)
        except Exception:
            return
        toml_models = raw.get("models")
        if isinstance(toml_models, dict):
            for provider, entries in toml_models.items():
                if isinstance(entries, dict):
                    base = self._models.setdefault(str(provider), {})
                    for k, v in entries.items():
                        base[str(k)] = v
        toml_routing = raw.get("routing")
        if isinstance(toml_routing, dict):
            for lane, targets in toml_routing.items():
                if isinstance(targets, list) and targets:
                    self._routing[str(lane)] = [str(t) for t in targets if str(t).strip()]

    def _resolve_path(self) -> Optional[Path]:
        if self._config_path is not None:
            return Path(self._config_path)
        try:
            from nexus_config.runtime_spec import resolve_toml_path

            return resolve_toml_path()
        except Exception:
            p = Path(__file__).resolve().parents[1] / "nexus.toml"
            return p if p.is_file() else None

    def get_model(self, provider: str, role: str, default: str = "") -> str:
        prov = str(provider).strip().lower()
        rl = str(role).strip().lower()
        env_key = f"NEXUS_MODEL_{prov.upper()}_{rl.upper()}"
        env_val = os.environ.get(env_key, "").strip()
        if env_val:
            return env_val
        val = self._models.get(prov, {}).get(rl, default)
        return str(val or default)

    def get_base_url(self, provider: str, default: str = "") -> str:
        prov = str(provider).strip().lower()
        return str(self._models.get(prov, {}).get("base_url", default) or default).rstrip("/")

    def get_lane(self, lane: str) -> List[str]:
        return list(self._routing.get(str(lane).strip().lower(), []))

    def is_vision_capable(self, provider: str, role: str) -> bool:
        return (str(provider).strip().lower(), str(role).strip().lower()) in VISION_CAPABLE_ROLES

    def snapshot(self) -> Dict[str, Any]:
        return {"models": copy.deepcopy(self._models), "routing": copy.deepcopy(self._routing)}


_registry: Optional[ModelRegistry] = None


def get_model_registry() -> ModelRegistry:
    global _registry
    if _registry is None:
        _registry = ModelRegistry()
    return _registry


def reset_model_registry(config_path: Optional[Path] = None) -> ModelRegistry:
    global _registry
    _registry = ModelRegistry(config_path=config_path)
    return _registry
