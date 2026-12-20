"""
NEXUS AI v4.0 — Tool 40: Approval Guard, Permission Memory & Live Morning Brief
Merged from OpenUltron (`tools/proactive_tools.py`, `tools/approval_store.py`,
`server/assistant_tools.py` morning_brief).
"""

import json
import os
from datetime import datetime
from typing import Any, Dict, Optional


def approval_guard(
    action: str,
    action_type: str = "",
    description: str = "",
    permission_key: str = "",
    tier: str = "medium",
    action_id: str = "",
    approved: bool = False,
    remember: bool = False,
    response_text: str = "",
    city: str = "",
    payload: Optional[Dict[str, Any]] = None,
) -> str:
    """
    Manage action approvals, permission memory, and full live morning brief.

    Args:
        action: "check_permission", "queue", "list_pending", "decide", "parse_reply", "morning_brief"
        city: Home city for morning_brief weather (optional).
    """
    try:
        from nexus_brain.approval_store import get_approval_store

        store = get_approval_store()
        act = (action or "").strip().lower()

        if act == "check_permission":
            rule = store.get_permission(permission_key)
            return json.dumps({
                "success": True,
                "result": {
                    "permission_key": permission_key,
                    "decision": rule.decision if rule else "unknown",
                },
                "error": None,
            })

        if act == "queue":
            if not action_type or not permission_key:
                return json.dumps({"success": False, "result": None, "error": "action_type and permission_key required"})
            item = store.queue_action(
                action_type=action_type,
                description=description or action_type,
                payload=payload or {},
                permission_key=permission_key,
                tier=tier,
            )
            return json.dumps({
                "success": True,
                "result": {"id": item.id, "status": item.status, "tier": item.tier},
                "error": None,
            })

        if act in ("list_pending", "list"):
            store.expire_stale()
            items = store.list_pending()
            return json.dumps({
                "success": True,
                "result": [
                    {
                        "id": i.id,
                        "action_type": i.action_type,
                        "description": i.description,
                        "tier": i.tier,
                        "permission_key": i.permission_key,
                    }
                    for i in items
                ],
                "error": None,
            })

        if act == "decide":
            if not action_id:
                return json.dumps({"success": False, "result": None, "error": "action_id required"})
            res = store.record_decision(action_id, approved=approved, remember=remember)
            if not res:
                return json.dumps({"success": False, "result": None, "error": f"Action '{action_id}' not found"})
            return json.dumps({"success": True, "result": {"id": res.id, "status": res.status}, "error": None})

        if act == "parse_reply":
            outcomes = store.parse_response(response_text)
            return json.dumps({
                "success": True,
                "result": [{"action_id": aid, "status": st} for aid, st in outcomes],
                "error": None,
            })

        if act == "morning_brief":
            brief: Dict[str, Any] = {"date": f"{datetime.now():%A %d %B %Y}"}
            home_city = (city or os.environ.get("NEXUS_HOME_CITY") or os.environ.get("ULTRON_HOME_CITY") or "").strip()
            if home_city:
                try:
                    from nexus_tools.tools.t03_web_search import get_weather
                    brief["weather"] = get_weather(home_city)
                except Exception as exc:
                    brief["weather"] = f"unavailable ({exc})"
            try:
                from nexus_tools.tools.t15_email_client import email_client
                mail_res = json.loads(email_client(action="read", max_emails=3, unread_only=True))
                brief["unread_mail"] = mail_res.get("result") if mail_res.get("success") else mail_res.get("error")
            except Exception as exc:
                brief["unread_mail"] = f"unavailable ({exc})"
            try:
                from nexus_tools.tools.t21_calendar_manager import calendar_manager
                if os.environ.get("GOOGLE_CALENDAR_ICS", "").strip():
                    cal_res = json.loads(calendar_manager(action="google_ics", days_ahead=1))
                    brief["calendar"] = cal_res.get("result") if cal_res.get("success") else cal_res.get("error")
            except Exception as exc:
                brief["calendar"] = f"unavailable ({exc})"
            try:
                from nexus_brain.chief_of_staff import get_chief_of_staff
                brief["chief_of_staff"] = get_chief_of_staff().morning_brief()
            except Exception as exc:
                brief["chief_of_staff"] = f"unavailable ({exc})"
            try:
                from nexus_brain.app_tracker import usage
                brief["app_usage"] = usage("today", top=5)
            except Exception:
                pass
            return json.dumps({"success": True, "result": brief, "error": None})

        return json.dumps({"success": False, "result": None, "error": f"Unknown action '{action}'"})
    except Exception as e:
        return json.dumps({"success": False, "result": None, "error": str(e)})
