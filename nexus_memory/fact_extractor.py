"""
NEXUS AI v4.0 — Defensive Durable Fact Extractor
Merged from OpenUltron (`memory/extractor.py`).

Extracts durable, long-term user facts/preferences from a conversation turn,
gracefully parsing JSON arrays or bulleted output, and refuses secrets/credentials
before persisting anything to long-term memory.
"""

from __future__ import annotations

import asyncio
import json
import logging
import re
from typing import Any, List, Optional

logger = logging.getLogger("nexus.fact_extractor")

_DEFAULT_SYSTEM_PROMPT = (
    "You extract durable, long-term facts about the user from a single conversation exchange. "
    "A good fact is stable over time and useful in future conversations: preferences, identity, "
    "goals, ongoing projects, constraints, or relationships. Ignore one-off tasks, small talk, "
    "and passwords/secrets.\n\n"
    "Respond with ONLY a JSON array of short fact strings (each under 200 characters). "
    "If nothing worth remembering, respond with []."
)


class FactExtractor:
    """Extract memory-worthy durable facts from a conversation exchange. Never raises."""

    def __init__(
        self,
        llm_client: Any = None,
        *,
        max_facts_per_turn: int = 10,
        max_fact_chars: int = 200,
        system_prompt: Optional[str] = None,
    ) -> None:
        self._llm = llm_client
        self._max_facts_per_turn = max_facts_per_turn
        self._max_fact_chars = max_fact_chars
        self._system_prompt = system_prompt or _DEFAULT_SYSTEM_PROMPT

    def extract(self, user_text: str, assistant_text: str = "") -> List[str]:
        """Synchronously extract durable facts (best-effort, never raises)."""
        user_text = (user_text or "").strip()
        if not user_text:
            return []

        exchange = f"User: {user_text}"
        if assistant_text and assistant_text.strip():
            exchange += f"\nAssistant: {assistant_text.strip()}"

        messages = [
            {"role": "system", "content": self._system_prompt},
            {"role": "user", "content": exchange},
        ]

        try:
            client = self._llm
            if client is None:
                from nexus_brain.llm_router import get_llm_router

                client = get_llm_router()

            if hasattr(client, "generate") and asyncio.iscoroutinefunction(client.generate):
                try:
                    asyncio.get_running_loop()
                    return []  # Caller should use extract_async inside active event loop
                except RuntimeError:
                    resp = asyncio.run(
                        client.generate(messages=messages, role="voice", temperature=0.0, max_tokens=512)
                    )
            elif hasattr(client, "generate"):
                resp = client.generate(messages=messages, temperature=0.0, max_tokens=512)
            else:
                return []

            content = resp.get("content", "") if isinstance(resp, dict) else str(getattr(resp, "content", resp) or "")
            return self._parse(content)
        except Exception:
            logger.debug("Fact extraction skipped", exc_info=True)
            return []

    async def extract_async(self, user_text: str, assistant_text: str = "") -> List[str]:
        """Async version of extract() safe to call from orchestrator background tasks."""
        user_text = (user_text or "").strip()
        if not user_text:
            return []
        norm = re.sub(r"^(?:(?:hey|ok|okay|hi|hello)\s+)?(?:nexus|jarvis|ultron)[\s,!.:;?]*", "", user_text, flags=re.IGNORECASE).strip().lower()
        if norm in ("", "hi", "hello", "hey", "how are you", "how are you?", "what's up", "whats up", "thanks", "thank you", "bye", "goodbye"):
            return []

        exchange = f"User: {user_text}"
        if assistant_text and assistant_text.strip():
            exchange += f"\nAssistant: {assistant_text.strip()}"

        messages = [
            {"role": "system", "content": self._system_prompt},
            {"role": "user", "content": exchange},
        ]
        try:
            client = self._llm
            if client is None:
                from nexus_brain.llm_router import get_llm_router

                client = get_llm_router()
            resp = await client.generate(messages=messages, role="voice", temperature=0.0, max_tokens=512)
            content = resp.get("content", "") if isinstance(resp, dict) else str(getattr(resp, "content", resp) or "")
            return self._parse(content)
        except Exception:
            logger.debug("Async fact extraction skipped", exc_info=True)
            return []

    def _parse(self, content: str) -> List[str]:
        if not content or not content.strip():
            return []
        raw = self._coerce_to_list(content)
        facts: List[str] = []
        seen = set()
        for item in raw:
            fact = self._clean_fact(item)
            if not fact:
                continue
            low = fact.lower()
            if low in seen:
                continue
            seen.add(low)
            facts.append(fact)
            if len(facts) >= self._max_facts_per_turn:
                break
        return facts

    @staticmethod
    def _coerce_to_list(content: str) -> List[str]:
        match = re.search(r"\[.*\]", content, re.DOTALL)
        if match:
            try:
                parsed = json.loads(match.group(0))
                if isinstance(parsed, list):
                    return [str(x) for x in parsed]
            except (json.JSONDecodeError, ValueError):
                pass
        items: List[str] = []
        for line in content.splitlines():
            line = line.strip()
            if not line:
                continue
            line = re.sub(r"^\s*(?:[-*•]|\d+[.)])\s*", "", line)
            if line:
                items.append(line)
        return items

    def _clean_fact(self, item: str) -> str:
        from nexus_tools.security_guard import looks_secret

        fact = str(item).strip().strip("\"'").strip()
        if not fact or fact.lower() in ("[]", "none", "n/a", "null"):
            return ""
        if looks_secret(fact):
            return ""
        if len(fact) > self._max_fact_chars:
            fact = fact[: self._max_fact_chars].rstrip()
        return fact
