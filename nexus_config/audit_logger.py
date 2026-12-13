"""NEXUS AI v4.0 — Enterprise Audit Logger (JSON-lines rotating log with @audited decorator)."""

import asyncio
import json
import logging
import os
import threading
import time
import uuid
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from functools import lru_cache, wraps
from logging.handlers import RotatingFileHandler
from typing import Any, Callable, Dict, Optional, TypeVar

from nexus_config.settings import APP_ROOT, get_settings

SENSITIVE_PATTERNS = frozenset([
    "api_key", "apikey", "password", "passwd", "token", "secret", "auth",
    "authorization", "credential", "private_key", "access_key", "bearer",
    "oauth", "jwt", "cookie", "session_id", "code", "content", "body",
    "payload", "key", "email", "phone", "credit", "pin",
])
MAX_LOG_STR = 200


@dataclass
class AuditEntry:
    timestamp: str
    session_id: str
    module: str
    function_name: str
    event_type: str
    data: Dict[str, Any]
    duration_ms: float
    success: bool
    error: Optional[str]
    thread_id: int
    process_id: int


def auto_redact(data: Any, depth: int = 0) -> Any:
    if depth > 10:
        return "[DEPTH_EXCEEDED]"
    if isinstance(data, dict):
        return {
            k: (
                f"[REDACTED:{len(str(v))}]"
                if any(p in str(k).lower() for p in SENSITIVE_PATTERNS)
                else auto_redact(v, depth + 1)
            )
            for k, v in data.items()
        }
    if isinstance(data, (list, tuple)):
        return [auto_redact(i, depth + 1) for i in data]
    if isinstance(data, str):
        return f"[CONTENT:{len(data)}]" if depth > 0 and len(data) > MAX_LOG_STR else data
    if isinstance(data, (int, float, bool)) or data is None:
        return data
    serialized = str(data)
    return f"[OBJ:{type(data).__name__}:{len(serialized)}]" if len(serialized) > MAX_LOG_STR else serialized


class NexusAuditLogger:
    def __init__(self) -> None:
        self._s = get_settings()
        self._sid = str(uuid.uuid4())
        self._lock = threading.Lock()
        self._log = logging.getLogger("nexus.audit")
        self._log.setLevel(logging.DEBUG)
        self._log.propagate = False
        log_path = APP_ROOT / "logs" / "nexus_audit.jsonl"
        fh = RotatingFileHandler(
            str(log_path),
            maxBytes=self._s.AUDIT_LOG_MAX_BYTES,
            backupCount=self._s.AUDIT_LOG_BACKUP_COUNT,
            encoding="utf-8",
            delay=True,
        )
        fh.setLevel(logging.DEBUG)
        fh.setFormatter(logging.Formatter("%(message)s"))
        self._log.addHandler(fh)
        ch = logging.StreamHandler()
        ch.setLevel(logging.WARNING)
        ch.setFormatter(logging.Formatter("[AUDIT] %(message)s"))
        self._log.addHandler(ch)
        threading.Thread(target=self._flush_loop, daemon=True).start()

    @property
    def session_id(self) -> str:
        return self._sid

    def log(
        self,
        event_type: str,
        data: Any,
        module: str = "nexus",
        function_name: str = "unknown",
        duration_ms: float = 0.0,
        success: bool = True,
        error: Optional[str] = None,
    ) -> None:
        try:
            entry = AuditEntry(
                timestamp=datetime.now(timezone.utc).astimezone().isoformat(),
                session_id=self._sid,
                module=module,
                function_name=function_name,
                event_type=event_type,
                data=auto_redact(data),
                duration_ms=round(duration_ms, 3),
                success=success,
                error=error,
                thread_id=threading.current_thread().ident or 0,
                process_id=os.getpid(),
            )
            with self._lock:
                msg = json.dumps(asdict(entry), ensure_ascii=False, default=str)
                self._log.debug(msg)
                if not success or event_type == "SECURITY_REJECT":
                    self._log.warning(msg)
        except Exception:
            pass

    def _flush_loop(self) -> None:
        while True:
            time.sleep(30)
            try:
                for handler in self._log.handlers:
                    if hasattr(handler, "flush"):
                        handler.flush()
            except Exception:
                pass

    def get_recent_entries(self, n: int = 10) -> list:
        try:
            log_path = APP_ROOT / "logs" / "nexus_audit.jsonl"
            if not log_path.exists():
                return []
            with open(log_path, "r", encoding="utf-8", errors="replace") as f:
                lines = f.readlines()
            entries = []
            for line in reversed(lines):
                stripped = line.strip()
                if not stripped:
                    continue
                try:
                    entries.append(json.loads(stripped))
                except Exception:
                    continue
                if len(entries) >= n:
                    break
            return list(reversed(entries))
        except Exception:
            return []


F = TypeVar("F", bound=Callable[..., Any])


def audited(event_type: str, module: str = ""):
    def deco(func):
        func_module = module or getattr(func, "__module__", "unknown")
        func_name = func.__name__
        if asyncio.iscoroutinefunction(func):
            @wraps(func)
            async def async_wrapper(*args, **kwargs):
                audit_logger = get_audit_logger()
                start = time.perf_counter()
                err = None
                try:
                    return await func(*args, **kwargs)
                except Exception as ex:
                    err = f"{type(ex).__name__}:{ex}"
                    raise
                finally:
                    audit_logger.log(
                        event_type,
                        {"a": len(args), "k": list(kwargs.keys())},
                        func_module,
                        func_name,
                        (time.perf_counter() - start) * 1000,
                        err is None,
                        err,
                    )

            return async_wrapper

        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            audit_logger = get_audit_logger()
            start = time.perf_counter()
            err = None
            try:
                return func(*args, **kwargs)
            except Exception as ex:
                err = f"{type(ex).__name__}:{ex}"
                raise
            finally:
                audit_logger.log(
                    event_type,
                    {"a": len(args), "k": list(kwargs.keys())},
                    func_module,
                    func_name,
                    (time.perf_counter() - start) * 1000,
                    err is None,
                    err,
                )

        return sync_wrapper

    return deco


@lru_cache(maxsize=1)
def get_audit_logger() -> NexusAuditLogger:
    return NexusAuditLogger()
