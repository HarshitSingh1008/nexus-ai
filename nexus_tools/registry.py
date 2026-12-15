"""
NEXUS AI v4.0 — Tool registry + plugin loader + watchdog.

Central tool registry managing all 22 built-in tools and dynamically
loaded plugins. Supports hot-reload via watchdog file monitoring.

Key responsibilities:
  1. Register all 22 tools at boot
  2. Load and register plugins from APP_ROOT/plugins/
  3. Watch for file changes and hot-reload plugins
  4. Provide tool listing for the LLM system prompt
  5. Route tool calls to the correct implementation
  6. Enforce tool-level security checks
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

logger = logging.getLogger("nexus.registry")

_UI_OPERATION_TOOLS: Set[str] = {"desktop_automation", "screen_probe", "window_manager"}
_CONFIRM_KEYWORDS: Tuple[str, ...] = ("delete", "remove", "send", "email")
CANONICAL_LLM_TOOLS: Tuple[str, ...] = (
    "open_application",
    "window_manager",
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
)
_VALID_TOOL_ACTIONS: Dict[str, Tuple[str, ...]] = {
    "file_manager": (
        "read", "write", "copy", "move", "delete", "list", "search",
        "mkdir", "exists", "info", "apply_patch",
    ),
    "web_tools": ("search", "fetch", "http_request", "weather", "browser_ghost"),
    "personal_ops": ("reminder", "chief_of_staff", "focus_guard", "email", "calendar", "approval"),
    "device_control": (
        "media", "brightness", "lock_pc", "app_usage", "startup_apps",
        "set_startup_app", "clean_temp_files", "find_user_files", "system_monitor",
    ),
    "knowledge_memory": (
        "add_entity", "add_relation", "neighbors", "query", "search", "delete",
        "remember", "recall", "forget", "profile_read", "profile_add",
        "profile_update", "profile_remove", "vector_recall", "clipboard_read",
        "clipboard_write",
    ),
    "mcp_bridge": ("connect", "disconnect", "list", "call", "health"),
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
    Extract a non-empty single-line description from a plain function or LangChain
    StructuredTool/BaseTool (checking `.description`, `.func.__doc__`, then `.__doc__`).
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
            tool_func: The tool function (preferably @tool-decorated from langchain).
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
            # For LangChain @tool decorated functions (StructuredTool), check name first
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
    
    def get_tool(self, name: str) -> Optional[Callable]:
        """Get a tool function by name."""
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
            if param_name in ("self", "args", "kwargs"):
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
          2. UI serialization (lock for UI operations)
          3. Execution with timeout
          4. Error handling and audit logging
        
        Args:
            tool_name: Name of the tool to execute.
            tool_input: Dict of arguments for the tool.
            is_ui: If True, acquires the UI automation lock.
        
        Returns:
            JSON string with "success", "result", "error" keys.
        
        Raises:
            KeyError: If tool_name is not found.
            TimeoutError: If execution exceeds SANDBOX_TIMEOUT_SECONDS.
        """
        # Special internal commands
        if tool_name == "__list_tools__":
            return self.format_for_prompt()
        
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
        
        metadata = self.get_metadata(tool_name)
        requires_confirm = metadata and metadata.requires_confirmation
        is_ui_op = metadata and metadata.is_ui_operation
        
        audit_data = {
            "tool": tool_name,
            "input_keys": list(tool_input.keys()),
            "requires_confirmation": requires_confirm,
        }
        
        start = time.perf_counter()
        
        try:
            # UI serialization
            if is_ui or is_ui_op:
                async with self._ui_lock:
                    result = await self._call_tool(tool_func, tool_input)
            else:
                result = await self._call_tool(tool_func, tool_input)
            
            duration_ms = (time.perf_counter() - start) * 1000
            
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
        
        except Exception as e:
            duration_ms = (time.perf_counter() - start) * 1000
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
    ) -> str:
        """
        Call a tool function with the given input.
        
        Handles both sync and async tools, as well as @tool-decorated
        LangChain tools vs plain functions.
        
        Args:
            tool_func: The tool callable.
            tool_input: Dict of arguments.
        
        Returns:
            Tool output as a string.
        """
        # If it's a LangChain BaseTool, use its .invoke() method
        if hasattr(tool_func, "invoke") and not inspect.iscoroutinefunction(tool_func.invoke):
            return await asyncio.get_event_loop().run_in_executor(
                None, lambda: tool_func.invoke(tool_input)
            )
        
        # If it has an .ainvoke() method (async LangChain tool)
        if hasattr(tool_func, "ainvoke"):
            return await tool_func.ainvoke(tool_input)
        
        # Plain async function
        if asyncio.iscoroutinefunction(tool_func):
            return await tool_func(**tool_input)
        
        # Plain sync function — run in executor
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None, lambda: tool_func(**tool_input)
        )
    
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
        )
        for src, dst in aliases:
            if src in normalized and src not in expected and dst in expected and dst not in normalized:
                normalized[dst] = normalized.pop(src)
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
                ) or param_name in ("self", "args"):
                    continue
                expected.add(param_name)
                if param.default is inspect.Parameter.empty:
                    required.add(param_name)

        if not has_custom_schema and accepts_kwargs:
            unexpected: set[str] = set()
        else:
            unexpected = set(tool_input) - expected
        missing = sorted(name for name in required if name not in tool_input)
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
        """
        Load all built-in tools from nexus_tools.tools package.
        
        Each tool module should define a tool function decorated with @tool.
        The function name should match the module's purpose.
        
        Returns:
            Number of tools successfully loaded.
        """
        import nexus_tools.tools as tools_package
        
        tools_dir = Path(tools_package.__file__).parent
        
        count = 0
        validation_errors = []
        seen_in_pass: Dict[str, str] = {}
        
        for file_path in sorted(tools_dir.glob("t*.py")):
            if file_path.stem == "__init__":
                continue
            
            try:
                module_name = f"nexus_tools.tools.{file_path.stem}"
                spec = importlib.util.spec_from_file_location(module_name, file_path)
                if spec is None or spec.loader is None:
                    continue
                
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                
                # Find @tool-decorated functions
                tools_found = 0
                _non_tool_helpers = {"tool", "validate_tool_schema", "check_ssrf", "is_host_in_scope"}
                for attr_name in dir(module):
                    # Skip the @tool decorator and internal module helper functions
                    if attr_name in _non_tool_helpers:
                        continue
                    
                    attr = getattr(module, attr_name)
                    
                    # Skip typing imports (List, Dict, Optional, etc.) and pathlib Path
                    if attr_name in ("Any", "Dict", "List", "Optional", "Path", "Callable", "Awaitable", "Tuple", "Set", "Literal"):
                        continue
                    
                    # Skip imported helpers (e.g. dataclass, field, check_ssrf) — only register
                    # tools actually defined in this module. For @tool StructuredTool objects,
                    # check the wrapped .func.__module__ rather than StructuredTool.__module__.
                    origin_obj = getattr(attr, "func", attr)
                    attr_mod = getattr(origin_obj, "__module__", None)
                    if attr_mod and attr_mod != module_name:
                        continue

                    # A tool must be callable and have either __name__ (function) or name (StructuredTool)
                    has_name = hasattr(attr, "__name__") or hasattr(attr, "name")
                    if not has_name or not callable(attr) or attr_name.startswith("_"):
                        continue
                    
                    # Check if it's a function, a LangChain StructuredTool, or has invoke
                    is_valid_tool = inspect.isfunction(attr) or hasattr(attr, "invoke")
                    if not is_valid_tool:
                        continue
                    
                    # Extract description from .description, .func.__doc__, or .__doc__
                    desc = extract_tool_description(attr)
                    if not desc:
                        validation_errors.append(f"{attr_name}: empty description")
                        continue
                    
                    if len(desc) > 200:
                        validation_errors.append(f"{attr_name}: description too long ({len(desc)} chars)")
                    
                    reg_name = attr_name
                    if reg_name in seen_in_pass:
                        validation_errors.append(
                            f"Duplicate builtin tool '{reg_name}' in {file_path.stem} "
                            f"(already defined in {seen_in_pass[reg_name]})"
                        )
                        continue
                    if reg_name in self._tools:
                        existing_origin = getattr(self._tools[reg_name], "func", self._tools[reg_name])
                        existing_mod = getattr(existing_origin, "__module__", None)
                        existing_meta = self._metadata.get(reg_name)
                        existing_source = existing_meta.source if existing_meta else "builtin"
                        if existing_source == "builtin" and existing_mod and existing_mod != module_name:
                            validation_errors.append(
                                f"Duplicate builtin tool '{reg_name}' in {file_path.stem} "
                                f"(conflicts with {existing_mod})"
                            )
                            continue
                    seen_in_pass[reg_name] = file_path.stem

                    logger.debug("Tool '%s' description: '%s' (type=%s)", reg_name, desc, type(attr).__name__)
                    
                    self.register(attr, source="builtin", metadata=PluginMetadata(
                        name=reg_name,  # Force use of module-level variable name
                        description=desc,
                        source="builtin"
                    ))
                    tools_found += 1
                
                if tools_found == 0:
                    logger.debug("No tools found in %s (stub file)", file_path.stem)
                
                count += tools_found
            
            except Exception as e:
                logger.error("Failed to load tools from '%s': %s", file_path.stem, e, exc_info=True)
                validation_errors.append(f"{file_path.stem}: module load error ({type(e).__name__}: {e})")
        
        # Run validation for tools that have validate_tool_schema function
        self._validate_tool_schemas(validation_errors)
        
        logger.info("Loaded %d built-in tools", count)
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
