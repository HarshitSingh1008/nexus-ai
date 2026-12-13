"""
NEXUS AI v4.0 — SQLite Proactive Action Approval Store & Permission Memory
Merged from OpenUltron (`tools/approval_store.py`, `tools/proactive_tools.py`).

Tracks proposed autonomous/risky actions across tiers (`trivial`, `low`, `medium`, `high`),
remembers `always_approve` / `always_deny` permission patterns, and parses shorthand
user confirmation messages (`yes <id>`, `always yes <id>`, `no all`).
"""

from __future__ import annotations

import json
import re
import sqlite3
import threading
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from nexus_config.settings import APP_ROOT

DECISION_ALWAYS_APPROVE = "always_approve"
DECISION_ALWAYS_DENY = "always_deny"
DECISION_ASK = "ask"

STATUS_PENDING = "pending"
STATUS_APPROVED = "approved"
STATUS_DENIED = "denied"
STATUS_EXPIRED = "expired"
STATUS_EXECUTED = "executed"

TIER_TRIVIAL = "trivial"
TIER_LOW = "low"
TIER_MEDIUM = "medium"
TIER_HIGH = "high"


@dataclass
class PendingAction:
    id: str
    action_type: str
    description: str
    payload: Dict[str, Any]
    permission_key: str
    tier: str
    status: str = STATUS_PENDING
    created_at: str = ""
    expires_at: str = ""
    notification_sent: bool = False
    decision_at: Optional[str] = None

    @classmethod
    def from_row(cls, row: tuple) -> "PendingAction":
        id_, atype, desc, payload_json, pkey, tier, status, cat, eat, notif, dat = row
        return cls(
            id=id_,
            action_type=atype,
            description=desc,
            payload=json.loads(payload_json) if payload_json else {},
            permission_key=pkey,
            tier=tier,
            status=status,
            created_at=cat or "",
            expires_at=eat or "",
            notification_sent=bool(notif),
            decision_at=dat,
        )


@dataclass
class PermissionRule:
    permission_key: str
    decision: str
    times_approved: int = 0
    times_denied: int = 0
    last_updated: str = ""
    notes: str = ""

    @classmethod
    def from_row(cls, row: tuple) -> "PermissionRule":
        return cls(
            permission_key=row[0],
            decision=row[1],
            times_approved=row[2],
            times_denied=row[3],
            last_updated=row[4] or "",
            notes=row[5] or "",
        )


class ApprovalStore:
    """SQLite store for pending confirmations and permission memory."""

    def __init__(self, db_path: Optional[str] = None) -> None:
        p = Path(db_path) if db_path else (APP_ROOT / "db" / "approvals.db")
        self._db_path = str(p)
        p.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(self._db_path, check_same_thread=False)
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._create_tables()

    def _create_tables(self) -> None:
        self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS pending_actions (
                id TEXT PRIMARY KEY,
                action_type TEXT NOT NULL,
                description TEXT NOT NULL,
                payload TEXT NOT NULL,
                permission_key TEXT NOT NULL,
                tier TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                notification_sent INTEGER NOT NULL DEFAULT 0,
                decision_at TEXT
            );
            CREATE TABLE IF NOT EXISTS permission_memory (
                permission_key TEXT PRIMARY KEY,
                decision TEXT NOT NULL,
                times_approved INTEGER NOT NULL DEFAULT 0,
                times_denied INTEGER NOT NULL DEFAULT 0,
                last_updated TEXT NOT NULL,
                notes TEXT NOT NULL DEFAULT ''
            );
            """
        )
        self._conn.commit()

    def queue_action(
        self,
        action_type: str,
        description: str,
        payload: Dict[str, Any],
        permission_key: str,
        tier: str = TIER_MEDIUM,
        ttl_hours: int = 24,
    ) -> PendingAction:
        now = datetime.now(timezone.utc)
        rule = self.get_permission(permission_key)
        initial_status = STATUS_PENDING
        if tier != TIER_HIGH and rule is not None:
            if rule.decision == DECISION_ALWAYS_APPROVE:
                initial_status = STATUS_APPROVED
            elif rule.decision == DECISION_ALWAYS_DENY:
                initial_status = STATUS_DENIED
        elif tier == TIER_TRIVIAL:
            initial_status = STATUS_APPROVED

        act = PendingAction(
            id=uuid.uuid4().hex[:12],
            action_type=action_type,
            description=description,
            payload=payload,
            permission_key=permission_key,
            tier=tier,
            status=initial_status,
            created_at=now.isoformat(),
            expires_at=(now + timedelta(hours=ttl_hours)).isoformat(),
        )
        with self._lock:
            self._conn.execute(
                "INSERT OR REPLACE INTO pending_actions "
                "(id, action_type, description, payload, permission_key, tier, status, created_at, expires_at, notification_sent, decision_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    act.id,
                    act.action_type,
                    act.description,
                    json.dumps(act.payload),
                    act.permission_key,
                    act.tier,
                    act.status,
                    act.created_at,
                    act.expires_at,
                    0,
                    None,
                ),
            )
            self._conn.commit()
        return act

    def get_action(self, action_id: str) -> Optional[PendingAction]:
        with self._lock:
            row = self._conn.execute(
                "SELECT id, action_type, description, payload, permission_key, tier, status, created_at, expires_at, notification_sent, decision_at "
                "FROM pending_actions WHERE id = ?",
                (action_id,),
            ).fetchone()
        return PendingAction.from_row(row) if row else None

    def list_pending(self) -> List[PendingAction]:
        now = datetime.now(timezone.utc).isoformat()
        with self._lock:
            rows = self._conn.execute(
                "SELECT id, action_type, description, payload, permission_key, tier, status, created_at, expires_at, notification_sent, decision_at "
                "FROM pending_actions WHERE status = ? AND expires_at > ? ORDER BY created_at",
                (STATUS_PENDING, now),
            ).fetchall()
        return [PendingAction.from_row(r) for r in rows]

    def update_payload(self, action_id: str, payload: Dict[str, Any]) -> Optional[PendingAction]:
        """Edit the proposed payload of a pending action before approval."""
        with self._lock:
            self._conn.execute(
                "UPDATE pending_actions SET payload = ? WHERE id = ?",
                (json.dumps(payload), action_id),
            )
            self._conn.commit()
        return self.get_action(action_id)

    def update_status(self, action_id: str, status: str) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self._lock:
            self._conn.execute(
                "UPDATE pending_actions SET status = ?, decision_at = ? WHERE id = ?",
                (status, now, action_id),
            )
            self._conn.commit()

    def expire_stale(self) -> int:
        now = datetime.now(timezone.utc).isoformat()
        with self._lock:
            cur = self._conn.execute(
                "UPDATE pending_actions SET status = ? WHERE status = ? AND expires_at <= ?",
                (STATUS_EXPIRED, STATUS_PENDING, now),
            )
            self._conn.commit()
            return cur.rowcount

    def get_permission(self, permission_key: str) -> Optional[PermissionRule]:
        with self._lock:
            row = self._conn.execute(
                "SELECT permission_key, decision, times_approved, times_denied, last_updated, notes "
                "FROM permission_memory WHERE permission_key = ?",
                (permission_key,),
            ).fetchone()
        return PermissionRule.from_row(row) if row else None

    def set_permission(
        self,
        permission_key: str,
        decision: str,
        *,
        approved: bool = False,
        notes: str = "",
    ) -> None:
        now = datetime.now(timezone.utc).isoformat()
        existing = self.get_permission(permission_key)
        with self._lock:
            if existing:
                ta = existing.times_approved + (1 if approved else 0)
                td = existing.times_denied + (0 if approved else 1)
                self._conn.execute(
                    "UPDATE permission_memory SET decision = ?, times_approved = ?, times_denied = ?, last_updated = ?, notes = ? "
                    "WHERE permission_key = ?",
                    (decision, ta, td, now, notes or existing.notes, permission_key),
                )
            else:
                self._conn.execute(
                    "INSERT INTO permission_memory (permission_key, decision, times_approved, times_denied, last_updated, notes) "
                    "VALUES (?, ?, ?, ?, ?, ?)",
                    (permission_key, decision, 1 if approved else 0, 0 if approved else 1, now, notes),
                )
            self._conn.commit()

    def record_decision(
        self, action_id: str, approved: bool, *, remember: bool = False, notes: str = ""
    ) -> Optional[PendingAction]:
        act = self.get_action(action_id)
        if not act:
            return None
        new_status = STATUS_APPROVED if approved else STATUS_DENIED
        self.update_status(action_id, new_status)
        if remember and act.tier != TIER_HIGH:
            self.set_permission(
                act.permission_key,
                DECISION_ALWAYS_APPROVE if approved else DECISION_ALWAYS_DENY,
                approved=approved,
                notes=notes,
            )
        return self.get_action(action_id)

    def parse_response(self, text: str) -> List[Tuple[str, str]]:
        """Parse messages like 'yes <id>', 'always yes <id>', 'yes all', 'no all'."""
        raw = (text or "").strip().lower()
        outcomes: List[Tuple[str, str]] = []
        if re.fullmatch(r"(?:yes|approve)\s+all", raw):
            for act in self.list_pending():
                self.record_decision(act.id, True)
                outcomes.append((act.id, STATUS_APPROVED))
            return outcomes
        if re.fullmatch(r"(?:no|deny|cancel)\s+all", raw):
            for act in self.list_pending():
                self.record_decision(act.id, False)
                outcomes.append((act.id, STATUS_DENIED))
            return outcomes

        m = re.match(r"^(?:(always)\s+)?(yes|approve|ok|no|deny|cancel)\s+([a-f0-9]{6,16})$", raw)
        if not m:
            m = re.match(r"^([a-f0-9]{6,16})\s+(?:(always)\s+)?(yes|approve|ok|no|deny|cancel)$", raw)
            if m:
                aid, always, verb = m.group(1), m.group(2), m.group(3)
            else:
                return outcomes
        else:
            always, verb, aid = m.group(1), m.group(2), m.group(3)

        approved = verb in ("yes", "approve", "ok")
        updated = self.record_decision(aid, approved, remember=bool(always))
        if updated:
            outcomes.append((aid, updated.status))
        return outcomes

    def close(self) -> None:
        with self._lock:
            self._conn.close()


@lru_cache(maxsize=1)
def get_approval_store() -> ApprovalStore:
    return ApprovalStore()
