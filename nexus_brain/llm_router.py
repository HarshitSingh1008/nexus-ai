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
import time
from dataclasses import dataclass
from typing import Optional, AsyncIterator, List, Dict, Any, Literal, Type, TypeVar

from nexus_config.settings import get_settings
from nexus_config.audit_logger import get_audit_logger
from nexus_brain.hydra_pool import (
    CircuitBreaker,
    CircuitState,
    HydraPoolMixin,
    ModelSlot,
    TokenBucket,
    build_default_model_slots,
)
from nexus_brain.llm_providers import LLMProvidersMixin

try:
    from pydantic import BaseModel, ValidationError
    PYDANTIC_AVAILABLE = True
except ImportError:
    PYDANTIC_AVAILABLE = False
    BaseModel = object
    ValidationError = Exception


logger = logging.getLogger("nexus.llm_router")


# Type variable for structured output
T = TypeVar('T', bound=BaseModel)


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


# ─── Main LLM Router ──────────────────────────────────────────────────────────

class LLMRouter(HydraPoolMixin, LLMProvidersMixin):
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
        import weakref
        self._hydra_client = httpx.AsyncClient(timeout=httpx.Timeout(90.0))
        self._hydra_client_loop: Optional[asyncio.AbstractEventLoop] = None
        self._hydra_clients: "weakref.WeakKeyDictionary[Any, Any]" = weakref.WeakKeyDictionary()
        self._slot_semaphores: Dict[str, asyncio.Semaphore] = {}
        self._slot_cooldowns: Dict[str, float] = {}
        self._slot_health: Dict[str, str] = {}
        self._model_slots: List[ModelSlot] = build_default_model_slots()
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