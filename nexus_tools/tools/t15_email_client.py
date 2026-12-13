"""
NEXUS AI v4.0 — Tool 15: Email client (SMTP send + IMAP read).
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Sends emails via SMTP and reads emails via IMAP with attachment support.
"""

import json
import logging
import os
import time
import smtplib
import imaplib
import email
from email.header import decode_header, make_header
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from pathlib import Path
from typing import Optional, List, Dict, Any

logger = logging.getLogger("nexus.tool.email_client")

_PLACEHOLDER_DOMAINS = {"example.com", "example.org", "example.net", "test.com"}


def _decode_mime_header(value: str) -> str:
    if not value:
        return ""
    try:
        return str(make_header(decode_header(value)))
    except Exception:
        return value


def _resolve_credentials(username: Optional[str], password: Optional[str]) -> tuple[Optional[str], Optional[str]]:
    resolved_user = (
        username
        or os.getenv("GMAIL_ADDRESS")
        or os.getenv("NEXUS_EMAIL_ADDRESS")
        or os.getenv("SMTP_USERNAME")
    )
    resolved_pass = (
        password
        or os.getenv("GMAIL_APP_PASSWORD")
        or os.getenv("NEXUS_EMAIL_PASSWORD")
        or os.getenv("SMTP_PASSWORD")
    )
    return resolved_user, resolved_pass


def _resolve_recipient(to: Optional[str], username: Optional[str]) -> tuple[Optional[str], Optional[str]]:
    if not to or not to.strip():
        return None, "Recipient (to) is required"
    cleaned = to.strip()
    if cleaned.lower() in {"me", "myself", "self"}:
        if not username:
            return None, "Cannot resolve 'me' without sender email username/GMAIL_ADDRESS"
        return username, None
    if "@" not in cleaned or "." not in cleaned.split("@", 1)[1]:
        return None, f"Invalid recipient email address: {cleaned}"
    local, domain = cleaned.lower().split("@", 1)
    if domain in _PLACEHOLDER_DOMAINS or local in {"recipient", "placeholder"}:
        return None, f"Refusing placeholder recipient address: {cleaned}. Ask user for the real email."
    return cleaned, None


def email_client(
    action: str,
    to: Optional[str] = None,
    subject: str = "",
    body: str = "",
    smtp_server: str = "smtp.gmail.com",
    smtp_port: int = 587,
    imap_server: str = "imap.gmail.com",
    imap_port: int = 993,
    username: Optional[str] = None,
    password: Optional[str] = None,
    attachment_paths: Optional[List[str]] = None,
    max_emails: int = 10,
    folder: str = "INBOX",
    unread_only: bool = False,
) -> str:
    """
    Send, draft, and read emails via SMTP/IMAP (with GMAIL_ADDRESS/GMAIL_APP_PASSWORD env fallback).
    
    Use this tool when: The user asks to send an email, queue an email draft for approval,
    check their inbox, read recent/unread emails, or send an email with attachments.
    
    Args:
        action: "send", "draft", or "read"
        to: Recipient email address (for "send"/"draft"; supports "me" for self).
        subject: Email subject line.
        body: Email body text.
        smtp_server: SMTP server hostname.
        smtp_port: SMTP server port (587 for TLS).
        imap_server: IMAP server hostname.
        imap_port: IMAP server port (993 for SSL).
        username: Email account username (defaults to GMAIL_ADDRESS env var).
        password: Email account password or app password (defaults to GMAIL_APP_PASSWORD env var).
        attachment_paths: List of file paths to attach.
        max_emails: Maximum emails to fetch (for "read").
        folder: IMAP folder to read from.
        unread_only: When True, fetch only UNSEEN messages (for "read").
    
    Returns:
        JSON string with keys:
          - success (bool): Whether the operation succeeded.
          - result (any): Confirmation or list of emails.
          - error (str or null): Error message if failed.
    """
    start = time.perf_counter()
    username, password = _resolve_credentials(username, password)
    
    try:
        if action == "send":
            return _send_email(to, subject, body, smtp_server, smtp_port, username, password, attachment_paths)
        elif action == "draft":
            return _queue_email_draft(to, subject, body, username, attachment_paths)
        elif action == "read":
            return _read_emails(imap_server, imap_port, username, password, max_emails, folder, unread_only=unread_only)
        else:
            return json.dumps({
                "success": False, "result": None,
                "error": f"Unknown action: '{action}'. Valid: send, draft, read"
            })
    except Exception as e:
        logger.error(f"email_client error: {e}", exc_info=True)
        return json.dumps({
            "success": False, "result": None,
            "error": f"{type(e).__name__}: {e}"
        })


def _queue_email_draft(to, subject, body, username, attachment_paths):
    """Queue an email draft into ApprovalStore for human approval before sending."""
    resolved_to, err = _resolve_recipient(to, username)
    if err:
        return json.dumps({"success": False, "result": None, "error": err})
    from nexus_brain.approval_store import get_approval_store
    pending = get_approval_store().queue_action(
        action_type="email_draft",
        description=f"Send email to {resolved_to}: {subject[:60]}",
        payload={
            "to": resolved_to,
            "subject": subject,
            "body": body[:2000],
            "attachments": attachment_paths or [],
        },
        permission_key=f"email.send.{resolved_to}",
        tier="medium",
    )
    return json.dumps({
        "success": True,
        "result": {
            "action_id": pending.id,
            "status": pending.status,
            "to": resolved_to,
            "subject": subject,
            "summary": pending.description,
        },
        "error": None,
        "metadata": {"queued_for_approval": True, "action_id": pending.id},
    })


def _send_email(to, subject, body, smtp_server, smtp_port, username, password, attachment_paths):
    """Send an email via SMTP."""
    resolved_to, err = _resolve_recipient(to, username)
    if err:
        return json.dumps({"success": False, "result": None, "error": err})
    if not username or not password:
        return json.dumps({
            "success": False, "result": None,
            "error": "Recipient (to), username, and password are required"
        })
    to = resolved_to
    
    msg = MIMEMultipart()
    msg["From"] = username
    msg["To"] = to
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain", "utf-8"))
    
    # Attach files
    if attachment_paths:
        for path in attachment_paths:
            try:
                p = Path(path)
                if p.exists():
                    with open(p, "rb") as f:
                        part = MIMEBase("application", "octet-stream")
                        part.set_payload(f.read())
                        encoders.encode_base64(part)
                        part.add_header("Content-Disposition", f"attachment; filename={p.name}")
                        msg.attach(part)
            except Exception as e:
                logger.warning(f"Failed to attach {path}: {e}")
    
    try:
        with smtplib.SMTP(smtp_server, smtp_port, timeout=30) as server:
            server.starttls()
            server.login(username, password)
            server.send_message(msg)
        
        return json.dumps({
            "success": True,
            "result": f"Email sent to {to}",
            "error": None,
            "metadata": {"to": to, "subject": subject, "attachments": len(attachment_paths or [])}
        })
    except smtplib.SMTPAuthenticationError:
        return json.dumps({
            "success": False, "result": None,
            "error": "SMTP authentication failed. Check username/password. For Gmail, use an App Password."
        })
    except smtplib.SMTPException as e:
        return json.dumps({
            "success": False, "result": None,
            "error": f"SMTP error: {e}"
        })


def _read_emails(imap_server, imap_port, username, password, max_emails, folder, unread_only: bool = False):
    """Read emails from IMAP inbox using BODY.PEEK[] and MIME header decoding."""
    if not username or not password:
        return json.dumps({
            "success": False, "result": None,
            "error": "Username and password are required"
        })
    
    max_emails = min(max(max_emails, 1), 50)
    search_criteria = "UNSEEN" if unread_only else "ALL"
    
    try:
        with imaplib.IMAP4_SSL(imap_server, imap_port, timeout=30) as mail:
            mail.login(username, password)
            mail.select(folder, readonly=True)
            
            status, messages = mail.search(None, search_criteria)
            if status != "OK":
                return json.dumps({"success": False, "result": None, "error": "No emails found"})
            
            email_ids = messages[0].split()
            # Get the most recent emails
            recent_ids = email_ids[-max_emails:]
            
            emails_list = []
            for eid in reversed(recent_ids):
                status, msg_data = mail.fetch(eid, "(BODY.PEEK[])")
                if status != "OK" or not msg_data or not isinstance(msg_data[0], tuple):
                    continue
                
                raw_email = msg_data[0][1]
                msg = email.message_from_bytes(raw_email)
                
                email_dict = {
                    "id": eid.decode(errors="replace"),
                    "from": _decode_mime_header(msg.get("From", "")),
                    "to": _decode_mime_header(msg.get("To", "")),
                    "subject": _decode_mime_header(msg.get("Subject", "")),
                    "date": msg.get("Date", ""),
                    "body": "",
                }
                
                # Extract body (prefer text/plain, fallback to stripped HTML)
                if msg.is_multipart():
                    for part in msg.walk():
                        ctype = part.get_content_type()
                        if ctype == "text/plain" and "attachment" not in str(part.get("Content-Disposition", "")).lower():
                            try:
                                charset = part.get_content_charset() or "utf-8"
                                email_dict["body"] = (part.get_payload(decode=True) or b"").decode(charset, errors="replace")[:1200]
                            except Exception:
                                pass
                            break
                else:
                    try:
                        charset = msg.get_content_charset() or "utf-8"
                        email_dict["body"] = (msg.get_payload(decode=True) or b"").decode(charset, errors="replace")[:1200]
                    except Exception:
                        pass
                
                emails_list.append(email_dict)
            
            return json.dumps({
                "success": True,
                "result": emails_list,
                "error": None,
                "metadata": {"count": len(emails_list), "folder": folder, "unread_only": unread_only}
            })
    
    except imaplib.IMAP4.error as e:
        return json.dumps({
            "success": False, "result": None,
            "error": f"IMAP error: {e}"
        })