"""
NEXUS AI — Dynamic Top-K Tool Retriever (Hybrid BM25 + Semantic RRF).

Prevents injecting every registered tool schema into each LLM call. Uses
`nexus_memory.bm25_index.BM25Index` + `hybrid_merge` RRF + `TokenCounter`
budgets to select only the top-K most relevant specialized tools plus a
small core always-on set.
"""

from __future__ import annotations

from dataclasses import dataclass
import inspect
import logging
import math
import re
from typing import TYPE_CHECKING, Dict, List, Sequence, Tuple

from nexus_brain.token_counter import get_token_counter
from nexus_memory.bm25_index import BM25Index, hybrid_merge, tokenize

if TYPE_CHECKING:
    from nexus_tools.registry import ToolRegistry

logger = logging.getLogger("nexus.tool_retriever")

# Minimal always-on core tools included alongside query-retrieved Top-K tools
DEFAULT_CORE_TOOLS: Tuple[str, ...] = (
    "file_manager",
    "run_system_command",
    "open_application",
)

# Domain synonym hints improving small-query recall across canonical tools.
_TOOL_SYNONYMS: Dict[str, str] = {
    "run_system_command": "shell powershell cmd bash terminal execute command disk network script ipconfig git status commit branch process pid kill task",
    "file_manager": "file folder directory read write copy move delete list rename path disk save patch apply_patch diff unified",
    "web_search": "search web google news latest lookup internet query current headline price",
    "get_weather": "weather forecast temperature rain wind humidity storm climate celsius fahrenheit",
    "web_fetch": "fetch url webpage scrape html article download website link content",
    "browser_ghost": "browser webpage site chrome click button fill form login playwright automate web tab",
    "desktop_automation": "click mouse type text hotkey shortcut press key coordinates gui input desktop",
    "python_interpreter": "python math calculate compute script code evaluate formula plot statistics json",
    "document_builder": "document word docx pdf report powerpoint pptx slides deck build file",
    "pdf_reader": "pdf read extract pages contract invoice resume document text",
    "window_manager": "window snap left right minimize maximize switch focus foreground resize close",
    "clipboard_manager": "clipboard copy paste copied text buffer history",
    "local_vector_db": "vector semantic memory remember recall notes embed database search local",
    "system_monitor": "cpu ram memory battery uptime gpu system health monitor specs disk usage",
    "code_editor_control": "vscode ide editor workspace open file line cursor",
    "email_client": "email mail gmail inbox unread send compose draft reply subject recipient",
    "workflow_macro": "workflow macro nexflow automation replay record saved steps",
    "image_processor": "image photo resize crop rotate blur watermark compress convert png jpg",
    "data_analyzer": "csv dataframe excel dataset statistics correlation column aggregate chart analyze",
    "process_manager": "process pid kill stop task running background executable",
    "notification_sender": "notification toast popup alert banner desktop message",
    "calendar_manager": "calendar event meeting agenda schedule appointment today upcoming invite",
    "git_operations": "git commit branch status diff log repo checkout merge push pull",
    "open_application": "open launch start app application program notepad calculator spotify chrome",
    "web_manager": "bookmark favorite website shortcut url open portal",
    "scheduler": "schedule remind reminder timer alarm cron recurring later minutes",
    "mcp_bridge": "mcp model context protocol external server tool bridge",
    "http_request": "http api rest curl get post put endpoint json webhook header",
    "apply_patch": "patch diff unified edit replace lines fix code file",
    "db_query": "sqlite sql database query select table schema rows columns",
    "skill_manager": "skill skills SKILL.md list load save instructions playbook",
    "screen_probe": "see screen ocr visible text active window ui controls find text screenshot",
    "walkthrough": "walkthrough tutorial steps guide record replay app ui",
    "focus_guard": "focus pomodoro distraction block site unblock timer concentrate",
    "chief_of_staff": "brief morning capture vault todo task deadline notes priority",
    "capability_synthesizer": "synthesize build create missing tool capability plugin",
    "think": "think plan reason reflect analyze complex step",
    "knowledge_memory": "knowledge graph entity relation connect project person graph recall",
    "device_control": "volume mute unmute brightness dark mode light mode screenshot lock screen media",
    "approval_guard": "approval approve deny permission pending guard confirmation",
    "security_recon": "security recon vulnerability port scan scope domain header check",
    "web_tools": "search web news latest fetch url webpage extract http api request weather forecast temperature browser playwright site",
    "personal_ops": "email inbox draft calendar event meeting scheduler reminder deadline brief todo focus pomodoro approval",
    "device_control": "volume mute brightness lock system monitor cpu ram memory battery startup media",
    "knowledge_memory": "facts USER.md profile knowledge graph vector recall clipboard remember notes entity relation",
    "python_interpreter": "python math calculate compute script code evaluate formula plot statistics json pdf document image csv excel powerpoint",
}


@dataclass(slots=True)
class ToolRetrievalResult:
    """Result of dynamic Top-K tool selection."""

    query: str
    selected_tools: List[str]
    retrieved_tools: List[str]
    core_tools: List[str]
    prompt_text: str
    full_prompt_tokens: int
    retrieved_prompt_tokens: int
    token_reduction_pct: float


class ToolRetriever:
    """
    Hybrid BM25 + semantic similarity RRF retriever over registered tools,
    enforcing compact `TokenCounter` budgets.
    """

    def __init__(self, registry: "ToolRegistry") -> None:
        self._registry = registry
        self._bm25 = BM25Index(k1=1.2, b=0.65)
        self._tool_docs: Dict[str, str] = {}
        self._tool_tokens: Dict[str, Dict[str, float]] = {}
        self._indexed_names: Tuple[str, ...] = ()
        self.refresh()

    def refresh(self) -> None:
        """Rebuild the in-memory BM25 and lexical-vector indices from registry."""
        list_tools = getattr(self._registry, "list_llm_tool_names", self._registry.list_tools)
        tool_names = tuple(list_tools())
        if tool_names == self._indexed_names and self._tool_docs:
            return

        self._bm25.clear()
        self._tool_docs.clear()
        self._tool_tokens.clear()

        for name in tool_names:
            meta = self._registry.get_metadata(name)
            func = self._registry.get_tool(name)
            desc = meta.description if meta else ((getattr(func, "__doc__", None) or "").strip().split("\n")[0])
            params: List[str] = []
            if func is not None:
                try:
                    sig = inspect.signature(getattr(func, "func", func))
                    params = [
                        pname
                        for pname in sig.parameters
                        if pname not in ("kwargs", "args", "self")
                    ]
                except (ValueError, TypeError):
                    params = []
            synonyms = _TOOL_SYNONYMS.get(name, "")
            spaced_name = name.replace("_", " ")
            doc = f"{name} {spaced_name} {desc} {' '.join(params)} {synonyms}".strip()
            self._tool_docs[name] = doc
            self._bm25.add(name, doc, {"name": name})

            tf: Dict[str, float] = {}
            for tok in tokenize(doc):
                tf[tok] = tf.get(tok, 0.0) + 1.0
            norm = math.sqrt(sum(v * v for v in tf.values())) or 1.0
            self._tool_tokens[name] = {k: v / norm for k, v in tf.items()}

        self._indexed_names = tool_names

    def _semantic_rank(self, query: str, limit: int = 12) -> List[str]:
        """Compute lightweight TF cosine similarity (optionally boosted by VectorStore tool_docs)."""
        q_toks = tokenize(query)
        q_tf: Dict[str, float] = {}
        for tok in q_toks:
            q_tf[tok] = q_tf.get(tok, 0.0) + 1.0
        q_norm = math.sqrt(sum(v * v for v in q_tf.values())) or 1.0
        q_vec = {k: v / q_norm for k, v in q_tf.items()}

        scores: Dict[str, float] = {}
        for name, t_vec in self._tool_tokens.items():
            dot = sum(weight * t_vec.get(tok, 0.0) for tok, weight in q_vec.items())
            if name.replace("_", " ") in query.lower():
                dot += 0.5
            if dot > 0:
                scores[name] = dot

        # Optional vector store boost when already warm (non-blocking)
        try:
            from nexus_memory.vector_store import get_vector_store

            vs = get_vector_store()
            if "tool_docs" in getattr(vs, "_collections", {}):
                hits = vs.search("tool_docs", query, limit=limit)
                for rank, hit in enumerate(hits):
                    tid = str(getattr(hit, "id", ""))
                    if tid in self._tool_tokens:
                        scores[tid] = scores.get(tid, 0.0) + (1.0 / (rank + 2))
        except Exception:
            pass

        ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
        return [name for name, _ in ranked[:limit]]

    def format_tool_line(self, name: str) -> str:
        """Render a compact single-line schema description for a tool."""
        meta = self._registry.get_metadata(name)
        func = self._registry.get_tool(name)
        if func is None:
            return ""
        if meta:
            desc = meta.description
        else:
            doc = (getattr(func, "__doc__", None) or "No description").strip()
            desc = doc.split("\n")[0][:200]
        param_sig = ""
        schema = self._registry.get_tool_schema(name)
        properties = schema.get("properties") if isinstance(schema, dict) else None
        if isinstance(properties, dict) and properties:
            parts = list(properties)
            param_sig = f"({', '.join(parts[:6])})"
        else:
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
        return f"  • {name}{param_sig}: {desc}"

    def retrieve(
        self,
        query: str,
        *,
        top_k: int = 6,
        include_core: bool = True,
        core_tools: Sequence[str] = DEFAULT_CORE_TOOLS,
        max_tokens: int = 1600,
        rrf_k: int = 60,
    ) -> ToolRetrievalResult:
        """
        Retrieve the top-K relevant tool schemas for *query* using hybrid RRF,
        bounded by *max_tokens* via `TokenCounter`.
        """
        self.refresh()
        counter = get_token_counter()
        all_names = list(self._indexed_names)

        full_lines = [line for name in all_names if (line := self.format_tool_line(name))]
        full_text = "\n".join(full_lines)
        full_tokens = counter.count_tokens(full_text)

        k = max(1, min(int(top_k), len(all_names) or 1))
        bm25_hits = self._bm25.search(query, limit=max(k * 2, 12))
        sem_ids = self._semantic_rank(query, limit=max(k * 2, 12))
        merged = hybrid_merge(sem_ids, bm25_hits, keyword_weight=0.45, rrf_k=rrf_k)

        retrieved: List[str] = []
        for tid, _score in merged:
            if tid in self._tool_docs and tid not in retrieved:
                retrieved.append(tid)
                if len(retrieved) >= k:
                    break

        # Deterministic backfill if sparse query produced < k hits
        if len(retrieved) < k:
            q_low = (query or "").lower()
            for name in all_names:
                if name not in retrieved and any(tok in name for tok in re.findall(r"[a-z]+", q_low)):
                    retrieved.append(name)
                    if len(retrieved) >= k:
                        break

        active_core: List[str] = []
        if include_core:
            for c_name in core_tools:
                if c_name in self._tool_docs and c_name not in retrieved:
                    active_core.append(c_name)

        # Assemble respecting TokenCounter budget (keep highest-ranked retrieved tools first)
        ordered = retrieved + active_core
        selected: List[str] = []
        lines: List[str] = []
        used_tokens = 0
        for name in ordered:
            line = self.format_tool_line(name)
            if not line:
                continue
            line_tokens = counter.count_tokens(line + "\n")
            if selected and (used_tokens + line_tokens) > max_tokens:
                continue
            selected.append(name)
            lines.append(line)
            used_tokens += line_tokens

        prompt_text = "\n".join(lines)
        ret_tokens = counter.count_tokens(prompt_text)
        reduction = (
            round(max(0.0, (1.0 - (ret_tokens / full_tokens)) * 100.0), 1)
            if full_tokens > 0
            else 0.0
        )
        return ToolRetrievalResult(
            query=query,
            selected_tools=selected,
            retrieved_tools=retrieved,
            core_tools=active_core,
            prompt_text=prompt_text,
            full_prompt_tokens=full_tokens,
            retrieved_prompt_tokens=ret_tokens,
            token_reduction_pct=reduction,
        )
