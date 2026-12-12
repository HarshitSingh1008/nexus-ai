"""
NEXUS AI v4.0 — Personal Chief of Staff & Growth Engine
Merged from potlakai/nus (/brief, /due, /quest, /level, /capture) and
potlakai/nus-companion (leftoff.js, growth/engine.js).

Manages:
- Explicit deadlines & urgency scanning (/due, /brief)
- Daily 3 quests (Due Pressure, Get Ahead, Skill Level-Up) with streaks (/quest)
- Miyagi-mode Lv1->Lv10 skill tracks (/level)
- Quick capture into clean categorized vault entries (/capture)
- 'Where I Left Off' context breadcrumbs (leftoff)
"""

from __future__ import annotations

import json
import re
from datetime import date, datetime
from pathlib import Path
from typing import Any, Dict, List, Optional


def _default_vault_dir() -> Path:
    return Path.home() / ".nexus_ai" / "vault"


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-") or "item"


class ChiefOfStaff:
    """Persistent chief-of-staff vault for deadlines, quests, skills, notes, and leftoff state."""

    def __init__(self, vault_dir: Optional[Path] = None, today_fn=None) -> None:
        self.dir = vault_dir or _default_vault_dir()
        self._state_path = self.dir / "chief_state.json"
        self._today_fn = today_fn or date.today
        self._state: Dict[str, Any] = self._load()

    def _load(self) -> Dict[str, Any]:
        if self._state_path.exists():
            try:
                return json.loads(self._state_path.read_text(encoding="utf-8"))
            except Exception:
                pass
        return {
            "deadlines": [],
            "skills": {},
            "quests": {},
            "captures": [],
            "leftoff": {},
        }

    def _save(self) -> None:
        self.dir.mkdir(parents=True, exist_ok=True)
        self._state_path.write_text(json.dumps(self._state, indent=2), encoding="utf-8")

    # ── Deadlines & /due ──────────────────────────────────────────────────────

    def add_deadline(self, title: str, due_date: str, course_or_project: str = "General", is_exam: bool = False) -> Dict[str, Any]:
        entry = {
            "id": _slug(f"{course_or_project}-{title}-{due_date}"),
            "title": title.strip(),
            "due_date": due_date.strip(),
            "category": course_or_project.strip() or "General",
            "is_exam": bool(is_exam),
            "done": False,
        }
        self._state["deadlines"].append(entry)
        self._save()
        return entry

    def get_due(self, days_ahead: int = 7) -> Dict[str, Any]:
        today = self._today_fn()
        overdue, due_today, upcoming = [], [], []
        for item in self._state["deadlines"]:
            if item.get("done"):
                continue
            try:
                d = datetime.strptime(item["due_date"], "%Y-%m-%d").date()
            except ValueError:
                continue
            delta = (d - today).days
            rec = {**item, "days_left": delta}
            if delta < 0:
                overdue.append(rec)
            elif delta == 0:
                due_today.append(rec)
            elif delta <= days_ahead:
                upcoming.append(rec)
        return {
            "date": today.isoformat(),
            "overdue": overdue,
            "today": due_today,
            "upcoming": sorted(upcoming, key=lambda x: x["days_left"]),
        }

    # ── Skill Tracks (/level) ─────────────────────────────────────────────────

    def start_skill(self, skill: str, goal: str = "") -> Dict[str, Any]:
        slug = _slug(skill)
        existing = self._state["skills"].get(slug)
        if existing:
            return existing
        track = {
            "slug": slug,
            "name": skill.strip(),
            "goal": goal.strip() or f"Master {skill.strip()} through consistent daily reps.",
            "level": 1,
            "max_level": 10,
            "reps_in_level": 0,
            "reps_per_level": 3,
            "total_reps": 0,
        }
        self._state["skills"][slug] = track
        self._save()
        return track

    def list_skills(self) -> List[Dict[str, Any]]:
        return list(self._state["skills"].values())

    def record_skill_rep(self, skill_slug: str) -> Optional[Dict[str, Any]]:
        track = self._state["skills"].get(skill_slug)
        if not track:
            return None
        track["total_reps"] += 1
        track["reps_in_level"] += 1
        leveled_up = False
        if track["reps_in_level"] >= track["reps_per_level"] and track["level"] < track["max_level"]:
            track["level"] += 1
            track["reps_in_level"] = 0
            leveled_up = True
        self._save()
        return {**track, "leveled_up": leveled_up}

    # ── Daily 3 Quests (/quest) ───────────────────────────────────────────────

    def generate_quests(self) -> Dict[str, Any]:
        today_str = self._today_fn().isoformat()
        if today_str in self._state["quests"]:
            return self._state["quests"][today_str]

        due = self.get_due(days_ahead=14)
        q1_src = (due["today"] or due["overdue"] or due["upcoming"] or [None])[0]
        q2_src = due["upcoming"][1] if len(due["upcoming"]) > 1 else (due["upcoming"][0] if due["upcoming"] and due["upcoming"][0] != q1_src else None)
        skills = self.list_skills()
        q3_skill = skills[0] if skills else None

        quests = [
            {
                "num": 1,
                "slot": "Due pressure",
                "title": f"Spend 25m on: {q1_src['title']} ({q1_src['category']})" if q1_src else "Clear 1 open inbox item or top task (25m)",
                "done": False,
            },
            {
                "num": 2,
                "slot": "Get ahead",
                "title": f"Outline first milestone for: {q2_src['title']}" if q2_src else "Front-load one upcoming deliverable before it becomes urgent (25m)",
                "done": False,
            },
            {
                "num": 3,
                "slot": "Level up",
                "title": f"Complete Lv.{q3_skill['level']} daily rep for {q3_skill['name']}" if q3_skill else "Run one 20-minute deliberate skill rep",
                "skill_slug": q3_skill["slug"] if q3_skill else None,
                "done": False,
            },
        ]
        self._state["quests"][today_str] = {"date": today_str, "items": quests}
        self._save()
        return self._state["quests"][today_str]

    def complete_quests(self, numbers: List[int]) -> Dict[str, Any]:
        today_str = self._today_fn().isoformat()
        day = self.generate_quests()
        completed = []
        leveled = []
        for q in day["items"]:
            if q["num"] in numbers and not q["done"]:
                q["done"] = True
                completed.append(q["num"])
                if q.get("skill_slug"):
                    res = self.record_skill_rep(q["skill_slug"])
                    if res and res.get("leveled_up"):
                        leveled.append(res["name"])
        self._state["quests"][today_str] = day
        self._save()
        return {"date": today_str, "completed": completed, "leveled_up": leveled, "streak_days": self.get_streak()}

    def get_streak(self) -> int:
        dates = sorted(self._state["quests"].keys(), reverse=True)
        streak = 0
        for d in dates:
            items = self._state["quests"][d].get("items", [])
            if any(q.get("done") for q in items):
                streak += 1
            else:
                break
        return streak

    # ── Quick Capture (/capture) ──────────────────────────────────────────────

    def capture(self, text: str, kind: str = "note", tags: Optional[List[str]] = None) -> Dict[str, Any]:
        entry = {
            "date": self._today_fn().isoformat(),
            "kind": kind.strip().lower() or "note",
            "text": text.strip(),
            "tags": tags or [],
        }
        self._state["captures"].append(entry)
        self._save()
        return entry

    # ── Where I Left Off (leftoff) ────────────────────────────────────────────

    def record_leftoff(self, app_or_project: str, summary: str, file_or_url: str = "") -> Dict[str, Any]:
        self._state["leftoff"] = {
            "app": app_or_project.strip(),
            "summary": summary.strip(),
            "target": file_or_url.strip(),
            "date": self._today_fn().isoformat(),
        }
        self._save()
        return self._state["leftoff"]

    def get_leftoff(self) -> Dict[str, Any]:
        return dict(self._state.get("leftoff") or {})

    # ── Morning Brief (/brief) ────────────────────────────────────────────────

    def morning_brief(self) -> Dict[str, Any]:
        due = self.get_due(days_ahead=7)
        quests = self.generate_quests()
        skills = self.list_skills()
        leftoff = self.get_leftoff()
        return {
            "date": due["date"],
            "due_today": due["today"],
            "overdue": due["overdue"],
            "this_week": due["upcoming"],
            "quests": quests["items"],
            "streak_days": self.get_streak(),
            "active_skills": [{"name": s["name"], "level": s["level"]} for s in skills],
            "left_off": leftoff,
        }


_cos: Optional[ChiefOfStaff] = None


def get_chief_of_staff() -> ChiefOfStaff:
    global _cos
    if _cos is None:
        _cos = ChiefOfStaff()
    return _cos
