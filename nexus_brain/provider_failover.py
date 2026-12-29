"""6-lane multi-provider workload router with strict Gemini-first failover and cooldowns."""

from __future__ import annotations

import logging
import os
import threading
import time
from typing import Any, Dict, List, Optional, Tuple

import httpx

from nexus_config.model_registry import ModelRegistry, get_model_registry

logger = logging.getLogger("nexus.provider_failover")

_PROVIDER_ENV_ALIASES: Dict[str, Tuple[str, ...]] = {
    "nvidia": ("NVIDIA_API_KEY", "NVAPI_KEY"),
    "openrouter": ("OPENROUTER_API_KEY",),
    "groq": ("GROQ_API_KEY",),
    "sambanova": ("SAMBANOVA_API_KEY",),
    "cloudflare": ("CLOUDFLARE_API_TOKEN", "CLOUDFLARE_API_KEY"),
}


class ProviderFailoverRouter:
    """Routes across Gemini slots and OpenAI-compatible providers with vision & cooldown guards."""

    def __init__(self, registry: Optional[ModelRegistry] = None) -> None:
        self._registry = registry or get_model_registry()
        self._lock = threading.Lock()
        self._cooldowns: Dict[Tuple[str, str], float] = {}

    def _get_provider_key(self, provider: str, role: str) -> str:
        prov = provider.lower()
        if prov == "gemini":
            k1 = os.environ.get("GEMINI_API_KEY", "").strip() or os.environ.get("GOOGLE_API_KEY", "").strip()
            k2 = os.environ.get("GEMINI_API_KEY_2", "").strip() or os.environ.get("GEMINI_API_KEY_BACKUP", "").strip()
            if role in ("slot2", "fast_slot2"):
                return k2
            if role in ("slot1", "fast_slot1"):
                return k1
            return k1 or k2
        for env_name in _PROVIDER_ENV_ALIASES.get(prov, ()):
            val = os.environ.get(env_name, "").strip()
            if val:
                return val
        return ""

    def _has_key(self, provider: str, role: str) -> bool:
        if provider == "cloudflare":
            return bool(self._get_provider_key("cloudflare", role) and os.environ.get("CLOUDFLARE_ACCOUNT_ID", "").strip())
        return bool(self._get_provider_key(provider, role))

    def mark_cooldown(self, provider: str, slot_or_role: str, *, seconds: float = 60.0, reason: str = "") -> None:
        until = time.monotonic() + max(0.01, float(seconds))
        with self._lock:
            self._cooldowns[(provider.lower(), slot_or_role.lower())] = until
        logger.info("Provider cooldown: %s:%s for %.1fs (%s)", provider, slot_or_role, seconds, reason or "rate_limit")

    def is_in_cooldown(self, provider: str, slot_or_role: str) -> bool:
        key = (provider.lower(), slot_or_role.lower())
        with self._lock:
            until = self._cooldowns.get(key, 0.0)
            if until <= 0.0:
                return False
            if time.monotonic() >= until:
                self._cooldowns.pop(key, None)
                return False
            return True

    def resolve_candidates(self, lane: str, *, has_images: bool = False) -> List[Tuple[str, str]]:
        raw_targets = self._registry.get_lane(lane)
        out: List[Tuple[str, str]] = []
        for entry in raw_targets:
            if ":" not in entry:
                continue
            prov, role = [p.strip().lower() for p in entry.split(":", 1)]
            expanded = [("gemini", "fast_slot1"), ("gemini", "fast_slot2")] if (prov == "gemini" and role == "fast") else [(prov, role)]
            for e_prov, e_role in expanded:
                if has_images and not self._registry.is_vision_capable(e_prov, e_role):
                    continue
                if not self._has_key(e_prov, e_role):
                    continue
                if self.is_in_cooldown(e_prov, e_role):
                    continue
                out.append((e_prov, e_role))
        return out

    def _model_for_target(self, provider: str, role: str) -> str:
        if provider == "gemini" and role in ("slot1", "slot2"):
            return self._registry.get_model("gemini", "planner", "gemini-helium")
        if provider == "gemini" and role in ("fast", "fast_slot1", "fast_slot2"):
            return self._registry.get_model("gemini", "fast", "gemini-3.5-flash-lite")
        return self._registry.get_model(provider, role)

    def chat_completion(
        self,
        lane: str,
        messages: List[Dict[str, Any]],
        *,
        has_images: bool = False,
        max_tokens: int = 1024,
        temperature: float = 0.2,
        timeout_s: float = 12.0,
    ) -> Dict[str, Any]:
        """Execute a chat completion across configured providers in lane order."""
        candidates = self.resolve_candidates(lane, has_images=has_images)
        errors: List[str] = []
        for prov, role in candidates:
            model_id = self._model_for_target(prov, role)
            api_key = self._get_provider_key(prov, role)
            eff_timeout = max(float(timeout_s), 25.0) if prov == "nvidia" else float(timeout_s)
            try:
                if prov == "gemini":
                    text = self._call_gemini(api_key, model_id, messages, max_tokens=max_tokens, temperature=temperature, timeout_s=eff_timeout)
                else:
                    base_url = self._registry.get_base_url(prov)
                    text = self._call_openai_compat(base_url, api_key, model_id, messages, max_tokens=max_tokens, temperature=temperature, timeout_s=eff_timeout)
                if text:
                    return {"success": True, "provider": prov, "slot": role, "model": model_id, "text": text}
                errors.append(f"{prov}:{role} empty")
            except Exception as exc:
                msg = str(exc)
                low = msg.lower()
                cd = 300.0 if ("daily" in low or "perday" in low) else 60.0
                if "429" in low or "quota" in low or "rate" in low or "503" in low or "504" in low or "timeout" in low:
                    self.mark_cooldown(prov, role, seconds=cd, reason=type(exc).__name__)
                errors.append(f"{prov}:{role} {type(exc).__name__}")
        return {"success": False, "provider": None, "slot": None, "model": None, "text": "", "errors": errors}

    def _call_gemini(
        self,
        api_key: str,
        model_id: str,
        messages: List[Dict[str, Any]],
        *,
        max_tokens: int,
        temperature: float,
        timeout_s: float,
    ) -> str:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=api_key, http_options={"timeout": int(timeout_s * 1000)})
        prompt = "\n".join(f"{m.get('role', 'user')}: {m.get('content', '')}" for m in messages)
        cfg = types.GenerateContentConfig(max_output_tokens=max_tokens, temperature=temperature)
        resp = client.models.generate_content(model=model_id, contents=prompt, config=cfg)
        return str(getattr(resp, "text", "") or "").strip()

    def _call_openai_compat(
        self,
        base_url: str,
        api_key: str,
        model_id: str,
        messages: List[Dict[str, Any]],
        *,
        max_tokens: int,
        temperature: float,
        timeout_s: float,
    ) -> str:
        url = f"{base_url.rstrip('/')}/chat/completions"
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        payload = {"model": model_id, "messages": messages, "max_tokens": max_tokens, "temperature": temperature}
        with httpx.Client(timeout=timeout_s) as client:
            resp = client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
        choices = data.get("choices") or []
        if not choices:
            return ""
        msg = choices[0].get("message") or {}
        return str(msg.get("content") or "").strip()


_router: Optional[ProviderFailoverRouter] = None


def get_provider_failover_router() -> ProviderFailoverRouter:
    global _router
    if _router is None:
        _router = ProviderFailoverRouter()
    return _router
