"""
NEXUS AI — Declarative Runtime Spec organized around OpenJarvis's 5 Primitives:
  1. Intelligence (routing policy, model lanes, fallback chain)
  2. Engine       (local inference backends & transport limits)
  3. Agents       (orchestration bounds, UI serialization, approvals)
  4. Tools & Memory (Top-K retrieval, hybrid memory, voice pipeline, HUD)
  5. Learning     (unified SKILL.md skill engine & eval-gated optimization)
plus explicit Privacy guardrails.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
import tomllib
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

logger = logging.getLogger("nexus.runtime_spec")


class IntelligenceSpec(BaseModel):
    """Model lanes, routing policy, and failover chain."""

    model_config = ConfigDict(extra="forbid")

    routing_policy: Literal["auto", "local_only", "cloud_first", "balanced"] = "auto"
    fast_model: str = Field("qwen3.5:2b", min_length=1)
    deep_model: str = Field("qwen3.5:4b", min_length=1)
    vision_model: str = Field("qwen2.5vl:3b", min_length=1)
    intent_model: str = Field("tinyllama:1.1b-chat-v1-q4_K_M", min_length=1)
    temperature: float = Field(0.1, ge=0.0, le=2.0)
    max_tokens: int = Field(8192, ge=256, le=32768)
    fallback_order: List[str] = Field(
        default_factory=lambda: ["ollama", "llamacpp", "groq", "nvidia_nim", "openrouter"]
    )


class EngineSpec(BaseModel):
    """Local/remote inference engine transport configuration."""

    model_config = ConfigDict(extra="forbid")

    default: Literal["ollama", "llamacpp", "groq", "nvidia_nim", "openrouter"] = "ollama"
    ollama_url: str = Field("http://localhost:11434", min_length=1)
    llamacpp_url: str = Field("http://127.0.0.1:8080", min_length=1)
    request_timeout_s: int = Field(120, ge=5, le=600)
    max_concurrent_requests: int = Field(2, ge=1, le=16)


class AgentsSpec(BaseModel):
    """Orchestration bounds, serialization, and human-in-the-loop defaults."""

    model_config = ConfigDict(extra="forbid")

    default_agent: str = Field("orchestrator", min_length=1)
    max_recursion_depth: int = Field(3, ge=1, le=10)
    max_dag_nodes: int = Field(20, ge=1, le=100)
    max_debug_retries: int = Field(3, ge=1, le=10)
    ui_serialization_lock: bool = True
    approval_mode: Literal["strict", "balanced", "auto"] = "balanced"


class ToolsSpec(BaseModel):
    """Tool registry retrieval and execution guardrails."""

    model_config = ConfigDict(extra="forbid")

    retrieval_top_k: int = Field(6, ge=1, le=40)
    always_on_tools: List[str] = Field(
        default_factory=lambda: [
            "think",
            "file_manager",
            "run_system_command",
            "open_application",
            "web_search",
            "approval_guard",
        ]
    )
    sandbox_enabled: bool = True
    parallel_tool_workers: int = Field(3, ge=1, le=16)


class MemorySpec(BaseModel):
    """Vector + BM25 hybrid memory configuration."""

    model_config = ConfigDict(extra="forbid")

    vector_store: Literal["chromadb", "in_memory"] = "chromadb"
    bm25_enabled: bool = True
    hybrid_rrf_k: int = Field(60, ge=1, le=200)
    injection_results: int = Field(5, ge=1, le=20)
    max_tokens: int = Field(500, ge=100, le=2000)
    working_memory_turns: int = Field(20, ge=5, le=100)


class AudioSpec(BaseModel):
    """Streaming STT/TTS voice pipeline configuration."""

    model_config = ConfigDict(extra="forbid")

    stt_backend: Literal["faster_whisper", "whisper_cpp", "groq", "disabled"] = "faster_whisper"
    stt_model: str = Field("base.en", min_length=1)
    tts_backend: Literal["edge_tts", "sapi5", "pyttsx3", "disabled"] = "edge_tts"
    tts_voice: str = Field("NEXUS_PRIME", min_length=1)
    tts_fallback: Literal["sapi5", "pyttsx3", "none"] = "sapi5"
    barge_in_enabled: bool = True
    wake_word_enabled: bool = True
    keyless_wake_word_enabled: bool = False
    wake_words: List[str] = Field(default_factory=lambda: ["nexus", "jarvis"])
    hold_to_talk_enabled: bool = True
    hold_to_talk_hotkey: str = Field("right_alt", min_length=1)


class LiveSpec(BaseModel):
    """Native full-duplex Gemini Live audio/vision spine configuration."""

    model_config = ConfigDict(extra="forbid")

    enabled: bool = True
    model: str = Field("gemini-4-live", min_length=1)
    fallback_model: str = Field("gemini-3.8-live", min_length=1)
    voice: str = Field("Puck", min_length=1)
    thinking_level: Literal["MINIMAL", "LOW", "MEDIUM", "HIGH", "XHIGH"] = "MINIMAL"
    affective_dialog: bool = False
    vision_enabled: bool = False
    google_search_grounding: bool = False


class UISpec(BaseModel):
    """Desktop HUD, overlay bridge, and local OpenAI endpoint settings."""

    model_config = ConfigDict(extra="forbid")

    mode: Literal["web", "hud", "headless"] = "web"
    theme: Literal["jarvis", "jarvis_classic", "jarvis_prime", "midnight_blue", "void_black"] = "jarvis"
    ws_host: str = Field("127.0.0.1", min_length=1)
    ws_port: int = Field(8765, ge=1024, le=65535)
    stealth_mode: bool = False
    serve_host: str = Field("127.0.0.1", min_length=1)
    serve_port: int = Field(8787, ge=1024, le=65535)


class ToolsAndMemorySpec(BaseModel):
    """Fourth primitive: tools, hybrid memory, voice pipeline, and UI surface."""

    model_config = ConfigDict(extra="forbid")

    tools: ToolsSpec = Field(default_factory=ToolsSpec)
    memory: MemorySpec = Field(default_factory=MemorySpec)
    audio: AudioSpec = Field(default_factory=AudioSpec)
    ui: UISpec = Field(default_factory=UISpec)


class LearningSpec(BaseModel):
    """Fifth primitive: unified SKILL.md skill engine & eval-gated learning."""

    model_config = ConfigDict(extra="forbid")

    skills_dir: str = Field("~/.nexus_ai/skills", min_length=1)
    skill_discovery_enabled: bool = True
    adaptive_playbook_enabled: bool = True
    eval_gated_promotion: bool = True
    min_trace_frequency: int = Field(3, ge=1, le=50)


class PersonaSpec(BaseModel):
    """Living spoken persona configuration."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field("NEXUS", min_length=1)
    style: str = Field("witty_warm", min_length=1)
    humor_level: float = Field(0.7, ge=0.0, le=1.0)
    warmth_level: float = Field(0.8, ge=0.0, le=1.0)
    jester_banter: bool = True


class PrivacySpec(BaseModel):
    """Privacy-first and secret/vision boundary controls."""

    model_config = ConfigDict(extra="forbid")

    local_first: bool = True
    scrub_secrets_before_cloud: bool = True
    vision_privacy_gate: Literal["block_cloud", "warn", "allow_local_only"] = "block_cloud"
    telemetry_enabled: bool = True
    audit_log_max_bytes: int = Field(10485760, ge=65536)


class NexusRuntimeSpec(BaseModel):
    """Root declarative runtime specification loaded from nexus.toml."""

    model_config = ConfigDict(extra="forbid")

    intelligence: IntelligenceSpec = Field(default_factory=IntelligenceSpec)
    engine: EngineSpec = Field(default_factory=EngineSpec)
    agents: AgentsSpec = Field(default_factory=AgentsSpec)
    tools_and_memory: ToolsAndMemorySpec = Field(default_factory=ToolsAndMemorySpec)
    learning: LearningSpec = Field(default_factory=LearningSpec)
    persona: PersonaSpec = Field(default_factory=PersonaSpec)
    privacy: PrivacySpec = Field(default_factory=PrivacySpec)
    live: LiveSpec = Field(default_factory=LiveSpec)


def resolve_toml_path(config_path: Optional[Path] = None) -> Optional[Path]:
    """Locate the highest-priority existing nexus.toml path."""
    if config_path is not None:
        return Path(config_path)

    env_path = os.environ.get("NEXUS_CONFIG_PATH", "").strip()
    if env_path:
        p = Path(env_path).expanduser()
        if p.exists():
            return p

    cwd_toml = Path.cwd() / "nexus.toml"
    if cwd_toml.exists():
        return cwd_toml

    repo_toml = Path(__file__).resolve().parent.parent / "nexus.toml"
    if repo_toml.exists():
        return repo_toml

    user_toml = Path.home() / ".nexus_ai" / "nexus.toml"
    if user_toml.exists():
        return user_toml

    return None


def load_runtime_spec(config_path: Optional[Path] = None) -> NexusRuntimeSpec:
    """Load and strictly validate NexusRuntimeSpec from TOML (or defaults if absent)."""
    target = resolve_toml_path(config_path)
    if target is None:
        return NexusRuntimeSpec()
    if not target.exists():
        raise FileNotFoundError(f"nexus.toml not found: {target}")

    with open(target, "rb") as fh:
        raw = tomllib.load(fh)
    return NexusRuntimeSpec.model_validate(raw)


def _format_toml_value(val: Any) -> str:
    if isinstance(val, bool):
        return "true" if val else "false"
    if isinstance(val, (int, float)):
        return str(val)
    if isinstance(val, list):
        rendered = ", ".join(_format_toml_value(item) for item in val)
        return f"[{rendered}]"
    escaped = str(val).replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def render_runtime_toml(
    spec: NexusRuntimeSpec,
    *,
    hardware_comment: str = "",
) -> str:
    """Serialize a validated NexusRuntimeSpec to clean, commented TOML."""
    lines: List[str] = ["# NEXUS AI Declarative Runtime Specification (5 Primitives)"]
    if hardware_comment:
        for comment_line in hardware_comment.strip().splitlines():
            lines.append(f"# {comment_line.lstrip('# ')}")
    lines.append("")

    def _emit_section(header: str, data: Dict[str, Any]) -> None:
        lines.append(f"[{header}]")
        for key, value in data.items():
            lines.append(f"{key} = {_format_toml_value(value)}")
        lines.append("")

    _emit_section("intelligence", spec.intelligence.model_dump())
    _emit_section("engine", spec.engine.model_dump())
    _emit_section("agents", spec.agents.model_dump())
    _emit_section("tools_and_memory.tools", spec.tools_and_memory.tools.model_dump())
    _emit_section("tools_and_memory.memory", spec.tools_and_memory.memory.model_dump())
    _emit_section("tools_and_memory.audio", spec.tools_and_memory.audio.model_dump())
    _emit_section("tools_and_memory.ui", spec.tools_and_memory.ui.model_dump())
    _emit_section("learning", spec.learning.model_dump())
    _emit_section("persona", spec.persona.model_dump())
    _emit_section("privacy", spec.privacy.model_dump())
    _emit_section("live", spec.live.model_dump())
    return "\n".join(lines).rstrip() + "\n"


def describe_primitives(spec: Optional[NexusRuntimeSpec] = None) -> Dict[str, Dict[str, Any]]:
    """Return a structured summary of the 5 OpenJarvis-aligned runtime primitives."""
    cfg = spec or load_runtime_spec()
    return {
        "Intelligence": {
            "routing_policy": cfg.intelligence.routing_policy,
            "fast_model": cfg.intelligence.fast_model,
            "deep_model": cfg.intelligence.deep_model,
            "vision_model": cfg.intelligence.vision_model,
            "fallback_order": cfg.intelligence.fallback_order,
        },
        "Engine": {
            "default": cfg.engine.default,
            "ollama_url": cfg.engine.ollama_url,
            "llamacpp_url": cfg.engine.llamacpp_url,
            "request_timeout_s": cfg.engine.request_timeout_s,
        },
        "Agents": {
            "default_agent": cfg.agents.default_agent,
            "max_recursion_depth": cfg.agents.max_recursion_depth,
            "max_dag_nodes": cfg.agents.max_dag_nodes,
            "ui_serialization_lock": cfg.agents.ui_serialization_lock,
            "approval_mode": cfg.agents.approval_mode,
        },
        "Tools & Memory": {
            "retrieval_top_k": cfg.tools_and_memory.tools.retrieval_top_k,
            "vector_store": cfg.tools_and_memory.memory.vector_store,
            "bm25_enabled": cfg.tools_and_memory.memory.bm25_enabled,
            "stt_backend": cfg.tools_and_memory.audio.stt_backend,
            "tts_backend": cfg.tools_and_memory.audio.tts_backend,
            "ui_mode": cfg.tools_and_memory.ui.mode,
        },
        "Learning": {
            "skills_dir": cfg.learning.skills_dir,
            "skill_discovery_enabled": cfg.learning.skill_discovery_enabled,
            "adaptive_playbook_enabled": cfg.learning.adaptive_playbook_enabled,
            "eval_gated_promotion": cfg.learning.eval_gated_promotion,
        },
    }
