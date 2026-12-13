"""
NEXUS AI — Locked Single-User Telegram Voice & Chat Bridge
Merged & hardened from OpenUltron.

Security & Privacy:
- Fails CLOSED when no `allowed_user_id` / `allowed_chat_ids` is configured.
- Validates BOTH `from.id` (user ID) and `chat.id` on every update.
- Never logs the Telegram bot token URL.
- Routes voice notes & text through the exact same privacy redaction and
  `ApprovalStore` gates as the desktop HUD, replying with text + optional voice.
"""

from __future__ import annotations

import asyncio
import inspect
import logging
import os
from typing import Any, Callable, Dict, List, Optional, Set

import httpx

logger = logging.getLogger("nexus.telegram")


def _parse_id_set(raw: Optional[str]) -> Set[str]:
    if not raw:
        return set()
    return {item.strip() for item in str(raw).split(",") if item.strip()}


class TelegramBridge:
    """Hardened Telegram Bot API adapter supporting text and voice-note loops."""

    def __init__(
        self,
        bot_token: str = "",
        allowed_user_id: Optional[str] = None,
        allowed_chat_ids: str = "",
        *,
        message_handler: Optional[Callable[[str], Any]] = None,
        stt_fn: Optional[Callable[[bytes, str], str]] = None,
        tts_bytes_fn: Optional[Callable[[str], tuple[bytes, str]]] = None,
    ) -> None:
        self._token = (bot_token or os.environ.get("TELEGRAM_BOT_TOKEN", "")).strip()
        single_uid = (
            allowed_user_id
            if allowed_user_id is not None
            else os.environ.get("TELEGRAM_ALLOWED_USER_ID", "")
        )
        raw_chats = allowed_chat_ids or os.environ.get("TELEGRAM_ALLOWED_CHAT_IDS", "")

        self._allowed_user_ids: Set[str] = _parse_id_set(single_uid)
        self._allowed: Set[str] = _parse_id_set(raw_chats) | self._allowed_user_ids
        self._offset: int = 0
        self._message_handler = message_handler
        self._stt_fn = stt_fn
        self._tts_bytes_fn = tts_bytes_fn

    @property
    def configured(self) -> bool:
        return bool(self._token)

    def is_user_allowed(self, user_id: str) -> bool:
        """Fail closed unless *user_id* explicitly matches configured allowlist."""
        uid = str(user_id or "").strip()
        if not uid:
            return False
        if self._allowed_user_ids:
            return uid in self._allowed_user_ids
        if self._allowed:
            return uid in self._allowed
        return False

    def is_chat_allowed(self, chat_id: str) -> bool:
        """Fail closed unless *chat_id* is explicitly present in configured allowlist."""
        cid = str(chat_id or "").strip()
        if not cid or not self._allowed:
            return False
        return cid in self._allowed

    def is_authorized(self, *, chat_id: str = "", user_id: str = "") -> bool:
        """Verify sender identity strictly (rejects unknown/empty/unmatched IDs)."""
        if user_id and not self.is_user_allowed(user_id):
            return False
        if chat_id and not self.is_chat_allowed(chat_id):
            return False
        return bool(user_id or chat_id)

    def send_message(self, chat_id: str, text: str) -> bool:
        if not self._token or not text:
            return False
        if not self.is_chat_allowed(chat_id):
            logger.warning("Refused Telegram send to unauthorized chat_id")
            return False
        try:
            from nexus_tools.security_guard import redact_secrets

            safe_text = redact_secrets(text)
            url = f"https://api.telegram.org/bot{self._token}/sendMessage"
            for start in range(0, len(safe_text), 4000):
                chunk = safe_text[start : start + 4000]
                r = httpx.post(url, json={"chat_id": str(chat_id), "text": chunk}, timeout=15)
                r.raise_for_status()
            return True
        except Exception as exc:
            logger.warning("Telegram send failed: %s", type(exc).__name__)
            return False

    def send_voice(
        self,
        chat_id: str,
        audio_bytes: bytes,
        *,
        filename: str = "reply.mp3",
        caption: str = "",
    ) -> bool:
        """Upload a synthesized voice reply via Telegram Bot API sendVoice/sendAudio."""
        if not self._token or not audio_bytes:
            return False
        if not self.is_chat_allowed(chat_id):
            logger.warning("Refused Telegram voice send to unauthorized chat_id")
            return False
        try:
            url = f"https://api.telegram.org/bot{self._token}/sendVoice"
            data = {"chat_id": str(chat_id)}
            if caption:
                from nexus_tools.security_guard import redact_secrets

                data["caption"] = redact_secrets(caption)[:1000]
            mime = "audio/ogg" if filename.endswith(".ogg") else "audio/mpeg"
            r = httpx.post(
                url,
                data=data,
                files={"voice": (filename, audio_bytes, mime)},
                timeout=30,
            )
            r.raise_for_status()
            return True
        except Exception as exc:
            logger.warning("Telegram voice send failed: %s", type(exc).__name__)
            return False

    def _download_voice_bytes(self, file_id: str) -> Optional[bytes]:
        if not self._token or not file_id:
            return None
        try:
            info_url = f"https://api.telegram.org/bot{self._token}/getFile"
            r = httpx.get(info_url, params={"file_id": file_id}, timeout=15)
            r.raise_for_status()
            file_path = (r.json().get("result") or {}).get("file_path")
            if not file_path:
                return None
            dl_url = f"https://api.telegram.org/file/bot{self._token}/{file_path}"
            dl = httpx.get(dl_url, timeout=30)
            dl.raise_for_status()
            return dl.content
        except Exception as exc:
            logger.warning("Telegram voice download failed: %s", type(exc).__name__)
            return None

    def _transcribe_voice_bytes(self, audio_bytes: bytes, fmt: str = "ogg") -> str:
        if self._stt_fn is not None:
            return str(self._stt_fn(audio_bytes, fmt) or "").strip()
        from nexus_audio.capture import transcribe_audio_bytes

        return transcribe_audio_bytes(audio_bytes, audio_format=fmt).strip()

    def _synthesize_reply_audio(self, text: str) -> tuple[bytes, str]:
        if self._tts_bytes_fn is not None:
            return self._tts_bytes_fn(text)
        from nexus_audio.tts_engine import get_tts_engine

        return get_tts_engine().synthesize_to_bytes(text)

    def _run_with_gates(self, prompt_text: str) -> str:
        """Apply ApprovalStore shorthand resolution, secret redaction, and chat sanitization."""
        from nexus_brain.approval_store import get_approval_store
        from nexus_overlay.core_integration import sanitize_for_chat
        from nexus_tools.security_guard import redact_secrets

        clean_prompt = redact_secrets(prompt_text)

        # Handle approval confirmations (`yes <id>`, `always yes <id>`, `no all`) before LLM
        outcomes = get_approval_store().parse_response(clean_prompt)
        if outcomes:
            summary = ", ".join(f"{aid}: {status}" for aid, status in outcomes)
            return f"Approval decision recorded ({summary})."

        if self._message_handler is not None:
            raw_reply = self._message_handler(clean_prompt)
            if inspect.isawaitable(raw_reply):
                raw_reply = asyncio.run(raw_reply)
        else:
            from nexus_brain.orchestrator import get_orchestrator

            state = asyncio.run(get_orchestrator().run(clean_prompt))
            raw_reply = state.get("final_response", "") if isinstance(state, dict) else str(state)

        sanitized = sanitize_for_chat(str(raw_reply or ""))
        return redact_secrets(sanitized or str(raw_reply or "")).strip() or "Done."

    def handle_update(self, update: Dict[str, Any], *, reply_with_voice: bool = True) -> Dict[str, Any]:
        """
        Process a single Telegram update enforcing strict user/chat allowlisting,
        voice-note-in -> voice-reply-out, and privacy/approval gates.
        """
        msg = update.get("message") or {}
        chat_id = str((msg.get("chat") or {}).get("id", "")).strip()
        user_id = str((msg.get("from") or {}).get("id", "")).strip() or chat_id

        if not self.is_authorized(chat_id=chat_id, user_id=user_id):
            logger.warning("Rejected unauthorized Telegram update (user=%s, chat=%s)", user_id or "?", chat_id or "?")
            return {"accepted": False, "authorized": False, "error": "unauthorized"}

        voice = msg.get("voice") or msg.get("audio")
        text = (msg.get("text") or "").strip()
        is_voice = bool(voice and isinstance(voice, dict) and voice.get("file_id"))

        if is_voice and not text:
            audio_bytes = self._download_voice_bytes(str(voice["file_id"]))
            if not audio_bytes:
                return {"accepted": False, "authorized": True, "error": "voice_download_failed"}
            mime = str(voice.get("mime_type", ""))
            fmt = "ogg" if "ogg" in mime or "opus" in mime else "mp3"
            text = self._transcribe_voice_bytes(audio_bytes, fmt=fmt)

        if not text:
            return {"accepted": False, "authorized": True, "error": "empty_message"}

        reply_text = self._run_with_gates(text)
        text_sent = self.send_message(chat_id, reply_text) if self._token else True
        voice_sent = False
        if is_voice and reply_with_voice:
            audio_out, fname = self._synthesize_reply_audio(reply_text)
            if audio_out:
                voice_sent = (
                    self.send_voice(chat_id, audio_out, filename=fname, caption=reply_text[:200])
                    if self._token
                    else True
                )

        return {
            "accepted": True,
            "authorized": True,
            "chat_id": chat_id,
            "user_id": user_id,
            "input_text": text,
            "reply_text": reply_text,
            "is_voice": is_voice,
            "text_sent": text_sent,
            "voice_sent": voice_sent,
        }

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
                cid = str((msg.get("chat") or {}).get("id", "")).strip()
                uid = str((msg.get("from") or {}).get("id", "")).strip() or cid
                txt = (msg.get("text") or "").strip()
                has_voice = bool(msg.get("voice") or msg.get("audio"))
                if self.is_authorized(chat_id=cid, user_id=uid) and (txt or has_voice):
                    accepted.append(
                        {
                            "chat_id": cid,
                            "user_id": uid,
                            "text": txt,
                            "voice": msg.get("voice") or msg.get("audio"),
                            "message_id": msg.get("message_id"),
                            "raw_update": upd,
                        }
                    )
                elif cid or uid:
                    logger.warning("Ignored Telegram update from unauthorized sender (user=%s, chat=%s)", uid or "?", cid or "?")
            return accepted
        except Exception as exc:
            logger.warning("Telegram poll failed: %s", type(exc).__name__)
            return []
