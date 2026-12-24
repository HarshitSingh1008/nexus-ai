"""
NEXUS AI v4.0 — Tool registry + plugin loader + watchdog.

Central tool registry managing the 12 canonical built-in tools and dynamically
loaded plugins. Supports hot-reload via watchdog file monitoring.

Key responsibilities:
  1. Register the 12 canonical tools at boot
  2. Load and register plugins from APP_ROOT/plugins/
  3. Watch for file changes and hot-reload plugins
  4. Provide tool listing for the LLM system prompt
  5. Route tool calls to the correct implementation
  6. Enforce tool-level security checks
  7. Risk classification + UndoJournal + ApprovalStore integration (Upgrade #4)
"""

import asyncio
import contextvars
import importlib
import importlib.util
import inspect
import json
import logging
import sys
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional, Dict, Any, List, Callable, Awaitable, Set, Tuple, Union, get_args, get_origin, get_type_hints
from functools import lru_cache

from nexus_config.settings import get_settings, APP_ROOT
from nexus_config.audit_logger import get_audit_logger
from nexus_brain.service_lifecycle import ServiceBase
from nexus_brain.action_policy import ActionRiskClassifier
from nexus_brain.approval_store import (
    get_approval_store,
    TIER_HIGH,
    DECISION_ALWAYS_APPROVE,
    DECISION_ALWAYS_DENY,
)

logger = logging.getLogger("nexus.registry")

_UI_OPERATION_TOOLS: Set[str] = {"desktop_automation", "screen_probe", "window_manager"}
_CONFIRM_KEYWORDS: Tuple[str, ...] = ("delete", "remove", "send", "email")
CANONICAL_LLM_TOOLS: Tuple[str, ...] = (
    "open_application",
    "desktop_automation",
    "screen_probe",
    "file_manager",
    "run_system_command",
    "python_interpreter",
    "web_tools",
    "device_control",
    "knowledge_memory",
    "personal_ops",
    "mcp_bridge",
    "task_runner",
)
_VALID_TOOL_ACTIONS: Dict[str, Tuple[str, ...]] = {
    "task_runner": (
        "spawn", "watch", "watch_screen", "auto_advance_media", "status", "pause", "resume", "cancel", "recall",
        "list_routines", "compile_routine", "run_routine", "delete_routine",
        "sandbox_start", "sandbox_stop",
    ),
    "file_manager": (
        "read", "write", "copy", "move", "delete", "list", "search",
        "mkdir", "exists", "info", "apply_patch", "undo", "undo_history",
    ),
    "web_tools": ("search", "fetch", "http_request", "weather", "browser_ghost", "cdp_status", "launch_debug_browser", "watch_video"),
    "personal_ops": ("remind", "reminder", "minutes", "schedule", "chief_of_staff", "focus_guard", "email", "calendar", "approval", "undo", "undo_history"),
    "device_control": (
        "media", "brightness", "lock_pc", "app_usage", "startup_apps",
        "set_startup_app", "clean_temp_files", "find_user_files", "system_monitor",
    ),
    "knowledge_memory": (
        "add_entity", "add_relation", "neighbors", "query", "search", "delete",
        "remember", "recall", "forget", "profile_read", "profile_add",
        "profile_update", "profile_remove", "vector_recall", "clipboard_read",
        "clipboard_write", "session_recall", "permanent_recall", "task_recall",
    ),
    "mcp_bridge": ("connect", "disconnect", "list", "call", "health"),
}

# Internal legacy callers resolve to a canonical tool without registering a
# duplicate top-level name or inflating list_tools().
_LEGACY_TOOL_ALIASES: Dict[str, Tuple[str, Dict[str, Any]]] = {
    "system_monitor": ("device_control", {"action": "system_monitor"}),
    "window_manager": ("desktop_automation", {}),
}


def _json_schema_for_type(annotation: Any) -> Dict[str, Any]:
    """Translate common Python annotations into a compact JSON Schema node."""
    origin = get_origin(annotation)
    args = get_args(annotation)
    if origin is Union:
        non_none = [arg for arg in args if arg is not type(None)]
        return _json_schema_for_type(non_none[0]) if non_none else {"type": "string"}
    if origin in (list, List):
        item_type = args[0] if args else str
        return {"type": "array", "items": _json_schema_for_type(item_type)}
    if origin in (dict, Dict):
        return {"type": "object"}
    if annotation in (str,):
        return {"type": "string"}
    if annotation in (int,):
        return {"type": "integer"}
    if annotation in (float,):
        return {"type": "number"}
    if annotation in (bool,):
        return {"type": "boolean"}
    if annotation in (list, List):
        return {"type": "array", "items": {"type": "string"}}
    if annotation in (dict, Dict):
        return {"type": "object"}
    return {"type": "string"}


_ASYNC_UI_LOCK_DEPTH: contextvars.ContextVar[int] = contextvars.ContextVar(
    "nexus_ui_lock_depth", default=0
)


class SharedUILock:
    """
    Cross-thread + cross-event-loop UI serialization lock.
    Serializes concurrent UI operations across TaskPlanner, ToolRegistry, and
    WebSocket server threads without `bound to a different event loop` errors,
    while allowing safe re-entry within the same async task or OS thread.
    """

    def __init__(self) -> None:
        self._raw = threading.Lock()
        self._meta_lock = threading.Lock()
        self._sync_owner: Optional[int] = None
        self._sync_depth: int = 0

    def acquire(self, blocking: bool = True, timeout: float = -1) -> bool:
        tid = threading.get_ident()
        with self._meta_lock:
            if self._sync_owner == tid:
                self._sync_depth += 1
                return True
        ok = self._raw.acquire(blocking, timeout) if timeout >= 0 else self._raw.acquire(blocking)
        if ok:
            with self._meta_lock:
                self._sync_owner = tid
                self._sync_depth = 1
        return ok

    def release(self) -> None:
        with self._meta_lock:
            if self._sync_depth > 1 and self._sync_owner == threading.get_ident():
                self._sync_depth -= 1
                return
            self._sync_owner = None
            self._sync_depth = 0
        self._raw.release()

    def locked(self) -> bool:
        return self._raw.locked()

    def __enter__(self):
        self.acquire()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.release()

    async def acquire_async(self, timeout: float = 15.0) -> bool:
        depth = _ASYNC_UI_LOCK_DEPTH.get()
        if depth > 0:
            _ASYNC_UI_LOCK_DEPTH.set(depth + 1)
            return True
        if self._raw.acquire(False):
            _ASYNC_UI_LOCK_DEPTH.set(1)
            return True
        cancelled = threading.Event()

        def _acquire_in_thread() -> bool:
            ok = self._raw.acquire(True, timeout)
            if ok and cancelled.is_set():
                self._raw.release()
                return False
            return ok

        try:
            ok = await asyncio.to_thread(_acquire_in_thread)
        except BaseException:
            cancelled.set()
            raise
        if ok:
            _ASYNC_UI_LOCK_DEPTH.set(1)
        return ok

    async def __aenter__(self):
        depth = _ASYNC_UI_LOCK_DEPTH.get()
        if depth > 0:
            _ASYNC_UI_LOCK_DEPTH.set(depth + 1)
            return self
        await asyncio.to_thread(self._raw.acquire)
        _ASYNC_UI_LOCK_DEPTH.set(1)
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        depth = _ASYNC_UI_LOCK_DEPTH.get()
        if depth > 1:
            _ASYNC_UI_LOCK_DEPTH.set(depth - 1)
            return
        _ASYNC_UI_LOCK_DEPTH.set(0)
        self._raw.release()


SHARED_UI_LOCK: SharedUILock = SharedUILock()


def extract_tool_description(tool_func: Any) -> str:
    """
    Extract a non-empty single-line description from a plain callable
    (checking `.description`, `.func.__doc__`, then `.__doc__`).
    """
    raw = ""
    desc_attr = getattr(tool_func, "description", None)
    if isinstance(desc_attr, str) and desc_attr.strip():
        raw = desc_attr
        if " - " in raw:
            raw = raw.split(" - ", 1)[1]
    if not raw.strip():
        inner = getattr(tool_func, "func", None)
        if inner is not None and isinstance(getattr(inner, "__doc__", None), str):
            raw = inner.__doc__ or ""
    if not raw.strip() and isinstance(getattr(tool_func, "__doc__", None), str):
        raw = tool_func.__doc__ or ""
    for line in raw.strip().splitlines():
        s = line.strip()
        if s:
            return s[:200]
    return ""


def is_tool_output_success(output: Any) -> Tuple[bool, Optional[str]]:
    """
    Determine whether any tool output (JSON string, dict, or plain text) represents
    success or failure, handling tools with or without an explicit `"success"` key.
    """
    if output is None:
        return False, "Tool returned None"

    parsed: Any = None
    if isinstance(output, dict):
        parsed = output
    elif isinstance(output, str):
        stripped = output.strip()
        if not stripped:
            return False, "Tool returned empty output"
        if stripped.startswith("{") or stripped.startswith("["):
            try:
                parsed = json.loads(stripped)
            except (json.JSONDecodeError, TypeError):
                parsed = None
    if isinstance(parsed, dict):
        if parsed.get("success") is False or parsed.get("ok") is False:
            return False, str(parsed.get("error") or parsed.get("result") or "Tool reported failure")
        status_val = str(parsed.get("status", "")).strip().lower()
        if status_val in ("error", "failed", "failure", "blocked"):
            return False, str(parsed.get("error") or f"Tool status={status_val}")
        err_val = parsed.get("error")
        if err_val and parsed.get("success") is not True:
            return False, str(err_val)
        rc = parsed.get("returncode")
        if rc not in (0, None) and parsed.get("success") is not True:
            return False, str(err_val or f"returncode={rc}")
        return True, None

    text = str(output).strip()
    low = text.lower()
    if low.startswith(("error:", "failed:", "exception:", "traceback (most recent call last)", "blocked:")):
        return False, text[:200]
    return True, None


# ─── Tool Execution Context ────────────────────────────────────────────────────

@dataclass
class ToolExecutionContext:
    """
    Context for a tool execution with progress tracking.
    
    Allows tools to report progress during long-running operations.
    """
    execution_id: str
    tool_name: str
    input_data: Dict[str, Any]
    start_time: float
    progress_callback: Optional[Callable[[float, str], Awaitable[None]]] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    async def report_progress(self, progress: float, message: str = "") -> None:
        """Report progress (0.0 to 1.0)."""
        if self.progress_callback:
            await self.progress_callback(min(1.0, max(0.0, progress)), message)


@dataclass
class ToolExecutionResult:
    """Result of a tool execution."""
    success: bool
    result: Any = None
    error: Optional[str] = None
    duration_ms: float = 0.0
    execution_id: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)


# ─── Plugin Metadata ──────────────────────────────────────────────────────────

@dataclass
class PluginMetadata:
    """
    Metadata for a registered plugin or tool.
    
    Fields:
        name: Tool function name (snake_case).
        description: One-sentence description for LLM selection.
        source: "builtin" | "plugin" | "synthesized".
        version: Semantic version string.
        author: Plugin author name.
        tags: List of category keywords.
        module_path: Python module path.
        is_ui_operation: True if this tool uses PyAutoGUI (needs serialization).
        requires_confirmation: True if destructive (delete, send email, etc.).
        needs_network: True if this tool makes network requests.
        added_at: ISO timestamp of registration.
    """
    name: str
    description: str
    source: str  # "builtin" | "plugin" | "synthesized"
    version: str = "1.0.0"
    author: str = "NEXUS AI"
    tags: List[str] = field(default_factory=list)
    module_path: str = ""
    is_ui_operation: bool = False
    requires_confirmation: bool = False
    needs_network: bool = False
    added_at: str = ""


# ─── Tool Registry ────────────────────────────────────────────────────────────

class ToolRegistry(ServiceBase):
    """
    Central tool registry for NEXUS AI.
    
    Built-in helpers, plugins, and synthesized tools register here. Only the
    canonical core surface and typed MCP tools are exposed to LLM consumers.
    The registry provides:
      - Tool lookup by name
      - Tool execution with error handling and progress tracking
      - Tool listing formatted for LLM system prompt
      - Plugin hot-reload via watchdog
    
    Usage:
        registry = get_tool_registry()
        async with registry.lifespan():
            registry.register(my_tool_func, source="plugin")
            result = await registry.execute("file_manager", {"path": "/tmp"})
            tools_list = registry.format_for_prompt()
    """
    CANONICAL_TOOL_NAMES = CANONICAL_LLM_TOOLS
    
    def __init__(self):
        super().__init__("tool_registry")
        self._settings = get_settings()
        self._audit_logger = get_audit_logger()
        
        # Tool storage
        self._tools: Dict[str, Callable] = {}
        self._metadata: Dict[str, PluginMetadata] = {}
        self._lock = threading.RLock()
        self._builtin_load_lock = threading.Lock()
        self._builtins_loaded = False
        self._tool_schemas: Dict[str, Dict[str, Any]] = {}
        
        # Watchdog for plugin hot-reload
        self._watchdog_running = False
        self._watchdog_thread: Optional[threading.Thread] = None
        self._last_reload_times: Dict[str, float] = {}
        
        # Unified UI automation lock shared with TaskPlanner & WebSocket threads
        self._ui_lock = SHARED_UI_LOCK
        
        # Track tool sources for audit
        self._tool_sources: Dict[str, str] = {}
        
        # Lazy import state for tools/tool modules
        self._tool_modules: Dict[str, Any] = {}
        
        # Execution tracking
        self._active_executions: Dict[str, ToolExecutionContext] = {}
        self._execution_history: List[ToolExecutionResult] = []
        self._max_history = 100
        self._retriever = None
    
    # ── Tool Registration ─────────────────────────────────────────────────
    
    def register(
        self,
        tool_func: Callable,
        source: str = "builtin",
        metadata: Optional[PluginMetadata] = None,
    ) -> None:
        """
        Register a tool function in the registry.
        
        Args:
            tool_func: A plain Python callable with a docstring and type hints.
            source: "builtin" | "plugin" | "synthesized".
            metadata: Optional PluginMetadata. Generated if not provided.
        
        Raises:
            ValueError: If tool_func has no name or a tool with that name is
                       already registered from a different source.
        """
        import datetime
        
        # If metadata is provided with a name, use that (most authoritative)
        if metadata and metadata.name:
            name = metadata.name
        else:
            name = getattr(tool_func, "name", None) or getattr(tool_func, "__name__", None)
        
        if not name:
            raise ValueError("Tool function must have a __name__ attribute or metadata with a name.")
        
        description = (
            metadata.description.strip()[:200]
            if (metadata and metadata.description and metadata.description.strip())
            else extract_tool_description(tool_func)
        )
        if not description or description == "No description available":
            raise ValueError(
                f"Tool '{name}' has an empty description/docstring; refusing silent blank registration."
            )

        with self._lock:
            # Check conflicts
            existing = self._metadata.get(name)
            if existing and existing.source != source and source != "synthesized":
                logger.warning(
                    "Tool '%s' already registered from source '%s'. Overwriting from '%s'.",
                    name, existing.source, source,
                )

            self._tools[name] = tool_func
            self._tool_sources[name] = source
            self._retriever = None

            is_ui_default = (
                name in _UI_OPERATION_TOOLS
                or any(k in description.lower() for k in ("click", "type", "screenshot", "mouse"))
            )
            needs_confirm_default = any(k in name.lower() for k in _CONFIRM_KEYWORDS)

            if metadata:
                if not metadata.is_ui_operation and is_ui_default:
                    metadata.is_ui_operation = True
                if not metadata.requires_confirmation and needs_confirm_default:
                    metadata.requires_confirmation = True
                if not metadata.module_path:
                    metadata.module_path = getattr(getattr(tool_func, "func", tool_func), "__module__", "unknown")
                if not metadata.added_at:
                    metadata.added_at = datetime.datetime.now().isoformat()
                self._metadata[name] = metadata
            else:
                self._metadata[name] = PluginMetadata(
                    name=name,
                    description=description[:200],
                    source=source,
                    module_path=getattr(getattr(tool_func, "func", tool_func), "__module__", "unknown"),
                    is_ui_operation=is_ui_default,
                    requires_confirmation=needs_confirm_default,
                    added_at=datetime.datetime.now().isoformat(),
                )

            logger.info("Registered tool '%s' (source=%s)", name, source)
    
    def unregister(self, name: str) -> bool:
        """
        Remove a tool from the registry.
        
        Args:
            name: Tool name to unregister.
        
        Returns:
            True if tool was found and removed.
        """
        with self._lock:
            if name in self._tools:
                del self._tools[name]
                self._metadata.pop(name, None)
                self._tool_sources.pop(name, None)
                self._tool_schemas.pop(name, None)
                logger.info("Unregistered tool '%s'", name)
                return True
            return False
    
    @staticmethod
    def _resolve_legacy_alias(
        tool_name: str, tool_input: Dict[str, Any]
    ) -> Tuple[str, Dict[str, Any]]:
        """Resolve an internal legacy call without exposing another tool."""
        alias = _LEGACY_TOOL_ALIASES.get(tool_name)
        if alias is None:
            return tool_name, tool_input
        canonical, defaults = alias
        merged = dict(defaults)
        merged.update(tool_input)
        return canonical, merged

    def get_tool(self, name: str) -> Optional[Callable]:
        """Get a registered canonical or dynamic tool function by name."""
        with self._lock:
            return self._tools.get(name)
    
    def get_metadata(self, name: str) -> Optional[PluginMetadata]:
        """Get metadata for a tool by name."""
        with self._lock:
            return self._metadata.get(name)

    def set_tool_schema(self, name: str, schema: Dict[str, Any]) -> None:
        """Attach a complete JSON Schema to a dynamically registered tool."""
        if not isinstance(schema, dict) or schema.get("type") != "object":
            raise ValueError(f"Tool schema for '{name}' must be an object schema.")
        with self._lock:
            if name not in self._tools:
                raise KeyError(f"Cannot attach a schema to unregistered tool '{name}'.")
            self._tool_schemas[name] = dict(schema)
            self._retriever = None

    def get_tool_schema(self, name: str) -> Dict[str, Any]:
        """Return the full JSON Schema for a registered tool when available."""
        with self._lock:
            custom = self._tool_schemas.get(name)
            if custom is not None:
                return dict(custom)
            tool = self._tools.get(name)
        if tool is None:
            return {}

        schema = getattr(tool, "args_schema", None)
        if schema is not None:
            try:
                raw = schema.schema() if hasattr(schema, "schema") else schema.model_json_schema()
                if isinstance(raw, dict):
                    return raw
            except Exception:
                logger.debug("Could not extract schema for tool %s", name, exc_info=True)
        args = getattr(tool, "args", None)
        if isinstance(args, dict):
            return {"type": "object", "properties": dict(args)}

        fn = getattr(tool, "func", tool)
        try:
            signature = inspect.signature(fn)
        except (TypeError, ValueError):
            return {}
        properties: Dict[str, Dict[str, Any]] = {}
        required: List[str] = []
        try:
            resolved_hints = get_type_hints(fn)
        except Exception:
            resolved_hints = {}
        for param_name, param in signature.parameters.items():
            if param_name == "self" or param.kind in (
                inspect.Parameter.VAR_POSITIONAL,
                inspect.Parameter.VAR_KEYWORD,
                inspect.Parameter.POSITIONAL_ONLY,
            ):
                continue
            annotation = resolved_hints.get(param_name, param.annotation)
            entry = _json_schema_for_type(annotation)
            if param.default is inspect.Parameter.empty:
                required.append(param_name)
            elif param.default is not None and isinstance(
                param.default, (str, int, float, bool)
            ):
                entry["default"] = param.default
            properties[param_name] = entry
        result: Dict[str, Any] = {"type": "object", "properties": properties}
        if required:
            result["required"] = required
        return result

    def list_llm_tool_names(self) -> List[str]:
        """Return the canonical 12 tools plus schema-backed dynamic MCP tools."""
        with self._lock:
            core = [name for name in CANONICAL_LLM_TOOLS if name in self._tools]
            dynamic = [
                name
                for name, metadata in self._metadata.items()
                if metadata.source == "plugin"
                and name in self._tool_schemas
                and name not in CANONICAL_LLM_TOOLS
            ]
        return core + sorted(dynamic)
    
    def list_tools(self, source: Optional[str] = None) -> List[str]:
        """
        List registered tool names.
        
        Args:
            source: Filter by source ("builtin", "plugin", "synthesized").
                   None returns all tools.
        
        Returns:
            Sorted list of tool names.
        """
        if not self._builtins_loaded:
            self.load_builtin_tools()
        with self._lock:
            if source:
                return sorted([
                    name for name, src in self._tool_sources.items()
                    if src == source
                ])
            return sorted(self._tools.keys())
    
    def tool_count(self) -> int:
        """Return the total number of registered tools."""
        with self._lock:
            return len(self._tools)
    
    # ── Tool Execution ────────────────────────────────────────────────────
    
    async def execute(
        self,
        tool_name: str,
        tool_input: Dict[str, Any],
        is_ui: bool = False,
    ) -> str:
        """
        Execute a tool by name with the given input.
        
        Handles:
          1. Tool lookup
          2. Risk classification + approval gating
          3. UndoJournal snapshots for reversible writes
          4. UI serialization (lock for UI operations)
          5. Execution with timeout
          6. Error handling and audit logging
        
        Args:
            tool_name: Name of the tool to execute.
            tool_input: Dict of arguments for the tool.
            is_ui: If True, acquires the UI automation lock.
        
        Returns:
            JSON string with "success", "result", "error" keys (and "requires_approval", "action_id", "risk" if pending approval).
        
        Raises:
            KeyError: If tool_name is not found.
            TimeoutError: If execution exceeds SANDBOX_TIMEOUT_SECONDS.
        """
        # Special internal commands
        if tool_name == "__list_tools__":
            return self.format_for_prompt()

        if not isinstance(tool_input, dict):
            return json.dumps({
                "success": False,
                "result": None,
                "error": "Tool input must be a JSON object.",
                "expected_parameters": [],
                "missing_required": [],
            })
        tool_name, tool_input = self._resolve_legacy_alias(tool_name, tool_input)
        tool_func = self.get_tool(tool_name)
        if tool_func is None:
            return json.dumps({
                "success": False,
                "result": None,
                "error": f"Tool '{tool_name}' not found in registry. "
                         f"Available: {', '.join(self.list_tools()[:10])}...",
            })

        # Normalize common LLM argument aliases to match the tool's actual schema
        if isinstance(tool_input, dict):
            tool_input = self._normalize_tool_input(tool_func, tool_input)
        else:
            return json.dumps({
                "success": False,
                "result": None,
                "error": "Tool input must be a JSON object.",
                "expected_parameters": [],
                "missing_required": [],
            })

        validation_error = self._validate_tool_input(tool_name, tool_func, tool_input)
        if validation_error is not None:
            return json.dumps(validation_error)

        from nexus_tools.loop_guard import get_loop_guard

        loop_guard = get_loop_guard()
        loop_blocked = loop_guard.check_before_execute(tool_name, tool_input)
        if loop_blocked is not None:
            return json.dumps(loop_blocked)
        
        metadata = self.get_metadata(tool_name)
        requires_confirm = metadata and metadata.requires_confirmation
        is_ui_op = metadata and metadata.is_ui_operation
        
        # ─── Risk Classification & Approval Gating ─────────────────────────────
        action = tool_input.get("action") or tool_input.get("operation") or (
            "run" if tool_name == "run_system_command" else ""
        )
        risk = ActionRiskClassifier.classify(tool_name, action)
        
        # Get approval mode from settings
        approval_mode = "delete_only"
        try:
            from nexus_config.runtime_spec import load_runtime_spec
            spec = load_runtime_spec()
            approval_mode = spec.agents.approval_mode
        except Exception:
            pass
        
        needs_approval = ActionRiskClassifier.requires_approval(
            tool_name, action, approval_mode, tool_input=tool_input
        )
        
        # Check if approval needed
        if needs_approval:
            approval_store = get_approval_store()
            permission_key = f"{tool_name}:{action}"
            tier = TIER_HIGH
            permission = approval_store.get_permission(permission_key)
            if permission is not None:
                if permission.decision == DECISION_ALWAYS_APPROVE:
                    needs_approval = False
                elif permission.decision == DECISION_ALWAYS_DENY:
                    return json.dumps({
                        "success": False,
                        "result": None,
                        "error": "Permission denied by approval memory",
                        "permission_denied": True,
                        "permission_key": permission_key,
                    })
        if needs_approval:
            pending = approval_store.queue_action(
                action_type=f"{tool_name}:{action}",
                description=f"{tool_name}.{action}",
                payload=tool_input,
                permission_key=permission_key,
                tier=tier,
            )
            
            # Emit HUD Approval Diff Card via EventBus/WebSocket
            try:
                from nexus_overlay.core_integration import get_overlay_integration
                integration = get_overlay_integration()
                if hasattr(integration, "_ws_server") and integration._ws_server:
                    integration._ws_server.send_approval_request({
                        "id": pending.id,
                        "action_type": pending.action_type,
                        "description": pending.description,
                        "payload": pending.payload,
                        "permission_key": pending.permission_key,
                        "tier": pending.tier,
                        "created_at": pending.created_at,
                        "expires_at": pending.expires_at,
                    })
            except Exception:
                pass
            
            return json.dumps({
                "success": False,
                "result": None,
                "error": "Awaiting user approval in HUD",
                "requires_approval": True,
                "action_id": pending.id,
                "risk": risk,
                "risk_level": risk,
            })
        
        audit_data = {
            "tool": tool_name,
            "input_keys": list(tool_input.keys()),
            "requires_confirmation": requires_confirm,
            "risk": risk,
        }
        
        base_timeout = float(getattr(self._settings, "SANDBOX_TIMEOUT_SECONDS", 30.0) or 30.0)
        tool_timeout = (
            max(45.0, base_timeout)
            if tool_name in ("open_application", "run_system_command")
            else base_timeout
        )
        start = time.perf_counter()

        try:
            # UI serialization with bounded acquire + per-tool execution timeout
            if is_ui or is_ui_op:
                if not await self._ui_lock.acquire_async(timeout=15.0):
                    raise asyncio.TimeoutError("Timed out waiting for UI lock")
                exec_holder: List[asyncio.Future] = []
                try:
                    result = await asyncio.wait_for(
                        self._call_tool(
                            tool_func,
                            tool_input,
                            executor_future_holder=exec_holder,
                        ),
                        timeout=tool_timeout,
                    )
                except (asyncio.CancelledError, asyncio.TimeoutError):
                    if exec_holder:
                        exec_fut = exec_holder[0]
                        if not exec_fut.done():
                            from nexus_tools.win_driver.errors import (
                                cancel_active_input,
                                clear_input_cancel,
                            )

                            cancel_active_input()
                            try:
                                await asyncio.wait_for(asyncio.shield(exec_fut), timeout=1.5)
                            except Exception:
                                pass
                            finally:
                                clear_input_cancel()
                    raise
                finally:
                    await self._ui_lock.__aexit__(None, None, None)
            else:
                result = await asyncio.wait_for(
                    self._call_tool(tool_func, tool_input), timeout=tool_timeout
                )
            
            duration_ms = (time.perf_counter() - start) * 1000

            if isinstance(result, dict):
                result = json.dumps(result, default=str)

            # Redact leaked API keys / tokens / OTPs / cards from tool output before returning
            if isinstance(result, str):
                from nexus_tools.security_guard import log_action, redact_secrets

                result = redact_secrets(result)
                try:
                    log_action("registry", tool_name, tool_input, result)
                except Exception as log_exc:
                    logger.error(
                        "Security guard log_action failed for '%s': %s",
                        tool_name,
                        log_exc,
                        exc_info=True,
                    )

            ok_out, out_err = is_tool_output_success(result)
            loop_guard.record_result(tool_name, tool_input, result)
            parsed_verified = False
            try:
                parsed = json.loads(result) if isinstance(result, str) else result
                if isinstance(parsed, dict):
                    parsed_verified = bool(parsed.get("verified", False))
            except Exception:
                parsed_verified = False
            try:
                from nexus_brain.six_clocks import ActionClockRecord, get_six_clocks
                act = str(tool_input.get("action") or tool_input.get("operation") or "")
                get_six_clocks().record(
                    ActionClockRecord(
                        tool=tool_name,
                        action=act,
                        tier=2 if (is_ui or is_ui_op) else 0,
                        provider_slot="registry",
                        dispatch_ms=round(duration_ms, 3),
                        verified=parsed_verified,
                        success=ok_out,
                        zero_llm=False,
                    )
                )
            except Exception:
                pass
            self._audit_logger.log(
                event_type="TOOL_SUCCESS" if ok_out else "TOOL_FAILURE",
                data=audit_data,
                module="nexus_tools.registry",
                function_name=tool_name,
                duration_ms=duration_ms,
                success=ok_out,
                error=out_err,
            )

            return result
        
        except asyncio.TimeoutError:
            duration_ms = (time.perf_counter() - start) * 1000
            timeout_err = f"Tool '{tool_name}' timed out after {int(tool_timeout)}s"
            self._audit_logger.log(
                event_type="TOOL_TIMEOUT",
                data=audit_data,
                module="nexus_tools.registry",
                function_name=tool_name,
                duration_ms=duration_ms,
                success=False,
                error=timeout_err,
            )
            return json.dumps({
                "success": False,
                "result": None,
                "error": timeout_err,
                "timed_out": True,
            })

        except Exception as e:
            duration_ms = (time.perf_counter() - start) * 1000
            try:
                from nexus_brain.six_clocks import ActionClockRecord, get_six_clocks
                act = str(tool_input.get("action") or tool_input.get("operation") or "")
                get_six_clocks().record(
                    ActionClockRecord(
                        tool=tool_name,
                        action=act,
                        tier=2 if (is_ui or is_ui_op) else 0,
                        provider_slot="registry",
                        dispatch_ms=round(duration_ms, 3),
                        verified=False,
                        success=False,
                        zero_llm=False,
                    )
                )
            except Exception:
                pass
            error_msg = f"{type(e).__name__}: {e}"
            
            # Audit failure
            self._audit_logger.log(
                event_type="TOOL_FAILURE",
                data=audit_data,
                module="nexus_tools.registry",
                function_name=tool_name,
                duration_ms=duration_ms,
                success=False,
                error=error_msg,
            )
            
            return json.dumps({
                "success": False,
                "result": None,
                "error": error_msg,
            })
    
    async def _call_tool(
        self,
        tool_func: Callable,
        tool_input: Dict[str, Any],
        executor_future_holder: Optional[List[asyncio.Future]] = None,
    ) -> str:
        """
        Call a tool function with the given input.
        
        Handles both synchronous and asynchronous plain Python callables.
        
        Args:
            tool_func: The tool callable.
            tool_input: Dict of arguments.
        
        Returns:
            Tool output as a string.
        """
        # Plain async function
        if asyncio.iscoroutinefunction(tool_func):
            return await tool_func(**tool_input)
        
        # Plain sync function — run in executor
        loop = asyncio.get_running_loop()
        exec_fut = loop.run_in_executor(None, lambda: tool_func(**tool_input))
        if executor_future_holder is not None:
            executor_future_holder.append(exec_fut)
        return await asyncio.shield(exec_fut)
    
    def execute_sync(
        self,
        tool_name: str,
        tool_input: Dict[str, Any],
    ) -> str:
        """
        Synchronous tool execution (for use in thread pool).
        
        Args:
            tool_name: Name of the tool.
            tool_input: Dict of arguments.
        
        Returns:
            JSON string result.
        """
        if not isinstance(tool_input, dict):
            return json.dumps({"success": False, "error": "Tool input must be a JSON object."})
        tool_name, tool_input = self._resolve_legacy_alias(tool_name, tool_input)
        tool_func = self.get_tool(tool_name)
        if tool_func is None:
            return json.dumps({
                "success": False,
                "error": f"Tool '{tool_name}' not found.",
            })
        
        try:
            if asyncio.iscoroutinefunction(tool_func):
                return asyncio.run(tool_func(**tool_input))
            return tool_func(**tool_input)
        except Exception as e:
            return json.dumps({"success": False, "error": str(e)})
    
    @staticmethod
    def _normalize_tool_input(tool_func: Callable, tool_input: Dict[str, Any]) -> Dict[str, Any]:
        """Map common LLM parameter name variants (e.g. action->operation, filepath->path) to expected params."""
        expected: Set[str] = set()
        schema = getattr(tool_func, "args_schema", None)
        if schema is not None:
            v1 = getattr(schema, "__fields__", None)
            v2 = getattr(schema, "model_fields", None)
            if v1:
                expected = set(v1.keys())
            elif v2:
                expected = set(v2.keys())
        if not expected:
            try:
                expected = set(inspect.signature(getattr(tool_func, "func", tool_func)).parameters.keys())
            except (ValueError, TypeError):
                return tool_input

        normalized = dict(tool_input)
        aliases = (
            ("action", "operation"),
            ("operation", "action"),
            ("app_name", "name"),
            ("filepath", "path"),
            ("file_path", "path"),
            ("dir", "path"),
            ("directory", "path"),
            ("cmd", "command"),
            ("seconds", "duration"),
            ("title", "window_title"),
            ("window", "window_title"),
            ("app", "window_title"),
            ("target", "window_title"),
            ("key", "keys"),
            ("shortcut", "keys"),
            ("shortcut", "text"),
            ("key", "text"),
            ("keys", "text"),
            ("hotkey", "text"),
            ("amount", "scroll_amount"),
            ("clicks", "scroll_amount"),
            ("x_coord", "x"),
            ("y_coord", "y"),
            ("pos_x", "x"),
            ("pos_y", "y"),
            ("coord_x", "x"),
            ("coord_y", "y"),
            ("x_value", "x"),
            ("y_value", "y"),
            ("from_x", "start_x"),
            ("from_y", "start_y"),
            ("to_x", "end_x"),
            ("to_y", "end_y"),
            ("start_x_value", "start_x"),
            ("start_y_value", "start_y"),
            ("end_x_value", "end_x"),
            ("end_y_value", "end_y"),
            ("target_x", "end_x"),
            ("target_y", "end_y"),
            ("start_x", "x"),
            ("from_x", "x"),
            ("start_y", "y"),
            ("from_y", "y"),
            ("end_x", "to_x"),
            ("target_x", "to_x"),
            ("end_y", "to_y"),
            ("target_y", "to_y"),
            ("content", "text"),
            ("value", "text"),
            ("url", "target"),
        )
        for src, dst in aliases:
            if src in normalized and src not in expected and dst in expected and dst not in normalized:
                normalized[dst] = normalized.pop(src)

        for int_key in (
            "x", "y", "start_x", "start_y", "end_x", "end_y",
            "x1", "y1", "x2", "y2", "to_x", "to_y",
            "scroll_amount", "width", "height",
        ):
            if int_key in normalized and int_key in expected:
                val = normalized[int_key]
                if isinstance(val, (float, str)) and not isinstance(val, bool):
                    try:
                        normalized[int_key] = int(float(val))
                    except (ValueError, TypeError):
                        pass
        return normalized

    def _validate_tool_input(
        self,
        tool_name: str,
        tool_func: Callable,
        tool_input: Dict[str, Any],
    ) -> Optional[Dict[str, Any]]:
        """Return a structured self-correction response for invalid tool arguments."""
        with self._lock:
            has_custom_schema = tool_name in self._tool_schemas
        schema = self.get_tool_schema(tool_name)
        properties = schema.get("properties") if isinstance(schema, dict) else None
        expected = set(properties) if isinstance(properties, dict) else set()
        required = set(schema.get("required", [])) if isinstance(schema, dict) else set()
        fn = getattr(tool_func, "func", tool_func)
        try:
            signature = inspect.signature(fn)
        except (TypeError, ValueError):
            signature = None

        accepts_kwargs = False
        if signature is not None:
            for param_name, param in signature.parameters.items():
                if param.kind == inspect.Parameter.VAR_KEYWORD:
                    accepts_kwargs = True
                    continue
                if param.kind in (
                    inspect.Parameter.VAR_POSITIONAL,
                    inspect.Parameter.POSITIONAL_ONLY,
                ) or param_name == "self":
                    continue
                expected.add(param_name)
                if param.default is inspect.Parameter.empty:
                    required.add(param_name)

        if not has_custom_schema and accepts_kwargs:
            unexpected: set[str] = set()
        else:
            unexpected = set(tool_input) - expected
        missing = sorted(name for name in required if name not in tool_input)
        if tool_name == "file_manager" and "path" not in tool_input:
            action_value = tool_input.get("operation", tool_input.get("action"))
            if str(action_value).lower() not in ("undo", "undo_history"):
                missing.append("path")
        valid_actions = _VALID_TOOL_ACTIONS.get(tool_name, ())
        action_value = tool_input.get("action", tool_input.get("operation"))
        invalid_action = bool(
            valid_actions
            and action_value is not None
            and str(action_value).strip().lower() not in valid_actions
        )
        if not unexpected and not missing and not invalid_action:
            return None

        errors = []
        if missing:
            errors.append(f"Missing required parameter(s): {', '.join(missing)}.")
        if unexpected:
            errors.append(f"Unexpected parameter(s): {', '.join(sorted(unexpected))}.")
        if invalid_action:
            errors.append(
                f"Unknown action '{action_value}'. Valid actions: {', '.join(valid_actions)}."
            )
        result: Dict[str, Any] = {
            "success": False,
            "result": None,
            "error": " ".join(errors),
            "expected_parameters": sorted(expected),
            "missing_required": missing,
        }
        if valid_actions:
            result["valid_actions"] = list(valid_actions)
        if unexpected:
            result["unexpected_parameters"] = sorted(unexpected)
        return result

    # ── Prompt Formatting & Top-K Retrieval ─────────────────────────────

    def get_retriever(self):
        """Return lazy hybrid BM25+semantic ToolRetriever bound to this registry."""
        if self._retriever is None:
            from nexus_tools.tool_retriever import ToolRetriever

            self._retriever = ToolRetriever(self)
        return self._retriever

    def retrieve_tools(
        self,
        query: str,
        *,
        top_k: int = 6,
        include_core: bool = True,
        max_tokens: int = 1600,
    ):
        """Retrieve only the top-K relevant tool schemas for *query* within token budget."""
        return self.get_retriever().retrieve(
            query,
            top_k=top_k,
            include_core=include_core,
            max_tokens=max_tokens,
        )

    def format_for_prompt(
        self,
        query: Optional[str] = None,
        *,
        top_k: int = 6,
        max_tokens: int = 1600,
    ) -> str:
        """
        Format registered tools for the LLM system prompt.
        When *query* is given, performs dynamic Top-K hybrid retrieval instead
        of injecting every canonical and MCP schema into every LLM call.
        """
        if query:
            return self.retrieve_tools(query, top_k=top_k, max_tokens=max_tokens).prompt_text

        with self._lock:
            lines = []
            for name in self.list_llm_tool_names():
                meta = self._metadata.get(name)
                func = self._tools[name]
                if meta and meta.description.strip():
                    desc = meta.description.strip()
                else:
                    desc = extract_tool_description(func) or "No description"
                param_sig = ""
                try:
                    sig = inspect.signature(getattr(func, "func", func))
                    parts = []
                    for pname, param in sig.parameters.items():
                        if pname in ("kwargs", "args", "self"):
                            continue
                        parts.append(pname if param.default is inspect.Parameter.empty else f"{pname}?")
                    if parts:
                        param_sig = f"({', '.join(parts[:6])})"
                except (ValueError, TypeError):
                    pass
                lines.append(f"  • {name}{param_sig}: {desc}")
            
            return "\n".join(lines)
    
    def format_for_llm_json(self) -> str:
        """
        Format tools as JSON for LLM tool use.
        
        Returns:
            JSON array of tool descriptors.
        """
        
        with self._lock:
            tools = []
            for name in self.list_llm_tool_names():
                meta = self._metadata.get(name)
                func = self._tools[name]
                
                # Get parameter info from signature or schema
                params: Dict[str, str] = {}
                try:
                    sig = inspect.signature(func)
                    for pname, param in sig.parameters.items():
                        if pname in ("kwargs", "args"):
                            continue
                        annotation = str(param.annotation) if param.annotation != inspect.Parameter.empty else "any"
                        default = f"={param.default}" if param.default != inspect.Parameter.empty else ""
                        params[pname] = f"{annotation}{default}"
                except (ValueError, TypeError):
                    params = {}
                
                tools.append({
                    "name": name,
                    "description": (meta.description.strip() if (meta and meta.description.strip()) else extract_tool_description(func)),
                    "parameters": params,
                    "parameters_json_schema": self.get_tool_schema(name),
                    "source": self._tool_sources.get(name, "unknown"),
                    "is_ui": meta.is_ui_operation if meta else False,
                    "requires_confirmation": meta.requires_confirmation if meta else False,
                })
            
            return json.dumps(tools, indent=2)
    
    # ── Plugin Loading ───────────────────────────────────────────────────
    
    def load_plugins_from_directory(self, plugins_dir: Optional[Path] = None) -> int:
        """
        Load all plugin modules from a directory.
        
        Each plugin module should define a `register(registry)` function.
        
        Args:
            plugins_dir: Directory containing plugin .py files.
                        Defaults to APP_ROOT/plugins/.
        
        Returns:
            Number of plugins successfully loaded.
        """
        if plugins_dir is None:
            plugins_dir = APP_ROOT / "plugins"
        
        if not plugins_dir.exists():
            plugins_dir.mkdir(parents=True, exist_ok=True)
            logger.info("Created plugins directory: %s", plugins_dir)
            return 0
        
        count = 0
        for file_path in sorted(plugins_dir.glob("*.py")):
            if file_path.stem.startswith("_"):
                continue
            
            try:
                self._load_plugin_file(file_path)
                count += 1
            except Exception as e:
                logger.warning("Failed to load plugin '%s': %s", file_path.stem, e)
        
        logger.info("Loaded %d plugins from %s", count, plugins_dir)
        return count
    
    def _load_plugin_file(self, file_path: Path) -> None:
        """
        Load a single plugin file.
        
        The plugin file must define a `register(registry)` function that
        returns a list of PluginMetadata.
        
        Args:
            file_path: Path to the plugin .py file.
        """
        module_name = f"nexus_plugins.{file_path.stem}"
        spec = importlib.util.spec_from_file_location(module_name, file_path)
        if spec is None or spec.loader is None:
            raise ImportError(f"Could not load spec for {file_path}")
        
        module = importlib.util.module_from_spec(spec)
        
        # Remove from cache if previously loaded
        if module_name in sys.modules:
            del sys.modules[module_name]
        
        spec.loader.exec_module(module)
        sys.modules[module_name] = module
        
        # Call register function
        if hasattr(module, "register"):
            register_func = module.register
            if callable(register_func):
                metadatas = register_func(self)
                if isinstance(metadatas, list):
                    for meta in metadatas:
                        if isinstance(meta, PluginMetadata):
                            self.register(
                                self.get_tool(meta.name),
                                source="plugin",
                                metadata=meta,
                            )
                            logger.info("Plugin tool registered: %s", meta.name)
    
    # ── Plugin Watchdog ──────────────────────────────────────────────────
    
    def start_watchdog(self, plugins_dir: Optional[Path] = None) -> None:
        """
        Start a background thread that watches for plugin file changes.
        
        When a plugin file changes, it is automatically reloaded.
        Uses file modification time polling (no inotify dependency).
        
        Args:
            plugins_dir: Directory to watch. Defaults to APP_ROOT/plugins/.
        """
        if self._watchdog_running:
            return
        
        if plugins_dir is None:
            plugins_dir = APP_ROOT / "plugins"
        
        plugins_dir.mkdir(parents=True, exist_ok=True)
        
        self._watchdog_running = True
        self._watchdog_thread = threading.Thread(
            target=self._watchdog_loop,
            args=(plugins_dir,),
            daemon=True,
            name="nexus-plugin-watchdog",
        )
        self._watchdog_thread.start()
        logger.info("Plugin watchdog started for %s", plugins_dir)
    
    def stop_watchdog(self) -> None:
        """Stop the plugin watchdog thread."""
        self._watchdog_running = False
        logger.info("Plugin watchdog stopped.")
    
    def _watchdog_loop(self, plugins_dir: Path) -> None:
        """
        Polling loop for plugin file changes.
        
        Checks file modification times every PLUGIN_RELOAD_DEBOUNCE_SECONDS.
        When a change is detected, reloads the plugin.
        """
        debounce = self._settings.PLUGIN_RELOAD_DEBOUNCE_SECONDS
        
        while self._watchdog_running:
            time.sleep(debounce)
            
            try:
                if not plugins_dir.exists():
                    continue
                
                for file_path in plugins_dir.glob("*.py"):
                    if file_path.stem.startswith("_"):
                        continue
                    
                    mtime = file_path.stat().st_mtime
                    last_time = self._last_reload_times.get(file_path.stem, 0)
                    
                    if mtime > last_time:
                        logger.info("Plugin file changed: %s", file_path.stem)
                        try:
                            self._load_plugin_file(file_path)
                            self._last_reload_times[file_path.stem] = mtime
                        except Exception as e:
                            logger.error("Plugin reload failed for '%s': %s", file_path.stem, e)
            
            except Exception as e:
                logger.debug("Watchdog loop error: %s", e)
    
    # ─── Built-in Tool Loading ────────────────────────────────────────────
    
    def load_builtin_tools(self) -> int:
        """Load built-ins once, serializing concurrent startup attempts."""
        with self._builtin_load_lock:
            if self._builtins_loaded:
                return len(self.list_tools("builtin"))
            loaded = self._load_builtin_tools()
            self._builtins_loaded = True
            return loaded

    def _load_builtin_tools(self) -> int:
        """Register exactly the 12 canonical built-in tools, never helpers."""
        builtin_specs = (
            ("open_application", "nexus_tools.tools.t23_open_application", "open_application"),
            ("desktop_automation", "nexus_tools.tools.t06_desktop_automation", "desktop_automation"),
            ("screen_probe", "nexus_tools.tools.t32_screen_probe", "screen_probe"),
            ("file_manager", "nexus_tools.tools.t02_file_manager", "file_manager"),
            ("run_system_command", "nexus_tools.tools.t01_system_command", "run_system_command"),
            ("python_interpreter", "nexus_tools.tools.t07_python_interpreter", "python_interpreter"),
            ("web_tools", "nexus_tools.tools.t41_core_spine", "web_tools"),
            ("device_control", "nexus_tools.tools.t39_device_control", "device_control"),
            ("knowledge_memory", "nexus_tools.tools.t38_knowledge_graph", "knowledge_memory"),
            ("personal_ops", "nexus_tools.tools.t41_core_spine", "personal_ops"),
            ("mcp_bridge", "nexus_tools.tools.t27_mcp_bridge", "mcp_bridge"),
            ("task_runner", "nexus_tools.tools.t42_task_runner", "task_runner"),
        )
        count = 0
        validation_errors: List[str] = []
        for name, module_name, attr_name in builtin_specs:
            try:
                module = importlib.import_module(module_name)
                func = getattr(module, attr_name)
                if not callable(func):
                    raise TypeError(f"{attr_name} is not callable")
                desc = extract_tool_description(func)
                if not desc:
                    validation_errors.append(f"{name}: empty description")
                    continue
                self.register(
                    func,
                    source="builtin",
                    metadata=PluginMetadata(
                        name=name,
                        description=desc,
                        source="builtin",
                    ),
                )
                count += 1
            except Exception as exc:
                logger.error("Failed to load canonical tool '%s': %s", name, exc, exc_info=True)
                validation_errors.append(f"{name}: module load error ({type(exc).__name__}: {exc})")

        self._validate_tool_schemas(validation_errors)
        logger.info("Loaded %d canonical built-in tools", count)
        return count
    
    def _validate_tool_schemas(self, validation_errors: List[str]) -> None:
        """Validate tool schemas and descriptions at startup."""
        for name in sorted(self._tools.keys()):
            func = self._tools[name]
            meta = self._metadata.get(name)
            
            # Check description
            if meta and meta.description.strip():
                desc = meta.description.strip()
            else:
                desc = extract_tool_description(func)
            
            if not desc or desc == "No description available":
                validation_errors.append(f"{name}: empty description")
            
            if len(desc) > 200:
                validation_errors.append(f"{name}: description too long ({len(desc)} chars)")
            
            # Check for validate_tool_schema function in module
            origin_obj = getattr(func, "func", func)
            module_name = getattr(origin_obj, "__module__", "")
            if module_name:
                try:
                    module = sys.modules.get(module_name)
                    if module and hasattr(module, "validate_tool_schema"):
                        ok, msg = module.validate_tool_schema()
                        if not ok:
                            validation_errors.append(msg)
                except Exception as val_exc:
                    logger.error("validate_tool_schema failed for '%s': %s", name, val_exc, exc_info=True)
                    validation_errors.append(f"{name}: schema validator crashed ({val_exc})")
        
        if validation_errors:
            error_msg = "Tool validation failed:\n" + "\n".join(f"  - {e}" for e in validation_errors)
            logger.error(error_msg)
            raise RuntimeError(error_msg)
        else:
            logger.info("All tool schemas validated successfully")
    
    # ── Service Lifecycle ───────────────────────────────────────────────────
    
    async def _start(self) -> None:
        """Start tool registry - load built-in tools and start watchdog."""
        logger.info("Starting tool registry...")
        self.load_builtin_tools()
        
        if self._settings.PLUGIN_HOT_RELOAD:
            self.start_watchdog()
        
        logger.info("Tool registry ready with %d tools", self.tool_count())
    
    async def _stop(self) -> None:
        """Stop tool registry - stop watchdog."""
        logger.info("Stopping tool registry...")
        self.stop_watchdog()
        logger.info("Tool registry stopped")
    
    async def _health_check(self) -> tuple[bool, str, Dict[str, Any]]:
        """Check registry health."""
        tool_count = self.tool_count()
        if tool_count == 0:
            return False, "No tools registered", {"tool_count": 0}
        
        return True, "Registry healthy", {
            "tool_count": tool_count,
            "builtin_count": len(self.list_tools("builtin")),
            "plugin_count": len(self.list_tools("plugin")),
            "synthesized_count": len(self.list_tools("synthesized")),
            "watchdog_running": self._watchdog_running,
            "active_executions": len(self._active_executions),
        }


@lru_cache(maxsize=1)
def get_tool_registry() -> ToolRegistry:
    """
    Return the singleton ToolRegistry instance.
    
    Returns:
        ToolRegistry: The singleton registry instance.
    """
    return ToolRegistry()
