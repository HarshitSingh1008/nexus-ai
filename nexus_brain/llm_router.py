"""
NEXUS AI v4.0 — Local-first LLM router with Ollama (primary) and Groq (optional fallback).

Routing hierarchy:
  1. Ollama (local, unlimited, free) — primary for all roles
  2. Groq (cloud, rate-limited) — optional fallback if API key provided

Fallback chain: ollama → groq (circuit-breaker protected).
"""

import asyncio
import json
import logging
import os
import time
from pathlib import Path
from dataclasses import dataclass
from enum import Enum
from typing import Optional, AsyncIterator, List, Dict, Any, Literal, Type, TypeVar

from nexus_config.settings import APP_ROOT, get_settings
from nexus_config.audit_logger import get_audit_logger

try:
    from pydantic import BaseModel, ValidationError
    PYDANTIC_AVAILABLE = True
except ImportError:
    PYDANTIC_AVAILABLE = False
    BaseModel = object
    ValidationError = Exception


logger = logging.getLogger("nexus.llm_router")


@dataclass
class ModelSlot:
    name: str
    provider: str
    model: str
    env_var: str = ""
    max_input_tokens: int = 100_000
    supports_vision: bool = False
    max_concurrent: int = 2
    roles: tuple[str, ...] = ("default",)
    base_url: str = ""
    safety_net: bool = False


# Type variable for structured output
T = TypeVar('T', bound=BaseModel)


# ─── Circuit Breaker States ───────────────────────────────────────────────────

class CircuitState(Enum):
    CLOSED = "closed"      # Normal operation — requests are sent
    OPEN = "open"          # Failing — requests are blocked
    HALF_OPEN = "half_open"  # Testing if provider recovered


@dataclass
class CircuitBreaker:
    """Per-provider circuit breaker state."""
    provider: str
    failure_count: int = 0
    state: CircuitState = CircuitState.CLOSED
    last_failure_time: float = 0.0
    open_time: float = 0.0


# ─── LLM Role Enum ───────────────────────────────────────────────────────────

LLMRole = Literal["planner", "automation", "voice"]


# ─── LLM Response Types ───────────────────────────────────────────────────────

@dataclass
class LLMResponse:
    """Structured response from an LLM call."""
    content: str
    provider: str                             # "ollama" | "groq"
    model: str                                # Model name used
    role: str = "planner"                     # Role used: "planner" | "automation" | "voice"
    input_tokens: int = 0
    output_tokens: int = 0
    duration_ms: float = 0.0
    cost_usd: float = 0.0                     # Always 0 for Ollama
    success: bool = True
    error: Optional[str] = None
    streamed: bool = False
    parsed: Optional[Any] = None              # Parsed structured output (if applicable)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "content": self.content,
            "provider": self.provider,
            "model": self.model,
            "role": self.role,
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "duration_ms": self.duration_ms,
            "cost_usd": self.cost_usd,
            "success": self.success,
            "error": self.error,
            "streamed": self.streamed,
            "parsed": self.parsed,
        }


# ─── Rate Limiter Token Bucket ────────────────────────────────────────────────

class TokenBucket:
    """
    Simple token bucket rate limiter.

    Refills at rate tokens/second up to capacity.
    """

    def __init__(self, rate: float, capacity: int):
        self._rate = rate
        self._capacity = capacity
        self._tokens = float(capacity)
        self._last_refill = time.monotonic()
        self._lock = asyncio.Lock()

    async def acquire(self, tokens: int = 1, timeout: float = 10.0) -> bool:
        start = time.monotonic()
        async with self._lock:
            while time.monotonic() - start < timeout:
                self._refill()
                if self._tokens >= tokens:
                    self._tokens -= tokens
                    return True
                await asyncio.sleep(0.05)
            return False

    def _refill(self) -> None:
        elapsed = time.monotonic() - self._last_refill
        self._tokens = min(self._capacity, self._tokens + elapsed * self._rate)
        self._last_refill = time.monotonic()


# ─── Main LLM Router ──────────────────────────────────────────────────────────

class LLMRouter:
    """
    Local-first LLM router with Ollama (primary) and Groq (optional fallback).

    Usage:
        router = get_llm_router()

        # Auto-select model by role (uses Ollama models)
        response = await router.generate(messages, role="planner")

        # Force a specific model
        response = await router.generate(messages, model="llama3.2:3b-instruct-q4_K_M")

        # Streaming
        async for chunk in router.stream(messages, role="voice"):
            print(chunk)
    """

    def __init__(self):
        self._settings = get_settings()
        self._audit_logger = get_audit_logger()
        import httpx
        self._hydra_client = httpx.AsyncClient(timeout=httpx.Timeout(90.0))
        self._slot_semaphores: Dict[str, asyncio.Semaphore] = {}
        self._slot_cooldowns: Dict[str, float] = {}
        self._slot_health: Dict[str, str] = {}
        self._model_slots: List[ModelSlot] = [
            # 1. NVIDIA NIM
            ModelSlot("nvidia_nemotron_ultra", "nvidia", "nvidia/nemotron-3-ultra-550b-a55b", "NVIDIA_API_KEY", 200_000, False, 2, ("planner", "default"), "https://integrate.api.nvidia.com/v1/chat/completions"),
            ModelSlot("nvidia_nemotron_vl", "nvidia", "nvidia/nemotron-3.5-super-vl-120b-a12b", "NVIDIA_API_KEY", 120_000, True, 2, ("vision", "planner"), "https://integrate.api.nvidia.com/v1/chat/completions"),
            ModelSlot("nvidia_deepseek_v4_flash", "nvidia", "deepseek-ai/deepseek-v4.1-flash", "NVIDIA_API_KEY", 120_000, True, 3, ("vision", "planner", "default"), "https://integrate.api.nvidia.com/v1/chat/completions"),
            ModelSlot("nvidia_nemotron_lightning", "nvidia", "nvidia/nemotron-3.5-lightning-30b-a3b", "NVIDIA_API_KEY", 120_000, False, 3, ("executor", "decider", "default"), "https://integrate.api.nvidia.com/v1/chat/completions"),
            # 2. Google AI Studio (supports comma-separated GEMINI_API_KEY rotation)
            ModelSlot("gemini_3_8_flash", "google", "gemini-3.8-flash", "GEMINI_API_KEY", 500_000, True, 3, ("planner", "vision", "default"), "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"),
            ModelSlot("gemini_3_6_flash", "google", "gemini-3.6-flash", "GEMINI_API_KEY", 500_000, True, 3, ("planner", "vision", "executor", "default"), "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"),
            ModelSlot("gemini_3_5_flash_lite", "google", "gemini-3.5-flash-lite", "GEMINI_API_KEY", 500_000, True, 4, ("executor", "decider", "vision", "default"), "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"),
            # 3. Z.ai
            ModelSlot("zai_glm_4_7_flash", "zai", "glm-4.7-flash", "ZAI_API_KEY", 180_000, False, 2, ("planner", "executor", "default"), "https://api.z.ai/api/paas/v4/chat/completions"),
            ModelSlot("zai_glm_4_5_flash", "zai", "glm-4.5-flash", "ZAI_API_KEY", 100_000, False, 2, ("executor", "decider", "default"), "https://api.z.ai/api/paas/v4/chat/completions"),
            ModelSlot("zai_glm_4_6v_flash", "zai", "glm-4.6v-flash", "ZAI_API_KEY", 100_000, True, 2, ("vision",), "https://api.z.ai/api/paas/v4/chat/completions"),
            # 4. Groq (strictly 5K token cap)
            ModelSlot("groq_gpt_oss_120b", "groq", "openai/gpt-oss-120b", "GROQ_API_KEY", 5_000, False, 2, ("executor", "default"), "https://api.groq.com/openai/v1/chat/completions"),
            ModelSlot("groq_qwen3_8_27b", "groq", "qwen/qwen3.8-27b", "GROQ_API_KEY", 5_000, False, 2, ("executor", "decider", "default"), "https://api.groq.com/openai/v1/chat/completions"),
            ModelSlot("groq_gpt_oss_20b", "groq", "openai/gpt-oss-20b", "GROQ_API_KEY", 5_000, False, 2, ("decider", "executor"), "https://api.groq.com/openai/v1/chat/completions"),
            # 5. Cloudflare Workers AI
            ModelSlot("cloudflare_gpt_oss_20b", "cloudflare", "@cf/openai/gpt-oss-20b", "CLOUDFLARE_API_TOKEN", 28_000, False, 2, ("executor", "decider", "default"), "https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/v1/chat/completions"),
            # 6. SambaNova
            ModelSlot("sambanova_gpt_oss_120b", "sambanova", "gpt-oss-120b", "SAMBANOVA_API_KEY", 60_000, False, 2, ("executor", "default"), "https://api.sambanova.ai/v1/chat/completions"),
            ModelSlot("sambanova_llama_70b", "sambanova", "Meta-Llama-3.3-70B-Instruct", "SAMBANOVA_API_KEY", 60_000, False, 2, ("executor", "default"), "https://api.sambanova.ai/v1/chat/completions"),
            # 7. Protected Safety Net (strictly last)
            ModelSlot("openrouter", "openrouter", "openrouter/free", "OPENROUTER_API_KEY", 100_000, True, 2, ("default", "planner", "executor", "decider", "vision"), "https://openrouter.ai/api/v1/chat/completions", True),
            ModelSlot("kilo", "kilo", "kilo-auto/free", "", 100_000, False, 2, ("default", "planner", "executor", "decider"), "https://api.kilo.ai/api/gateway/chat/completions", True),
            ModelSlot("cohere", "cohere", "command-a-03-2025", "COHERE_API_KEY", 60_000, False, 1, ("default", "planner", "executor"), "https://api.cohere.com/compatibility/v1/chat/completions", True),
            ModelSlot("ollama", "ollama", "ollama", "OLLAMA_BASE_URL", 200_000, True, 2, ("default", "planner", "executor", "decider", "vision"), "", True),
        ]
        for slot in self._model_slots:
            self._slot_semaphores[slot.name] = asyncio.Semaphore(slot.max_concurrent)

        # Circuit breakers per provider
        self._circuit_breakers: Dict[str, CircuitBreaker] = {}
        self._cb_lock = asyncio.Lock()

        # Rate limiter for Groq only (Ollama has no rate limits)
        self._groq_rate_limiter = TokenBucket(
            rate=self._settings.GROQ_REQUESTS_PER_MINUTE / 60.0,
            capacity=max(1, self._settings.GROQ_REQUESTS_PER_MINUTE // 2),
        )

        # HTTP clients (lazy-initialized)
        self._groq_client = None
        self._ollama_client = None
        self._ollama_down_until: float = 0.0
        self._ollama_check_cache: Optional[tuple] = None  # (timestamp, reachable)

        # Role → Cloud Groq model mapping (default when online)
        self._cloud_role_models: Dict[str, str] = {
            "planner": self._settings.PLANNER_MODEL,
            "automation": self._settings.AUTOMATION_MODEL,
            "voice": self._settings.VOICE_MODEL,
        }

        # Role → Ollama model mapping (offline-only fallback)
        self._role_models: Dict[str, str] = {
            "planner": self._settings.OLLAMA_MODEL,
            "automation": self._settings.OLLAMA_MODEL,
            "voice": self._settings.OLLAMA_INTENT_MODEL,
        }

        # Cloud-first fallback order: Groq cloud models first; local Ollama ONLY when offline
        self._fallback_order = [
            self._settings.PLANNER_MODEL,      # Default >27B cloud model (openai/gpt-oss-120b)
            self._settings.AUTOMATION_MODEL,
            self._settings.VOICE_MODEL,
            "qwen/qwen3.8-27b",
            "openai/gpt-oss-20b",
            self._settings.OLLAMA_MODEL,       # Offline fallback only
            self._settings.OLLAMA_INTENT_MODEL,
        ]
        self._online_check_cache: Optional[tuple] = None  # (timestamp, online)

    def _get_cb(self, model: str) -> CircuitBreaker:
        """Get or create circuit breaker for a model."""
        if model not in self._circuit_breakers:
            self._circuit_breakers[model] = CircuitBreaker(provider=model)
        return self._circuit_breakers[model]

    async def _is_circuit_open(self, model: str) -> bool:
        """Check if a model is circuit-broken and attempt half-open recovery."""
        async with self._cb_lock:
            cb = self._get_cb(model)
            if cb.state == CircuitState.OPEN:
                elapsed = time.monotonic() - cb.open_time
                if elapsed > self._settings.CIRCUIT_BREAKER_RESET_SECONDS:
                    cb.state = CircuitState.HALF_OPEN
                    logger.info("Circuit breaker %s -> HALF_OPEN after %.0fs", model, elapsed)
                    return False
                return True
            return False

    async def _record_failure(self, model: str) -> None:
        async with self._cb_lock:
            cb = self._get_cb(model)
            cb.failure_count += 1
            cb.last_failure_time = time.monotonic()
            if cb.failure_count >= self._settings.CIRCUIT_BREAKER_FAILURES:
                cb.state = CircuitState.OPEN
                cb.open_time = time.monotonic()
                logger.warning("Circuit breaker %s -> OPEN (%d failures)", model, cb.failure_count)

    async def _record_success(self, model: str) -> None:
        async with self._cb_lock:
            cb = self._get_cb(model)
            if cb.state == CircuitState.HALF_OPEN:
                logger.info("Circuit breaker %s -> CLOSED (recovered)", model)
            cb.state = CircuitState.CLOSED
            cb.failure_count = 0

    # ── Model Selection ──────────────────────────────────────────────────────

    def _is_online_fast(self, timeout: float = 0.5) -> bool:
        """Check internet connectivity quickly (TCP to api.groq.com:443) with 15s TTL cache."""
        if not getattr(self._settings, "GROQ_API_KEY", None):
            return False
        now = time.monotonic()
        if self._online_check_cache and (now - self._online_check_cache[0]) < 15.0:
            return bool(self._online_check_cache[1])
        import socket
        online = False
        try:
            with socket.create_connection(("api.groq.com", 443), timeout=timeout):
                online = True
        except OSError:
            online = False
        self._online_check_cache = (now, online)
        return online

    def _get_runtime_routing_spec(self) -> tuple[str, List[str]]:
        """Read routing_policy and normalized fallback_order from nexus.toml."""
        default_order = ["ollama", "llamacpp", "groq", "nvidia_nim", "openrouter"]
        try:
            from nexus_config.runtime_spec import load_runtime_spec

            intel = load_runtime_spec().intelligence
            policy = str(getattr(intel, "routing_policy", "auto") or "auto").strip().lower()
            raw_order = getattr(intel, "fallback_order", None) or default_order
            norm = []
            for p in raw_order:
                tok = str(p).strip().lower()
                if tok == "nvidia":
                    tok = "nvidia_nim"
                if tok and tok not in norm:
                    norm.append(tok)
            return policy, norm or default_order
        except Exception:
            return "auto", default_order

    def _ordered_cloud_models(self, role: Optional[str] = None) -> List[str]:
        primary = (
            self._cloud_role_models[role]
            if (role and role in self._cloud_role_models)
            else self._settings.PLANNER_MODEL
        )
        order = [primary]
        for m in self._fallback_order:
            if self._is_groq_model(m) and m not in order:
                order.append(m)
        return order

    def _ordered_local_models(self, role: Optional[str] = None) -> List[str]:
        local_primary = self._role_models.get(role or "planner", self._settings.OLLAMA_MODEL)
        order = [local_primary]
        for m in (self._settings.OLLAMA_MODEL, self._settings.OLLAMA_INTENT_MODEL):
            if m and m not in order:
                order.append(m)
        return order

    def _resolve_model(self, role: Optional[str] = None, model: Optional[str] = None) -> str:
        """
        Resolve primary model honoring nexus.toml `routing_policy` and `fallback_order`.
        """
        if model:
            return model
        policy, fallback_order = self._get_runtime_routing_spec()
        if policy == "local_only":
            return self._ordered_local_models(role)[0]
        if policy == "balanced" and role == "voice" and "ollama" in fallback_order:
            return self._ordered_local_models(role)[0]
        if policy in ("cloud_first", "auto", "balanced") and "groq" in fallback_order and self._is_online_fast():
            return self._ordered_cloud_models(role)[0]
        return self._ordered_local_models(role)[0]

    def _get_model_order(self, role: Optional[str] = None) -> List[str]:
        """
        Return models in priority order honoring nexus.toml `routing_policy` & `fallback_order`.
        """
        policy, fallback_order = self._get_runtime_routing_spec()
        if policy == "local_only":
            return self._ordered_local_models(role) if "ollama" in fallback_order else self._get_lane_local_models(role)

        online = self._is_online_fast()
        has_groq = "groq" in fallback_order

        if policy == "balanced" and role == "voice":
            if "ollama" in fallback_order and self._is_ollama_reachable_fast():
                return self._ordered_local_models(role)
            if online and has_groq:
                return self._ordered_cloud_models(role)
            return self._ordered_local_models(role)

        if policy in ("cloud_first", "auto", "balanced") and online and has_groq:
            return self._ordered_cloud_models(role)

        return self._ordered_local_models(role)

    def _is_ollama_reachable_fast(self, timeout: float = 0.4) -> bool:
        """Quickly probe Ollama /api/tags with short TTL caching."""
        now = time.monotonic()
        if now < self._ollama_down_until:
            return False
        if self._ollama_check_cache and (now - self._ollama_check_cache[0]) < 30.0:
            return bool(self._ollama_check_cache[1])
        import urllib.request
        base_url = getattr(self._settings, "OLLAMA_BASE_URL", "http://localhost:11434")
        reachable = False
        try:
            with urllib.request.urlopen(f"{base_url}/api/tags", timeout=timeout) as resp:
                reachable = (resp.status == 200)
        except Exception:
            reachable = False
        self._ollama_check_cache = (now, reachable)
        if not reachable:
            self._ollama_down_until = now + self._settings.CIRCUIT_BREAKER_RESET_SECONDS
        return reachable

    def get_active_model_info(self, role: str = "planner") -> Dict[str, Any]:
        """Return which model and provider will handle requests right now."""
        groq_ok = bool(getattr(self._settings, "GROQ_API_KEY", None))
        online_ok = self._is_online_fast() if groq_ok else False
        cloud_model = self._cloud_role_models.get(role or "planner", getattr(self._settings, "PLANNER_MODEL", "openai/gpt-oss-120b"))
        local_model = self._role_models.get(role or "planner", self._settings.OLLAMA_MODEL)
        if online_ok and groq_ok:
            return {
                "active_model": cloud_model,
                "active_provider": "groq",
                "local_model": local_model,
                "cloud_model": cloud_model,
                "online": True,
                "ollama_reachable": False,
                "groq_configured": True,
            }
        ollama_ok = self._is_ollama_reachable_fast()
        return {
            "active_model": local_model,
            "active_provider": "ollama",
            "local_model": local_model,
            "cloud_model": cloud_model,
            "online": False,
            "ollama_reachable": ollama_ok,
            "groq_configured": groq_ok,
        }

    def _is_groq_model(self, model: str) -> bool:
        """Check if a model name is a Groq model."""
        groq_models = {
            self._settings.PLANNER_MODEL,
            self._settings.AUTOMATION_MODEL,
            self._settings.VOICE_MODEL,
            "openai/gpt-oss-120b",
            "openai/gpt-oss-20b",
            "llama-3.1-8b-instant",
            "llama-3.3-70b-versatile",
        }
        return model in groq_models or model.startswith(("qwen/", "openai/", "llama-", "mixtral-", "gemma2-"))

    def get_pool_status(self) -> Dict[str, Any]:
        """Return live Hydra slot health for HUD and diagnostics."""
        keys = self._load_extra_cloud_keys()
        now = time.monotonic()
        slots: Dict[str, Dict[str, Any]] = {}
        ready = 0
        for slot in self._model_slots:
            configured = not slot.env_var or bool(keys.get(slot.env_var))
            cooldown_keys = [slot.name] + [k for k in self._slot_cooldowns if k.startswith(f"{slot.name}:key")]
            cooldown_values = [max(0.0, self._slot_cooldowns[k] - now) for k in cooldown_keys]
            cooldown = min(cooldown_values) if cooldown_values else 0.0
            if cooldown > 0:
                state = "cooldown"
            elif not configured and slot.name != "ollama":
                state = "unconfigured"
            else:
                state = "ready"
                ready += 1
            slots[slot.name] = {
                "status": state,
                "remaining_cooldown_s": round(cooldown, 1),
                "model": slot.model,
                "max_input_tokens": slot.max_input_tokens,
            }
        return {"ready": ready, "slots": slots}

    def _cooldown_slot(self, slot_name: str, seconds: float) -> None:
        self._slot_cooldowns[slot_name] = time.monotonic() + max(0.0, seconds)

    @staticmethod
    def _estimate_messages_tokens(messages: List[Dict[str, Any]]) -> int:
        chars = 0
        for m in messages:
            c = m.get("content", "")
            if isinstance(c, str):
                chars += len(c)
            elif isinstance(c, list):
                for part in c:
                    if isinstance(part, dict) and part.get("type") == "text":
                        chars += len(str(part.get("text", "")))
                    elif isinstance(part, dict) and part.get("type") == "image_url":
                        chars += 1200
        return max(1, chars // 4)

    @staticmethod
    def _messages_require_vision(messages: List[Dict[str, Any]]) -> bool:
        for m in messages:
            c = m.get("content")
            if isinstance(c, list):
                for part in c:
                    if isinstance(part, dict) and part.get("type") in ("image_url", "image"):
                        return True
        return False

    @staticmethod
    def _iter_slot_keys(slot: ModelSlot, keys: Dict[str, str]) -> List[tuple[str, str]]:
        """Return list of (cooldown_key, api_key) for a slot (supports comma-separated keys)."""
        if not slot.env_var:
            return [(slot.name, "")]
        raw = str(keys.get(slot.env_var) or "").strip()
        if not raw:
            return []
        if slot.provider == "cloudflare" and not str(keys.get("CLOUDFLARE_ACCOUNT_ID") or "").strip():
            return []
        parts = [p.strip() for p in raw.split(",") if p.strip()]
        if len(parts) <= 1:
            return [(slot.name, parts[0])]
        return [(f"{slot.name}:key{i}", k) for i, k in enumerate(parts)]

    def _select_hydra_candidates(
        self,
        role: str,
        messages: List[Dict[str, Any]],
        *,
        keys: Optional[Dict[str, str]] = None,
    ) -> List[tuple[ModelSlot, str, str, str]]:
        """
        Return ordered [(slot, cooldown_key, api_key, endpoint_url)] for the requested role.
        Safety-net slots are ALWAYS sorted strictly last.
        """
        norm_role = (role or "default").strip().lower()
        if norm_role not in ("default", "planner", "executor", "decider", "vision"):
            norm_role = "default"
        keys_map = keys if keys is not None else self._load_extra_cloud_keys()
        est_tokens = self._estimate_messages_tokens(messages)
        needs_vision = self._messages_require_vision(messages)
        now = time.monotonic()

        _ROLE_PROVIDER_PRIORITY = {
            "planner": ("nvidia", "google", "zai", "groq", "cloudflare", "sambanova"),
            "executor": ("groq", "nvidia", "zai", "cloudflare", "sambanova", "google"),
            "decider": ("nvidia", "google", "zai", "groq", "cloudflare", "sambanova"),
            "vision": ("google", "nvidia", "zai"),
            "default": ("nvidia", "google", "zai", "groq", "cloudflare", "sambanova"),
        }
        prov_order = _ROLE_PROVIDER_PRIORITY.get(norm_role, _ROLE_PROVIDER_PRIORITY["default"])

        primaries: List[tuple[int, int, ModelSlot, str, str, str]] = []
        safety_nets: List[tuple[int, int, ModelSlot, str, str, str]] = []

        for idx, slot in enumerate(self._model_slots):
            if slot.provider == "ollama":
                continue
            if norm_role != "default" and norm_role not in slot.roles:
                continue
            if needs_vision and not slot.supports_vision:
                continue
            if est_tokens > slot.max_input_tokens:
                continue

            slot_keys = self._iter_slot_keys(slot, keys_map)
            if not slot_keys:
                continue

            url = slot.base_url
            if slot.provider == "cloudflare":
                acct = str(keys_map.get("CLOUDFLARE_ACCOUNT_ID") or "").strip()
                url = url.replace("{account_id}", acct)

            prov_rank = prov_order.index(slot.provider) if slot.provider in prov_order else 99
            for cd_key, api_key in slot_keys:
                if self._slot_cooldowns.get(cd_key, 0.0) > now:
                    continue
                entry = (prov_rank, idx, slot, cd_key, api_key, url)
                if slot.safety_net:
                    safety_nets.append(entry)
                else:
                    primaries.append(entry)

        primaries.sort(key=lambda t: (t[0], t[1]))
        safety_nets.sort(key=lambda t: t[1])
        ordered = primaries + safety_nets
        return [(s, cd, ak, u) for _, _, s, cd, ak, u in ordered]

    def _apply_hydra_cooldown(
        self,
        cooldown_key: str,
        status_code: int,
        headers: Any = None,
        body_text: str = "",
    ) -> None:
        """Apply provider/key cooldowns for 429, 401/402/403/404, 5xx, and rate-limit headers."""
        hdrs = {str(k).lower(): str(v) for k, v in (headers or {}).items()}
        low_body = (body_text or "").lower()
        if status_code == 429:
            retry_after = hdrs.get("retry-after")
            if retry_after and retry_after.replace(".", "", 1).isdigit():
                secs = max(5.0, float(retry_after))
            elif any(tok in low_body for tok in ("daily", "per day", "rpd", "day limit", "quota exceeded")):
                secs = 1800.0
            else:
                secs = 65.0
            self._cooldown_slot(cooldown_key, secs)
        elif status_code in (401, 402, 403, 404):
            self._cooldown_slot(cooldown_key, 21600.0)
        elif status_code >= 500:
            self._cooldown_slot(cooldown_key, 30.0)

    def _check_proactive_rate_limit_headers(self, cooldown_key: str, headers: Any) -> None:
        if not headers:
            return
        hdrs = {str(k).lower(): str(v) for k, v in headers.items()}
        rem_req = hdrs.get("x-ratelimit-remaining-requests")
        rem_tok = hdrs.get("x-ratelimit-remaining-tokens")
        if rem_req == "0" or rem_tok == "0":
            self._cooldown_slot(cooldown_key, 65.0)

    async def hydra_generate(
        self,
        messages: List[Dict[str, Any]],
        *,
        role: Literal["default", "planner", "executor", "decider", "vision"] = "default",
        temperature: float = 0.1,
        max_tokens: int = 2048,
    ) -> LLMResponse:
        """Role-aware non-streaming generation across Hydra slots with multi-key rotation."""
        t0 = time.perf_counter()
        candidates = self._select_hydra_candidates(role, messages)
        last_error = "No configured Hydra slots available"
        try:
            messages = self._check_and_prepare_cloud_payload(
                candidates[0][0].provider if candidates else "hydra",
                messages,
                base_url=candidates[0][3] if candidates else "",
            )
        except PermissionError as exc:
            return LLMResponse(
                content="", provider="privacy_gate", model="none", role=role,
                success=False, error=str(exc), duration_ms=(time.perf_counter() - t0) * 1000,
            )

        for slot, cd_key, api_key, url in candidates:
            sem = self._slot_semaphores.setdefault(slot.name, asyncio.Semaphore(slot.max_concurrent))
            headers = {"Content-Type": "application/json"}
            if api_key:
                headers["Authorization"] = f"Bearer {api_key}"
            payload = {
                "model": slot.model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
                "stream": False,
            }
            try:
                async with sem:
                    resp = await self._hydra_client.post(url, headers=headers, json=payload)
                if resp.status_code >= 400:
                    last_error = f"{slot.name} HTTP {resp.status_code}: {resp.text[:200]}"
                    self._apply_hydra_cooldown(cd_key, resp.status_code, resp.headers, resp.text)
                    continue
                self._check_proactive_rate_limit_headers(cd_key, resp.headers)
                data = resp.json()
                choice = (data.get("choices") or [{}])[0]
                content = str((choice.get("message") or {}).get("content") or "")
                usage = data.get("usage") or {}
                return LLMResponse(
                    content=content,
                    provider=slot.provider,
                    model=slot.model,
                    role=role,
                    input_tokens=int(usage.get("prompt_tokens") or 0),
                    output_tokens=int(usage.get("completion_tokens") or 0),
                    duration_ms=(time.perf_counter() - t0) * 1000.0,
                    success=True,
                )
            except Exception as exc:
                last_error = f"{slot.name}: {exc}"
                self._cooldown_slot(cd_key, 15.0)
                continue

        # Offline local Ollama fallback if all cloud slots failed/unconfigured
        try:
            local_model = self._get_lane_local_models(role)[0]
            local_resp = await self._call_ollama(local_model, messages, temperature, max_tokens)
            local_resp.role = role
            return local_resp
        except Exception as exc:
            return LLMResponse(
                content="",
                provider="none",
                model="none",
                role=role,
                duration_ms=(time.perf_counter() - t0) * 1000.0,
                success=False,
                error=f"{last_error}; local fallback: {exc}",
            )

    async def stream_lines(
        self,
        messages: List[Dict[str, Any]],
        *,
        role: Literal["default", "planner", "executor", "decider", "vision"] = "executor",
        temperature: float = 0.1,
        max_tokens: int = 2048,
    ) -> AsyncIterator[str]:
        """
        Stream OpenAI-compatible SSE (`stream=True`) and yield each complete line
        the millisecond `\n` arrives. Falls back to next slot if stream fails before yielding.
        """
        candidates = self._select_hydra_candidates(role, messages)
        try:
            messages = self._check_and_prepare_cloud_payload(
                candidates[0][0].provider if candidates else "hydra",
                messages,
                base_url=candidates[0][3] if candidates else "",
            )
        except PermissionError:
            return
        for slot, cd_key, api_key, url in candidates:
            sem = self._slot_semaphores.setdefault(slot.name, asyncio.Semaphore(slot.max_concurrent))
            headers = {"Content-Type": "application/json"}
            if api_key:
                headers["Authorization"] = f"Bearer {api_key}"
            payload = {
                "model": slot.model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
                "stream": True,
            }
            yielded_any = False
            buf = ""
            try:
                async with sem:
                    async with self._hydra_client.stream("POST", url, headers=headers, json=payload) as resp:
                        if resp.status_code >= 400:
                            body = (await resp.aread()).decode("utf-8", errors="ignore")
                            self._apply_hydra_cooldown(cd_key, resp.status_code, resp.headers, body)
                            continue
                        self._check_proactive_rate_limit_headers(cd_key, resp.headers)
                        async for raw_line in resp.aiter_lines():
                            if not raw_line:
                                continue
                            line = raw_line.strip()
                            if line.startswith("data:"):
                                line = line[5:].strip()
                            if not line or line == "[DONE]":
                                continue
                            try:
                                chunk = json.loads(line)
                            except json.JSONDecodeError:
                                continue
                            delta = ((chunk.get("choices") or [{}])[0].get("delta") or {}).get("content")
                            if not delta:
                                continue
                            buf += str(delta)
                            while "\n" in buf:
                                complete, buf = buf.split("\n", 1)
                                stripped = complete.strip()
                                if stripped:
                                    yielded_any = True
                                    yield stripped
                if buf.strip():
                    yielded_any = True
                    yield buf.strip()
                if yielded_any:
                    return
            except Exception:
                self._cooldown_slot(cd_key, 15.0)
                if yielded_any:
                    return
                continue

        # Fallback: non-streaming hydra_generate split by line
        fallback = await self.hydra_generate(messages, role=role, temperature=temperature, max_tokens=max_tokens)
        if fallback.success and fallback.content:
            for ln in fallback.content.splitlines():
                if ln.strip():
                    yield ln.strip()

    # ── Public API ───────────────────────────────────────────────────────────

    def _load_extra_cloud_keys(self) -> Dict[str, str]:
        """Load extra provider keys (OpenRouter, NVIDIA NIM, Gemini, Anthropic, OpenAI, OmniRoute)."""
        keys: Dict[str, str] = {}
        for env_file in (
            APP_ROOT / "cloud-keys.env",
            Path.home() / ".openjarvis" / "cloud-keys.env",
        ):
            if env_file.exists():
                try:
                    for raw in env_file.read_text(encoding="utf-8", errors="ignore").splitlines():
                        line = raw.strip()
                        if line and not line.startswith("#") and "=" in line:
                            k, v = line.split("=", 1)
                            val = v.strip().strip('"').strip("'")
                            if val:
                                keys[k.strip()] = val
                except OSError:
                    pass
        for name in (
            "OPENAI_API_KEY",
            "ANTHROPIC_API_KEY",
            "GEMINI_API_KEY",
            "GOOGLE_API_KEY",
            "OPENROUTER_API_KEY",
            "NVIDIA_API_KEY",
            "GROQ_API_KEY",
            "ZAI_API_KEY",
            "CLOUDFLARE_API_TOKEN",
            "CLOUDFLARE_ACCOUNT_ID",
            "MISTRAL_API_KEY",
            "SAMBANOVA_API_KEY",
            "COHERE_API_KEY",
            "OLLAMA_BASE_URL",
            "MINIMAX_API_KEY",
            "OMNIROUTE_URL",
            "OMNIROUTE_MODELS",
        ):
            val = os.environ.get(name) or getattr(self._settings, name, None)
            if val:
                keys[name] = str(val)
        return keys

    @staticmethod
    def _detect_extra_cloud_provider(model_name: str) -> Optional[str]:
        m = (model_name or "").strip()
        if not m:
            return None
        if m == "ultron-free" or m.startswith("omniroute/"):
            return "omniroute"
        if m.startswith(("nvapi-", "nvidia/")):
            return "nvidia"
        if m.startswith(("gpt-", "o1-", "o3-", "o4-", "chatgpt-")):
            return "openai"
        if m.startswith("claude-"):
            return "anthropic"
        if m.startswith("gemini-"):
            return "google"
        if m.startswith("openrouter/") or m.endswith(":free"):
            return "openrouter"
        return None

    @staticmethod
    def resolve_lane(role: Optional[str] = None, query: Optional[str] = None) -> str:
        """
        Map high-level dual-lane names ("fast"/"live" vs "deep"/"reasoning") or "auto"
        into router roles while preserving legacy ("planner"|"automation"|"voice").
        """
        r = (role or "").strip().lower()
        if r in ("fast", "live", "voice", "intent"):
            return "voice"
        if r in ("deep", "reasoning", "coding", "planner"):
            return "planner"
        if r == "automation":
            return "automation"
        if r in ("auto", ""):
            if query:
                from nexus_brain.complexity import score_complexity

                comp = score_complexity(query)
                return "planner" if comp.tier in ("moderate", "complex", "very_complex") else "voice"
            return "planner"
        return "planner"

    def _get_lane_local_models(self, role: str) -> List[str]:
        """Return ordered local models (fast vs deep lane + configured OLLAMA_MODEL)."""
        models: List[str] = []
        try:
            from nexus_config.runtime_spec import load_runtime_spec

            spec = load_runtime_spec()
            if role == "voice":
                models.extend([spec.intelligence.fast_model, self._settings.OLLAMA_INTENT_MODEL, self._settings.OLLAMA_MODEL])
            else:
                models.extend([self._settings.OLLAMA_MODEL, spec.intelligence.deep_model, spec.intelligence.fast_model])
        except Exception:
            if role == "voice":
                models.extend([self._settings.OLLAMA_INTENT_MODEL, self._settings.OLLAMA_MODEL])
            else:
                models.append(self._settings.OLLAMA_MODEL)
        dedup: List[str] = []
        for m in models:
            if m and m not in dedup:
                dedup.append(m)
        return dedup

    def _check_and_prepare_cloud_payload(
        self,
        provider: str,
        messages: List[Dict[str, Any]],
        *,
        base_url: str = "",
    ) -> List[Dict[str, Any]]:
        """
        Enforce secret/OTP/card scrubbing and the Vision Privacy Gate before any
        payload leaves localhost. Preserves attached images when only text is redacted.
        """
        from nexus_tools.security_guard import (
            evaluate_vision_privacy,
            is_local_engine_target,
            sanitize_messages_for_engine,
        )

        is_local = is_local_engine_target(provider, base_url)
        if not is_local:
            gate = evaluate_vision_privacy(
                messages,
                target_provider=provider,
                target_url=base_url,
            )
            if not gate.allowed:
                raise PermissionError(gate.reason or "Blocked by Vision Privacy Gate")
        return sanitize_messages_for_engine(messages, is_local=is_local)

    async def _call_extra_cloud_httpx(
        self,
        provider: str,
        model: str,
        messages: List[Dict[str, str]],
        temperature: float,
        max_tokens: int,
    ) -> Optional[LLMResponse]:
        """Direct lightweight httpx cloud call inspired by OpenUltron cloud_router.py."""
        import httpx

        keys = self._load_extra_cloud_keys()
        provider_base_url = (
            keys.get("OMNIROUTE_URL", "http://127.0.0.1:20128").rstrip("/")
            if provider == "omniroute"
            else ""
        )
        messages = self._check_and_prepare_cloud_payload(
            provider, messages, base_url=provider_base_url
        )
        if provider == "omniroute":
            base_url = provider_base_url
            target_model = model.removeprefix("omniroute/") or keys.get("OMNIROUTE_MODELS", "ultron-free")
            url = f"{base_url}/v1/chat/completions"
            headers = {"Content-Type": "application/json"}
        elif provider == "nvidia":
            api_key = keys.get("NVIDIA_API_KEY", "")
            if not api_key:
                return None
            base_url = "https://integrate.api.nvidia.com/v1"
            target_model = model.removeprefix("nvidia/")
            url = f"{base_url}/chat/completions"
            headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        elif provider == "openrouter":
            api_key = keys.get("OPENROUTER_API_KEY", "")
            if not api_key:
                return None
            target_model = model.removeprefix("openrouter/") if model.count("/") >= 2 else model
            url = "https://openrouter.ai/api/v1/chat/completions"
            headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        elif provider == "openai":
            api_key = keys.get("OPENAI_API_KEY", "")
            if not api_key:
                return None
            target_model = model
            url = "https://api.openai.com/v1/chat/completions"
            headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        elif provider == "anthropic":
            api_key = keys.get("ANTHROPIC_API_KEY", "")
            if not api_key:
                return None
            sys_txt = ""
            chat_msgs = []
            for m in messages:
                role = m.get("role", "user")
                if role == "system":
                    sys_txt = (sys_txt + "\n" + (m.get("content") or "")).strip()
                else:
                    chat_msgs.append(
                        {"role": "assistant" if role == "assistant" else "user", "content": m.get("content") or ""}
                    )
            payload_ant: Dict[str, Any] = {
                "model": model,
                "messages": chat_msgs,
                "max_tokens": min(max_tokens, 4096),
                "temperature": temperature,
            }
            if sys_txt:
                payload_ant["system"] = sys_txt
            async with httpx.AsyncClient(timeout=90) as client:
                r = await client.post(
                    "https://api.anthropic.com/v1/messages",
                    json=payload_ant,
                    headers={
                        "x-api-key": api_key,
                        "anthropic-version": "2023-06-01",
                        "Content-Type": "application/json",
                    },
                )
                r.raise_for_status()
                data = r.json()
                text = "".join(
                    b.get("text", "") for b in (data.get("content") or []) if b.get("type") == "text"
                )
                return LLMResponse(content=text, provider="anthropic", model=model)
        elif provider == "google":
            api_key = keys.get("GEMINI_API_KEY") or keys.get("GOOGLE_API_KEY", "")
            if not api_key:
                return None
            contents = []
            for m in messages:
                role = m.get("role", "user")
                txt = m.get("content") or ""
                if role == "system":
                    contents.append({"role": "user", "parts": [{"text": txt}]})
                    contents.append({"role": "model", "parts": [{"text": "Understood."}]})
                elif role == "assistant":
                    contents.append({"role": "model", "parts": [{"text": txt}]})
                else:
                    contents.append({"role": "user", "parts": [{"text": txt}]})
            g_url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
            async with httpx.AsyncClient(timeout=90) as client:
                r = await client.post(
                    g_url,
                    json={
                        "contents": contents,
                        "generationConfig": {
                            "temperature": temperature,
                            "maxOutputTokens": min(max_tokens, 4096),
                        },
                    },
                )
                r.raise_for_status()
                data = r.json()
                parts = data.get("candidates", [{}])[0].get("content", {}).get("parts", [])
                text = "".join(p.get("text", "") for p in parts)
                return LLMResponse(content=text, provider="google", model=model)
        else:
            return None

        payload: Dict[str, Any] = {
            "model": target_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": min(max_tokens, 4096),
        }
        async with httpx.AsyncClient(timeout=90) as client:
            r = await client.post(url, json=payload, headers=headers)
            r.raise_for_status()
            data = r.json()
            msg = (data.get("choices") or [{}])[0].get("message") or {}
            return LLMResponse(content=(msg.get("content") or ""), provider=provider, model=target_model)

    async def _try_extra_cloud_fallback(
        self,
        messages: List[Dict[str, str]],
        temperature: float,
        max_tokens: int,
        explicit_model: Optional[str] = None,
    ) -> Optional[LLMResponse]:
        """Try configured secondary cloud providers (OpenRouter, NVIDIA NIM, OmniRoute, etc.)."""
        if explicit_model:
            prov = self._detect_extra_cloud_provider(explicit_model)
            if prov:
                try:
                    return await self._call_extra_cloud_httpx(
                        prov, explicit_model, messages, temperature, max_tokens
                    )
                except Exception as exc:
                    logger.debug("Explicit extra cloud model %s failed: %s", explicit_model, exc)
            return None

        policy, fallback_order = self._get_runtime_routing_spec()
        if policy == "local_only":
            return None

        keys = self._load_extra_cloud_keys()
        available: Dict[str, tuple[str, str]] = {}
        if keys.get("OPENROUTER_API_KEY"):
            available["openrouter"] = ("openrouter", "meta-llama/llama-3.3-70b-instruct:free")
        if keys.get("NVIDIA_API_KEY"):
            available["nvidia_nim"] = ("nvidia", "nvidia/llama-3.3-nemotron-super-49b-v1")
        if keys.get("OPENAI_API_KEY"):
            available["openai"] = ("openai", "gpt-4o-mini")
        if keys.get("GEMINI_API_KEY") or keys.get("GOOGLE_API_KEY"):
            available["google"] = ("google", "gemini-2.5-flash")
        if keys.get("ANTHROPIC_API_KEY"):
            available["anthropic"] = ("anthropic", "claude-sonnet-4-5")

        candidates: List[tuple[str, str]] = []
        for entry in fallback_order:
            if entry in available and available[entry] not in candidates:
                candidates.append(available[entry])
        for pair in available.values():
            if pair not in candidates:
                candidates.append(pair)

        for prov, mdl in candidates:
            try:
                res = await self._call_extra_cloud_httpx(prov, mdl, messages, temperature, max_tokens)
                if res and res.content.strip():
                    return res
            except Exception as exc:
                logger.debug("Backup cloud provider %s failed: %s", prov, exc)
        return None

    async def generate(
        self,
        messages: List[Dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        response_format: Optional[Dict[str, str]] = None,
        role: Optional[str] = None,
        model: Optional[str] = None,
        prefer_provider: Optional[str] = None,
    ) -> LLMResponse:
        """
        Send messages to the LLM across dual lanes (fast/live vs deep/reasoning)
        with secret scrubbing, Vision Privacy Gate, and resilient failover:
        Groq -> NVIDIA NIM / OpenRouter :free -> Local Ollama -> Local llama.cpp.
        """
        if not messages or not any(str(m.get("content") or "").strip() for m in messages if m.get("role") == "user"):
            raise ValueError("Handoff[orchestrator->llm_router] refused empty user messages in generate()")

        last_user = next(
            (str(m.get("content") or "") for m in reversed(messages) if m.get("role") == "user"),
            "",
        )
        logger.debug("Handoff[llm_router.generate] role=%s msgs=%d user_chars=%d", role, len(messages), len(last_user))
        resolved_role = self.resolve_lane(role, query=last_user)
        if temperature is not None:
            temp = temperature
        elif resolved_role in ("voice", "chat"):
            from nexus_brain.persona import get_conversational_temperature

            temp = get_conversational_temperature()
        else:
            temp = min(0.1, float(self._settings.LLM_TEMPERATURE))
        if max_tokens is not None:
            max_tok = max_tokens
        else:
            from nexus_brain.complexity import adjust_tokens_for_model, score_complexity

            comp = score_complexity(last_user)
            target_m = model or await asyncio.to_thread(self._resolve_model, resolved_role)
            max_tok = min(self._settings.LLM_MAX_TOKENS, adjust_tokens_for_model(comp.suggested_max_tokens, target_m))
        start = time.perf_counter()

        # Respect routing_policy & fallback_order from nexus.toml when prefer_provider not overridden
        routing_policy, cfg_fallback_order = self._get_runtime_routing_spec()
        if prefer_provider is None and routing_policy == "local_only":
            prefer_provider = "ollama"

        hydra_candidates = self._select_hydra_candidates(resolved_role, messages)
        has_hydra_key = any(bool(candidate[2]) for candidate in hydra_candidates)
        legacy_groq_override = "_call_groq" in getattr(self, "__dict__", {})
        if routing_policy != "local_only" and prefer_provider != "ollama" and model is None and has_hydra_key and not legacy_groq_override:
            try:
                hydra_response = await self.hydra_generate(
                    messages,
                    role=resolved_role,
                    temperature=temp,
                    max_tokens=max_tok,
                )
                if hydra_response.success and hydra_response.content.strip():
                    hydra_response.duration_ms = (time.perf_counter() - start) * 1000
                    return hydra_response
            except PermissionError as priv_err:
                return LLMResponse(
                    content="", provider="privacy_gate", model="none", role=resolved_role,
                    success=False, error=str(priv_err),
                    duration_ms=(time.perf_counter() - start) * 1000,
                )

        # If caller explicitly named a non-Groq cloud model (OpenRouter/OpenAI/Anthropic/Gemini/NVIDIA/OmniRoute)
        if model and self._detect_extra_cloud_provider(model):
            try:
                extra_res = await self._try_extra_cloud_fallback(messages, temp, max_tok, explicit_model=model)
                if extra_res and extra_res.content.strip():
                    extra_res.duration_ms = (time.perf_counter() - start) * 1000
                    return extra_res
            except PermissionError as priv_err:
                return LLMResponse(
                    content="",
                    provider="privacy_gate",
                    model=model,
                    role=resolved_role,
                    success=False,
                    error=str(priv_err),
                    duration_ms=(time.perf_counter() - start) * 1000,
                )

        model_order = await asyncio.to_thread(self._get_model_order, resolved_role)
        if prefer_provider == "ollama":
            model_order = self._get_lane_local_models(resolved_role)
        elif prefer_provider == "groq":
            model_order = [m for m in self._fallback_order if self._is_groq_model(m)]

        last_error: Optional[str] = None
        models_tried = 0

        for model_name in model_order:
            models_tried += 1
            if not self._is_groq_model(model_name) and prefer_provider != "ollama":
                if time.monotonic() < self._ollama_down_until:
                    logger.debug("Skipping %s — Ollama unreachable cooldown active", model_name)
                    continue
            if await self._is_circuit_open(model_name):
                logger.debug("Skipping %s — circuit is OPEN", model_name)
                continue

            if self._is_groq_model(model_name):
                acquired = await self._groq_rate_limiter.acquire()
                if not acquired:
                    logger.warning("Groq rate limited, trying next model")
                    continue

            try:
                if self._is_groq_model(model_name):
                    safe_msgs = self._check_and_prepare_cloud_payload("groq", messages)
                    response = await self._call_groq(
                        model=model_name,
                        messages=safe_msgs,
                        temperature=temp,
                        max_tokens=max_tok,
                        response_format=response_format,
                    )
                else:
                    response = await self._call_ollama(
                        model=model_name,
                        messages=messages,
                        temperature=temp,
                        max_tokens=max_tok,
                        response_format=response_format,
                    )

                await self._record_success(model_name)
                if not response.content.strip() and len(model_order) > 1:
                    logger.debug("Empty response from %s, trying next model", model_name)
                    continue

                duration = (time.perf_counter() - start) * 1000
                response.duration_ms = duration
                response.cost_usd = 0.0
                return response
            except PermissionError as priv_err:
                last_error = str(priv_err)
                # Reroute to local vision if policy requests allow_local_only, otherwise stop cloud leak
                from nexus_tools.security_guard import evaluate_vision_privacy

                gate = evaluate_vision_privacy(messages, target_provider="groq")
                if gate.action != "reroute_local":
                    return LLMResponse(
                        content="",
                        provider="privacy_gate",
                        model=model_name,
                        role=resolved_role,
                        success=False,
                        error=last_error,
                        duration_ms=(time.perf_counter() - start) * 1000,
                    )
                break
            except Exception as e:
                last_error = str(e)
                await self._record_failure(model_name)
                if not self._is_groq_model(model_name) and any(
                    k in last_error.lower() for k in ("connect", "refused", "10061", "timed out")
                ):
                    self._ollama_down_until = time.monotonic() + self._settings.CIRCUIT_BREAKER_RESET_SECONDS
                    self._ollama_check_cache = (time.monotonic(), False)
                logger.warning("%s failed: %s. Trying next model.", model_name, e)

        if prefer_provider != "ollama":
            try:
                extra_backup = await self._try_extra_cloud_fallback(messages, temp, max_tok)
                if extra_backup and extra_backup.content.strip():
                    extra_backup.duration_ms = (time.perf_counter() - start) * 1000
                    extra_backup.role = resolved_role
                    return extra_backup
            except PermissionError as priv_err:
                last_error = str(priv_err)

        # Resilient local failover chain (honoring ollama vs llamacpp order in nexus.toml fallback_order)
        if prefer_provider != "groq":
            local_backends = [b for b in cfg_fallback_order if b in ("ollama", "llamacpp")] or ["ollama", "llamacpp"]
            for backend in local_backends:
                if backend == "ollama":
                    for local_model in self._get_lane_local_models(resolved_role):
                        if local_model in model_order:
                            continue
                        models_tried += 1
                        try:
                            response = await self._call_ollama(
                                model=local_model,
                                messages=messages,
                                temperature=temp,
                                max_tokens=max_tok,
                                response_format=response_format,
                            )
                            if response and response.content.strip():
                                await self._record_success(local_model)
                                response.duration_ms = (time.perf_counter() - start) * 1000
                                response.role = resolved_role
                                return response
                        except Exception as exc:
                            last_error = str(exc)
                            await self._record_failure(local_model)
                elif backend == "llamacpp":
                    try:
                        llama_res = await self._call_llamacpp(messages, temp, max_tok)
                        if llama_res and llama_res.content.strip():
                            llama_res.duration_ms = (time.perf_counter() - start) * 1000
                            llama_res.role = resolved_role
                            return llama_res
                    except Exception as exc:
                        last_error = str(exc)

        duration = (time.perf_counter() - start) * 1000

        return LLMResponse(
            content="",
            provider="none",
            model="none",
            role=resolved_role,
            success=False,
            error=last_error or "All models exhausted",
            duration_ms=duration,
        )

    async def stream(
        self,
        messages: List[Dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        role: Optional[str] = None,
        model: Optional[str] = None,
    ) -> AsyncIterator[str]:
        """
        Stream tokens from the LLM with automatic model fallback.

        If the primary model fails during streaming, the next available
        model is used for the entire stream.

        Yields:
            Token strings as they arrive.
        """
        if not messages or not any(str(m.get("content") or "").strip() for m in messages if m.get("role") == "user"):
            raise ValueError("Handoff[orchestrator->llm_router] refused empty user messages in stream()")

        last_user = next(
            (str(m.get("content") or "") for m in reversed(messages) if m.get("role") == "user"),
            "",
        )
        logger.debug("Handoff[llm_router.stream] role=%s msgs=%d user_chars=%d", role, len(messages), len(last_user))
        resolved_role = self.resolve_lane(role, query=last_user)
        if temperature is not None:
            temp = temperature
        elif resolved_role in ("voice", "chat"):
            from nexus_brain.persona import get_conversational_temperature

            temp = get_conversational_temperature()
        else:
            temp = min(0.1, float(self._settings.LLM_TEMPERATURE))
        max_tok = max_tokens if max_tokens is not None else self._settings.LLM_MAX_TOKENS

        model_order = await asyncio.to_thread(self._get_model_order, resolved_role)
        last_error = "No models available"

        for model_name in model_order:
            if not self._is_groq_model(model_name) and time.monotonic() < self._ollama_down_until:
                continue
            if await self._is_circuit_open(model_name):
                continue

            if self._is_groq_model(model_name):
                acquired = await self._groq_rate_limiter.acquire()
                if not acquired:
                    continue

            try:
                if self._is_groq_model(model_name):
                    safe_msgs = self._check_and_prepare_cloud_payload("groq", messages)
                    async for token in self._stream_groq(
                        model=model_name, messages=safe_msgs,
                        temperature=temp, max_tokens=max_tok,
                    ):
                        yield token
                else:
                    async for token in self._stream_ollama(
                        model=model_name, messages=messages,
                        temperature=temp, max_tokens=max_tok,
                    ):
                        yield token

                await self._record_success(model_name)
                return
            except Exception as e:
                last_error = str(e)
                await self._record_failure(model_name)
                if not self._is_groq_model(model_name) and any(
                    k in last_error.lower() for k in ("connect", "refused", "10061", "timed out")
                ):
                    self._ollama_down_until = time.monotonic() + self._settings.CIRCUIT_BREAKER_RESET_SECONDS
                    self._ollama_check_cache = (time.monotonic(), False)
                logger.warning("Streaming %s failed: %s", model_name, e)

        # Fallback to local Ollama if cloud stream exhausted
        for local_model in self._get_lane_local_models(resolved_role):
            if local_model in model_order:
                continue
            try:
                async for token in self._stream_ollama(
                    model=local_model, messages=messages, temperature=temp, max_tokens=max_tok
                ):
                    yield token
                return
            except Exception as exc:
                last_error = str(exc)

        yield f"\n[NEXUS WARNING: All models unavailable — {last_error}]"

    # ── Ollama Implementation (Primary) ──────────────────────────────────────

    async def _call_llamacpp(
        self,
        messages: List[Dict[str, Any]],
        temperature: float,
        max_tokens: int,
    ) -> Optional[LLMResponse]:
        """Call a local llama.cpp OpenAI-compatible server on localhost."""
        import httpx

        base_url = "http://127.0.0.1:8080"
        model_id = "local-gguf"
        try:
            from nexus_config.runtime_spec import load_runtime_spec

            spec = load_runtime_spec()
            base_url = spec.engine.llamacpp_url.rstrip("/")
            model_id = spec.intelligence.fast_model
        except Exception:
            pass

        payload = {
            "model": model_id,
            "messages": [{"role": m["role"], "content": m.get("content", "")} for m in messages],
            "temperature": temperature,
            "max_tokens": min(max_tokens, 4096),
        }
        async with httpx.AsyncClient(timeout=30) as client:
            r = await client.post(f"{base_url}/v1/chat/completions", json=payload)
            r.raise_for_status()
            data = r.json()
            msg = (data.get("choices") or [{}])[0].get("message") or {}
            return LLMResponse(
                content=(msg.get("content") or ""),
                provider="llamacpp",
                model=model_id,
            )

    async def _get_ollama_client(self):
        if self._ollama_client is None:
            from ollama import AsyncClient
            self._ollama_client = AsyncClient(
                host=self._settings.OLLAMA_BASE_URL,
                timeout=self._settings.LLM_REQUEST_TIMEOUT,
            )
        return self._ollama_client

    async def _call_ollama(
        self, model: str, messages: List[Dict[str, str]],
        temperature: float, max_tokens: int,
        response_format: Optional[Dict[str, str]] = None,
    ) -> LLMResponse:
        logger.info("OLLAMA call starting (model=%s, %d msgs)", model, len(messages))
        call_start = time.perf_counter()
        client = await self._get_ollama_client()

        # Convert messages to Ollama format, preserving attached image payloads for local VLMs
        ollama_messages = []
        for m in messages:
            entry: Dict[str, Any] = {"role": m["role"], "content": m.get("content", "")}
            if m.get("images"):
                entry["images"] = list(m["images"])
            ollama_messages.append(entry)

        options = {
            "temperature": temperature,
            "num_predict": max_tokens,
        }

        if response_format and response_format.get("type") == "json_object":
            options["format"] = "json"

        response = await client.chat(
            model=model,
            messages=ollama_messages,
            options=options,
            stream=False,
        )

        duration = (time.perf_counter() - call_start) * 1000
        raw_content = response.get("message", {}).get("content", "")
        import re as _re
        content = _re.sub(r"<think>[\s\S]*?(?:</think>|$)", "", raw_content).strip() or raw_content

        # Ollama doesn't provide token counts in non-streaming response
        # Estimate based on character count (rough approximation: 1 token ≈ 4 chars)
        input_chars = sum(len(str(m.get("content", ""))) for m in messages)
        output_chars = len(content)
        input_tokens = max(1, input_chars // 4)
        output_tokens = max(1, output_chars // 4)

        logger.info("OLLAMA call completed in %.0fms (est. %d+%d tokens) [%s]",
                    duration, input_tokens, output_tokens, model)

        return LLMResponse(
            content=content,
            provider="ollama",
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
        )

    async def _stream_ollama(
        self, model: str, messages: List[Dict[str, str]],
        temperature: float, max_tokens: int,
    ) -> AsyncIterator[str]:
        logger.info("OLLAMA stream starting (model=%s)", model)
        client = await self._get_ollama_client()

        ollama_messages = [
            {"role": m["role"], "content": m["content"]}
            for m in messages
        ]

        options = {
            "temperature": temperature,
            "num_predict": max_tokens,
        }

        stream = await client.chat(
            model=model,
            messages=ollama_messages,
            options=options,
            stream=True,
        )

        token_count = 0
        async for chunk in stream:
            if chunk.get("message", {}).get("content"):
                token_count += 1
                yield chunk["message"]["content"]

        logger.info("OLLAMA stream completed (%d chunks) [%s]", token_count, model)

    # ── Groq Implementation (Optional Fallback) ──────────────────────────────

    async def _get_groq_client(self):
        if self._groq_client is None:
            from groq import AsyncGroq
            self._groq_client = AsyncGroq(
                api_key=self._settings.GROQ_API_KEY,
                timeout=self._settings.LLM_REQUEST_TIMEOUT,
                max_retries=0,
            )
        return self._groq_client

    _NO_JSON_MODE_MODELS: set[str] = {"openai/gpt-oss-20b"}

    # Groq model max token limits (safety caps aligned with Groq on-demand limits)
    _GROQ_MAX_TOKENS: Dict[str, int] = {
        "openai/gpt-oss-120b": 4096,
        "openai/gpt-oss-20b": 4096,
        "qwen/qwen3.8-27b": 750,
        "llama3-70b-8192": 8192,
        "llama3-8b-8192": 8192,
        "mixtral-8x7b-32768": 32768,
        "gemma-7b-it": 8192,
    }

    def _get_groq_max_tokens(self, model: str, requested: int) -> int:
        """Get safe max tokens for Groq model."""
        cap = self._GROQ_MAX_TOKENS.get(model, 8192)
        return min(requested, cap)

    @staticmethod
    def _extract_json_from_text(raw: str) -> str:
        """Strip markdown fences / prose and extract a balanced JSON object or array."""
        text = (raw or "").strip()
        if text.startswith("```"):
            lines = text.splitlines()
            if lines and lines[0].lstrip().startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            text = "\n".join(lines).strip()
        try:
            return json.dumps(json.loads(text))
        except Exception:
            pass
        for open_ch, close_ch in (("{", "}"), ("[", "]")):
            start_idx = text.find(open_ch)
            if start_idx == -1:
                continue
            depth = 0
            in_str = False
            escape = False
            for i in range(start_idx, len(text)):
                ch = text[i]
                if escape:
                    escape = False
                    continue
                if ch == "\\" and in_str:
                    escape = True
                    continue
                if ch == '"':
                    in_str = not in_str
                    continue
                if not in_str:
                    if ch == open_ch:
                        depth += 1
                    elif ch == close_ch:
                        depth -= 1
                        if depth == 0:
                            candidate = text[start_idx : i + 1]
                            return json.dumps(json.loads(candidate))
        raise ValueError("Could not extract valid JSON from unconstrained fallback response")

    async def _call_groq(
        self, model: str, messages: List[Dict[str, str]],
        temperature: float, max_tokens: int,
        response_format: Optional[Dict[str, str]] = None,
    ) -> LLMResponse:
        logger.info("GROQ call starting (model=%s, %d msgs)", model, len(messages))
        call_start = time.perf_counter()
        client = await self._get_groq_client()
        
        # Apply safety cap for Groq models
        safe_max_tokens = self._get_groq_max_tokens(model, max_tokens)
        if safe_max_tokens != max_tokens:
            logger.info("Capping max_tokens for %s: %d -> %d", model, max_tokens, safe_max_tokens)
        
        safe_messages = self._check_and_prepare_cloud_payload("groq", messages)
        kwargs: Dict[str, Any] = dict(
            model=model,
            messages=safe_messages,
            temperature=temperature,
            max_tokens=safe_max_tokens,
        )
        stripped_json_mode = False
        no_json_models = getattr(self, "_no_json_mode_models", set(self._NO_JSON_MODE_MODELS))
        self._no_json_mode_models = no_json_models
        if response_format:
            if model in no_json_models:
                stripped_json_mode = True
            else:
                kwargs["response_format"] = response_format

        response = None
        for attempt in range(3):
            try:
                response = await client.chat.completions.create(**kwargs)
                break
            except Exception as exc:
                err_str = str(exc)
                # Recover Harmony/Groq tool_use_failed when no tools were bound in JSON-ReAct mode
                if "tool_use_failed" in err_str and "failed_generation" in err_str:
                    import re as _re
                    fg_m = _re.search(r"'failed_generation':\s*('.*?')\s*\}", err_str, _re.DOTALL)
                    if fg_m:
                        try:
                            import ast as _ast
                            raw_fg = _ast.literal_eval(fg_m.group(1))
                            obj = json.loads(raw_fg)
                            if isinstance(obj, dict) and "name" in obj:
                                args = obj.get("arguments") or {}
                                if isinstance(args, str):
                                    try:
                                        args = json.loads(args)
                                    except Exception:
                                        args = {"code": args}
                                return LLMResponse(
                                    content=json.dumps({"tool": obj["name"], "args": args}),
                                    provider="groq",
                                    model=model,
                                )
                        except Exception:
                            pass
                # Free-tier models (e.g. gpt-oss-20b) may reject strict JSON mode with 400 json_validate_failed;
                # retry immediately without response_format and parse JSON from text output instead.
                if ("json_validate_failed" in err_str or "400" in err_str) and "response_format" in kwargs:
                    kwargs.pop("response_format", None)
                    no_json_models.add(model)
                    stripped_json_mode = True
                    continue
                # Daily quota (TPD) exhausted -> fail fast without sleeping so fallback model takes over immediately
                if "tokens per day" in err_str.lower() or "tpd" in err_str.lower():
                    raise
                # Brief retry on transient per-minute (TPM) 429 rate limit
                if ("429" in err_str or "rate_limit" in err_str) and attempt < 2:
                    await asyncio.sleep(0.8 * (attempt + 1))
                    continue
                raise

        choice = response.choices[0]
        usage = response.usage
        duration = (time.perf_counter() - call_start) * 1000

        # GPT-OSS reasoning models may return answer in reasoning field
        content = choice.message.content or ""
        if not content and hasattr(choice.message, "reasoning") and choice.message.reasoning:
            content = choice.message.reasoning
        if stripped_json_mode and content:
            content = self._extract_json_from_text(content)

        logger.info("GROQ call completed in %.0fms (%d+%d tokens) [%s]",
                     duration, usage.prompt_tokens if usage else 0,
                     usage.completion_tokens if usage else 0, model)

        return LLMResponse(
            content=content,
            provider="groq",
            model=model,
            input_tokens=usage.prompt_tokens if usage else 0,
            output_tokens=usage.completion_tokens if usage else 0,
        )

    async def _stream_groq(
        self, model: str, messages: List[Dict[str, str]],
        temperature: float, max_tokens: int,
    ) -> AsyncIterator[str]:
        logger.info("GROQ stream starting (model=%s)", model)
        client = await self._get_groq_client()
        
        # Apply safety cap for Groq models
        safe_max_tokens = self._get_groq_max_tokens(model, max_tokens)
        if safe_max_tokens != max_tokens:
            logger.info("Capping max_tokens for %s: %d -> %d", model, max_tokens, safe_max_tokens)
        
        stream = await client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=safe_max_tokens,
            stream=True,
        )
        token_count = 0
        async for chunk in stream:
            if chunk.choices:
                delta = chunk.choices[0].delta
                if delta and delta.content:
                    token_count += 1
                    yield delta.content
        logger.info("GROQ stream completed (%d chunks) [%s]", token_count, model)

    async def generate_structured(
        self,
        messages: List[Dict[str, str]],
        response_model: Type[T],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        role: Optional[str] = None,
        model: Optional[str] = None,
        max_retries: int = 2,
    ) -> LLMResponse:
        """
        Generate a structured response parsed into a Pydantic model.
        
        Uses JSON mode with schema validation and automatic retry on parse failure.
        
        Args:
            messages: Chat messages.
            response_model: Pydantic model class to parse response into.
            temperature: Overrides default LLM_TEMPERATURE (set low for structured output).
            max_tokens: Overrides default LLM_MAX_TOKENS.
            role: "planner" | "automation" | "voice" — selects model automatically.
            model: Force a specific model name.
            max_retries: Maximum retries on parse failure.
        
        Returns:
            LLMResponse with parsed model in `parsed` field.
        """
        if not PYDANTIC_AVAILABLE:
            raise RuntimeError("Pydantic not available for structured output")
        
        # Get JSON schema from model
        schema = response_model.model_json_schema()
        
        # Add schema instruction to system message
        schema_instruction = (
            f"\n\nYou MUST respond with a valid JSON object matching this schema:\n"
            f"{json.dumps(schema, indent=2)}\n"
            f"Do not include any explanation, markdown, or extra text."
        )
        
        # Inject schema instruction
        enhanced_messages = messages.copy()
        if enhanced_messages and enhanced_messages[0].get("role") == "system":
            enhanced_messages[0]["content"] += schema_instruction
        else:
            enhanced_messages.insert(0, {
                "role": "system",
                "content": f"You are a structured output generator.{schema_instruction}"
            })
        
        last_error = None
        
        for attempt in range(max_retries + 1):
            response = await self.generate(
                messages=enhanced_messages,
                temperature=temperature if temperature is not None else 0.0,  # Low temp for structure
                max_tokens=max_tokens,
                response_format={"type": "json_object"},
                role=role,
                model=model,
            )
            
            if not response.success:
                last_error = response.error
                continue
            
            # Try to parse and validate
            try:
                parsed_data = json.loads(response.content)
                validated = response_model(**parsed_data)
                response.parsed = validated
                response.content = validated.model_dump_json()
                return response
            except (json.JSONDecodeError, ValidationError) as e:
                last_error = f"Parse/validation failed: {e}"
                logger.warning("Structured output attempt %d failed: %s", attempt + 1, e)
                
                if attempt < max_retries:
                    # Add error feedback for retry
                    enhanced_messages.append({
                        "role": "assistant",
                        "content": response.content
                    })
                    enhanced_messages.append({
                        "role": "user",
                        "content": f"The previous response was invalid JSON or didn't match the schema. Error: {e}. Please try again with valid JSON only."
                    })
                    continue
        
        # All retries exhausted
        return LLMResponse(
            content="",
            provider="none",
            model="none",
            role=role or "planner",
            success=False,
            error=last_error or "Structured output validation failed after retries",
        )

    def estimate_cost(
        self,
        model: str,
        input_tokens: int,
        output_tokens: int,
    ) -> float:
        """Estimate the USD cost of an LLM call. Returns 0 for Ollama (free)."""
        if not self._is_groq_model(model):
            return 0.0

        # Approximate Groq pricing (USD per 1K tokens)
        _GROQ_COST_1K_INPUT: Dict[str, float] = {
            "openai/gpt-oss-120b": 0.15,
            "openai/gpt-oss-20b": 0.075,
            "qwen/qwen3.8-27b": 0.80,
        }
        _GROQ_COST_1K_OUTPUT: Dict[str, float] = {
            "openai/gpt-oss-120b": 0.60,
            "openai/gpt-oss-20b": 0.30,
            "qwen/qwen3.8-27b": 4.00,
        }
        return (
            input_tokens / 1000.0 * _GROQ_COST_1K_INPUT.get(model, 0.0005)
            + output_tokens / 1000.0 * _GROQ_COST_1K_OUTPUT.get(model, 0.0007)
        )


_LLM_ROUTER_INSTANCE: Optional[LLMRouter] = None


def get_llm_router() -> LLMRouter:
    """
    Return the singleton LLMRouter instance.

    The router is initialized once and reused across all sessions.
    Client connections are lazy-initialized on first use.

    Returns:
        LLMRouter: The singleton router instance.
    """
    global _LLM_ROUTER_INSTANCE
    if _LLM_ROUTER_INSTANCE is None:
        _LLM_ROUTER_INSTANCE = LLMRouter()
    return _LLM_ROUTER_INSTANCE


def reset_llm_router() -> None:
    global _LLM_ROUTER_INSTANCE
    _LLM_ROUTER_INSTANCE = None


HydraRouter = LLMRouter
get_hydra_router = get_llm_router