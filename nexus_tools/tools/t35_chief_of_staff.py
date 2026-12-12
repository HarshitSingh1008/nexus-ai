"""
NEXUS AI v4.0 — Tool 35: Personal Chief of Staff
Merged from potlakai/nus (/brief, /due, /quest, /level, /capture) & nus-companion (leftoff).
"""

import json
from typing import List, Optional


def chief_of_staff(
    action: str = "brief",
    title: str = "",
    due_date: str = "",
    category: str = "General",
    skill: str = "",
    goal: str = "",
    quest_numbers: Optional[List[int]] = None,
    text: str = "",
    tags: Optional[List[str]] = None,
    days_ahead: int = 7,
) -> str:
    """
    Personal chief-of-staff: morning brief, deadlines, daily quests, skill leveling, capture, leftoff.

    Args:
        action: "brief", "due", "add_deadline", "quest", "complete_quest",
                "level_start", "level_list", "capture", "record_leftoff", "leftoff".
    """
    try:
        from nexus_brain.chief_of_staff import get_chief_of_staff

        cos = get_chief_of_staff()
        act = (action or "brief").strip().lower()

        if act == "brief":
            return json.dumps({"success": True, "result": cos.morning_brief(), "error": None})
        if act == "due":
            return json.dumps({"success": True, "result": cos.get_due(days_ahead=days_ahead), "error": None})
        if act == "add_deadline":
            return json.dumps({"success": True, "result": cos.add_deadline(title, due_date, category), "error": None})
        if act == "quest":
            return json.dumps({"success": True, "result": cos.generate_quests(), "error": None})
        if act == "complete_quest":
            return json.dumps({"success": True, "result": cos.complete_quests(quest_numbers or []), "error": None})
        if act == "level_start":
            return json.dumps({"success": True, "result": cos.start_skill(skill, goal), "error": None})
        if act == "level_list":
            return json.dumps({"success": True, "result": cos.list_skills(), "error": None})
        if act == "capture":
            return json.dumps({"success": True, "result": cos.capture(text, tags=tags), "error": None})
        if act == "record_leftoff":
            return json.dumps({"success": True, "result": cos.record_leftoff(title or category, text), "error": None})
        if act == "leftoff":
            return json.dumps({"success": True, "result": cos.get_leftoff(), "error": None})
        return json.dumps({"success": False, "result": None, "error": f"Unknown action '{action}'"})
    except Exception as e:
        return json.dumps({"success": False, "result": None, "error": str(e)})
