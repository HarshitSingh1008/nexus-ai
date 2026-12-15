"""Official MCP Python SDK client integration for NEXUS AI."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
import json
import logging
from pathlib import Path
import shutil
import threading
from typing import Any, Awaitable, Callable, Dict, List, Optional

from nexus_config.settings import APP_ROOT

logger = logging.getLogger("nexus.mcp")


class MCPError(RuntimeError):
    """Error returned by an MCP server."""


@dataclass
class MCPToolDescriptor:
    name: str
    description: str
    input_schema: Dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "inputSchema": self.input_schema,
        }


class _AsyncLoopThread:
    """Owns the event loop used by all long-lived MCP client sessions."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._thread: Optional[threading.Thread] = None

    def start(self) -> asyncio.AbstractEventLoop:
        with self._lock:
            if self._loop is not None and self._thread is not None and self._thread.is_alive():
                return self._loop
            ready = threading.Event()
            state: Dict[str, asyncio.AbstractEventLoop] = {}

            def run_loop() -> None:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                state["loop"] = loop
                ready.set()
                try:
                    loop.run_forever()
                finally:
                    pending = asyncio.all_tasks(loop)
                    for task in pending:
                        task.cancel()
                    if pending:
                        loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))
                    loop.run_until_complete(loop.shutdown_asyncgens())
                    loop.close()

            thread = threading.Thread(target=run_loop, name="nexus-mcp-asyncio", daemon=True)
            thread.start()
            ready.wait()
            self._loop = state["loop"]
            self._thread = thread
            return self._loop

    def submit(self, coroutine: Awaitable[Any]) -> Any:
        loop = self.start()
        if threading.current_thread() is self._thread:
            raise RuntimeError("Synchronous MCP calls cannot run on the MCP event-loop thread")
        return asyncio.run_coroutine_threadsafe(coroutine, loop).result()

    async def stop_async(self) -> None:
        with self._lock:
            loop, thread = self._loop, self._thread
            self._loop = None
            self._thread = None
        if loop is not None and thread is not None:
            loop.call_soon_threadsafe(loop.stop)
            await asyncio.to_thread(thread.join, 10)


class MCPClient:
    """A persistent initialized MCP session, bound to its manager's event loop."""

    def __init__(
        self,
        owner: "_SessionOwner",
        runner: Callable[[Awaitable[Any]], Any],
        transport_kind: str,
    ) -> None:
        self._owner = owner
        self._runner = runner
        self.transport_kind = transport_kind
        self._closed = False

    async def _list_tools(self) -> List[MCPToolDescriptor]:
        result = await self._owner.invoke(lambda session: session.list_tools())
        return [
            MCPToolDescriptor(
                name=tool.name,
                description=tool.description or "",
                input_schema=dict(tool.input_schema),
            )
            for tool in result.tools
        ]

    def list_tools(self) -> List[MCPToolDescriptor]:
        return self._runner(self._list_tools())

    async def _call_tool(self, name: str, arguments: Optional[Dict[str, Any]]) -> str:
        result = await self._owner.invoke(
            lambda session: session.call_tool(name, arguments=arguments or {})
        )
        if result.is_error:
            raise MCPError(_text_content(result.content) or f"MCP tool '{name}' returned an error")

        content_text = _text_content(result.content)
        if content_text:
            return content_text
        structured = getattr(result, "structured_content", None)
        if structured is not None:
            return json.dumps(structured, ensure_ascii=False)
        return ""

    def call_tool(self, name: str, arguments: Optional[Dict[str, Any]] = None) -> str:
        return self._runner(self._call_tool(name, arguments))

    async def _health(self) -> bool:
        await self._owner.invoke(lambda session: session.send_ping())
        return True


class _SessionOwner:
    """Runs transport and session lifecycle in one task, as required by AnyIO."""

    def __init__(self, kind: str, command: Optional[List[str]], env: Optional[Dict[str, str]], url: Optional[str]) -> None:
        self.kind = kind
        self.command = command
        self.env = env
        self.url = url
        self._queue: asyncio.Queue[Any] = asyncio.Queue()
        self._ready: asyncio.Future[None] = asyncio.get_running_loop().create_future()
        self._failure: Optional[BaseException] = None
        self._task = asyncio.create_task(self._run())

    async def _run(self) -> None:
        try:
            from mcp import ClientSession

            if self.kind == "stdio":
                from mcp import StdioServerParameters
                from mcp.client.stdio import stdio_client

                assert self.command
                transport_context = stdio_client(
                    StdioServerParameters(command=self.command[0], args=self.command[1:], env=self.env)
                )
            else:
                from mcp.client.streamable_http import streamable_http_client

                assert self.url
                transport_context = streamable_http_client(self.url)

            async with transport_context as (read_stream, write_stream):
                async with ClientSession(read_stream, write_stream) as session:
                    await session.initialize()
                    if not self._ready.done():
                        self._ready.set_result(None)
                    while True:
                        item = await self._queue.get()
                        if item is None:
                            break
                        operation, result_future = item
                        try:
                            result = await operation(session)
                        except BaseException as exc:
                            if not result_future.done():
                                result_future.set_exception(exc)
                        else:
                            if not result_future.done():
                                result_future.set_result(result)
        except BaseException as exc:
            self._failure = exc
            if not self._ready.done():
                self._ready.set_exception(exc)
        finally:
            while not self._queue.empty():
                item = self._queue.get_nowait()
                if item is not None:
                    _, result_future = item
                    if not result_future.done():
                        result_future.set_exception(RuntimeError("MCP session is closed"))

    async def wait_ready(self) -> None:
        await self._ready

    async def invoke(self, operation: Callable[[Any], Awaitable[Any]]) -> Any:
        await self._ready
        if self._failure is not None or self._task.done():
            raise RuntimeError("MCP session is closed")
        result_future = asyncio.get_running_loop().create_future()
        await self._queue.put((operation, result_future))
        return await result_future

    async def close(self) -> None:
        if not self._task.done():
            await self._queue.put(None)
            await self._task


def _text_content(content: Any) -> str:
    pieces: List[str] = []
    for item in content or []:
        if getattr(item, "type", None) == "text":
            pieces.append(str(getattr(item, "text", "")))
        elif hasattr(item, "model_dump"):
            pieces.append(json.dumps(item.model_dump(mode="json", by_alias=True), ensure_ascii=False))
        else:
            pieces.append(json.dumps(item, ensure_ascii=False, default=str))
    return "\n".join(pieces)


class MCPManager:
    """Manage long-lived stdio and Streamable HTTP MCP sessions."""

    def __init__(self, config_path: Optional[Path] = None) -> None:
        self._config_path = Path(config_path) if config_path else (APP_ROOT / "mcp_servers.json")
        self._clients: Dict[str, MCPClient] = {}
        self._lock = threading.RLock()
        self._loop_thread = _AsyncLoopThread()

    def _submit(self, coroutine: Awaitable[Any]) -> Any:
        return self._loop_thread.submit(coroutine)

    @staticmethod
    def _launcher_available(command: List[str]) -> bool:
        if not command:
            return False
        executable = command[0]
        return Path(executable).is_file() or shutil.which(executable) is not None

    async def _open_session(self, kind: str, command: Optional[List[str]], env: Optional[Dict[str, str]], url: Optional[str]) -> MCPClient:
        if kind == "stdio" and not command:
            raise ValueError("A stdio command is required")
        if kind == "http" and not url:
            raise ValueError("An HTTP URL is required")
        if kind not in ("stdio", "http"):
            raise ValueError("Transport must be 'stdio' or 'http'")
        owner = _SessionOwner(kind, command, env, url)
        try:
            await owner.wait_ready()
        except BaseException:
            await owner.close()
            raise
        return MCPClient(owner, self._submit, kind)

    async def _close_client(self, client: MCPClient) -> None:
        if client._closed:
            return
        client._closed = True
        await client._owner.close()

    async def _connect(self, kind: str, command: Optional[List[str]], env: Optional[Dict[str, str]], url: Optional[str]) -> MCPClient:
        return await self._open_session(kind, command, env, url)

    def _install_client(
        self,
        name: str,
        kind: str,
        command: Optional[List[str]] = None,
        env: Optional[Dict[str, str]] = None,
        url: Optional[str] = None,
        persist: bool = True,
        register_tools: bool = True,
    ) -> List[str]:
        client = self._submit(self._connect(kind, command, env, url))
        try:
            tools = client.list_tools()
        except BaseException:
            self._submit(self._close_client(client))
            raise
        with self._lock:
            previous = self._clients.get(name)
            self._clients[name] = client
        if previous is not None:
            self._submit(self._close_client(previous))

        if persist:
            self._save_server_config(name, kind, command, env, url)
        return self._register_tools(name, client, tools) if register_tools else [t.name for t in tools]

    def connect_server(
        self,
        name: str,
        command: List[str],
        env: Optional[Dict[str, str]] = None,
        persist: bool = True,
        register_tools: bool = True,
    ) -> List[str]:
        if not isinstance(command, list) or not command:
            raise ValueError("A non-empty stdio command list is required")
        if not self._launcher_available(command):
            raise FileNotFoundError(f"MCP launcher '{Path(command[0]).name}' was not found")
        return self._install_client(name, "stdio", command=command, env=env, persist=persist, register_tools=register_tools)

    def connect_http_server(
        self,
        name: str,
        url: str,
        persist: bool = True,
        register_tools: bool = True,
    ) -> List[str]:
        if not isinstance(url, str) or not url.lower().startswith(("http://", "https://")):
            raise ValueError("A valid HTTP or HTTPS URL is required")
        return self._install_client(name, "http", url=url, persist=persist, register_tools=register_tools)

    def _register_tools(self, server_name: str, client: MCPClient, tools: List[MCPToolDescriptor]) -> List[str]:
        from nexus_tools.registry import get_tool_registry

        registry = get_tool_registry()
        registered: List[str] = []
        for descriptor in tools:
            tool_id = f"mcp_{server_name}_{descriptor.name}"

            def make_wrapper(remote_name: str, description: str, wrapper_name: str) -> Callable[..., str]:
                def wrapper(**kwargs: Any) -> str:
                    try:
                        return json.dumps(
                            {"success": True, "result": client.call_tool(remote_name, kwargs), "error": None},
                            ensure_ascii=False,
                        )
                    except Exception:
                        return json.dumps(
                            {"success": False, "result": None, "error": "MCP tool call failed"},
                            ensure_ascii=False,
                        )

                wrapper.__name__ = wrapper_name
                wrapper.__doc__ = description or f"Call MCP tool '{remote_name}' on server '{server_name}'."
                return wrapper

            registry.register(make_wrapper(descriptor.name, descriptor.description, tool_id), source="plugin")
            registry.set_tool_schema(tool_id, descriptor.input_schema)
            registered.append(tool_id)
        return registered

    def connect_configured_server(self, name: str, register_tools: bool = True) -> List[str]:
        config = self._read_config()
        servers = config.get("mcpServers", config)
        spec = servers.get(name) if isinstance(servers, dict) else None
        if not isinstance(spec, dict):
            raise KeyError(f"No MCP server configuration named '{name}'")
        if spec.get("disabled"):
            raise ValueError(f"MCP server '{name}' is disabled")
        return self._connect_spec(name, spec, register_tools=register_tools)

    def _connect_spec(self, name: str, spec: Dict[str, Any], register_tools: bool = True) -> List[str]:
        kind = str(spec.get("type", spec.get("transport", ""))).lower()
        url = spec.get("url")
        if kind in ("http", "streamable-http", "streamable_http") or url:
            return self.connect_http_server(
                name, str(url or ""), persist=False, register_tools=register_tools
            )
        command_value = spec.get("command")
        if isinstance(command_value, str):
            command = [command_value] + [str(arg) for arg in spec.get("args", [])]
        elif isinstance(command_value, list):
            command = [str(part) for part in command_value]
        else:
            raise ValueError(f"Invalid stdio configuration for server '{name}'")
        return self.connect_server(
            name,
            command,
            env=spec.get("env"),
            persist=False,
            register_tools=register_tools,
        )

    def list_servers(self) -> Dict[str, List[str]]:
        with self._lock:
            clients = list(self._clients.items())
        result: Dict[str, List[str]] = {}
        for name, client in clients:
            try:
                result[name] = [tool.name for tool in client.list_tools()]
            except Exception:
                result[name] = []
        return result

    def list_tool_descriptors(self) -> Dict[str, List[Dict[str, Any]]]:
        with self._lock:
            clients = list(self._clients.items())
        descriptors: Dict[str, List[Dict[str, Any]]] = {}
        for name, client in clients:
            try:
                descriptors[name] = [tool.as_dict() for tool in client.list_tools()]
            except Exception:
                descriptors[name] = []
        return descriptors

    def call_tool(self, server_name: str, tool_name: str, arguments: Optional[Dict[str, Any]] = None) -> str:
        with self._lock:
            client = self._clients.get(server_name)
        if client is None:
            raise KeyError(f"MCP server '{server_name}' is not connected")
        return client.call_tool(tool_name, arguments)

    def disconnect_server(self, name: str) -> bool:
        with self._lock:
            client = self._clients.pop(name, None)
        if client is None:
            return False
        self._submit(self._close_client(client))
        return True

    def health(self, name: Optional[str] = None) -> Dict[str, Any]:
        with self._lock:
            selected = {
                server_name: client
                for server_name, client in self._clients.items()
                if name is None or server_name == name
            }
        if name and name not in selected:
            return {"server": name, "connected": False, "healthy": False}
        health: Dict[str, Any] = {}
        for server_name, client in selected.items():
            try:
                health[server_name] = {
                    "connected": True,
                    "healthy": bool(self._submit(client._health())),
                    "transport": client.transport_kind,
                }
            except Exception:
                health[server_name] = {
                    "connected": True,
                    "healthy": False,
                    "transport": client.transport_kind,
                }
        return health

    def _read_config(self) -> Dict[str, Any]:
        if not self._config_path.exists():
            return {}
        try:
            config = json.loads(self._config_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            logger.warning("Unable to read MCP server configuration")
            return {}
        return config if isinstance(config, dict) else {}

    def load_configured_servers(self) -> Dict[str, List[str]]:
        config = self._read_config()
        servers = config.get("mcpServers", config)
        if not isinstance(servers, dict):
            return {}
        loaded: Dict[str, List[str]] = {}
        for name, spec in servers.items():
            if not isinstance(spec, dict) or spec.get("disabled"):
                continue
            kind = str(spec.get("type", spec.get("transport", ""))).lower()
            if kind not in ("http", "streamable-http", "streamable_http") and not spec.get("url"):
                command_value = spec.get("command")
                if isinstance(command_value, list):
                    command = [str(part) for part in command_value]
                elif isinstance(command_value, str):
                    command = [command_value] + [str(arg) for arg in spec.get("args", [])]
                else:
                    continue
                # Avoid invoking missing npx/uvx/etc. during application startup.
                if not self._launcher_available(command):
                    logger.info("Skipping configured MCP stdio server '%s': launcher unavailable", name)
                    continue
            try:
                loaded[str(name)] = self._connect_spec(str(name), spec)
            except Exception:
                logger.warning("Unable to connect configured MCP server '%s'", name)
        return loaded

    async def close_all(self) -> None:
        with self._lock:
            clients = list(self._clients.values())
            self._clients.clear()
        loop = self._loop_thread._loop
        if clients and loop is not None and loop.is_running():
            async def close_clients() -> None:
                for client in clients:
                    try:
                        await self._close_client(client)
                    except Exception:
                        pass

            future = asyncio.run_coroutine_threadsafe(close_clients(), loop)
            await asyncio.wrap_future(future)
        await self._loop_thread.stop_async()

    def _save_server_config(
        self,
        name: str,
        kind: str,
        command: Optional[List[str]],
        env: Optional[Dict[str, str]],
        url: Optional[str],
    ) -> None:
        try:
            data = self._read_config()
            servers = data.get("mcpServers")
            if not isinstance(servers, dict):
                servers = {}
                data["mcpServers"] = servers
            if kind == "http":
                spec: Dict[str, Any] = {"type": "http", "url": url}
            else:
                assert command
                spec = {"type": "stdio", "command": command[0], "args": command[1:]}
                if env:
                    spec["env"] = env
            servers[name] = spec
            self._config_path.parent.mkdir(parents=True, exist_ok=True)
            self._config_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        except Exception:
            # Configs may contain credentials; never include contents or exceptions in logs.
            logger.warning("Unable to save MCP server configuration")


_manager: Optional[MCPManager] = None
_manager_lock = threading.Lock()


def get_mcp_manager() -> MCPManager:
    global _manager
    with _manager_lock:
        if _manager is None:
            _manager = MCPManager()
        return _manager


async def close_all() -> None:
    """Close all MCP connections and the dedicated asyncio loop."""
    await get_mcp_manager().close_all()
