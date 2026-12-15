"""Canonical action routers for consolidated web and personal operations."""

from __future__ import annotations

import asyncio
import json
from typing import Any, Dict, List, Optional


_WEB_ACTIONS = ("search", "fetch", "http_request", "weather", "browser_ghost")
_PERSONAL_ACTIONS = (
    "reminder",
    "chief_of_staff",
    "focus_guard",
    "email",
    "calendar",
    "approval",
)


async def web_tools(
    action: str,
    query: str = "",
    url: str = "",
    method: str = "GET",
    headers: Optional[Dict[str, str]] = None,
    body: Optional[str] = None,
    location: str = "",
    search_type: str = "text",
    max_results: int = 5,
    extract_links: bool = True,
    max_length: int = 10000,
    timeout: int = 30,
    browser_action: str = "open",
    selector: Optional[str] = None,
    text: Optional[str] = None,
    javascript: Optional[str] = None,
    fields: Optional[Dict[str, str]] = None,
    headless: bool = True,
    wait_seconds: float = 1.0,
    use_opera_gx: bool = False,
    persistent: Optional[bool] = None,
    files: Optional[List[str]] = None,
    max_depth: int = 10,
) -> str:
    """Search, fetch safely, make HTTP requests, check weather, or control a browser."""
    from nexus_tools.registry import get_tool_registry

    registry = get_tool_registry()
    operation = (action or "").strip().lower()
    if operation not in _WEB_ACTIONS:
        return _invalid_action(operation, _WEB_ACTIONS)

    if operation == "search":
        if not query.strip():
            return _missing("query", ("action", "query", "max_results", "search_type"))
        return await registry.execute(
            "web_search",
            {"query": query, "max_results": max_results, "search_type": search_type},
        )
    if operation == "fetch":
        if not url.strip():
            return _missing("url", ("action", "url", "extract_links", "max_length"))
        from nexus_tools.tools.t28_http_request import check_ssrf

        ssrf_error = await asyncio.to_thread(check_ssrf, url)
        if ssrf_error:
            return json.dumps({"success": False, "result": None, "error": ssrf_error})
        return await registry.execute(
            "web_fetch",
            {"url": url, "extract_links": extract_links, "max_length": max_length},
        )
    if operation == "http_request":
        if not url.strip():
            return _missing("url", ("action", "url", "method", "headers", "body", "timeout"))
        return await registry.execute(
            "http_request",
            {"url": url, "method": method, "headers": headers, "body": body, "timeout": timeout},
        )
    if operation == "weather":
        place = location or query
        if not place.strip():
            return _missing("location", ("action", "location", "query"))
        return await registry.execute("get_weather", {"location": place})
    return await registry.execute(
        "browser_ghost",
        {
            "action": browser_action,
            "url": url or None,
            "selector": selector,
            "text": text,
            "javascript": javascript,
            "fields": fields,
            "headless": headless,
            "wait_seconds": wait_seconds,
            "use_opera_gx": use_opera_gx,
            "persistent": persistent,
            "files": files,
            "max_depth": max_depth,
        },
    )


async def personal_ops(
    action: str,
    sub_action: str = "",
    prompt: str = "",
    schedule_type: str = "once",
    schedule_value: str = "60",
    task_id: str = "",
    title: str = "",
    due_date: str = "",
    category: str = "General",
    skill: str = "",
    goal: str = "",
    quest_numbers: Optional[List[int]] = None,
    text: str = "",
    tags: Optional[List[str]] = None,
    days_ahead: int = 7,
    command: str = "",
    url: str = "",
    email_action: str = "draft",
    to: Optional[str] = None,
    subject: str = "",
    body: str = "",
    attachment_paths: Optional[List[str]] = None,
    calendar_action: str = "open_google_event",
    ical_path: Optional[str] = None,
    description: str = "",
    start_time: Optional[str] = None,
    end_time: Optional[str] = None,
    location: str = "",
    max_events: int = 20,
    ics_url: Optional[str] = None,
    open_browser: bool = True,
    approval_action: str = "queue",
    action_type: str = "",
    permission_key: str = "",
    tier: str = "medium",
    action_id: str = "",
    approved: bool = False,
    remember: bool = False,
    response_text: str = "",
    payload: Optional[Dict[str, Any]] = None,
) -> str:
    """Manage reminders, briefs, focus, email/calendar drafts, and approvals."""
    from nexus_tools.registry import get_tool_registry

    registry = get_tool_registry()
    operation = (action or "").strip().lower()
    if operation not in _PERSONAL_ACTIONS:
        return _invalid_action(operation, _PERSONAL_ACTIONS)
    if operation == "reminder":
        return await registry.execute(
            "scheduler",
            {
                "action": sub_action or "create",
                "prompt": prompt,
                "schedule_type": schedule_type,
                "schedule_value": schedule_value,
                "task_id": task_id,
            },
        )
    if operation == "chief_of_staff":
        return await registry.execute(
            "chief_of_staff",
            {
                "action": sub_action or "brief",
                "title": title,
                "due_date": due_date,
                "category": category,
                "skill": skill,
                "goal": goal,
                "quest_numbers": quest_numbers,
                "text": text,
                "tags": tags,
                "days_ahead": days_ahead,
            },
        )
    if operation == "focus_guard":
        return await registry.execute(
            "focus_guard",
            {"action": sub_action or "command", "command": command, "url": url},
        )
    if operation == "email":
        return await registry.execute(
            "email_client",
            {
                "action": email_action,
                "to": to,
                "subject": subject,
                "body": body,
                "attachment_paths": attachment_paths,
            },
        )
    if operation == "calendar":
        return await registry.execute(
            "calendar_manager",
            {
                "action": calendar_action,
                "ical_path": ical_path,
                "summary": title or subject,
                "description": description or text,
                "start_time": start_time,
                "end_time": end_time,
                "location": location,
                "days_ahead": days_ahead,
                "max_events": max_events,
                "ics_url": ics_url,
                "open_browser": open_browser,
            },
        )
    return await registry.execute(
        "approval_guard",
        {
            "action": approval_action,
            "action_type": action_type,
            "description": description or text,
            "permission_key": permission_key,
            "tier": tier,
            "action_id": action_id,
            "approved": approved,
            "remember": remember,
            "response_text": response_text,
            "payload": payload,
        },
    )


def _invalid_action(action: str, valid_actions: tuple[str, ...]) -> str:
    return json.dumps(
        {
            "success": False,
            "result": None,
            "error": f"Unknown action '{action}'. Valid actions: {', '.join(valid_actions)}.",
            "valid_actions": list(valid_actions),
            "expected_parameters": ["action"],
            "missing_required": [],
        }
    )


def _missing(parameter: str, expected: tuple[str, ...]) -> str:
    return json.dumps(
        {
            "success": False,
            "result": None,
            "error": f"Missing required parameter: {parameter}.",
            "expected_parameters": list(expected),
            "missing_required": [parameter],
        }
    )
