"""
NEXUS AI v4.0 — Tool 34: Focus Guard & Exam Lockdown Check
Natural-language social feed guard ('keep me off Reels for 20 minutes') and proctored exam check.
"""

import json


def focus_guard(action: str = "command", command: str = "", url: str = "") -> str:
    """
    Control distraction focus guard or check proctored exam status.

    Args:
        action: "command" (parse natural phrase like 'keep me off Reels for 20 minutes' or 'let me back'),
                "status" (show current state), "check_url" (test if URL is guarded), or "exam_check".
        command: Spoken or typed guard command (for "command").
        url: URL to check against active guard (for "check_url").

    Returns:
        JSON string with keys: success, result, error.
    """
    try:
        from nexus_brain.focus_guard import check_exam_lockdown, get_focus_guard

        guard = get_focus_guard()
        act = (action or "command").strip().lower()
        if act == "command":
            res = guard.handle_command(command)
            return json.dumps({"success": True, "result": res, "error": None})
        if act == "status":
            return json.dumps({
                "success": True,
                "result": {
                    "active": guard.active,
                    "feeds": guard.feeds,
                    "until_app": guard.until_app,
                    "expires_at": guard.expires_at,
                },
                "error": None,
            })
        if act == "check_url":
            reason = guard.refuse_url(url)
            return json.dumps({"success": True, "result": {"blocked": bool(reason), "reason": reason}, "error": None})
        if act == "exam_check":
            proc = check_exam_lockdown()
            return json.dumps({"success": True, "result": {"exam_active": bool(proc), "process": proc}, "error": None})
        return json.dumps({"success": False, "result": None, "error": f"Unknown action '{action}'"})
    except Exception as e:
        return json.dumps({"success": False, "result": None, "error": str(e)})
