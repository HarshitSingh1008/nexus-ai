# ==================================================================
# NEXUS AI v4.0 - Sliding window & tiered context compression
# Module: nexus_brain/conversation_summarizer.py
# ==================================================================
"""
Sliding window context management & progressive compression.
Provides:
  - Rule-based pre-compression (truncates oversized tool outputs, preserves JSON)
  - Tiered progressive compression (L0 full -> L1 condensed -> L2 one-line)
  - Structured multi-turn conversation summarization
"""

from functools import lru_cache
import json
import logging
from typing import List, Dict, Any, Optional

logger = logging.getLogger("nexus.summarizer")

DEFAULT_TOOL_OUTPUT_MAX = 2000


class ConversationSummarizer:
    """Manages sliding window context, pre-compression, and summarization."""

    def __init__(self, window_size: int = 10, tool_output_max: int = DEFAULT_TOOL_OUTPUT_MAX):
        """Initialize the conversation summarizer."""
        self.window_size = window_size
        self.tool_output_max = tool_output_max
        self.summary_cache: Dict[str, str] = {}
        logger.debug("ConversationSummarizer initialized")

    def precompress_tool_outputs(
        self,
        conversation: List[Dict[str, Any]],
        max_chars: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """
        Rule-based pre-compression (zero LLM calls):
        Truncates oversized tool outputs while preserving compact JSON when valid.
        """
        limit = max_chars if max_chars is not None else self.tool_output_max
        compressed: List[Dict[str, Any]] = []
        for msg in conversation:
            role = str(msg.get("role", "")).lower()
            content = str(msg.get("content", ""))
            if (role == "tool" or content.startswith("[Tool Result:")) and len(content) > limit:
                suffix = "\n[...truncated]"
                try:
                    parsed = json.loads(content)
                    compact = json.dumps(parsed, separators=(",", ":"))
                    truncated = compact[:limit] + suffix if len(compact) > limit else compact
                except (json.JSONDecodeError, TypeError):
                    truncated = content[:limit] + suffix
                compressed.append({**msg, "content": truncated})
            else:
                compressed.append(msg)
        return compressed

    def tiered_compress(
        self,
        conversation: List[Dict[str, Any]],
        threshold: float = 0.6,
    ) -> List[Dict[str, Any]]:
        """
        Progressive compression:
          - L2 (oldest): condensed single-line digest
          - L1 (middle): short per-turn bullet summary
          - L0 (newest): full verbatim messages
        """
        if not conversation:
            return []
        pre = self.precompress_tool_outputs(conversation)
        n = len(pre)
        if n <= 4:
            return pre

        threshold = max(0.1, min(0.9, threshold))
        l2_end = int(n * threshold * 0.5)
        l1_end = int(n * threshold)

        l2_msgs = pre[:l2_end]
        l1_msgs = pre[l2_end:l1_end]
        l0_msgs = pre[l1_end:]

        result: List[Dict[str, Any]] = []
        if l2_msgs:
            one_liners = "; ".join(
                f"{m.get('role', 'msg')}: {' '.join(str(m.get('content', '')).split())[:60]}"
                for m in l2_msgs
                if str(m.get("content", "")).strip()
            )
            if one_liners:
                result.append({"role": "system", "content": f"[Oldest context] {one_liners}"})

        if l1_msgs:
            bullets = "\n".join(
                f"- {m.get('role', 'msg')}: {' '.join(str(m.get('content', '')).split())[:200]}"
                for m in l1_msgs
                if str(m.get("content", "")).strip()
            )
            if bullets:
                result.append({"role": "system", "content": f"[Earlier context]\n{bullets}"})

        result.extend(l0_msgs)
        return result

    def summarize(self, conversation: List[Dict[str, Any]], max_items: int = 8) -> str:
        """
        Summarize a conversation into concise bullet points of recent turns.
        """
        if not conversation:
            return "No conversation history."

        lines = []
        recent = conversation[-max_items:]
        for msg in recent:
            role = str(msg.get("role", "user")).upper()
            content = " ".join(str(msg.get("content", "")).split())
            if not content:
                continue
            snippet = content[:140] + ("..." if len(content) > 140 else "")
            lines.append(f"- [{role}] {snippet}")

        if not lines:
            return f"Summary of {len(conversation)} messages"
        return f"Conversation summary ({len(conversation)} turns):\n" + "\n".join(lines)

    def get_window(
        self, conversation: List[Dict[str, Any]], size: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """Get the sliding window of recent messages (with tool output pre-compression)."""
        if size is None:
            size = self.window_size
        window = conversation[-size:] if len(conversation) > size else list(conversation)
        return self.precompress_tool_outputs(window)


@lru_cache(maxsize=1)
def get_conversation_summarizer() -> ConversationSummarizer:
    """Return the singleton ConversationSummarizer instance."""
    return ConversationSummarizer()
