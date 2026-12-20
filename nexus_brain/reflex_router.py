"""
NEXUS AI v4.0 — Zero-LLM Reflex Router, Phonetic Matcher & 'Did You Mean?'
Merged from potlakai/nus-companion (reflex/router.js, reflex/soundslike.js, did-you-mean.js).

Handles instant deterministic voice/text commands without waiting for an LLM,
recovers from Whisper STT mishearings ('NordPad' -> Notepad, 'oogle crome' -> Google Chrome),
and splits multi-action utterances safely ('open Notepad and snap left').
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

_ROUTINE_TRIGGER_CACHE: Optional[List[Dict[str, Any]]] = None
_ROUTINE_TRIGGER_CACHE_AT: float = 0.0

_VERB_PREFIX_RE = re.compile(
    r"^\s*(?:(?:hey|ok|okay|so|um+|uh+|please|pls|nexus|nus|can you|could you|would you|can u)[\s,]+)*"
    r"(?:open(?: up)?|launch|start|go to|switch to|bring up|pull up|close|quit)\s+(?:the\s+|my\s+|a\s+|an\s+)?",
    re.I,
)
_TAIL_NOISE_RE = re.compile(
    r"\s+(?:app|application|program|window|for me|please|now|real quick)[\s.,!?]*$",
    re.I,
)

_VERBS_CLAUSE = (
    r"(?:can you |could you |please |lets |let's |now )*"
    r"(?:open|launch|start|search|google|look up|type|write|create|make|close|switch|"
    r"snap|move|take|go to|play|pause|mute|turn|add|remember|remind|what|help|show|"
    r"teach|walk me|guide me|explain|maximize|minimize|keep me off|block|let me back|"
    r"lower|raise|dim|brighten|lock|set|unmute|check|skip)"
)
_CLAUSE_SPLIT_RE = re.compile(
    rf"\s*(?:[,.;!?]+\s+(?={_VERBS_CLAUSE}\b)|(?:,?\s*\band then\b|,?\s*\bthen\b|,?\s*\band\b)\s+(?={_VERBS_CLAUSE}\b))",
    re.I,
)

_COURTESY_PREFIX_RE = re.compile(
    r"^(?:(?:hey|hi|ok|okay|yo|please|pls|nexus|jarvis|can you|could you|would you|tell me|check)\s+)+",
    re.I,
)
_COURTESY_SUFFIX_RE = re.compile(r"[\s,!?.]+(?:please|now|right now|for me)[\s,!?.]*$", re.I)

QUICK_COMMANDS: Tuple[str, ...] = (
    "pause",
    "play",
    "next song",
    "previous track",
    "turn the volume up",
    "turn the volume down",
    "mute",
    "unmute",
    "dim screen",
    "lock my pc",
    "what time is it",
    "what's today's date",
    "battery level",
    "cpu usage",
    "take a screenshot",
    "new tab",
    "close tab",
    "minimize this window",
    "maximize this window",
    "snap left",
    "snap right",
    "morning brief",
    "what's due today",
    "where did i leave off",
)

COMMON_SITES: Dict[str, str] = {
    "youtube": "https://www.youtube.com",
    "gmail": "https://mail.google.com",
    "github": "https://github.com",
    "reddit": "https://www.reddit.com",
    "instagram": "https://www.instagram.com",
    "claude": "https://claude.ai",
    "chatgpt": "https://chatgpt.com",
    "calendar": "https://calendar.google.com",
    "drive": "https://drive.google.com",
    "docs": "https://docs.google.com",
    "linkedin": "https://www.linkedin.com",
    "amazon": "https://www.amazon.com",
    "netflix": "https://www.netflix.com",
    "spotify": "https://open.spotify.com",
    "x": "https://x.com",
    "twitter": "https://x.com",
}

DEFAULT_APPS: List[Dict[str, str]] = [
    {"name": "Notepad", "aliases": "notepad, note pad, notes, nordpad"},
    {"name": "Google Chrome", "aliases": "chrome, google chrome, browser"},
    {"name": "Microsoft Edge", "aliases": "edge, microsoft edge"},
    {"name": "Visual Studio Code", "aliases": "vscode, vs code, code, visual studio code"},
    {"name": "Calculator", "aliases": "calculator, calc"},
    {"name": "File Explorer", "aliases": "explorer, files, file explorer"},
    {"name": "Terminal", "aliases": "terminal, powershell, cmd, command prompt"},
    {"name": "Spotify", "aliases": "spotify, music"},
    {"name": "Microsoft Word", "aliases": "word, winword, microsoft word"},
    {"name": "Microsoft Excel", "aliases": "excel, spreadsheet, microsoft excel"},
]


def _squash(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def levenshtein(a: str, b: str) -> int:
    m, n = len(a), len(b)
    if not m:
        return n
    if not n:
        return m
    prev = list(range(n + 1))
    for i in range(1, m + 1):
        cur = [i]
        for j in range(1, n + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost))
        prev = cur
    return prev[n]


def similarity(a: str, b: str) -> float:
    x, y = _squash(a), _squash(b)
    if not x or not y:
        return 0.0
    return 1.0 - levenshtein(x, y) / max(len(x), len(y))


def _app_spoken_names(app: Dict[str, str]) -> List[str]:
    names = [app.get("name", "")]
    aliases = app.get("aliases", "")
    if aliases:
        names.extend(p.strip() for p in aliases.split(","))
    return [n for n in names if len(_squash(n)) >= 4]


def sounds_like_app(
    clause: str,
    apps: Optional[Sequence[Dict[str, str]]] = None,
    min_score: float = 0.6,
    margin: float = 0.1,
) -> Optional[Dict[str, Any]]:
    """
    Match a spoken 'open <garbled>' clause against known apps using edit distance.
    Returns {'app': app_dict, 'score': float, 'heard': str} or None.
    """
    text = (clause or "").strip()
    m = _VERB_PREFIX_RE.match(text)
    if not m:
        return None
    heard = _TAIL_NOISE_RE.sub("", text[m.end():]).strip(".,!? ")
    if len(_squash(heard)) < 4 or len(heard.split()) > 3:
        return None

    catalog = list(apps) if apps is not None else DEFAULT_APPS
    heard_sq = _squash(heard)
    scored: List[Dict[str, Any]] = []
    for app in catalog:
        top = 0.0
        for name in _app_spoken_names(app):
            top = max(top, similarity(heard, name))
            first = _squash(name.split()[0])
            if first == heard_sq and _squash(name) != heard_sq:
                top = max(top, 0.92)
        scored.append({"app": app, "score": top, "heard": heard})

    scored.sort(key=lambda r: (-r["score"], len(r["app"].get("name", ""))))
    if not scored or scored[0]["score"] < min_score:
        return None

    best = scored[0]
    best_sq = _squash(best["app"].get("name", ""))
    for rival in scored[1:]:
        rival_sq = _squash(rival["app"].get("name", ""))
        if not (best_sq.startswith(rival_sq) or rival_sq.startswith(best_sq)):
            if best["score"] - rival["score"] < margin:
                return None
            break
    return best


def suggest_did_you_mean(
    heard: str,
    apps: Optional[Sequence[Dict[str, str]]] = None,
    recent: Optional[Sequence[str]] = None,
    limit: int = 3,
) -> List[Dict[str, str]]:
    """Offer up to 3 'Did you mean ...?' recovery choices on noisy STT input."""
    cleaned = re.sub(r"\s+", " ", re.sub(r"[^a-z0-9\s'.]", " ", (heard or "").lower())).strip()
    if not cleaned:
        return []
    m = _VERB_PREFIX_RE.match(cleaned)
    target = _TAIL_NOISE_RE.sub("", cleaned[m.end():] if m else cleaned).strip()

    candidates: List[Tuple[float, str, str]] = []
    seen = set()

    def _add(score: float, label: str, command: str) -> None:
        key = command.lower()
        if key not in seen:
            seen.add(key)
            candidates.append((score, label, command))

    for app in (apps if apps is not None else DEFAULT_APPS):
        best = max((similarity(target, n) for n in _app_spoken_names(app)), default=0.0)
        if best >= 0.5:
            _add(best, f"Open {app['name']}", f"open {app['name']}")

    for site_key, _url in COMMON_SITES.items():
        score = similarity(target, site_key)
        if score >= 0.55:
            _add(score, f"Open {site_key.title()}", f"open {site_key}")

    for qc in QUICK_COMMANDS:
        score = similarity(cleaned, qc)
        if score >= 0.55:
            _add(score, qc.capitalize(), qc)

    for prev in (recent or []):
        score = similarity(cleaned, prev)
        if score >= 0.5:
            _add(score, prev, prev)

    candidates.sort(key=lambda x: -x[0])
    return [{"label": lbl, "command": cmd} for _, lbl, cmd in candidates[:limit]]


def split_clauses(text: str) -> List[str]:
    """Split compound utterances ('open Chrome and snap left') without breaking phrases."""
    raw = (text or "").strip()
    if not raw:
        return []
    return [c.strip() for c in _CLAUSE_SPLIT_RE.split(raw) if c and c.strip()]


@dataclass
class ReflexDecision:
    intent: str
    tool_name: str
    tool_args: Dict[str, Any]
    confidence: float
    clause: str


_BROWSER_PROCS = frozenset(
    {"chrome.exe", "msedge.exe", "firefox.exe", "brave.exe", "opera.exe", "vivaldi.exe", "chrome", "msedge", "firefox", "brave"}
)


def _is_browser_foreground() -> bool:
    """Return True when a desktop browser is currently the foreground window."""
    try:
        from nexus_tools.screen_probe import get_foreground_window

        proc = str((get_foreground_window() or {}).get("process") or "").strip().lower()
        return proc in _BROWSER_PROCS
    except Exception:
        return False


class ReflexRouter:
    """Zero-LLM instant router for local reversible desktop actions."""

    def match_clause(
        self,
        clause: str,
        apps: Optional[Sequence[Dict[str, str]]] = None,
    ) -> Optional[ReflexDecision]:
        c = (clause or "").strip()
        low = c.lower()
        if not c or len(c.split()) > 20:
            return None

        # Normalize polite filler for clean single-intent commands (without stripping meaningful nouns)
        stripped = _COURTESY_SUFFIX_RE.sub("", _COURTESY_PREFIX_RE.sub("", low)).strip(" ?!.,")

        # 0. Deterministic undo reflex (0.1s instant)
        if re.fullmatch(r"(?:please\s+)?(?:undo\s+(?:that|last\s+(?:action|change)?|it)|revert\s+(?:last\s+(?:action|change)?|it)|ctrl\s*z|control\s*z)", stripped):
            return ReflexDecision("undo", "personal_ops", {"action": "undo"}, 0.99, c)

        # 0. Local time / date (0.1ms instant desktop clock; avoid timezones/scheduled events)
        if not re.search(r"\b(?:in|at|for|for the|meeting|event|due|timezone|alarm|timer|flight)\b", stripped):
            if re.fullmatch(r"(?:what(?:'s| is)?\s+(?:the\s+|current\s+)?)?(?:time\s+and\s+date|date\s+and\s+time)(?:\s+(?:is\s+it|now|today))?", stripped):
                return ReflexDecision("datetime", "__local_clock__", {"mode": "datetime"}, 0.96, c)
            if re.fullmatch(r"(?:what\s+time\s+is\s+it|what(?:'s| is)\s+(?:the\s+)?(?:current\s+)?time(?:\s+right\s+now)?|(?:current\s+)?time(?:\s+now)?)", stripped):
                return ReflexDecision("time_now", "__local_clock__", {"mode": "time"}, 0.96, c)
            if re.fullmatch(r"(?:what(?:'s| is)\s+(?:today'?s\s+)?(?:date|day(?:\s+of\s+the\s+week)?)|today'?s\s+date|what\s+day\s+is\s+(?:it|today)|what\s+date\s+is\s+(?:it|today)|current\s+date)", stripped):
                return ReflexDecision("date_today", "__local_clock__", {"mode": "date"}, 0.96, c)

        # 1. Media & Volume (single-intent only; never hijack "play <specific song>" or "mute after ...")
        m_vol = re.fullmatch(
            r"(?:(?:set|turn|put|change|adjust)\s+(?:the\s+)?)?volume\s*(?:to|at|=)?\s*(\d{1,3})\s*%?",
            stripped,
        )
        if m_vol:
            lvl = max(0, min(int(m_vol.group(1)), 100))
            return ReflexDecision("set_volume", "device_control", {"action": "media", "media_action": "set_volume", "level": lvl}, 0.96, c)
        if re.fullmatch(r"(?:(?:turn\s+(?:the\s+)?|raise\s+|increase\s+|pump\s+)?volume\s+up|turn\s+up\s+(?:the\s+)?volume|increase\s+(?:the\s+)?volume|raise\s+(?:the\s+)?volume|louder)", stripped):
            return ReflexDecision("volume_up", "device_control", {"action": "media", "media_action": "volume_up"}, 0.96, c)
        if re.fullmatch(r"(?:(?:turn\s+(?:the\s+)?|lower\s+|decrease\s+)?volume\s+down|turn\s+down\s+(?:the\s+)?volume|decrease\s+(?:the\s+)?volume|lower\s+(?:the\s+)?volume|quieter|softer)", stripped):
            return ReflexDecision("volume_down", "device_control", {"action": "media", "media_action": "volume_down"}, 0.96, c)
        if re.fullmatch(r"unmute(?:\s+(?:the\s+)?(?:audio|sound|volume|mic))?", stripped):
            return ReflexDecision("unmute", "device_control", {"action": "media", "media_action": "unmute"}, 0.96, c)
        if re.fullmatch(r"mute(?:\s+(?:the\s+)?(?:audio|sound|volume|pc|computer|it))?", stripped):
            return ReflexDecision("mute", "device_control", {"action": "media", "media_action": "mute"}, 0.96, c)
        if re.fullmatch(r"(?:pause|play|resume)(?:\s+(?:the\s+)?(?:music|audio|song|track|video|media|playback))?", stripped):
            return ReflexDecision("play_pause", "device_control", {"action": "media", "media_action": "play_pause"}, 0.95, c)
        if re.fullmatch(r"(?:next\s+(?:song|track)|skip(?:\s+(?:this\s+)?(?:song|track))?)", stripped):
            return ReflexDecision("next_track", "device_control", {"action": "media", "media_action": "next"}, 0.95, c)
        if re.fullmatch(r"(?:previous|prev|last)\s+(?:song|track)", stripped):
            return ReflexDecision("prev_track", "device_control", {"action": "media", "media_action": "previous"}, 0.95, c)

        # 2. Screen Brightness
        m_bright = re.fullmatch(
            r"(?:(?:set|turn|adjust|change)\s+(?:the\s+)?(?:screen\s+)?)?brightness\s*(?:to|at|=)?\s*(\d{1,3})\s*%?",
            stripped,
        )
        if m_bright:
            lvl = max(0, min(int(m_bright.group(1)), 100))
            return ReflexDecision("brightness_set", "device_control", {"action": "brightness", "level": lvl}, 0.95, c)
        if re.fullmatch(r"(?:dim\s+(?:the\s+)?(?:screen|display)|(?:lower|decrease)\s+(?:the\s+)?(?:screen\s+)?brightness|brightness\s+down)", stripped):
            return ReflexDecision("brightness_dim", "device_control", {"action": "brightness", "level": 30}, 0.94, c)
        if re.fullmatch(r"(?:brighten\s+(?:the\s+)?(?:screen|display)|(?:increase|raise)\s+(?:the\s+)?(?:screen\s+)?brightness|brightness\s+up)", stripped):
            return ReflexDecision("brightness_up", "device_control", {"action": "brightness", "level": 85}, 0.94, c)

        # 3. Lock PC
        if re.fullmatch(r"lock\s+(?:my\s+|the\s+)?(?:pc|computer|screen|workstation|laptop|windows)", stripped):
            return ReflexDecision("lock_pc", "device_control", {"action": "lock_pc"}, 0.96, c)

        # 4. Quick system check (battery, CPU)
        if re.fullmatch(r"(?:(?:what(?:'s| is)\s+(?:my\s+|the\s+)?|check\s+(?:my\s+|the\s+)?)?battery(?:\s+level|\s+percentage|\s+status)?|how\s+much\s+battery(?:\s+(?:do\s+i\s+have|is\s+left))?)", stripped):
            return ReflexDecision("battery_level", "system_monitor", {"metric": "battery"}, 0.95, c)
        if re.fullmatch(r"(?:(?:what(?:'s| is)\s+(?:my\s+|the\s+)?|check\s+(?:my\s+|the\s+)?)?cpu(?:\s+usage|\s+load)?)", stripped):
            return ReflexDecision("cpu_usage", "system_monitor", {"metric": "cpu"}, 0.95, c)

        # Focus guard shortcuts
        if re.search(r"\b(?:keep me off|block|no more)\b.*\b(?:reels|instagram|tiktok|shorts|twitter|x|socials?)\b", low) or re.search(r"\b(?:ok\s+)?let me back\b", low):
            return ReflexDecision("focus_guard", "focus_guard", {"command": c}, 0.95, c)

        # Window management / quick desktop hotkeys
        if re.search(r"\b(?:snap|slide|move)\b.*\bleft\b", low):
            return ReflexDecision("snap_left", "window_manager", {"action": "snap_left"}, 0.94, c)
        if re.search(r"\b(?:snap|slide|move)\b.*\bright\b", low):
            return ReflexDecision("snap_right", "window_manager", {"action": "snap_right"}, 0.94, c)
        if re.search(r"^(?:please\s+)?maximi[sz]e\b", low):
            return ReflexDecision("maximize", "window_manager", {"action": "maximize"}, 0.9, c)
        if re.search(r"^(?:please\s+)?minimi[sz]e\b", low):
            return ReflexDecision("minimize", "window_manager", {"action": "minimize"}, 0.9, c)
        if re.fullmatch(r"(?:please\s+)?(?:close|exit)\s+(?:this|the|current|active)?\s*(?:window|app|application)", stripped):
            return ReflexDecision("close_window", "desktop_automation", {"action": "hotkey", "text": "alt+f4"}, 0.95, c)
        if re.fullmatch(r"(?:please\s+)?(?:open\s+)?(?:a\s+)?new\s+tab(?:\s+please)?", stripped):
            return ReflexDecision("new_tab", "desktop_automation", {"action": "hotkey", "text": "ctrl+t"}, 0.95, c)
        if re.fullmatch(r"(?:please\s+)?close\s+(?:this\s+|the\s+|current\s+)?tab(?:\s+please)?", stripped):
            return ReflexDecision("close_tab", "desktop_automation", {"action": "hotkey", "text": "ctrl+w"}, 0.95, c)
        # Browser-foreground 0-LLM tab & scroll reflexes (never hijack 'close <named> tab')
        if _is_browser_foreground():
            if re.fullmatch(r"(?:next|switch)\s+tab", stripped):
                return ReflexDecision("next_tab", "desktop_automation", {"action": "hotkey", "text": "ctrl+tab"}, 0.95, c)
            if re.fullmatch(r"(?:previous|prev|last)\s+tab", stripped):
                return ReflexDecision("prev_tab", "desktop_automation", {"action": "hotkey", "text": "ctrl+shift+tab"}, 0.95, c)
            if re.fullmatch(r"(?:reopen(?:\s+closed)?|undo\s+close)\s+tab", stripped):
                return ReflexDecision("reopen_tab", "desktop_automation", {"action": "hotkey", "text": "ctrl+shift+t"}, 0.95, c)
            if re.fullmatch(r"scroll\s+down(?:\s+a\s+(?:bit|little))?", stripped):
                return ReflexDecision("scroll_down", "desktop_automation", {"action": "scroll_down", "scroll_amount": -5}, 0.94, c)
            if re.fullmatch(r"scroll\s+up(?:\s+a\s+(?:bit|little))?", stripped):
                return ReflexDecision("scroll_up", "desktop_automation", {"action": "scroll_up", "scroll_amount": 5}, 0.94, c)
        if re.fullmatch(r"(?:please\s+)?(?:switch|next|change)\s+(?:window|app|application)", stripped):
            return ReflexDecision("switch_window", "desktop_automation", {"action": "hotkey", "text": "alt+tab"}, 0.94, c)

        # Chief of staff shortcuts
        if re.search(r"\b(?:morning brief|daily brief|my brief|what'?s on my plate|my agenda)\b", low):
            return ReflexDecision("brief", "chief_of_staff", {"action": "brief"}, 0.9, c)
        if re.search(r"\b(?:my quests?|daily quests?|today'?s quests?)\b", low):
            return ReflexDecision("quests", "chief_of_staff", {"action": "quest"}, 0.9, c)
        if re.search(r"\bwhere (?:did i|was i) leave off\b", low):
            return ReflexDecision("leftoff", "chief_of_staff", {"action": "leftoff"}, 0.9, c)

        # Quick note/document creation (single-intent)
        if re.fullmatch(r"(?:please\s+)?(?:create|make|open|start)\s+(?:a\s+)?(?:new\s+)?(?:note|file|document|doc)(?:\s+please)?", stripped):
            return ReflexDecision("new_note", "desktop_automation", {"action": "hotkey", "text": "ctrl+n"}, 0.95, c)

        # Quick typing clause (single-intent) - preserves casing/punctuation from original clause
        m_type = re.match(r"^(?:please\s+)?(?:type|write)\s+(?:this\s+|the\s+following\s+)?(?P<txt>.+)$", c.strip(), re.I)
        if m_type:
            txt = m_type.group("txt").strip()
            # avoid hijacking complex instructions like "write a python script ..." (heuristic: long or has 'that/which/about')
            if txt and len(txt) <= 220 and not re.search(r"\b(?:script|program|code|function|essay|email\s+to|about|that|which|explain|summarize)\b", txt.lower()):
                return ReflexDecision("quick_type", "desktop_automation", {"action": "paste", "text": txt}, 0.94, c)

        def _is_meta_browser_query(query_text: str) -> bool:
            q_low = (query_text or "").strip().lower()
            if not q_low:
                return True
            if re.match(r"^(?:for\s+)?me\b", q_low):
                return True
            return bool(
                re.search(
                    r"\b(?:on\s+this|in\s+this|this\s+window|this\s+tab|chrome|browser|just\s+opened)\b",
                    q_low,
                )
            )

        # Direct real-browser search reflexes (zero-LLM, opens in user's default browser)
        m_yt = re.search(r"\b(?:search\s+(?:in|on)\s+youtube(?:\s+for)?|youtube\s+search(?:\s+for)?|search\s+youtube(?:\s+for)?)\s+(?P<q>.+)$", c, re.I)
        if m_yt:
            q = m_yt.group("q").strip().strip('"\'')
            if q and not _is_meta_browser_query(q):
                return ReflexDecision("youtube_search", "open_application", {"name": f"__url__https://www.youtube.com/results?search_query={__import__('urllib.parse').parse.quote_plus(q)}"}, 0.96, c)
        m_github = re.search(r"\bsearch\s+(?:in|on)\s+github(?:\s+for)?\s+(?P<q>.+)$", c, re.I)
        if m_github:
            q = m_github.group("q").strip().strip('"\'')
            if q and not _is_meta_browser_query(q):
                return ReflexDecision("github_search", "open_application", {"name": f"__url__https://github.com/search?q={__import__('urllib.parse').parse.quote_plus(q)}&type=repositories"}, 0.96, c)
        m_spotify = re.search(r"\bsearch\s+(?:in|on)\s+spotify(?:\s+for)?\s+(?P<q>.+)$", c, re.I)
        if m_spotify:
            q = m_spotify.group("q").strip().strip('"\'')
            if q and not _is_meta_browser_query(q):
                return ReflexDecision("spotify_search", "open_application", {"name": f"__url__https://open.spotify.com/search/{__import__('urllib.parse').parse.quote(q)}"}, 0.96, c)
        m_amazon = re.search(r"\bsearch\s+(?:in|on)\s+amazon(?:\s+for)?\s+(?P<q>.+)$", c, re.I)
        if m_amazon:
            q = m_amazon.group("q").strip().strip('"\'')
            if q and not _is_meta_browser_query(q):
                return ReflexDecision("amazon_search", "open_application", {"name": f"__url__https://www.amazon.com/s?k={__import__('urllib.parse').parse.quote_plus(q)}"}, 0.96, c)
        m_google = re.search(r"\b(?:google|search\s+(?:for|on\s+google|google\s+for)?|look\s+up)\s+(?P<q>.+)$", c, re.I)
        if m_google:
            if re.search(
                r"\b(?:my\s+(?:files?|emails?|inbox|drive|folder|folders|computer|pc|laptop|disk|memory|notes?|vault)|"
                r"in\s+(?:my\s+)?(?:files?|emails?|inbox|drive|folder|folders|memory|vault)|"
                r"(?:local|files?|folders?|emails?|memory|config\.json|\.py|\.txt|\.md|\.json|\.toml)\b)",
                c,
                re.I,
            ):
                return None
            q = m_google.group("q").strip().strip('"\'')
            # don't hijack "search in youtube/github/spotify/amazon ..." (already handled) or very generic desktop commands
            if q and not re.match(r"^(?:in|on)\s+(?:youtube|github|spotify|amazon)\b", q, re.I) and not re.search(r"\b(file|folder|window|app|computer|pc)\b", q, re.I):
                return ReflexDecision("google_search", "open_application", {"name": f"__url__https://www.google.com/search?q={__import__('urllib.parse').parse.quote_plus(q)}"}, 0.95, c)

        # Sites (open directly in user's real default browser)
        m_site = _VERB_PREFIX_RE.match(low)
        if m_site:
            target = _TAIL_NOISE_RE.sub("", low[m_site.end():]).strip(".,!? ")
            if target in COMMON_SITES:
                return ReflexDecision("open_site", "open_application", {"name": f"__url__{COMMON_SITES[target]}"}, 0.94, c)

        # Compiled 0-LLM routines with trigger phrases
        try:
            from nexus_memory.memory_store import get_memory_store
            global _ROUTINE_TRIGGER_CACHE, _ROUTINE_TRIGGER_CACHE_AT
            now = time.monotonic()
            if _ROUTINE_TRIGGER_CACHE is None or now - _ROUTINE_TRIGGER_CACHE_AT > 5.0:
                _ROUTINE_TRIGGER_CACHE = get_memory_store().list_routines()
                _ROUTINE_TRIGGER_CACHE_AT = now
            for row in _ROUTINE_TRIGGER_CACHE:
                phrases = __import__("json").loads(row.get("trigger_phrases_json") or "[]")
                for phrase in phrases:
                    p_low = str(phrase or "").strip().lower()
                    if p_low and (low == p_low or p_low in low):
                        return ReflexDecision(
                            "run_routine",
                            "task_runner",
                            {"action": "run_routine", "name": row["name"]},
                            0.97,
                            c,
                        )
        except Exception:
            pass

        # Phonetic app recovery ('NordPad' -> Notepad)
        # Bypass when compound action intents are present or no imperative launch verb is used
        compound_intents = (
            "search", "find", "play", "watch", "type", "click",
            "scroll", "navigate", "go to", "look up", "on this", "in this",
        )
        if any(intent in low for intent in compound_intents) or not re.search(r"\b(open|launch|start)\b", low):
            return None
        hit = sounds_like_app(c, apps=apps)
        if hit and hit["score"] >= 0.72:
            return ReflexDecision("open_app", "open_application", {"app_name": hit["app"]["name"]}, hit["score"], c)

        return None

    def route(self, utterance: str, apps: Optional[Sequence[Dict[str, str]]] = None) -> List[ReflexDecision]:
        clauses = split_clauses(utterance)
        if not clauses:
            return []
        decisions: List[ReflexDecision] = []
        for clause in clauses:
            dec = self.match_clause(clause, apps=apps)
            if dec is None:
                # Partial match in a multi-clause command is unsafe to execute as a chain.
                # Return empty so the orchestrator falls back to the planner.
                return [] if len(clauses) > 1 else []
            decisions.append(dec)
        return decisions
