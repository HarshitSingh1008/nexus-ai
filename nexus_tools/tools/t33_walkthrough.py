"""
NEXUS AI v4.0 — Tool 33: Walkthrough Recorder & Replay
Save and replay step-by-step UI walkthroughs per application.
"""

import json
from typing import List, Optional


def walkthrough(
    action: str,
    app: str = "",
    goal: str = "",
    steps: Optional[List[str]] = None,
    query: str = "",
    walkthrough_id: str = "",
) -> str:
    """
    Save, find, or delete reusable step-by-step app walkthroughs.

    Args:
        action: "save", "find", or "delete".
        app: Application/process name (e.g. "excel", "opera", "vscode").
        goal: What the walkthrough accomplishes.
        steps: List of step-by-step instructions (for "save").
        query: Search keyword (for "find").
        walkthrough_id: ID to delete (for "delete").

    Returns:
        JSON string with keys: success, result, error.
    """
    try:
        from nexus_brain.walkthrough_store import get_walkthrough_store

        store = get_walkthrough_store()
        act = (action or "").strip().lower()

        if act == "save":
            if not app.strip() or not goal.strip() or not steps:
                return json.dumps({"success": False, "result": None, "error": "app, goal, and steps are required"})
            wt = store.save(app, goal, steps)
            return json.dumps({"success": True, "result": wt.to_dict(), "error": None})

        if act == "find":
            matches = [w.to_dict() for w in store.find(app=app, query=query)]
            return json.dumps({"success": True, "result": matches, "error": None})

        if act == "delete":
            ok = store.delete(walkthrough_id.strip())
            return json.dumps({"success": ok, "result": f"Deleted {walkthrough_id}" if ok else None, "error": None if ok else "Not found"})

        return json.dumps({"success": False, "result": None, "error": f"Unknown action '{action}'"})
    except Exception as e:
        return json.dumps({"success": False, "result": None, "error": str(e)})
