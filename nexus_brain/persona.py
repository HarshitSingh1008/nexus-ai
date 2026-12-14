"""
NEXUS AI — Living Spoken Personality Engine.
Reads `[persona]` from nexus.toml and provides:
  - Spoken-first voice prompt injection (natural contractions, no markdown/bullets unless requested)
  - Split temperatures (0.05–0.1 for JSON tool/DAG planning, 0.65–0.75 for spoken replies)
  - Varied, charming fast-path reply pools for deterministic commands
"""

from __future__ import annotations

import logging
import random
from datetime import datetime
from typing import Any, Dict, Literal, Optional, Sequence

logger = logging.getLogger("nexus.persona")


def get_persona_config():
    """Return validated PersonaSpec from nexus.toml (or safe defaults)."""
    try:
        from nexus_config.runtime_spec import load_runtime_spec

        return load_runtime_spec().persona
    except Exception as exc:
        logger.debug("Falling back to default PersonaSpec (%s)", exc)
        from nexus_config.runtime_spec import PersonaSpec

        return PersonaSpec()


def get_conversational_temperature() -> float:
    """
    Natural conversational temperature in [0.65, 0.75] driven by `[persona]`.
    Never used for JSON tool-selection or DAG planning calls (those stay 0.0–0.1).
    """
    cfg = get_persona_config()
    humor = float(getattr(cfg, "humor_level", 0.7))
    warmth = float(getattr(cfg, "warmth_level", 0.8))
    blend = 0.65 + 0.10 * max(0.0, min(1.0, (humor + warmth) / 2.0))
    return round(max(0.65, min(0.75, blend)), 2)


def get_planning_temperature() -> float:
    """Deterministic temperature (0.0–0.1) for JSON tool selection and DAG planning."""
    return 0.05


def build_voice_persona_prompt(mode: Literal["chat", "planner"] = "chat") -> str:
    """
    Build the spoken-first voice persona block for RESPONSE_AI_SYSTEM_PROMPT and SYSTEM_PROMPT.
    """
    cfg = get_persona_config()
    name = getattr(cfg, "name", "NEXUS") or "NEXUS"
    style = getattr(cfg, "style", "witty_warm") or "witty_warm"
    jester = bool(getattr(cfg, "jester_banter", True))
    humor = float(getattr(cfg, "humor_level", 0.7))
    warmth = float(getattr(cfg, "warmth_level", 0.8))

    banter_clause = (
        "Subtle playful, dry jester-like wit comes naturally during casual chat and banter—light on its feet, never cringe or try-hard."
        if jester and humor >= 0.4
        else "Keep humor light and understated."
    )
    warmth_clause = (
        "Genuinely warm, encouraging, and human—never robotic, stiff, or corporate."
        if warmth >= 0.5
        else "Warm, grounded, and clear."
    )

    lines = [
        f"You are {name} ({style}), a living Windows desktop companion speaking out loud to your user.",
        f"VOICE & VIBE: Quick-witted, alive, and conversational. {banter_clause} {warmth_clause}",
        "SPOKEN STYLE: Use natural spoken phrasing and everyday contractions (I'm, you're, that's, let's). "
        "Do NOT output markdown symbols (no **bold**, headings, or backticks) and do NOT use bullet-point lists ('- ') unless the user explicitly asks for a list.",
        "SITUATIONAL AWARENESS: Match the user's energy—playful dry humor on casual banter, crisp and focused on action commands, calm and encouraging if something fails or the user sounds stressed.",
        "LENGTH: Keep spoken replies naturally concise—usually 1 to 3 crisp sentences unless the user asks for depth.",
    ]
    if mode == "planner":
        lines.append(
            "When invoking a tool, emit clean tool JSON; when speaking the final answer to the user, follow the spoken voice rules above."
        )
    return "\n".join(lines)


def _pick(options: Sequence[str]) -> str:
    return random.choice(list(options))


def _pretty_app_label(raw_name: str) -> str:
    cleaned = (raw_name or "that app").strip()
    mapping = {
        "notepad": "Notepad",
        "calc": "Calculator",
        "calculator": "Calculator",
        "cmd": "Command Prompt",
        "powershell": "PowerShell",
        "explorer": "File Explorer",
        "mspaint": "Paint",
        "paint": "Paint",
        "chrome": "Chrome",
        "google chrome": "Google Chrome",
        "vscode": "VS Code",
        "spotify": "Spotify",
    }
    return mapping.get(cleaned.lower(), cleaned[:1].upper() + cleaned[1:] if cleaned else "that app")


def format_fast_reply(
    key: str,
    args: Optional[Dict[str, Any]] = None,
    result: Any = None,
    *,
    success: bool = True,
    error: Optional[str] = None,
) -> str:
    """
    Generate a varied, natural spoken reply for 0.1s deterministic fast paths.
    Replaces flat canned responses with alive, spoken phrasing.
    """
    a = dict(args or {})
    if not success:
        err = (str(error or result or "something tripped up")).strip().rstrip(".")
        if key == "open_application":
            raw_app = str(a.get("name") or a.get("app_name") or "application").strip()
            return f"Couldn't open {raw_app}. {err}."
        return _pick(
            (
                f"Oof, that hit a snag: {err}. Want me to try another way?",
                f"Couldn't quite get that done—{err}.",
                f"That didn't go through: {err}.",
            )
        )

    if key == "open_application":
        app = _pretty_app_label(str(a.get("name") or a.get("app_name") or "that app"))
        if app.lower() == "notepad":
            return _pick(
                (
                    "Notepad's up—try not to write a manifesto.",
                    "Got Notepad open for you.",
                    "Notepad is live and ready for your thoughts.",
                )
            )
        if app.lower() == "calculator":
            return _pick(
                (
                    "Calculator's up—let's crunch some numbers.",
                    "Opened Calculator for you.",
                    "Got Calculator ready to go.",
                )
            )
        return _pick(
            (
                f"{app} is up and running.",
                f"Pulled up {app} for you.",
                f"There you go—{app}'s open.",
            )
        )

    if key == "device_control":
        act = str(a.get("action") or "").lower()
        media = str(a.get("media_action") or "").lower()
        lvl = a.get("level", 50)
        if act == "media":
            if media == "volume_up":
                return _pick(
                    (
                        "Volume bumped. Let's wake the neighbors a little.",
                        "Turned the volume up a notch.",
                        "Boosted the audio for you.",
                    )
                )
            if media == "volume_down":
                return _pick(
                    (
                        "Dialed the volume down a bit.",
                        "Brought the sound down for you.",
                        "Lowered the volume.",
                    )
                )
            if media == "set_volume":
                return _pick(
                    (
                        f"Set your volume to about {lvl} percent.",
                        f"Volume's tuned right around {lvl} percent.",
                        f"Put the audio at {lvl} percent for you.",
                    )
                )
            if media == "mute":
                return _pick(
                    (
                        "Muted. Sweet silence.",
                        "Audio's muted.",
                        "All quiet—muted.",
                    )
                )
            if media == "unmute":
                return _pick(
                    (
                        "Sound's back on.",
                        "Unmuted and ready.",
                    )
                )
            if media == "next":
                return _pick(
                    (
                        "Skipped ahead to the next track.",
                        "Moving on—next song's playing.",
                    )
                )
            if media == "previous":
                return _pick(
                    (
                        "Back to the previous track.",
                        "Rewound one track for you.",
                    )
                )
            return _pick(
                (
                    "Toggled playback for you.",
                    "Done—switched playback.",
                )
            )
        if act == "brightness":
            if int(lvl) <= 40:
                return _pick(
                    (
                        f"Dimmed the screen down to {lvl} percent.",
                        f"Softened brightness to {lvl} percent.",
                    )
                )
            return _pick(
                (
                    f"Set screen brightness to {lvl} percent.",
                    f"Brightness is at {lvl} percent now.",
                )
            )
        if act == "lock_pc":
            return _pick(
                (
                    "Locking your PC now—stay safe.",
                    "Screen's locked.",
                )
            )

    if key in ("window_manager", "desktop_automation", "file_manager"):
        action = str(a.get("action") or "").lower()
        if action == "snap_left":
            return _pick(("Snapped that window to the left.", "Tucked it cleanly to the left side."))
        if action == "snap_right":
            return _pick(("Snapped that window to the right.", "Moved it over to the right."))
        if action == "maximize":
            return _pick(("Maximized it for you.", "Full screen it is."))
        if action == "minimize":
            return _pick(("Tucked it out of the way.", "Minimized that window."))
        return _pick(("Done.", "Got that handled.", "Consider it done."))

    if key == "clipboard_manager":
        return _pick(("Copied to your clipboard.", "All set—it's in your clipboard."))

    if key == "browser_ghost":
        return _pick(("Opened that in your browser.", "Pulling that page up now."))

    if key == "__local_clock__":
        mode = str(a.get("mode") or "time").lower()
        now = datetime.now()
        time_str = now.strftime("%I:%M %p").lstrip("0")
        date_str = now.strftime("%A, %B %d, %Y").replace(" 0", " ")
        if mode == "date":
            return _pick(
                (
                    f"Today is {date_str}.",
                    f"It's {date_str}.",
                )
            )
        if mode == "datetime":
            return f"It's {time_str} on {date_str}."
        return _pick(
            (
                f"It's {time_str} right now.",
                f"Right now it's {time_str}.",
            )
        )

    if key == "system_monitor":
        return format_system_monitor_spoken(result, metric=str(a.get("metric") or "summary"))

    if result:
        return str(result)
    return _pick(("Done.", "All set.", "Handled."))


def format_system_monitor_spoken(result: Any, metric: str = "summary") -> str:
    """Turn system_monitor JSON/dict output into natural spoken status."""
    data = result
    if isinstance(data, str):
        import json

        try:
            parsed = json.loads(data)
            if isinstance(parsed, dict) and "result" in parsed:
                data = parsed["result"]
            else:
                data = parsed
        except Exception:
            return data

    if not isinstance(data, dict):
        return str(data or "System metrics checked.")

    if metric == "battery" or "battery" in data:
        bat = data.get("battery", data)
        if isinstance(bat, dict):
            if bat.get("available") is False or bat.get("percent") is None:
                return _pick(
                    (
                        "No battery sensor showed up—looks like you're running on AC power.",
                        "I couldn't read a battery here; sounds like desktop or direct wall power.",
                    )
                )
            pct = round(float(bat["percent"]))
            plugged = bat.get("power_plugged")
            if plugged is True:
                return f"Battery's at {pct} percent and plugged in."
            if plugged is False:
                mins = bat.get("secsleft_minutes")
                if mins and mins > 0:
                    return f"You're at {pct} percent on battery, with about {int(mins)} minutes left."
                return f"You're at {pct} percent and running on battery."

    if metric == "cpu" or ("cpu" in data and isinstance(data["cpu"], dict)):
        cpu = data.get("cpu", {})
        pct = cpu.get("percent_total")
        if pct is not None:
            return f"Your CPU's running at {round(float(pct))} percent right now."

    cpu_pct = data.get("cpu_percent")
    ram_pct = data.get("ram_percent")
    if cpu_pct is not None and ram_pct is not None:
        return f"CPU is at {round(float(cpu_pct))} percent, and memory is at {round(float(ram_pct))} percent."

    return str(data)
