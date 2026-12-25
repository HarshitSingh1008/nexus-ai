"""Shared thread-safe Gemini API key failover pool (zero secret logging)."""

from __future__ import annotations

import logging
import os
import threading
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple, TypeVar

logger = logging.getLogger("nexus.api_key_pool")
T = TypeVar("T")

KEY_ENV_NAMES: Tuple[str, ...] = (
    "GEMINI_API_KEY", "GEMINI_API_KEYS", "GEMINI_API_KEY_1", "GEMINI_API_KEY_2",
    "GEMINI_API_KEY_3", "GEMINI_API_KEY_BACKUP", "GEMINI_BACKUP_API_KEY",
    "GOOGLE_API_KEY", "GOOGLE_API_KEY_BACKUP",
)


def is_rate_limit_error(exc: BaseException) -> Tuple[bool, bool]:
    """Return (is_rate_limit, is_daily_quota) for a Gemini exception."""
    msg = str(exc)
    low = msg.lower()
    return (
        "429" in msg or "resource_exhausted" in low or "quota" in low or "rate limit" in low,
        "PerDay" in msg or "GenerateRequestsPerDay" in msg or "per_day" in low,
    )


def _discover_keys() -> List[Tuple[str, str]]:
    """Discover (env_name, key) pairs in priority order without logging key values."""
    sources: List[Dict[str, Optional[str]]] = [dict(os.environ)]
    try:
        from dotenv import dotenv_values

        for p in (Path.home() / ".nexus_ai" / ".env", Path.cwd() / ".env"):
            if p.is_file():
                sources.append(dotenv_values(p))
    except Exception:
        pass
    try:
        from nexus_config.settings import get_settings

        s = get_settings()
        sources.append({"GEMINI_API_KEY": getattr(s, "GEMINI_API_KEY", None), "GOOGLE_API_KEY": getattr(s, "GOOGLE_API_KEY", None)})
    except Exception:
        pass
    seen: set[str] = set()
    out: List[Tuple[str, str]] = []
    for src in sources:
        for name in KEY_ENV_NAMES:
            raw = src.get(name)
            if not raw:
                continue
            for part in str(raw).split(","):
                val = part.strip().strip('"').strip("'")
                if val and val not in seen:
                    seen.add(val)
                    out.append((name, val))
    return out


class ApiKeyPool:
    """Thread-safe ordered Gemini API key pool with RPM/daily cooldown rotation."""

    def __init__(self, keys: Optional[List[Tuple[str, str]]] = None) -> None:
        self._lock = threading.RLock()
        items = keys if keys is not None else _discover_keys()
        self._slots: List[Dict[str, Any]] = [
            {"slot": i + 1, "env_name": env, "key": k, "cooldown_until": 0.0}
            for i, (env, k) in enumerate(items) if k
        ]
        self._model_cooldowns: Dict[Tuple[int, str], float] = {}

    def slot_count(self) -> int:
        with self._lock:
            return len(self._slots)

    def detected_env_names(self) -> List[str]:
        with self._lock:
            return [str(s["env_name"]) for s in self._slots]

    def get_active_key(self) -> Tuple[int, str]:
        with self._lock:
            if not self._slots:
                return 0, ""
            now = time.monotonic()
            for e in self._slots:
                if now >= float(e["cooldown_until"]):
                    return int(e["slot"]), str(e["key"])
            earliest = min(self._slots, key=lambda e: float(e["cooldown_until"]))
            return int(earliest["slot"]), str(earliest["key"])

    def is_slot_model_available(self, slot: int, model: str = "") -> bool:
        with self._lock:
            now = time.monotonic()
            for e in self._slots:
                if int(e["slot"]) == slot and now < float(e["cooldown_until"]):
                    return False
            if model and now < self._model_cooldowns.get((slot, model), 0.0):
                return False
            return True

    def mark_model_unavailable(self, slot: int, model: str, ttl: float = 3600.0) -> None:
        if slot > 0 and model:
            with self._lock:
                self._model_cooldowns[(slot, model)] = time.monotonic() + ttl

    def mark_rate_limited(self, slot: int, is_daily: bool = False, model: str = "") -> None:
        ttl = 3600.0 if is_daily else 60.0
        with self._lock:
            if model and is_daily:
                self._model_cooldowns[(slot, model)] = time.monotonic() + ttl
                logger.warning("Gemini key_slot=%d model=%s rate-limited (is_daily=True, cooldown=%.0fs)", slot, model, ttl)
                return
            for e in self._slots:
                if int(e["slot"]) == slot:
                    e["cooldown_until"] = time.monotonic() + ttl
                    logger.warning("Gemini key_slot=%d rate-limited (is_daily=%s, cooldown=%.0fs)", slot, is_daily, ttl)
                    break

    def get_genai_client(self, *, slot: Optional[int] = None, client_factory: Optional[Callable[..., Any]] = None, http_options: Optional[Dict[str, Any]] = None) -> Tuple[int, Any]:
        if slot is not None:
            with self._lock:
                key = next((str(e["key"]) for e in self._slots if int(e["slot"]) == slot), "")
        else:
            slot, key = self.get_active_key()
        if not key and client_factory is None:
            raise RuntimeError("No GEMINI_API_KEY/GOOGLE_API_KEY configured")
        kw: Dict[str, Any] = {"api_key": key}
        if http_options is not None:
            kw["http_options"] = http_options
        elif client_factory is None:
            kw["http_options"] = {"api_version": "v1beta"}
        if client_factory is not None:
            return slot, client_factory(**kw)
        from google import genai
        return slot, genai.Client(**kw)

    def run_with_key_failover(self, call_fn: Callable[[int, Any], T], *, model: str = "", client_factory: Optional[Callable[..., Any]] = None, http_options: Optional[Dict[str, Any]] = None) -> Tuple[int, T]:
        tried: set[int] = set()
        last_exc: Optional[Exception] = None
        all_slots = list(range(1, self.slot_count() + 1)) if self.slot_count() > 0 else []
        avail = [s for s in all_slots if self.is_slot_model_available(s, model)]
        if all_slots and not avail:
            raise RuntimeError(f"All Gemini API key slots cooled down for {model or 'default'}")
        iter_slots = avail if avail else [0]
        for slot in iter_slots:
            if slot in tried:
                continue
            tried.add(slot)
            _, client = self.get_genai_client(slot=slot if slot > 0 else None, client_factory=client_factory, http_options=http_options)
            try:
                return slot, call_fn(slot, client)
            except Exception as exc:
                last_exc = exc
                msg = str(exc)
                is_rl, is_daily = is_rate_limit_error(exc)
                if is_rl and slot > 0:
                    self.mark_rate_limited(slot, is_daily=is_daily, model=model)
                    continue
                if ("404" in msg or "NOT_FOUND" in msg) and slot > 0 and model:
                    self.mark_model_unavailable(slot, model)
                    continue
                raise
        if last_exc is not None:
            raise last_exc
        raise RuntimeError("All Gemini API key slots exhausted")


_POOL: Optional[ApiKeyPool] = None
_POOL_LOCK = threading.Lock()


def get_api_key_pool() -> ApiKeyPool:
    global _POOL
    with _POOL_LOCK:
        if _POOL is None:
            _POOL = ApiKeyPool()
        return _POOL


def reset_api_key_pool(keys: Optional[List[Tuple[str, str]]] = None) -> ApiKeyPool:
    global _POOL
    with _POOL_LOCK:
        _POOL = ApiKeyPool(keys=keys)
        return _POOL
