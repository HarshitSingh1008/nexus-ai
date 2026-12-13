"""
NEXUS AI v4.0 — Pure-Python BM25 Keyword Index & Hybrid Rank Fusion
Merged from potlakai/nus-companion (companion/src/recall/bm25.js).

Provides fast keyword search over notes, memories, and documents with zero
external dependencies, plus Reciprocal Rank Fusion (RRF) with semantic ChromaDB hits.
"""

from __future__ import annotations

import math
import re
import unicodedata
from collections import Counter
from typing import Any, Dict, List, Optional, Sequence, Tuple

_STOPWORDS = frozenset(
    "a an and are as at be been but by can could did do does doing for from had has have "
    "how i if in into is it its just me my of on or our so than that the their them then "
    "there these they this to too us was we were what when where which who why will with "
    "would you your".split()
)

_ASK_STOPWORDS = frozenset(
    "about across all any ask asked chat chats claude chatgpt gpt gemini conversation "
    "conversations tell told say said know show give find look week month year today "
    "yesterday last ago working work worked thing things stuff something vault note notes "
    "file files please nus two both these those merge combine compare gap between talk "
    "talked talking remember recall search mention mentioned ever before".split()
)

_TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9'+#.-]*")


def tokenize(text: str) -> List[str]:
    norm = unicodedata.normalize("NFKD", str(text or ""))
    folded = "".join(c for c in norm if not unicodedata.combining(c)).lower()
    out: List[str] = []
    for w in _TOKEN_RE.findall(folded):
        w = re.sub(r"^[.'-]+|[.'-]+$", "", w)
        if w.endswith("'s"):
            w = w[:-2]
        if len(w) < 2 or len(w) > 40 or w in _STOPWORDS:
            continue
        if len(w) > 12 and any(ch.isdigit() for ch in w):
            continue
        if len(w) > 4 and w.endswith("s") and not w.endswith(("ss", "us", "is")):
            w = w[:-1]
        out.append(w)
    return out


def query_terms(text: str) -> List[str]:
    seen = set()
    terms: List[str] = []
    for t in tokenize(text):
        if t not in _ASK_STOPWORDS and t not in seen:
            seen.add(t)
            terms.append(t)
    return terms


class BM25Index:
    """In-memory incremental BM25 inverted index."""

    def __init__(self, k1: float = 1.2, b: float = 0.75) -> None:
        self.k1 = k1
        self.b = b
        self._docs: Dict[str, Dict[str, Any]] = {}
        self._postings: Dict[str, Dict[str, int]] = {}
        self._total_len: int = 0

    @property
    def size(self) -> int:
        return len(self._docs)

    def remove(self, doc_id: str) -> bool:
        rec = self._docs.pop(doc_id, None)
        if rec is None:
            return False
        self._total_len -= rec["len"]
        for term in rec["tf"]:
            posting = self._postings.get(term)
            if posting is not None:
                posting.pop(doc_id, None)
                if not posting:
                    del self._postings[term]
        return True

    def add(self, doc_id: str, text: str, meta: Optional[Dict[str, Any]] = None) -> None:
        self.remove(doc_id)
        tokens = tokenize(text)
        tf = Counter(tokens)
        self._docs[doc_id] = {"len": len(tokens), "tf": tf, "text": text, "meta": meta or {}}
        self._total_len += len(tokens)
        for term, count in tf.items():
            self._postings.setdefault(term, {})[doc_id] = count

    def search(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        terms = query_terms(query)
        n_docs = len(self._docs)
        if not n_docs or not terms:
            return []
        avg_len = (self._total_len / n_docs) or 1.0
        scores: Dict[str, float] = {}
        matched: Dict[str, int] = {}

        for term in terms:
            posting = self._postings.get(term)
            if not posting:
                continue
            df = len(posting)
            idf = math.log(1.0 + (n_docs - df + 0.5) / (df + 0.5))
            for doc_id, tf in posting.items():
                d_len = self._docs[doc_id]["len"]
                denom = tf + self.k1 * (1.0 - self.b + self.b * (d_len / avg_len))
                scores[doc_id] = scores.get(doc_id, 0.0) + idf * (tf * (self.k1 + 1.0)) / denom
                matched[doc_id] = matched.get(doc_id, 0) + 1

        ranked = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))[:limit]
        return [
            {
                "id": doc_id,
                "score": round(score, 6),
                "matched": matched[doc_id],
                "text": self._docs[doc_id]["text"],
                "meta": self._docs[doc_id]["meta"],
            }
            for doc_id, score in ranked
        ]

    def clear(self) -> None:
        self._docs.clear()
        self._postings.clear()
        self._total_len = 0


def hybrid_merge(
    semantic_ids: Sequence[str],
    bm25_hits: Sequence[Dict[str, Any]],
    keyword_weight: float = 0.35,
    rrf_k: int = 60,
) -> List[Tuple[str, float]]:
    """Reciprocal Rank Fusion combining semantic rank list and BM25 hits."""
    kw = max(0.0, min(1.0, float(keyword_weight)))
    sw = 1.0 - kw
    fused: Dict[str, float] = {}
    for rank, doc_id in enumerate(semantic_ids):
        fused[doc_id] = fused.get(doc_id, 0.0) + sw * (1.0 / (rrf_k + rank + 1))
    for rank, hit in enumerate(bm25_hits):
        doc_id = str(hit["id"])
        fused[doc_id] = fused.get(doc_id, 0.0) + kw * (1.0 / (rrf_k + rank + 1))
    return sorted(fused.items(), key=lambda kv: -kv[1])
