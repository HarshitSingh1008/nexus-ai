"""
NEXUS AI — Local OpenAI-Compatible HTTP Endpoint (`nexus serve`).
Bound to 127.0.0.1 by default using Python stdlib ThreadingHTTPServer so external
editors/tools can talk to Nexus AI without bundling FastAPI/Uvicorn in desktop builds.
"""

from __future__ import annotations

import asyncio
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import ipaddress
import json
import logging
import time
import uuid
from typing import Any, Callable, Dict, List, Optional

from nexus_config.runtime_spec import describe_primitives, load_runtime_spec

logger = logging.getLogger("nexus.server")

MAX_BODY_BYTES = 2 * 1024 * 1024  # 2 MB cap
CompletionHandler = Callable[[Dict[str, Any]], str]


def _default_completion_handler(payload: Dict[str, Any]) -> str:
    """Route an OpenAI chat completion request through Nexus AI's LLMRouter."""
    messages = payload.get("messages") or []
    model = str(payload.get("model") or "").strip()
    temperature = payload.get("temperature")
    max_tokens = payload.get("max_tokens")

    from nexus_brain.llm_router import get_llm_router

    router = get_llm_router()

    async def _run() -> str:
        kwargs: Dict[str, Any] = {"messages": messages}
        if model and model not in ("nexus-local", "default"):
            kwargs["preferred_model"] = model
        if isinstance(temperature, (int, float)):
            kwargs["temperature"] = float(temperature)
        if isinstance(max_tokens, int) and max_tokens > 0:
            kwargs["max_tokens"] = max_tokens
        resp = await router.generate(**kwargs)
        if getattr(resp, "success", False):
            return str(getattr(resp, "content", "") or "")
        raise RuntimeError(str(getattr(resp, "error", "") or "Generation failed"))

    return asyncio.run(_run())


def _is_loopback_host(host: str) -> bool:
    if host in ("127.0.0.1", "localhost", "::1"):
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def create_local_server(
    host: str = "127.0.0.1",
    port: int = 8787,
    *,
    completion_handler: Optional[CompletionHandler] = None,
    allow_remote: bool = False,
) -> ThreadingHTTPServer:
    """Create a configured local OpenAI-compatible ThreadingHTTPServer."""
    if not allow_remote and not _is_loopback_host(host):
        raise ValueError(
            f"Refusing to bind nexus serve to non-loopback host '{host}' without allow_remote=True"
        )

    handler_fn = completion_handler or _default_completion_handler

    class _NexusHTTPHandler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, format: str, *args: Any) -> None:
            logger.debug("nexus.server: " + format, *args)

        def _send_json(self, status: int, data: Dict[str, Any]) -> None:
            body = json.dumps(data).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            path = self.path.split("?", 1)[0]
            spec = load_runtime_spec()
            if path == "/health":
                self._send_json(
                    200,
                    {
                        "status": "ok",
                        "service": "nexus-ai",
                        "engine": spec.engine.default,
                        "primitives": list(describe_primitives(spec).keys()),
                    },
                )
                return

            if path == "/v1/models":
                created = int(time.time())
                model_ids: List[str] = [
                    "nexus-local",
                    spec.intelligence.fast_model,
                    spec.intelligence.deep_model,
                    spec.intelligence.vision_model,
                ]
                seen: set[str] = set()
                items = []
                for mid in model_ids:
                    if mid and mid not in seen:
                        seen.add(mid)
                        items.append(
                            {
                                "id": mid,
                                "object": "model",
                                "created": created,
                                "owned_by": "nexus-ai",
                            }
                        )
                self._send_json(200, {"object": "list", "data": items})
                return

            self._send_json(
                404,
                {"error": {"message": f"Unknown path: {path}", "type": "not_found"}},
            )

        def do_POST(self) -> None:
            path = self.path.split("?", 1)[0]
            if path != "/v1/chat/completions":
                self._send_json(
                    404,
                    {"error": {"message": f"Unknown path: {path}", "type": "not_found"}},
                )
                return

            try:
                content_length = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                self._send_json(
                    400,
                    {"error": {"message": "Invalid Content-Length header", "type": "invalid_request_error"}},
                )
                return

            if content_length <= 0 or content_length > MAX_BODY_BYTES:
                self._send_json(
                    400,
                    {
                        "error": {
                            "message": f"Body size must be 1..{MAX_BODY_BYTES} bytes",
                            "type": "invalid_request_error",
                        }
                    },
                )
                return

            raw_body = self.rfile.read(content_length)
            try:
                payload = json.loads(raw_body.decode("utf-8"))
            except Exception:
                self._send_json(
                    400,
                    {"error": {"message": "Malformed JSON body", "type": "invalid_request_error"}},
                )
                return

            messages = payload.get("messages")
            if not isinstance(messages, list) or not messages:
                self._send_json(
                    400,
                    {"error": {"message": "'messages' must be a non-empty list", "type": "invalid_request_error"}},
                )
                return

            spec = load_runtime_spec()
            model = str(payload.get("model") or spec.intelligence.fast_model or "nexus-local")
            stream = bool(payload.get("stream", False))

            try:
                reply_text = str(handler_fn(payload) or "")
            except Exception as exc:
                self._send_json(
                    502,
                    {"error": {"message": str(exc), "type": "upstream_error"}},
                )
                return

            completion_id = f"chatcmpl-{uuid.uuid4().hex[:12]}"
            created = int(time.time())
            prompt_tokens = sum(len(str(m.get("content", "")).split()) for m in messages if isinstance(m, dict))
            completion_tokens = len(reply_text.split())

            if stream:
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                self.send_header("Cache-Control", "no-cache")
                self.end_headers()

                chunk = {
                    "id": completion_id,
                    "object": "chat.completion.chunk",
                    "created": created,
                    "model": model,
                    "choices": [
                        {
                            "index": 0,
                            "delta": {"role": "assistant", "content": reply_text},
                            "finish_reason": "stop",
                        }
                    ],
                }
                self.wfile.write(f"data: {json.dumps(chunk)}\n\n".encode("utf-8"))
                self.wfile.write(b"data: [DONE]\n\n")
                self.wfile.flush()
                return

            self._send_json(
                200,
                {
                    "id": completion_id,
                    "object": "chat.completion",
                    "created": created,
                    "model": model,
                    "choices": [
                        {
                            "index": 0,
                            "message": {"role": "assistant", "content": reply_text},
                            "finish_reason": "stop",
                        }
                    ],
                    "usage": {
                        "prompt_tokens": prompt_tokens,
                        "completion_tokens": completion_tokens,
                        "total_tokens": prompt_tokens + completion_tokens,
                    },
                },
            )

    server = ThreadingHTTPServer((host, port), _NexusHTTPHandler)
    return server


def serve(
    host: str = "127.0.0.1",
    port: int = 8787,
    *,
    allow_remote: bool = False,
) -> None:
    """Start the local OpenAI-compatible HTTP endpoint and block until Ctrl+C."""
    server = create_local_server(host=host, port=port, allow_remote=allow_remote)
    bound_host, bound_port = server.server_address[:2]
    print(f"NEXUS AI OpenAI-compatible endpoint listening on http://{bound_host}:{bound_port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
