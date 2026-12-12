"""
NEXUS AI v4.0 — Focus Guard & Proctored Exam Detector
Merged from potlakai/nus-companion (reflex/focus-guard.js & win/examguard.js).

Features:
- Natural-language distraction blocker: 'keep me off Reels for 20 minutes',
  'block TikTok until I close Word', 'ok let me back'.
- Only inspects real browser processes whose title names a guarded feed.
- Prevents tools/reflexes from opening guarded sites while active (refuse_url).
- Detects LockDown Browser proctored exams (check_exam_lockdown).
"""

from __future__ import annotations

import re
import subprocess
import sys
import time
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Tuple
from urllib.parse import urlparse

DEFAULT_FEEDS = ["Instagram", "Reels", "TikTok", "Shorts"]
DEFAULT_MINUTES = 20
MAX_MINUTES = 480
BACK_WINDOW_SECONDS = 10 * 60

BROWSER_PROCESS_RE = re.compile(
    r"^(?:chrome|msedge|firefox|brave|opera|vivaldi|arc|waterfox)(?:\.exe)?$", re.I
)
EXAM_PROCESS_RE = re.compile(r"^lockdownbrowser(?:oem)?\.exe$", re.I)

_FEED_SPECS = [
    {"name": "Instagram", "feeds": ["Instagram", "Reels"], "words": ["instagram", "insta", "ig", "reels", "reel"], "hosts": ["instagram.com"]},
    {"name": "YouTube Shorts", "feeds": ["Shorts"], "words": ["youtube shorts", "shorts", "short"], "paths": [("youtube.com", "/shorts")]},
    {"name": "TikTok", "feeds": ["TikTok"], "words": ["tiktok", "tik tok", "ticktock"], "hosts": ["tiktok.com"]},
    {"name": "X", "feeds": ["X"], "words": ["twitter", "x", "x dot com"], "hosts": ["x.com", "twitter.com"], "title_re": re.compile(r"/ X(?:\s*[-|].*)?$|\bon X: |\bTwitter\b", re.I)},
]

_FEED_URLS = {
    "instagram": "https://www.instagram.com/",
    "reels": "https://www.instagram.com/reels/",
    "tiktok": "https://www.tiktok.com/",
    "shorts": "https://www.youtube.com/shorts/",
    "x": "https://x.com/",
}

_NUM_WORDS = {
    "a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "ten": 10, "fifteen": 15, "twenty": 20, "thirty": 30, "forty": 40,
    "forty-five": 45, "sixty": 60, "ninety": 90,
}

_STOP_RE = re.compile(r"\b(?:stop|turn off|disable|end|cancel)\s+(?:the\s+)?(?:focus\s*guard|guard|blocking)\b", re.I)
_BACK_RE = re.compile(r"\b(?:ok\s+|okay\s+|please\s+)?let me back(?:\s+(?:on|in))?\b", re.I)
_DUR_RE = re.compile(r"(?:for\s+)?(?:the\s+next\s+)?(\d+(?:\.\d+)?|half(?:\s+an)?|[a-z-]+)\s*(minutes?|mins?|m|hours?|hrs?|h)\b", re.I)
_UNTIL_RE = re.compile(r"\b(?:until|till)\s+(?:i\s+(?:close|quit|finish|am done with)\s+)?([a-z0-9][a-z0-9\s+.-]{1,30}?)(?:\s+is\s+closed)?$", re.I)


def is_browser_process(process_name: str) -> bool:
    return bool(BROWSER_PROCESS_RE.match((process_name or "").strip()))


def match_feed(title: str, feeds: Optional[List[str]] = None) -> Optional[str]:
    t = title or ""
    if not t:
        return None
    active = feeds or DEFAULT_FEEDS
    for f in active:
        spec = next((s for s in _FEED_SPECS if f.lower() in [x.lower() for x in s["feeds"]]), None)
        if spec and "title_re" in spec:
            if spec["title_re"].search(t):
                return f
            continue
        if re.search(rf"(?:^|[^a-z0-9]){re.escape(f)}(?![a-z0-9])", t, re.I):
            return f
    return None


def should_close_window(title: str, process_name: str, feeds: Optional[List[str]] = None) -> bool:
    return is_browser_process(process_name) and match_feed(title, feeds) is not None


def parse_duration_minutes(text: str) -> Optional[int]:
    m = _DUR_RE.search(text or "")
    if not m:
        return None
    raw_num, unit = m.group(1).lower().strip(), m.group(2).lower()
    if raw_num.startswith("half"):
        return 30
    try:
        val = float(raw_num)
    except ValueError:
        val = _NUM_WORDS.get(raw_num)
        if val is None:
            return None
    mins = val * 60 if unit.startswith("h") else val
    return max(1, min(MAX_MINUTES, round(mins)))


def check_exam_lockdown(tasklist_csv: Optional[str] = None) -> Optional[str]:
    """Return LockDown Browser process name if active, else None."""
    if tasklist_csv is None:
        if sys.platform != "win32":
            return None
        try:
            creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            res = subprocess.run(
                ["tasklist", "/FI", "IMAGENAME eq lockdownbrowser*", "/FO", "CSV", "/NH"],
                capture_output=True,
                text=True,
                timeout=4,
                creationflags=creationflags,
            )
            tasklist_csv = res.stdout or ""
        except Exception:
            return None
    for line in tasklist_csv.splitlines():
        m = re.match(r'^"([^"]+)"', line.strip())
        if m and EXAM_PROCESS_RE.match(m.group(1)):
            return m.group(1)
    return None


@dataclass
class FocusGuard:
    now_fn: Callable[[], float] = time.time
    active: bool = False
    feeds: List[str] = field(default_factory=lambda: list(DEFAULT_FEEDS))
    expires_at: float = 0.0
    until_app: str = ""
    last_closed_feed: str = ""
    last_closed_at: float = 0.0

    def handle_command(self, command: str) -> Dict[str, str]:
        cmd = (command or "").strip()
        now = self.now_fn()

        if _STOP_RE.search(cmd):
            self.active = False
            self.until_app = ""
            return {"status": "stopped", "message": "Focus guard turned off."}

        if _BACK_RE.search(cmd):
            self.active = False
            self.until_app = ""
            url = _FEED_URLS.get(self.last_closed_feed.lower(), "")
            if url and (now - self.last_closed_at) <= BACK_WINDOW_SECONDS:
                return {"status": "reopen", "url": url, "message": f"Letting you back on {self.last_closed_feed}."}
            return {"status": "stopped", "message": "Focus guard off."}

        # Extract specific feeds requested, or all default feeds
        chosen: List[str] = []
        low = cmd.lower()
        for spec in _FEED_SPECS:
            if any(re.search(rf"\b{re.escape(w)}\b", low) for w in spec["words"]):
                for f in spec["feeds"]:
                    if f not in chosen:
                        chosen.append(f)
        self.feeds = chosen or list(DEFAULT_FEEDS)

        mins = parse_duration_minutes(cmd)
        until_m = _UNTIL_RE.search(cmd) if mins is None else None
        if until_m:
            self.until_app = until_m.group(1).strip()
            self.expires_at = now + MAX_MINUTES * 60
            self.active = True
            return {"status": "active", "message": f"Guarding {', '.join(self.feeds)} until you close {self.until_app}."}

        dur = mins or DEFAULT_MINUTES
        self.until_app = ""
        self.expires_at = now + dur * 60
        self.active = True
        return {"status": "active", "message": f"Guarding {', '.join(self.feeds)} for {dur} minutes."}

    def check_window(self, title: str, process_name: str, open_processes: Optional[List[str]] = None) -> Dict[str, str]:
        if not self.active:
            return {"action": "none"}
        now = self.now_fn()
        if self.expires_at and now >= self.expires_at:
            self.active = False
            return {"action": "expired", "message": "Focus session ended."}
        if self.until_app and open_processes is not None:
            if not any(self.until_app.lower() in p.lower() for p in open_processes):
                self.active = False
                return {"action": "expired", "message": f"{self.until_app} closed; focus guard ended."}

        matched = match_feed(title, self.feeds) if is_browser_process(process_name) else None
        if matched:
            self.last_closed_feed = matched
            self.last_closed_at = now
            return {"action": "close_tab", "feed": matched}
        return {"action": "none"}

    def refuse_url(self, url: str) -> Optional[str]:
        """If active and URL belongs to a guarded feed, return refusal reason; else None."""
        if not self.active:
            return None
        if self.expires_at and self.now_fn() >= self.expires_at:
            self.active = False
            return None
        parsed = urlparse((url or "").lower())
        host = parsed.netloc.lstrip("www.")
        path = parsed.path or "/"
        for f in self.feeds:
            spec = next((s for s in _FEED_SPECS if f.lower() in [x.lower() for x in s["feeds"]]), None)
            if not spec:
                continue
            for h in spec.get("hosts", []):
                if host == h or host.endswith("." + h):
                    return f"{f} is guarded right now."
            for h, prefix in spec.get("paths", []):
                if (host == h or host.endswith("." + h)) and path.startswith(prefix):
                    return f"{f} is guarded right now."
        return None


_guard: Optional[FocusGuard] = None


def get_focus_guard() -> FocusGuard:
    global _guard
    if _guard is None:
        _guard = FocusGuard()
    return _guard
