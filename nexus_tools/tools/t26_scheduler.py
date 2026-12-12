"""
NEXUS AI v4.0 — Tool 26: Persistent Task & Reminder Scheduler
Schedules one-shot reminders, interval checks, or daily tasks.
"""

import json
import logging

logger = logging.getLogger("nexus.tool.scheduler")


def scheduler(
    action: str,
    prompt: str = "",
    schedule_type: str = "once",
    schedule_value: str = "60",
    task_id: str = "",
) -> str:
    """
    Create, list, or cancel scheduled tasks and reminders.

    Args:
        action: "create", "list", or "cancel".
        prompt: Task or reminder prompt to execute when due (required for "create").
        schedule_type: "once" (duration like "5m" or ISO datetime), "interval" (e.g. "30m"), or "daily" ("HH:MM").
        schedule_value: Schedule value matching schedule_type.
        task_id: Task ID to cancel (required for "cancel").

    Returns:
        JSON string with keys: success, result, error.
    """
    try:
        from nexus_brain.scheduler import get_task_scheduler

        sched = get_task_scheduler()
        act = (action or "").strip().lower()

        if act == "create":
            if not prompt.strip():
                return json.dumps({"success": False, "result": None, "error": "prompt is required"})
            task = sched.schedule(prompt=prompt, schedule_type=schedule_type, schedule_value=schedule_value)
            return json.dumps({"success": True, "result": task.to_dict(), "error": None})

        if act == "list":
            tasks = [t.to_dict() for t in sched.list_tasks(include_inactive=False)]
            return json.dumps({"success": True, "result": tasks, "error": None})

        if act == "cancel":
            if not task_id.strip():
                return json.dumps({"success": False, "result": None, "error": "task_id is required"})
            ok = sched.cancel(task_id.strip())
            return json.dumps({
                "success": ok,
                "result": f"Cancelled {task_id}" if ok else None,
                "error": None if ok else f"Active task '{task_id}' not found",
            })

        return json.dumps({
            "success": False,
            "result": None,
            "error": f"Unknown action '{action}'. Expected create, list, or cancel.",
        })
    except Exception as e:
        return json.dumps({"success": False, "result": None, "error": str(e)})
