"""
NEXUS AI v4.0 — Enhanced vector store with proper indexing and querying.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Provides:
- Multiple collection support with proper indexing
- Hybrid search (vector + keyword)
- Metadata filtering
- Batch operations
- Memory namespaces
"""

import logging
import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, AsyncGenerator
from contextlib import asynccontextmanager

from nexus_config.settings import get_settings, APP_ROOT

logger = logging.getLogger("nexus.vector_store")


@dataclass
class MemoryRecord:
    """A memory record with vector embedding."""
    id: str
    document: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    embedding: Optional[List[float]] = None
    collection: str = "default"
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)


@dataclass
class SearchResult:
    """Result of a vector search."""
    id: str
    document: str
    metadata: Dict[str, Any]
    score: float
    collection: str


@dataclass
class CollectionInfo:
    """Information about a collection."""
    name: str
    count: int
    metadata: Dict[str, Any]


class VectorStore:
    """
    Enhanced vector store with ChromaDB backend.
    
    Features:
    - Multiple named collections
    - Hybrid search (semantic + keyword)
    - Metadata filtering
    - Batch operations for efficiency
    - Automatic embedding generation
    - Collection statistics
    """
    
    # Default collections
    DEFAULT_COLLECTIONS = {
        "agent_memory": "Episodic memories of agent tasks",
        "user_preferences": "User preference facts",
        "synthesized_tools": "Documentation for synthesized tools",
        "conversation_history": "Conversation summaries",
        "tool_docs": "Tool documentation for retrieval",
    }
    
    def __init__(self):
        self._settings = get_settings()
        self._client = None
        self._collections: Dict[str, Any] = {}
        self._embedder = None
        self._bm25_indices: Dict[str, Any] = {}
        self._initialized = False

    def _get_bm25(self, collection: str):
        if collection not in self._bm25_indices:
            from nexus_memory.bm25_index import BM25Index

            idx = BM25Index()
            try:
                coll = self.get_collection(collection)
                existing = coll.get(include=["documents", "metadatas"])
                for doc_id, doc_text, doc_meta in zip(
                    existing.get("ids") or [],
                    existing.get("documents") or [],
                    existing.get("metadatas") or [], strict=False,
                ):
                    idx.add(doc_id, doc_text or "", doc_meta or {})
            except Exception:
                pass
            self._bm25_indices[collection] = idx
        return self._bm25_indices[collection]
    
    def warmup_async(self) -> None:
        """Warm up ChromaDB and embedder in a background daemon thread so startup is instant."""
        if self._initialized or getattr(self, "_warming_up", False):
            return
        self._warming_up = True
        import threading

        def _bg():
            try:
                self.initialize()
            except Exception as e:
                logger.debug("Background vector store warmup error: %s", e)

        threading.Thread(target=_bg, daemon=True, name="nexus-vector-warmup").start()

    def initialize(self) -> bool:
        """Initialize the vector store."""
        if self._initialized:
            return True
        
        try:
            self._get_client()
            self._get_embedder()
            self._create_default_collections()
            self._initialized = True
            logger.info("Vector store initialized with %d collections", len(self._collections))
            return True
        except Exception as e:
            logger.error("Vector store initialization failed: %s", e)
            return False
    
    def _get_client(self):
        """Get or create ChromaDB client."""
        if self._client is None:
            import chromadb
            from chromadb.config import Settings

            settings = Settings(anonymized_telemetry=False)
            try:
                self._client = chromadb.PersistentClient(
                    path=str(APP_ROOT / "db"), settings=settings
                )
                logger.info("ChromaDB persistent client created at %s", APP_ROOT / "db")
            except Exception as e:
                logger.warning("Persistent client failed, using ephemeral: %s", e)
                self._client = chromadb.EphemeralClient(settings=settings)
        return self._client
    
    def _get_embedder(self):
        """Get or create sentence transformer embedder (lazy, prefers local cache)."""
        if self._embedder is None:
            try:
                from sentence_transformers import SentenceTransformer
                cache_dir = APP_ROOT / "db" / "model_cache"
                cache_dir.mkdir(parents=True, exist_ok=True)
                try:
                    self._embedder = SentenceTransformer(
                        "all-MiniLM-L6-v2",
                        cache_folder=str(cache_dir),
                        device="cpu",
                        local_files_only=True,
                    )
                except Exception:
                    self._embedder = SentenceTransformer(
                        "all-MiniLM-L6-v2",
                        cache_folder=str(cache_dir),
                        device="cpu",
                    )
                logger.info("Sentence transformer loaded: all-MiniLM-L6-v2")
            except Exception as e:
                logger.warning("Failed to load embedder: %s", e)
                self._embedder = None
        return self._embedder
    
    def _create_default_collections(self) -> None:
        """Create default collections if they don't exist."""
        client = self._get_client()
        
        for name, description in self.DEFAULT_COLLECTIONS.items():
            if name not in self._collections:
                try:
                    self._collections[name] = client.get_collection(name)
                except Exception:
                    self._collections[name] = client.create_collection(
                        name=name,
                        metadata={"description": description, "hnsw:space": "cosine"}
                    )
                logger.debug("Collection ready: %s", name)
    
    def get_collection(self, name: str):
        """Get a collection by name, creating if needed."""
        if name not in self._collections:
            client = self._get_client()
            try:
                self._collections[name] = client.get_collection(name)
            except Exception:
                self._collections[name] = client.create_collection(
                    name=name,
                    metadata={"hnsw:space": "cosine"}
                )
        return self._collections[name]
    
    def list_collections(self) -> List[CollectionInfo]:
        """List all collections with info."""
        client = self._get_client()
        collections = []
        
        for coll in client.list_collections():
            try:
                count = coll.count()
            except Exception:
                count = 0
            collections.append(CollectionInfo(
                name=coll.name,
                count=count,
                metadata=coll.metadata or {},
            ))
        return collections
    
    def delete_collection(self, name: str) -> bool:
        """Delete a collection."""
        client = self._get_client()
        try:
            client.delete_collection(name)
            self._collections.pop(name, None)
            logger.info("Deleted collection: %s", name)
            return True
        except Exception as e:
            logger.error("Failed to delete collection %s: %s", name, e)
            return False
    
    # ── Memory Operations ─────────────────────────────────────────────────────
    
    def add_memory(
        self,
        collection: str,
        document: str,
        metadata: Optional[Dict[str, Any]] = None,
        doc_id: Optional[str] = None,
    ) -> str:
        """
        Add a memory to a collection.
        
        Args:
            collection: Collection name.
            document: Text content to embed and store.
            metadata: Optional metadata dict.
            doc_id: Optional custom ID (generated if not provided).
        
        Returns:
            The document ID.
        """
        if doc_id is None:
            doc_id = f"{collection}_{uuid.uuid4().hex[:12]}"
        
        coll = self.get_collection(collection)
        embedder = self._get_embedder()
        
        # Prepare metadata
        meta = metadata or {}
        meta.update({
            "created_at": time.time(),
            "updated_at": time.time(),
            "collection": collection,
        })
        
        try:
            if embedder:
                embedding = embedder.encode(document).tolist()
                coll.add(
                    ids=[doc_id],
                    embeddings=[embedding],
                    documents=[document],
                    metadatas=[meta],
                )
            else:
                coll.add(
                    ids=[doc_id],
                    documents=[document],
                    metadatas=[meta],
                )
            
            self._get_bm25(collection).add(doc_id, document, meta)
            logger.debug("Added memory to %s: %s", collection, doc_id)
            return doc_id
            
        except Exception as e:
            logger.error("Failed to add memory to %s: %s", collection, e)
            raise
    
    def add_memories_batch(
        self,
        collection: str,
        documents: List[str],
        metadatas: Optional[List[Dict[str, Any]]] = None,
        doc_ids: Optional[List[str]] = None,
    ) -> List[str]:
        """
        Add multiple memories in a single batch operation.
        
        Much more efficient than calling add_memory repeatedly.
        
        Args:
            collection: Collection name.
            documents: List of text documents.
            metadatas: Optional list of metadata dicts.
            doc_ids: Optional list of custom IDs.
        
        Returns:
            List of document IDs.
        """
        if not documents:
            return []
        
        coll = self.get_collection(collection)
        embedder = self._get_embedder()
        
        n = len(documents)
        if doc_ids is None:
            doc_ids = [f"{collection}_{uuid.uuid4().hex[:12]}" for _ in range(n)]
        if metadatas is None:
            metadatas = [{} for _ in range(n)]
        
        # Ensure all lists have same length
        metadatas = list(metadatas) + [{}] * (n - len(metadatas))
        metadatas = metadatas[:n]
        
        now = time.time()
        for _i, meta in enumerate(metadatas):
            meta.update({
                "created_at": now,
                "updated_at": now,
                "collection": collection,
            })
        
        try:
            if embedder:
                embeddings = embedder.encode(documents).tolist()
                coll.add(
                    ids=doc_ids,
                    embeddings=embeddings,
                    documents=documents,
                    metadatas=metadatas,
                )
            else:
                coll.add(
                    ids=doc_ids,
                    documents=documents,
                    metadatas=metadatas,
                )
            
            logger.info("Batch added %d memories to %s", n, collection)
            return doc_ids
            
        except Exception as e:
            logger.error("Failed to batch add memories to %s: %s", collection, e)
            raise
    
    def update_memory(
        self,
        collection: str,
        doc_id: str,
        document: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> bool:
        """Update an existing memory."""
        coll = self.get_collection(collection)
        embedder = self._get_embedder()
        
        try:
            # Get existing
            existing = coll.get(ids=[doc_id], include=["documents", "metadatas"])
            if not existing["ids"]:
                return False
            
            old_doc = existing["documents"][0]
            old_meta = existing["metadatas"][0]
            
            new_doc = document if document is not None else old_doc
            new_meta = {**old_meta, **(metadata or {})}
            new_meta["updated_at"] = time.time()
            
            if embedder and document is not None:
                embedding = embedder.encode(new_doc).tolist()
                coll.update(
                    ids=[doc_id],
                    embeddings=[embedding],
                    documents=[new_doc],
                    metadatas=[new_meta],
                )
            else:
                coll.update(
                    ids=[doc_id],
                    documents=[new_doc],
                    metadatas=[new_meta],
                )
            
            return True
            
        except Exception as e:
            logger.error("Failed to update memory %s: %s", doc_id, e)
            return False
    
    def delete_memory(self, collection: str, doc_id: str) -> bool:
        """Delete a memory by ID."""
        coll = self.get_collection(collection)
        try:
            coll.delete(ids=[doc_id])
            if collection in self._bm25_indices:
                self._bm25_indices[collection].remove(doc_id)
            return True
        except Exception as e:
            logger.error("Failed to delete memory %s: %s", doc_id, e)
            return False
    
    # ── Search Operations ─────────────────────────────────────────────────────
    
    def search(
        self,
        collection: str,
        query: str,
        n_results: int = 5,
        filter_metadata: Optional[Dict[str, Any]] = None,
        include_documents: bool = True,
        include_embeddings: bool = False,
    ) -> List[SearchResult]:
        """
        Search a collection by semantic similarity.
        
        Args:
            collection: Collection name.
            query: Search query text.
            n_results: Number of results to return.
            filter_metadata: Optional metadata filter (ChromaDB where clause).
            include_documents: Whether to include document text.
            include_embeddings: Whether to include embeddings.
        
        Returns:
            List of SearchResult objects.
        """
        coll = self.get_collection(collection)
        embedder = self._get_embedder()
        
        try:
            include = ["metadatas", "distances"]
            if include_documents:
                include.append("documents")
            if include_embeddings:
                include.append("embeddings")
            
            if embedder:
                query_embedding = embedder.encode(query).tolist()
                results = coll.query(
                    query_embeddings=[query_embedding],
                    n_results=n_results,
                    where=filter_metadata,
                    include=include,
                )
            else:
                results = coll.query(
                    query_texts=[query],
                    n_results=n_results,
                    where=filter_metadata,
                    include=include,
                )
            
            return self._parse_results(results, collection)
            
        except Exception as e:
            logger.error("Search failed in %s: %s", collection, e)
            return []
    
    def hybrid_search(
        self,
        collection: str,
        query: str,
        n_results: int = 5,
        filter_metadata: Optional[Dict[str, Any]] = None,
        keyword_weight: float = 0.3,
    ) -> List[SearchResult]:
        """
        Hybrid search combining semantic and keyword matching.
        
        Args:
            collection: Collection name.
            query: Search query.
            n_results: Number of results.
            filter_metadata: Optional metadata filter.
            keyword_weight: Weight for keyword score (0-1).
        
        Returns:
            Combined and reranked results.
        """
        # Semantic search + BM25 keyword fusion
        semantic_results = self.search(collection, query, n_results * 2, filter_metadata)
        bm25_hits = self._get_bm25(collection).search(query, limit=n_results * 2)
        if not bm25_hits:
            return semantic_results[:n_results]

        from nexus_memory.bm25_index import hybrid_merge

        by_id: Dict[str, SearchResult] = {r.id: r for r in semantic_results}
        for hit in bm25_hits:
            hid = str(hit["id"])
            if hid not in by_id:
                by_id[hid] = SearchResult(
                    id=hid,
                    document=hit.get("text", ""),
                    metadata=hit.get("meta") or {},
                    score=float(hit.get("score", 0.0)),
                    collection=collection,
                )

        fused = hybrid_merge(
            [r.id for r in semantic_results],
            bm25_hits,
            keyword_weight=keyword_weight,
        )
        out: List[SearchResult] = []
        for doc_id, rrf_score in fused[:n_results]:
            rec = by_id[doc_id]
            out.append(
                SearchResult(
                    id=rec.id,
                    document=rec.document,
                    metadata=rec.metadata,
                    score=round(rrf_score, 6),
                    collection=rec.collection,
                )
            )
        return out
    
    def get_memory(self, collection: str, doc_id: str) -> Optional[MemoryRecord]:
        """Get a single memory by ID."""
        coll = self.get_collection(collection)
        try:
            result = coll.get(
                ids=[doc_id],
                include=["documents", "metadatas", "embeddings"],
            )
            if not result["ids"]:
                return None
            
            return MemoryRecord(
                id=result["ids"][0],
                document=result["documents"][0] if result["documents"] else "",
                metadata=result["metadatas"][0] if result["metadatas"] else {},
                embedding=result["embeddings"][0] if result.get("embeddings") else None,
                collection=collection,
            )
        except Exception:
            return None
    
    def count(self, collection: str) -> int:
        """Get count of memories in a collection."""
        try:
            coll = self.get_collection(collection)
            return coll.count()
        except Exception:
            return 0
    
    # ── Internal ──────────────────────────────────────────────────────────────
    
    def _parse_results(self, results: Dict[str, Any], collection: str) -> List[SearchResult]:
        """Parse ChromaDB query results into SearchResult objects."""
        search_results = []
        
        ids = results.get("ids", [[]])[0]
        documents = results.get("documents", [[]])[0] if results.get("documents") else []
        metadatas = results.get("metadatas", [[]])[0] if results.get("metadatas") else []
        distances = results.get("distances", [[]])[0] if results.get("distances") else []
        
        for i, doc_id in enumerate(ids):
            doc = documents[i] if i < len(documents) else ""
            meta = metadatas[i] if i < len(metadatas) else {}
            dist = distances[i] if i < len(distances) else 1.0
            
            # Convert distance to similarity score (cosine: 0=identical, 2=opposite)
            score = max(0.0, 1.0 - dist / 2.0)
            
            search_results.append(SearchResult(
                id=doc_id,
                document=doc,
                metadata=meta,
                score=score,
                collection=collection,
            ))
        
        return search_results
    
    def heartbeat(self) -> bool:
        """Check if vector store is healthy."""
        try:
            self._get_client()
            return True
        except Exception:
            return False
    
    # ── Context Manager ───────────────────────────────────────────────────────
    
    @asynccontextmanager
    async def lifespan(self) -> AsyncGenerator["VectorStore", None]:
        """Context manager for vector store lifecycle."""
        try:
            self.initialize()
            yield self
        finally:
            pass  # ChromaDB handles cleanup


# Global instance
_vector_store: Optional[VectorStore] = None


def get_vector_store() -> VectorStore:
    """Get the global vector store instance (lazy initialization for fast startup)."""
    global _vector_store
    if _vector_store is None:
        _vector_store = VectorStore()
    return _vector_store


def reset_vector_store() -> None:
    """Reset vector store (for testing)."""
    global _vector_store
    _vector_store = None