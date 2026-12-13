"""
NEXUS AI v4.0 — Tool 21: Calendar management (iCal + Google Calendar).
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Reads and writes calendar events via iCal files and Google Calendar API.
"""

import json
import logging
import os
import re
import time
import urllib.parse
import webbrowser
from pathlib import Path
from typing import Optional, List, Dict, Any
from datetime import datetime, date, timedelta

logger = logging.getLogger("nexus.tool.calendar_manager")

_ICS_CACHE: Dict[str, Any] = {"url": "", "ts": 0.0, "events": []}
_ICS_CACHE_TTL_S = 300.0


def _unfold_ics_lines(raw_text: str) -> List[str]:
    """Unfold RFC 5545 folded lines (CRLF/LF followed by space or tab)."""
    lines: List[str] = []
    for raw_line in raw_text.replace("\r\n", "\n").split("\n"):
        if raw_line.startswith((" ", "\t")) and lines:
            lines[-1] += raw_line[1:]
        else:
            lines.append(raw_line)
    return lines


def _parse_ics_dt(val: str) -> Optional[datetime]:
    """Parse common ICS date/datetime strings (YYYYMMDD, YYYYMMDDTHHMMSS[Z])."""
    cleaned = val.strip().rstrip("Z")
    for fmt in ("%Y%m%dT%H%M%S", "%Y%m%dT%H%M", "%Y%m%d", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(cleaned, fmt)
        except ValueError:
            continue
    try:
        dt = datetime.fromisoformat(val.strip().replace("Z", "+00:00"))
        return dt.replace(tzinfo=None)
    except Exception:
        return None


def _parse_ics_text(raw_text: str, upcoming_only: bool = False, days_ahead: int = 7, max_events: int = 20) -> List[Dict[str, Any]]:
    """Pure-Python VEVENT parser supporting standard .ics feeds without requiring icalendar package."""
    events: List[Dict[str, Any]] = []
    current: Optional[Dict[str, Any]] = None
    now = datetime.now()
    cutoff = now + timedelta(days=days_ahead) if upcoming_only else None

    for line in _unfold_ics_lines(raw_text):
        stripped = line.strip()
        if stripped == "BEGIN:VEVENT":
            current = {"summary": "", "description": "", "location": "", "start": "", "end": "", "uid": "", "status": ""}
            continue
        if stripped == "END:VEVENT" and current is not None:
            start_dt = _parse_ics_dt(current.get("start", "")) if current.get("start") else None
            if upcoming_only and start_dt is not None:
                if start_dt < now or (cutoff and start_dt > cutoff):
                    current = None
                    continue
            events.append(current)
            current = None
            if len(events) >= max_events:
                break
            continue
        if current is None or ":" not in stripped:
            continue
        key_part, value = stripped.split(":", 1)
        key_name = key_part.split(";", 1)[0].upper()
        value = value.replace("\\n", "\n").replace("\\,", ",").replace("\\;", ";")
        if key_name == "SUMMARY":
            current["summary"] = value
        elif key_name == "DESCRIPTION":
            current["description"] = value
        elif key_name == "LOCATION":
            current["location"] = value
        elif key_name == "DTSTART":
            dt = _parse_ics_dt(value)
            current["start"] = dt.isoformat(sep=" ") if dt else value
        elif key_name == "DTEND":
            dt = _parse_ics_dt(value)
            current["end"] = dt.isoformat(sep=" ") if dt else value
        elif key_name == "UID":
            current["uid"] = value
        elif key_name == "STATUS":
            current["status"] = value

    events.sort(key=lambda e: e.get("start", ""))
    return events


def _escape_ics_text(text: str) -> str:
    return (text or "").replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def _parse_flexible_dt(dt_str: Optional[str], default: datetime) -> datetime:
    if not dt_str:
        return default
    try:
        dt = datetime.fromisoformat(dt_str.strip().replace("Z", "+00:00"))
        return dt.replace(tzinfo=None)
    except Exception:
        pass
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(dt_str.strip(), fmt)
        except ValueError:
            continue
    return _parse_ics_dt(dt_str) or default


def calendar_manager(
    action: str,
    ical_path: Optional[str] = None,
    summary: str = "",
    description: str = "",
    start_time: Optional[str] = None,
    end_time: Optional[str] = None,
    location: str = "",
    days_ahead: int = 7,
    max_events: int = 20,
    ics_url: Optional[str] = None,
    open_browser: bool = True,
) -> str:
    """
    Manage calendar events: read, create, list upcoming, sync Google ICS, or pre-fill Google Calendar.
    
    Use this tool when: The user asks about their schedule, wants to create
    a calendar event, fetch Google Calendar ICS events, or check upcoming appointments.
    
    Args:
        action: One of: "read_ical", "create_ical", "list_upcoming", "google_ics", "open_google_event"
        ical_path: Path to .ics file (for "read_ical", "create_ical", "list_upcoming").
        summary: Event title/summary (for "create_ical", "open_google_event").
        description: Event description.
        start_time: Start time in ISO format.
        end_time: End time in ISO format.
        location: Event location.
        days_ahead: Days to look ahead for "list_upcoming" / "google_ics".
        max_events: Maximum events to return.
        ics_url: Secret/public Google Calendar ICS URL (defaults to GOOGLE_CALENDAR_ICS env var).
        open_browser: Open pre-filled event URL in browser (for "open_google_event").
    
    Returns:
        JSON string with keys:
          - success (bool): Whether the operation succeeded.
          - result (any): Event list, URL, or confirmation.
          - error (str or null): Error message if failed.
    """
    start = time.perf_counter()
    max_events = min(max(max_events, 1), 100)
    
    try:
        if action == "read_ical":
            if not ical_path:
                return json.dumps({"success": False, "result": None, "error": "ical_path required"})
            
            p = Path(ical_path)
            if not p.exists():
                return json.dumps({"success": False, "result": None, "error": f"File not found: {ical_path}"})
            
            return _read_ical(p, max_events)
        
        elif action == "create_ical":
            if not ical_path:
                return json.dumps({"success": False, "result": None, "error": "ical_path required"})
            if not summary:
                return json.dumps({"success": False, "result": None, "error": "summary required"})
            
            return _create_ical(ical_path, summary, description, start_time, end_time, location)
        
        elif action == "list_upcoming":
            if ical_path:
                p = Path(ical_path)
                if p.exists():
                    return _read_ical(p, max_events, upcoming_only=True, days_ahead=days_ahead)
            env_ics = ics_url or os.getenv("GOOGLE_CALENDAR_ICS", "")
            if env_ics:
                return _fetch_google_ics(env_ics, days_ahead, max_events)
            return json.dumps({
                "success": True, "result": [],
                "error": None,
                "metadata": {"note": "No calendar file or GOOGLE_CALENDAR_ICS configured. Use ical_path or set GOOGLE_CALENDAR_ICS."}
            })
        
        elif action == "google_ics":
            target_url = ics_url or os.getenv("GOOGLE_CALENDAR_ICS", "")
            if not target_url:
                return json.dumps({
                    "success": False, "result": None,
                    "error": "GOOGLE_CALENDAR_ICS is not configured and no ics_url was provided."
                })
            return _fetch_google_ics(target_url, days_ahead, max_events)

        elif action == "open_google_event":
            if not summary:
                return json.dumps({"success": False, "result": None, "error": "summary required"})
            return _open_google_event(summary, description, start_time, end_time, location, open_browser=open_browser)
        
        else:
            return json.dumps({
                "success": False, "result": None,
                "error": f"Unknown action: '{action}'. Valid: read_ical, create_ical, list_upcoming, google_ics, open_google_event"
            })
    
    except Exception as e:
        logger.error(f"calendar_manager error: {e}", exc_info=True)
        return json.dumps({
            "success": False, "result": None,
            "error": f"{type(e).__name__}: {e}"
        })


def _fetch_google_ics(ics_url: str, days_ahead: int, max_events: int) -> str:
    """Fetch and parse a Google Calendar secret/public ICS feed with 5-minute TTL cache."""
    now_mono = time.monotonic()
    if (
        _ICS_CACHE.get("url") == ics_url
        and (now_mono - float(_ICS_CACHE.get("ts", 0.0))) < _ICS_CACHE_TTL_S
        and isinstance(_ICS_CACHE.get("raw"), str)
    ):
        raw_text = _ICS_CACHE["raw"]
        cached = True
    else:
        cached = False
        try:
            import httpx
            resp = httpx.get(ics_url, timeout=15.0, follow_redirects=True)
            resp.raise_for_status()
            raw_text = resp.text
        except ImportError:
            import urllib.request
            with urllib.request.urlopen(ics_url, timeout=15) as r:
                raw_text = r.read().decode("utf-8", errors="replace")
        _ICS_CACHE.update({"url": ics_url, "ts": now_mono, "raw": raw_text})

    events = _parse_ics_text(raw_text, upcoming_only=True, days_ahead=days_ahead, max_events=max_events)
    return json.dumps({
        "success": True,
        "result": events,
        "error": None,
        "metadata": {"count": len(events), "days_ahead": days_ahead, "cached": cached, "source": "google_ics"},
    })


def _open_google_event(
    summary: str,
    description: str,
    start_time: Optional[str],
    end_time: Optional[str],
    location: str,
    open_browser: bool = True,
) -> str:
    """Build (and optionally open) a pre-filled Google Calendar event creation URL."""
    now = datetime.now().replace(second=0, microsecond=0)
    dt_start = _parse_flexible_dt(start_time, now + timedelta(hours=1))
    dt_end = _parse_flexible_dt(end_time, dt_start + timedelta(hours=1))
    fmt = "%Y%m%dT%H%M%S"
    params = {
        "action": "TEMPLATE",
        "text": summary,
        "dates": f"{dt_start.strftime(fmt)}/{dt_end.strftime(fmt)}",
    }
    if description:
        params["details"] = description
    if location:
        params["location"] = location
    url = f"https://calendar.google.com/calendar/render?{urllib.parse.urlencode(params)}"
    opened = False
    if open_browser:
        try:
            opened = bool(webbrowser.open(url))
        except Exception:
            opened = False
    return json.dumps({
        "success": True,
        "result": {"url": url, "opened": opened, "summary": summary},
        "error": None,
        "metadata": {"url": url, "opened": opened},
    })


def _read_ical(path: Path, max_events: int, upcoming_only: bool = False, days_ahead: int = 7) -> str:
    """Read events from an iCal (.ics) file using icalendar if installed, else pure-Python RFC5545 parser."""
    try:
        from icalendar import Calendar
    except ImportError:
        try:
            raw_text = path.read_text(encoding="utf-8", errors="replace")
            events = _parse_ics_text(raw_text, upcoming_only=upcoming_only, days_ahead=days_ahead, max_events=max_events)
            return json.dumps({
                "success": True,
                "result": events,
                "error": None,
                "metadata": {"count": len(events), "file": str(path), "parser": "builtin_rfc5545"},
            })
        except Exception as e:
            return json.dumps({"success": False, "result": None, "error": f"Failed to read iCal file: {e}"})
    
    try:
        with open(path, "rb") as f:
            cal = Calendar.from_ical(f.read())
        
        events = []
        now = datetime.now()
        cutoff = now + timedelta(days=days_ahead) if upcoming_only else None
        
        for component in cal.walk():
            if component.name == "VEVENT":
                event_start = component.get("dtstart")
                if event_start:
                    if hasattr(event_start, "dt"):
                        event_start = event_start.dt
                
                event_end = component.get("dtend")
                if event_end:
                    if hasattr(event_end, "dt"):
                        event_end = event_end.dt
                
                # Filter for upcoming events
                if upcoming_only and event_start:
                    cmp_start: Optional[datetime] = None
                    if isinstance(event_start, datetime):
                        cmp_start = event_start.replace(tzinfo=None)
                    elif isinstance(event_start, date):
                        cmp_start = datetime.combine(event_start, datetime.min.time())
                    if cmp_start and (cmp_start < now or (cutoff and cmp_start > cutoff)):
                        continue
                
                event = {
                    "summary": str(component.get("summary", "")),
                    "description": str(component.get("description", "")),
                    "location": str(component.get("location", "")),
                    "start": str(event_start) if event_start else "",
                    "end": str(event_end) if event_end else "",
                    "uid": str(component.get("uid", "")),
                    "status": str(component.get("status", "")),
                }
                events.append(event)
                
                if len(events) >= max_events:
                    break
        
        # Sort by start time
        events.sort(key=lambda e: e.get("start", ""))
        
        return json.dumps({
            "success": True,
            "result": events,
            "error": None,
            "metadata": {"count": len(events), "file": str(path)}
        })
    
    except Exception as e:
        return json.dumps({
            "success": False, "result": None,
            "error": f"Failed to read iCal file: {e}"
        })


def _create_ical(ical_path: str, summary: str, description: str, start_time: Optional[str], end_time: Optional[str], location: str) -> str:
    """Create a new iCal (.ics) file with an event (works with or without icalendar installed)."""
    try:
        from icalendar import Calendar, Event
        has_ical = True
    except ImportError:
        has_ical = False
    
    try:
        now = datetime.now().replace(microsecond=0)
        dt_start = _parse_flexible_dt(start_time, now)
        dt_end = _parse_flexible_dt(end_time, dt_start + timedelta(hours=1))
        uid = f"nexus-{int(time.time())}@nexus-ai"

        out = Path(ical_path)
        out.parent.mkdir(parents=True, exist_ok=True)

        if has_ical:
            cal = Calendar()
            cal.add("prodid", "-//NEXUS AI//Calendar//EN")
            cal.add("version", "2.0")
            event = Event()
            event.add("summary", summary)
            event.add("description", description)
            event.add("location", location)
            event.add("uid", uid)
            event.add("dtstart", dt_start)
            event.add("dtend", dt_end)
            event.add("dtstamp", now)
            cal.add_component(event)
            with open(out, "wb") as f:
                f.write(cal.to_ical())
        else:
            fmt = "%Y%m%dT%H%M%S"
            ics_lines = [
                "BEGIN:VCALENDAR",
                "VERSION:2.0",
                "PRODID:-//NEXUS AI//Calendar//EN",
                "BEGIN:VEVENT",
                f"UID:{uid}",
                f"DTSTAMP:{now.strftime(fmt)}",
                f"DTSTART:{dt_start.strftime(fmt)}",
                f"DTEND:{dt_end.strftime(fmt)}",
                f"SUMMARY:{_escape_ics_text(summary)}",
                f"DESCRIPTION:{_escape_ics_text(description)}",
                f"LOCATION:{_escape_ics_text(location)}",
                "END:VEVENT",
                "END:VCALENDAR",
                "",
            ]
            out.write_text("\r\n".join(ics_lines), encoding="utf-8")
        
        return json.dumps({
            "success": True,
            "result": f"Created calendar event: {summary}",
            "error": None,
            "metadata": {"path": ical_path, "summary": summary}
        })
    
    except Exception as e:
        return json.dumps({
            "success": False, "result": None,
            "error": f"Failed to create iCal file: {e}"
        })