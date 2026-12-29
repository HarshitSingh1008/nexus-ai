"""Lightweight Cloudflare Workers AI utility client (bge-m3, reranker, whisper)."""

from __future__ import annotations

import base64
import logging
import os
from typing import Any, Dict, List, Optional

import httpx

from nexus_config.model_registry import ModelRegistry, get_model_registry

logger = logging.getLogger("nexus.cf_utility")


class CloudflareUtilityClient:
    """Calls Cloudflare Workers AI REST endpoints cleanly with graceful offline/unconfigured fallback."""

    def __init__(self, registry: Optional[ModelRegistry] = None, timeout_s: float = 12.0) -> None:
        self._registry = registry or get_model_registry()
        self._timeout_s = float(timeout_s)

    def _account_id(self) -> str:
        return os.environ.get("CLOUDFLARE_ACCOUNT_ID", "").strip()

    def _api_token(self) -> str:
        return os.environ.get("CLOUDFLARE_API_TOKEN", "").strip() or os.environ.get("CLOUDFLARE_API_KEY", "").strip()

    def is_configured(self) -> bool:
        return bool(self._account_id() and self._api_token())

    def endpoint_for(self, role: str) -> str:
        base = self._registry.get_base_url("cloudflare", "https://api.cloudflare.com/client/v4")
        model = self._registry.get_model("cloudflare", role)
        return f"{base}/accounts/{self._account_id()}/ai/run/{model}"

    def _post_json(self, role: str, payload: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        if not self.is_configured():
            return None
        headers = {"Authorization": f"Bearer {self._api_token()}", "Content-Type": "application/json"}
        try:
            with httpx.Client(timeout=self._timeout_s) as client:
                resp = client.post(self.endpoint_for(role), headers=headers, json=payload)
                resp.raise_for_status()
                return resp.json()
        except Exception as exc:
            logger.debug("Cloudflare %s call skipped (%s)", role, type(exc).__name__)
            return None

    def embed_texts(self, texts: List[str]) -> Optional[List[List[float]]]:
        """Generate dense vectors via @cf/baai/bge-m3; returns None if unconfigured/offline."""
        clean = [str(t or "") for t in texts if str(t or "").strip()]
        if not clean:
            return None
        data = self._post_json("embeddings", {"text": clean})
        if not isinstance(data, dict):
            return None
        res = data.get("result") or {}
        vectors = res.get("data") if isinstance(res, dict) else None
        if isinstance(vectors, list) and vectors and isinstance(vectors[0], list):
            return vectors
        return None

    def rerank_passages(self, query: str, passages: List[str], top_k: int = 5) -> Optional[List[Dict[str, Any]]]:
        """Rerank candidate passages via @cf/baai/bge-reranker-base; returns None on fallback."""
        if not query.strip() or not passages:
            return None
        contexts = [{"text": str(p)} for p in passages]
        data = self._post_json("reranker", {"query": query, "contexts": contexts, "top_k": int(top_k)})
        if not isinstance(data, dict):
            return None
        res = data.get("result") or {}
        ranked = res.get("response") if isinstance(res, dict) else None
        if isinstance(ranked, list):
            return ranked[:top_k]
        return None

    def transcribe_audio_bytes(self, wav_bytes: bytes) -> Optional[str]:
        """Emergency STT backup via @cf/openai/whisper."""
        if not wav_bytes or not self.is_configured():
            return None
        b64 = base64.b64encode(wav_bytes).decode("ascii")
        data = self._post_json("stt", {"audio": b64})
        if not isinstance(data, dict):
            return None
        res = data.get("result") or {}
        txt = res.get("text") if isinstance(res, dict) else None
        return str(txt).strip() if txt else None


_cf_client: Optional[CloudflareUtilityClient] = None


def get_cf_utility_client() -> CloudflareUtilityClient:
    global _cf_client
    if _cf_client is None:
        _cf_client = CloudflareUtilityClient()
    return _cf_client
