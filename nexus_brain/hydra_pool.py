"""NEXUS AI v4.0 — Hydra multi-provider slot pool, key rotation & SSE streaming."""

from __future__ import annotations

import asyncio
import json
import time
from dataclasses import dataclass
from enum import Enum
from typing import Any, AsyncIterator, Dict, List, Literal, Optional


class CircuitState(Enum):
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


@dataclass
class CircuitBreaker:
    """Per-provider circuit breaker state."""

    provider: str
    failure_count: int = 0
    state: CircuitState = CircuitState.CLOSED
    last_failure_time: float = 0.0
    open_time: float = 0.0


class TokenBucket:
    """Simple token bucket rate limiter."""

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


def build_default_model_slots() -> List[ModelSlot]:
    """Return the ordered Hydra model slot table (safety-net slots strictly last)."""
    return [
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


class HydraPoolMixin:
    """Hydra slot selection, cooldowns, multi-key rotation, and SSE streaming."""

    def _get_hydra_client(self):
        """Return a loop-safe httpx.AsyncClient for the current running event loop."""
        import httpx

        loop = asyncio.get_running_loop()
        if self._hydra_client is not None:
            if self._hydra_client_loop is None:
                self._hydra_client_loop = loop
            if self._hydra_client_loop is loop and not getattr(self._hydra_client, "is_closed", False):
                return self._hydra_client
        client = self._hydra_clients.get(loop)
        if client is None or getattr(client, "is_closed", False):
            client = httpx.AsyncClient(timeout=httpx.Timeout(90.0))
            self._hydra_clients[loop] = client
        return client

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
        return [(s, cd, ak, u) for _, _, s, cd, ak, u in (primaries + safety_nets)]

    def _apply_hydra_cooldown(
        self,
        cooldown_key: str,
        status_code: int,
        headers: Any = None,
        body_text: str = "",
    ) -> None:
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
        if hdrs.get("x-ratelimit-remaining-requests") == "0" or hdrs.get("x-ratelimit-remaining-tokens") == "0":
            self._cooldown_slot(cooldown_key, 65.0)

    async def hydra_generate(
        self,
        messages: List[Dict[str, Any]],
        *,
        role: Literal["default", "planner", "executor", "decider", "vision"] = "default",
        temperature: float = 0.1,
        max_tokens: int = 2048,
    ):
        """Role-aware non-streaming generation across Hydra slots with multi-key rotation."""
        from nexus_brain.llm_router import LLMResponse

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
                    resp = await self._get_hydra_client().post(url, headers=headers, json=payload)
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
        """Stream OpenAI-compatible SSE and yield each complete line."""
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
                    async with self._get_hydra_client().stream("POST", url, headers=headers, json=payload) as resp:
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

        fallback = await self.hydra_generate(messages, role=role, temperature=temperature, max_tokens=max_tokens)
        if fallback.success and fallback.content:
            for ln in fallback.content.splitlines():
                if ln.strip():
                    yield ln.strip()
