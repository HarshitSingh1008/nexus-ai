"""
NEXUS AI v4.0 — Tool 39: Windows Device & Personal Utilities Control
Merged from OpenUltron (`server/pc_control.py`, `server/assistant_tools.py`).

Provides media/volume keys, WMI screen brightness, workstation lock, startup apps
inspection/toggling, old temp file cleanup, app-usage tracking summary, and safe
personal-folder file search (filtering secret files like .env / .pem / id_rsa).
"""

from __future__ import annotations

import ctypes
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

_MEDIA_VKS = {
    "play_pause": 0xB3,
    "next": 0xB0,
    "previous": 0xB1,
    "stop": 0xB2,
    "mute": 0xAD,
    "volume_down": 0xAE,
    "volume_up": 0xAF,
}

_SECRET_FILE_RE = re.compile(
    r"(\.env$|\.pem$|\.key$|\.pfx$|\.p12$|\.kdbx$|id_rsa|id_ed25519|password|passwd|secret|"
    r"credential|wallet|seed|recovery|cloud-keys|token)",
    re.I,
)
_USER_FOLDERS = ["Desktop", "Documents", "Downloads", "Pictures", "Videos", "Music"]
_SKIP_DIRS = {"node_modules", ".git", "__pycache__", ".venv", "venv", "AppData", "$RECYCLE.BIN"}


def _tap_vk(vk: int, times: int = 1) -> None:
    for _ in range(times):
        ctypes.windll.user32.keybd_event(vk, 0, 0, 0)
        ctypes.windll.user32.keybd_event(vk, 0, 2, 0)


def _find_user_files(name: str = "", kind: str = "", folder: str = "") -> List[Dict[str, Any]]:
    home = Path.home()
    chosen = [f for f in _USER_FOLDERS if folder and f.lower() == folder.strip().lower()] or _USER_FOLDERS
    roots = [home / n for n in chosen] + [p / n for p in home.glob("OneDrive*") for n in chosen]
    roots = [r for r in roots if r.is_dir()]

    words = [w for w in re.split(r"\W+", (name or "").lower()) if w]
    ext = "." + kind.strip(". ").lower() if kind and kind.strip(". ") else ""
    hits: List[tuple[float, Path]] = []
    scanned = 0
    for root in roots:
        base_depth = len(root.parts)
        for dirpath, dirs, files in os.walk(root):
            dirs[:] = [
                d for d in dirs
                if d not in _SKIP_DIRS and not d.startswith(".") and (len(Path(dirpath).parts) - base_depth) < 4
            ]
            for f in files:
                scanned += 1
                low = f.lower()
                if _SECRET_FILE_RE.search(low):
                    continue
                if ext and not low.endswith(ext):
                    continue
                if not all(w in low for w in words):
                    continue
                p = Path(dirpath) / f
                try:
                    hits.append((p.stat().st_mtime, p))
                except OSError:
                    pass
            if scanned > 60000:
                break
    hits.sort(reverse=True)
    out = []
    for i, (mtime, p) in enumerate(hits[:15], 1):
        try:
            rel = str(p.relative_to(home))
        except ValueError:
            rel = str(p)
        out.append(
            {
                "number": i,
                "path": str(p),
                "relative": rel,
                "modified": f"{datetime.fromtimestamp(mtime):%Y-%m-%d %H:%M}",
                "size_kb": round(p.stat().st_size / 1024),
            }
        )
    return out


def device_control(
    action: str,
    media_action: str = "play_pause",
    level: int = 50,
    name: str = "",
    kind: str = "",
    folder: str = "",
    day: str = "today",
    confirm: bool = False,
) -> str:
    """
    Control PC hardware/media/utilities safely: volume, media keys, brightness, lock PC,
    app usage, startup apps, temp cleanup, and personal user folder search.

    Args:
        action: "media", "brightness", "lock_pc", "app_usage", "startup_apps",
                "set_startup_app", "clean_temp_files", or "find_user_files".
        media_action: For action="media": play_pause, next, previous, stop, mute, volume_up, volume_down, set_volume.
        level: Volume or brightness level 0-100.
        name: App name (for set_startup_app) or filename keywords (for find_user_files).
        kind: File extension filter (e.g. "pdf", "docx") for find_user_files.
        folder: User folder filter (e.g. "Downloads") for find_user_files.
        day: Day string ("today", "yesterday", or YYYY-MM-DD) for app_usage.
        confirm: True to actually delete >24h temp files (False previews size).
    """
    act = (action or "").strip().lower()
    try:
        if act == "media":
            if sys.platform != "win32":
                return json.dumps({"success": False, "result": None, "error": "Media keys are Windows-only"})
            sub = (media_action or "play_pause").strip().lower().replace(" ", "_").replace("-", "_")
            if sub == "set_volume":
                lvl = max(0, min(int(level), 100))
                _tap_vk(_MEDIA_VKS["volume_down"], 50)
                _tap_vk(_MEDIA_VKS["volume_up"], round(lvl / 2))
                return json.dumps({"success": True, "result": f"Volume set to ~{lvl}%", "error": None})
            if sub in ("volume_up", "volume_down"):
                _tap_vk(_MEDIA_VKS[sub], 5)
                return json.dumps({"success": True, "result": f"Volume {'up' if sub == 'volume_up' else 'down'} 10%", "error": None})
            if sub in _MEDIA_VKS:
                _tap_vk(_MEDIA_VKS[sub], 1)
                return json.dumps({"success": True, "result": f"Executed media action: {sub}", "error": None})
            return json.dumps({"success": False, "result": None, "error": f"Unknown media_action '{media_action}'"})

        if act == "brightness":
            if sys.platform != "win32":
                return json.dumps({"success": False, "result": None, "error": "Brightness control is Windows-only"})
            lvl = max(0, min(int(level), 100))
            r = subprocess.run(
                [
                    "powershell",
                    "-NoProfile",
                    "-Command",
                    f"(Get-CimInstance -Namespace root/WMI -ClassName WmiMonitorBrightnessMethods | "
                    f"Invoke-CimMethod -MethodName WmiSetBrightness -Arguments @{{Timeout=1;Brightness={lvl}}}) | Out-Null",
                ],
                capture_output=True,
                text=True,
                timeout=15,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            if r.returncode == 0:
                return json.dumps({"success": True, "result": f"Brightness set to {lvl}%", "error": None})
            return json.dumps({"success": False, "result": None, "error": r.stderr.strip() or "Display does not support WMI brightness"})

        if act == "lock_pc":
            if sys.platform != "win32":
                return json.dumps({"success": False, "result": None, "error": "lock_pc is Windows-only"})
            ctypes.windll.user32.LockWorkStation()
            return json.dumps({"success": True, "result": "Workstation locked", "error": None})

        if act == "app_usage":
            from nexus_brain.app_tracker import usage

            return json.dumps({"success": True, "result": usage(day=day, top=10), "error": None})

        if act == "startup_apps":
            from nexus_tools.tools.t13_system_monitor import _get_startup_apps

            return json.dumps({"success": True, "result": _get_startup_apps(), "error": None})

        if act == "set_startup_app":
            if sys.platform != "win32":
                return json.dumps({"success": False, "result": None, "error": "Windows-only"})
            import winreg

            target = (name or "").strip().lower()
            if not target:
                return json.dumps({"success": False, "result": None, "error": "name is required"})
            from nexus_tools.tools.t13_system_monitor import _get_startup_apps

            hit = next((e for e in _get_startup_apps() if target in e["name"].lower()), None)
            if not hit:
                return json.dumps({"success": False, "result": None, "error": f"No startup entry matching '{name}'"})
            if hit["scope"] == "HKLM":
                return json.dumps({"success": False, "result": None, "error": f"'{hit['name']}' is system-wide (HKLM) and requires admin rights"})
            approved_key = r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run"
            enable = bool(level)  # non-zero enables, 0 disables (or bool)
            flag = (b"\x02" if enable else b"\x03") + b"\x00" * 11
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, approved_key) as k:
                winreg.SetValueEx(k, hit["name"], 0, winreg.REG_BINARY, flag)
            return json.dumps({"success": True, "result": f"{hit['name']} startup {'enabled' if enable else 'disabled'}", "error": None})

        if act == "clean_temp_files":
            cutoff = time.time() - 86400
            dirs = [Path(os.environ.get("TEMP", "")), Path(r"C:\Windows\Temp")]
            valid_dirs = [d for d in dict.fromkeys(dirs) if str(d) and d.exists()]
            if not confirm:
                total = count = 0
                for d in valid_dirs:
                    for root, _dirs, files in os.walk(d):
                        for f in files:
                            try:
                                st = os.stat(os.path.join(root, f))
                                if st.st_mtime < cutoff:
                                    total += st.st_size
                                    count += 1
                            except OSError:
                                pass
                return json.dumps({
                    "success": True,
                    "result": {"preview": True, "old_files": count, "reclaimable_mb": round(total / 2**20, 1)},
                    "error": None,
                })
            freed = deleted = 0
            for d in valid_dirs:
                for root, _dirs, files in os.walk(d):
                    for f in files:
                        fp = os.path.join(root, f)
                        try:
                            st = os.stat(fp)
                            if st.st_mtime < cutoff:
                                os.remove(fp)
                                freed += st.st_size
                                deleted += 1
                        except OSError:
                            pass
            return json.dumps({
                "success": True,
                "result": {"deleted": deleted, "freed_mb": round(freed / 2**20, 1)},
                "error": None,
            })

        if act == "find_user_files":
            return json.dumps({"success": True, "result": _find_user_files(name=name, kind=kind, folder=folder), "error": None})

        return json.dumps({"success": False, "result": None, "error": f"Unknown action '{action}'"})
    except Exception as e:
        return json.dumps({"success": False, "result": None, "error": f"{type(e).__name__}: {e}"})
