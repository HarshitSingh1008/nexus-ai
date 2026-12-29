"""SQLite FTS5 drop-in compatibility wrapper for the former vector store."""

from __future__ import annotations

import time
import uuid
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from typing import Any, AsyncGenerator, Dict, List, Optional

from nexus_memory.memory_store import get_memory_store


@dataclass
class MemoryRecord:
    id: str
    document: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    embedding: Optional[List[float]] = None
    collection: str = "default"
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)


@dataclass
class SearchResult:
    id: str
    document: str
    metadata: Dict[str, Any]
    score: float
    collection: str


@dataclass
class CollectionInfo:
    name: str
    count: int
    metadata: Dict[str, Any]


class VectorStore:
    DEFAULT_COLLECTIONS = {
        "agent_memory": "Episodic memories",
        "user_preferences": "User preferences",
        "synthesized_tools": "Synthesized tool documentation",
        "conversation_history": "Conversation summaries",
        "tool_docs": "Tool documentation",
    }

    def __init__(self):
        self.store = get_memory_store()
        self._initialized = True

    def initialize(self) -> bool:
        self.store.count()
        self._initialized = True
        return True

    def warmup_async(self) -> None:
        self.initialize()

    def heartbeat(self) -> bool:
        try:
            return self.store.count() >= 0
        except Exception:
            return False

    def add_memory(self, collection: str, document: str, metadata: Optional[Dict[str, Any]] = None, doc_id: Optional[str] = None) -> str:
        doc_id = doc_id or f"{collection}_{uuid.uuid4().hex[:12]}"
        meta = dict(metadata or {})
        meta.setdefault("created_at", time.time())
        meta["updated_at"] = time.time()
        meta["collection"] = collection
        self.store.upsert_memory(doc_id, collection, document, meta)
        return doc_id

    def add_memories_batch(self, collection: str, documents: List[str], metadatas: Optional[List[Dict[str, Any]]] = None, doc_ids: Optional[List[str]] = None) -> List[str]:
        ids = doc_ids or [f"{collection}_{uuid.uuid4().hex[:12]}" for _ in documents]
        metas = metadatas or [{} for _ in documents]
        for i, document in enumerate(documents):
            self.add_memory(collection, document, metas[i] if i < len(metas) else {}, ids[i])
        return ids

    def store_memory(self, collection: str, text: str, metadata: Optional[Dict[str, Any]] = None, doc_id: Optional[str] = None) -> str:
        return self.add_memory(collection, text, metadata, doc_id)

    def update_memory(self, collection: str, doc_id: str, document: Optional[str] = None, metadata: Optional[Dict[str, Any]] = None) -> bool:
        existing = self.store.get_memory(doc_id)
        if not existing or existing["collection"] != collection:
            return False
        new_doc = document if document is not None else existing["document"]
        new_meta = dict(existing["metadata"])
        new_meta.update(metadata or {})
        new_meta["updated_at"] = time.time()
        self.store.upsert_memory(doc_id, collection, new_doc, new_meta)
        return True

    def delete_memory(self, collection: str, doc_id: str) -> bool:
        existing = self.store.get_memory(doc_id)
        if not existing or existing["collection"] != collection:
            return False
        return self.store.delete_memory(doc_id)

    def search(self, collection: str, query: str, n_results: int = 5, filter_metadata: Optional[Dict[str, Any]] = None, include_documents: bool = True, include_embeddings: bool = False) -> List[SearchResult]:
        rows = self.store.search(query, collection, n_results)
        out = []
        for row in rows:
            meta = row["metadata"]
            if filter_metadata and not all(meta.get(k) == v for k, v in filter_metadata.items()):
                continue
            out.append(SearchResult(row["id"], row["document"], meta, float(row["score"]), collection))
        return out

    def search_memory(self, collection: str, query: str, n_results: int = 5, filter_metadata: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        return [
            {"id": r.id, "document": r.document, "metadata": r.metadata, "score": r.score, "collection": r.collection}
            for r in self.search(collection, query, n_results, filter_metadata)
        ]

    def hybrid_search(self, collection: str, query: str, n_results: int = 5, filter_metadata: Optional[Dict[str, Any]] = None, keyword_weight: float = 0.3) -> List[SearchResult]:
        base = self.search(collection, query, max(n_results, 8), filter_metadata)
        if len(base) >= 2:
            try:
                from nexus_brain.cf_utility_client import get_cf_utility_client

                cf = get_cf_utility_client()
                if cf.is_configured():
                    ranked = cf.rerank_passages(query, [r.document for r in base], top_k=n_results)
                    if ranked:
                        reordered: List[SearchResult] = []
                        for item in ranked:
                            idx = item.get("id")
                            if isinstance(idx, int) and 0 <= idx < len(base):
                                r = base[idx]
                                reordered.append(SearchResult(r.id, r.document, r.metadata, float(item.get("score", r.score)), r.collection))
                        if reordered:
                            return reordered[:n_results]
            except Exception:
                pass
        return base[:n_results]

    def get_memory(self, collection: str, doc_id: str) -> Optional[MemoryRecord]:
        row = self.store.get_memory(doc_id)
        if not row or row["collection"] != collection:
            return None
        return MemoryRecord(id=row["id"], document=row["document"], metadata=row["metadata"], collection=collection, created_at=row["created_at"], updated_at=row["updated_at"])

    def count(self, collection: str) -> int:
        return self.store.count(collection)

    def list_collections(self) -> List[CollectionInfo]:
        existing = {c["name"]: c["count"] for c in self.store.list_collections()}
        return [CollectionInfo(name=name, count=existing.get(name, 0), metadata={"description": desc}) for name, desc in self.DEFAULT_COLLECTIONS.items()]

    def delete_collection(self, name: str) -> bool:
        from contextlib import closing
        with closing(self.store._connect()) as conn:
            conn.execute("DELETE FROM memories WHERE collection=?", (name,))
            conn.execute("DELETE FROM memories_bm25 WHERE collection=?", (name,))
        return True

    @asynccontextmanager
    async def lifespan(self) -> AsyncGenerator["VectorStore", None]:
        self.initialize()
        yield self


_vector_store: Optional[VectorStore] = None


def get_vector_store() -> VectorStore:
    global _vector_store
    if _vector_store is None:
        _vector_store = VectorStore()
    return _vector_store


def reset_vector_store() -> None:
    global _vector_store
    _vector_store = None
