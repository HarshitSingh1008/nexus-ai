"""
NEXUS AI v4.0 — Privacy-Preserving Windows App Usage Tracker
Merged from OpenUltron (`server/app_tracker.py`).

Samples the active foreground executable every 5s when the user is active
(idle limit: 120s via Win32 GetLastInputInfo). Never stores window titles so
private document names or email subjects are never leaked.
"""

from __future__ import annotations

import logging
import sqlite3
import sys
import threading
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional

from nexus_config.settings import APP_ROOT

logger = logging.getLogger("nexus.app_tracker")

DB_PATH = APP_ROOT / "db" / "app_usage.db"
INTERVAL_S = 5
IDLE_LIMIT_S = 120

FRIENDLY_APP_NAMES: Dict[str, str] = {
    "msedge": "Microsoft Edge",
    "chrome": "Google Chrome",
    "firefox": "Firefox",
    "brave": "Brave",
    "opera": "Opera",
    "code": "VS Code",
    "cursor": "Cursor",
    "devenv": "Visual Studio",
    "idea64": "IntelliJ IDEA",
    "pycharm64": "PyCharm",
    "windowsterminal": "Windows Terminal",
    "cmd": "Command Prompt",
    "powershell": "PowerShell",
    "pwsh": "PowerShell",
    "explorer": "File Explorer",
    "claude": "Claude",
    "winword": "Word",
    "excel": "Excel",
    "powerpnt": "PowerPoint",
    "outlook": "Outlook",
    "olk": "Outlook",
    "onenote": "OneNote",
    "teams": "Microsoft Teams",
    "ms-teams": "Microsoft Teams",
    "telegram": "Telegram",
    "whatsapp": "WhatsApp",
    "spotify": "Spotify",
    "vlc": "VLC",
    "notepad": "Notepad",
    "unity": "Unity",
    "slack": "Slack",
    "discord": "Discord",
    "zoom": "Zoom",
    "obs64": "OBS Studio",
    "photoshop": "Photoshop",
    "afterfx": "After Effects",
    "premiere": "Premiere Pro",
}

_IGNORE_EXES = {
    "lockapp",
    "searchhost",
    "shellexperiencehost",
    "startmenuexperiencehost",
    "applicationframehost",
}

_started = False
_lock = threading.Lock()
_stop_event = threading.Event()
_current = ""


def _connect(db_path: Optional[Path] = None) -> sqlite3.Connection:
    p = Path(db_path) if db_path else DB_PATH
    p.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(p), timeout=10, check_same_thread=False)
    con.execute(
        "CREATE TABLE IF NOT EXISTS usage "
        "(day TEXT, app TEXT, seconds INTEGER, PRIMARY KEY (day, app))"
    )
    return con


def foreground_app_name() -> Optional[str]:
    """Return friendly name of active foreground app (Windows), or None if idle/ignored."""
    if sys.platform != "win32":
        return None
    import ctypes
    import ctypes.wintypes as w
    import psutil

    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32

    class LASTINPUTINFO(ctypes.Structure):
        _fields_ = [("cbSize", w.UINT), ("dwTime", w.DWORD)]

    info = LASTINPUTINFO(cbSize=ctypes.sizeof(LASTINPUTINFO))
    if user32.GetLastInputInfo(ctypes.byref(info)):
        idle_ms = (kernel32.GetTickCount() - info.dwTime) & 0xFFFFFFFF
        if idle_ms / 1000.0 > IDLE_LIMIT_S:
            return None

    hwnd = user32.GetForegroundWindow()
    if not hwnd:
        return None
    pid = w.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    try:
        exe = psutil.Process(pid.value).name()
    except (psutil.Error, ValueError):
        return None
    key = exe.lower().removesuffix(".exe")
    if key in _IGNORE_EXES:
        return None
    return FRIENDLY_APP_NAMES.get(key, key.replace("_", " ").title())


def _sample_loop(stop_event: Optional[threading.Event] = None) -> None:
    global _current
    ev = stop_event or _stop_event
    con = _connect()
    try:
        while not ev.is_set():
            try:
                app = foreground_app_name()
                _current = app or ""
                if app:
                    with con:
                        con.execute(
                            "INSERT INTO usage VALUES (?, ?, ?) "
                            "ON CONFLICT(day, app) DO UPDATE SET seconds = seconds + ?",
                            (date.today().isoformat(), app, INTERVAL_S, INTERVAL_S),
                        )
            except Exception:
                logger.debug("App tracker sample failed", exc_info=True)
            if ev.wait(INTERVAL_S):
                break
    finally:
        con.close()


def start() -> None:
    """Start the background foreground app sampler once (Windows only)."""
    global _started
    with _lock:
        if _started or sys.platform != "win32":
            return
        _started = True
        _stop_event.clear()
    threading.Thread(target=_sample_loop, name="nexus-app-tracker", daemon=True).start()


def stop() -> None:
    """Stop the background foreground app sampler."""
    global _started
    with _lock:
        _stop_event.set()
        _started = False


class AppTracker:
    """Lifecycle & query wrapper around the foreground app SQLite sampler."""

    def __init__(self, db_path: Optional[Path] = None) -> None:
        self._db_path = Path(db_path) if db_path else None
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()

    def start(self) -> None:
        if self._db_path is None:
            start()
            return
        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                return
            if sys.platform != "win32":
                return
            self._stop_event.clear()
            self._thread = threading.Thread(
                target=_sample_loop,
                args=(self._stop_event,),
                name="nexus-app-tracker",
                daemon=True,
            )
            self._thread.start()

    def stop(self) -> None:
        if self._db_path is None:
            stop()
            return
        with self._lock:
            self._stop_event.set()
            self._thread = None

    def summary(self, days: int = 1, top: int = 12) -> List[Dict[str, Any]]:
        """Return aggregated foreground app usage `[{'app': ..., 'seconds': ...}]` over *days*."""
        n_days = max(1, min(int(days or 1), 90))
        since = (date.today() - timedelta(days=n_days - 1)).isoformat()
        con = _connect(self._db_path)
        try:
            rows = con.execute(
                "SELECT app, SUM(seconds) AS total_sec FROM usage "
                "WHERE day >= ? GROUP BY app ORDER BY total_sec DESC LIMIT ?",
                (since, max(1, min(int(top or 12), 50))),
            ).fetchall()
        finally:
            con.close()
        return [{"app": str(app_name), "seconds": int(sec or 0)} for app_name, sec in rows]


@lru_cache(maxsize=1)
def get_app_tracker() -> AppTracker:
    """Return the singleton AppTracker instance."""
    return AppTracker()


def record_sample(app_name: str, seconds: int = INTERVAL_S, day: Optional[date] = None, db_path: Optional[Path] = None) -> None:
    """Record a foreground app sample explicitly (used for testing/manual hooks)."""
    d = (day or date.today()).isoformat()
    with _connect(db_path) as con:
        con.execute(
            "INSERT INTO usage VALUES (?, ?, ?) "
            "ON CONFLICT(day, app) DO UPDATE SET seconds = seconds + ?",
            (d, app_name, int(seconds), int(seconds)),
        )


def usage(day: str = "today", top: int = 10, db_path: Optional[Path] = None) -> Dict[str, Any]:
    """Return per-app usage minutes for 'today', 'yesterday', or YYYY-MM-DD."""
    raw = str(day or "today").lower().strip()
    d = {"today": date.today(), "yesterday": date.today() - timedelta(days=1)}.get(raw)
    if d is None:
        try:
            d = date.fromisoformat(raw)
        except ValueError:
            d = date.today()

    con = _connect(db_path)
    try:
        rows = con.execute(
            "SELECT app, seconds FROM usage WHERE day = ? ORDER BY seconds DESC LIMIT ?",
            (d.isoformat(), max(1, min(int(top or 10), 30))),
        ).fetchall()
    finally:
        con.close()

    return {
        "day": d.isoformat(),
        "total_minutes": round(sum(s for _, s in rows) / 60),
        "apps": [{"app": a, "minutes": round(s / 60, 1)} for a, s in rows],
        "current_app": _current or None,
    }
