"""NEXUS AI v4.0 — LLM provider transports (Groq, Ollama, llama.cpp, extra cloud httpx)."""

from __future__ import annotations

import asyncio
import json
import logging
import os
import time
from pathlib import Path
from typing import Any, AsyncIterator, Dict, List, Optional

from nexus_config.settings import APP_ROOT

logger = logging.getLogger("nexus.llm_router")


class LLMProvidersMixin:
    """Provider client management, payload sanitization, and transport calls."""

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
            "OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY",
            "OPENROUTER_API_KEY", "NVIDIA_API_KEY", "GROQ_API_KEY", "ZAI_API_KEY",
            "CLOUDFLARE_API_TOKEN", "CLOUDFLARE_ACCOUNT_ID", "MISTRAL_API_KEY",
            "SAMBANOVA_API_KEY", "COHERE_API_KEY", "OLLAMA_BASE_URL",
            "MINIMAX_API_KEY", "OMNIROUTE_URL", "OMNIROUTE_MODELS",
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

    def _check_and_prepare_cloud_payload(
        self,
        provider: str,
        messages: List[Dict[str, Any]],
        *,
        base_url: str = "",
    ) -> List[Dict[str, Any]]:
        """Enforce secret/OTP/card scrubbing and the Vision Privacy Gate."""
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
    ):
        """Direct lightweight httpx cloud call."""
        import httpx
        from nexus_brain.llm_router import LLMResponse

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
    ):
        """Try configured secondary cloud providers."""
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

    async def _call_llamacpp(
        self,
        messages: List[Dict[str, Any]],
        temperature: float,
        max_tokens: int,
    ):
        """Call a local llama.cpp OpenAI-compatible server on localhost."""
        import httpx
        from nexus_brain.llm_router import LLMResponse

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
    ):
        from nexus_brain.llm_router import LLMResponse

        logger.info("OLLAMA call starting (model=%s, %d msgs)", model, len(messages))
        call_start = time.perf_counter()
        client = await self._get_ollama_client()

        ollama_messages = []
        for m in messages:
            entry: Dict[str, Any] = {"role": m["role"], "content": m.get("content", "")}
            if m.get("images"):
                entry["images"] = list(m["images"])
            ollama_messages.append(entry)

        options: Dict[str, Any] = {"temperature": temperature, "num_predict": max_tokens}
        if response_format and response_format.get("type") == "json_object":
            options["format"] = "json"

        response = await client.chat(
            model=model, messages=ollama_messages, options=options, stream=False,
        )
        duration = (time.perf_counter() - call_start) * 1000
        raw_content = response.get("message", {}).get("content", "")
        import re as _re
        content = _re.sub(r"<think>[\s\S]*?(?:</think>|$)", "", raw_content).strip() or raw_content

        input_chars = sum(len(str(m.get("content", ""))) for m in messages)
        input_tokens = max(1, input_chars // 4)
        output_tokens = max(1, len(content) // 4)
        logger.info("OLLAMA call completed in %.0fms (est. %d+%d tokens) [%s]", duration, input_tokens, output_tokens, model)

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
        ollama_messages = [{"role": m["role"], "content": m["content"]} for m in messages]
        options = {"temperature": temperature, "num_predict": max_tokens}
        stream = await client.chat(model=model, messages=ollama_messages, options=options, stream=True)
        token_count = 0
        async for chunk in stream:
            if chunk.get("message", {}).get("content"):
                token_count += 1
                yield chunk["message"]["content"]
        logger.info("OLLAMA stream completed (%d chunks) [%s]", token_count, model)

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
        return min(requested, self._GROQ_MAX_TOKENS.get(model, 8192))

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
                            return json.dumps(json.loads(text[start_idx : i + 1]))
        raise ValueError("Could not extract valid JSON from unconstrained fallback response")

    async def _call_groq(
        self, model: str, messages: List[Dict[str, str]],
        temperature: float, max_tokens: int,
        response_format: Optional[Dict[str, str]] = None,
    ):
        from nexus_brain.llm_router import LLMResponse

        logger.info("GROQ call starting (model=%s, %d msgs)", model, len(messages))
        call_start = time.perf_counter()
        client = await self._get_groq_client()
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
                if "tool_use_failed" in err_str and "failed_generation" in err_str:
                    import re as _re
                    fg_m = _re.search(r"'failed_generation':\s*('.*?')\s*\}", err_str, _re.DOTALL)
                    if fg_m:
                        try:
                            import ast as _ast
                            obj = json.loads(_ast.literal_eval(fg_m.group(1)))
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
                if ("json_validate_failed" in err_str or "400" in err_str) and "response_format" in kwargs:
                    kwargs.pop("response_format", None)
                    no_json_models.add(model)
                    stripped_json_mode = True
                    continue
                if "tokens per day" in err_str.lower() or "tpd" in err_str.lower():
                    raise
                if ("429" in err_str or "rate_limit" in err_str) and attempt < 2:
                    await asyncio.sleep(0.8 * (attempt + 1))
                    continue
                raise

        choice = response.choices[0]
        usage = response.usage
        duration = (time.perf_counter() - call_start) * 1000
        content = choice.message.content or ""
        if not content and hasattr(choice.message, "reasoning") and choice.message.reasoning:
            content = choice.message.reasoning
        if stripped_json_mode and content:
            content = self._extract_json_from_text(content)

        logger.info("GROQ call completed in %.0fms (%d+%d tokens) [%s]", duration, usage.prompt_tokens if usage else 0, usage.completion_tokens if usage else 0, model)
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
        safe_max_tokens = self._get_groq_max_tokens(model, max_tokens)
        if safe_max_tokens != max_tokens:
            logger.info("Capping max_tokens for %s: %d -> %d", model, max_tokens, safe_max_tokens)
        stream = await client.chat.completions.create(
            model=model, messages=messages, temperature=temperature, max_tokens=safe_max_tokens, stream=True,
        )
        token_count = 0
        async for chunk in stream:
            if chunk.choices:
                delta = chunk.choices[0].delta
                if delta and delta.content:
                    token_count += 1
                    yield delta.content
        logger.info("GROQ stream completed (%d chunks) [%s]", token_count, model)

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
        """Resolve primary model honoring nexus.toml `routing_policy` and `fallback_order`."""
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
        """Return models in priority order honoring nexus.toml `routing_policy` & `fallback_order`."""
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
                "active_model": cloud_model, "active_provider": "groq",
                "local_model": local_model, "cloud_model": cloud_model,
                "online": True, "ollama_reachable": False, "groq_configured": True,
            }
        ollama_ok = self._is_ollama_reachable_fast()
        return {
            "active_model": local_model, "active_provider": "ollama",
            "local_model": local_model, "cloud_model": cloud_model,
            "online": False, "ollama_reachable": ollama_ok, "groq_configured": groq_ok,
        }

    def _is_groq_model(self, model: str) -> bool:
        groq_models = {
            self._settings.PLANNER_MODEL, self._settings.AUTOMATION_MODEL, self._settings.VOICE_MODEL,
            "openai/gpt-oss-120b", "openai/gpt-oss-20b", "llama-3.1-8b-instant", "llama-3.3-70b-versatile",
        }
        return model in groq_models or model.startswith(("qwen/", "openai/", "llama-", "mixtral-", "gemma2-"))

    def _get_lane_local_models(self, role: str) -> List[str]:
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
