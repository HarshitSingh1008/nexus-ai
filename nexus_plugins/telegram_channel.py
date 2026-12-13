"""
NEXUS AI v4.0 — Optional Telegram Bot Bridge
Merged from OpenUltron (`channels/telegram.py`, `server/assistant_tools.py` _telegram).

Active only when TELEGRAM_BOT_TOKEN is set. Restricts replies/commands strictly
to TELEGRAM_ALLOWED_CHAT_IDS and never logs the bot token URL.
"""

from __future__ import annotations

import logging
import os
from typing import Any, Dict, List, Optional, Set

import httpx

logger = logging.getLogger("nexus.telegram")


class TelegramBridge:
    """Lightweight synchronous Telegram Bot API adapter via httpx."""

    def __init__(
        self,
        bot_token: str = "",
        allowed_chat_ids: str = "",
    ) -> None:
        self._token = (bot_token or os.environ.get("TELEGRAM_BOT_TOKEN", "")).strip()
        raw_ids = allowed_chat_ids or os.environ.get("TELEGRAM_ALLOWED_CHAT_IDS", "")
        self._allowed: Set[str] = {c.strip() for c in raw_ids.split(",") if c.strip()}
        self._offset: int = 0

    @property
    def configured(self) -> bool:
        return bool(self._token)

    def is_chat_allowed(self, chat_id: str) -> bool:
        return not self._allowed or str(chat_id).strip() in self._allowed

    def send_message(self, chat_id: str, text: str) -> bool:
        if not self._token or not text:
            return False
        if not self.is_chat_allowed(chat_id):
            logger.warning("Refused Telegram send to unauthorized chat_id")
            return False
        try:
            url = f"https://api.telegram.org/bot{self._token}/sendMessage"
            # Split long messages cleanly under Telegram's 4096 char limit
            for start in range(0, len(text), 4000):
                chunk = text[start : start + 4000]
                r = httpx.post(url, json={"chat_id": str(chat_id), "text": chunk}, timeout=15)
                r.raise_for_status()
            return True
        except Exception as exc:
            logger.warning("Telegram send failed: %s", type(exc).__name__)
            return False

    def poll_updates(self, timeout: int = 0) -> List[Dict[str, Any]]:
        if not self._token:
            return []
        try:
            url = f"https://api.telegram.org/bot{self._token}/getUpdates"
            r = httpx.get(url, params={"offset": self._offset, "timeout": timeout}, timeout=max(10, timeout + 5))
            r.raise_for_status()
            updates = r.json().get("result") or []
            accepted: List[Dict[str, Any]] = []
            for upd in updates:
                self._offset = max(self._offset, int(upd.get("update_id", 0)) + 1)
                msg = upd.get("message") or {}
                cid = str((msg.get("chat") or {}).get("id", ""))
                txt = (msg.get("text") or "").strip()
                if cid and txt and self.is_chat_allowed(cid):
                    accepted.append({"chat_id": cid, "text": txt, "message_id": msg.get("message_id")})
            return accepted
        except Exception as exc:
            logger.warning("Telegram poll failed: %s", type(exc).__name__)
            return []
