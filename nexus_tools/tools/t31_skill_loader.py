"""
NEXUS AI v4.0 — Tool 31: Skill Catalog Manager
Discover, load, or save reusable agent skills.
"""

import json
from typing import List, Optional


def skill_manager(
    action: str,
    name: str = "",
    query: str = "",
    description: str = "",
    instructions: str = "",
    tags: Optional[List[str]] = None,
) -> str:
    """
    Search, load, or save reusable task skills from NEXUS's SkillCatalog.

    Args:
        action: "list", "search", "get", or "save".
        name: Skill name (for "get" or "save").
        query: Search keyword (for "search").
        description: Skill description (for "save").
        instructions: Step-by-step skill instructions (for "save").
        tags: Optional list of tags (for "save").

    Returns:
        JSON string with keys: success, result, error.
    """
    try:
        from nexus_brain.skill_catalog import get_skill_catalog

        cat = get_skill_catalog()
        act = (action or "").strip().lower()

        if act == "list":
            return json.dumps({
                "success": True,
                "result": [{"name": s.name, "description": s.description} for s in cat.list_skills()],
                "error": None,
            })

        if act == "search":
            matches = cat.search(query)
            return json.dumps({
                "success": True,
                "result": [s.to_dict() for s in matches],
                "error": None,
            })

        if act == "get":
            skill = cat.get(name)
            if not skill:
                return json.dumps({"success": False, "result": None, "error": f"Skill '{name}' not found"})
            return json.dumps({"success": True, "result": skill.to_dict(), "error": None})

        if act == "save":
            if not name.strip() or not instructions.strip():
                return json.dumps({"success": False, "result": None, "error": "name and instructions required"})
            skill = cat.register(name, description, instructions, tags=tags)
            return json.dumps({"success": True, "result": skill.to_dict(), "error": None})

        return json.dumps({"success": False, "result": None, "error": f"Unknown action '{action}'"})
    except Exception as e:
        return json.dumps({"success": False, "result": None, "error": str(e)})
