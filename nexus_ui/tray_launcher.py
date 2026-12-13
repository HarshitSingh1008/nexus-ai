"""
NEXUS AI — Silent Background & System Tray Launcher (`pythonw`).

Starts the NEXUS AI desktop runtime cleanly with zero flashing console window
(`CREATE_NO_WINDOW`) and exposes an optional tray menu (`Show/Toggle HUD`,
`Toggle Stealth Mode`, `Quit`) when `pystray` + `Pillow` are available.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import subprocess
import sys
from typing import List, Optional


def _repo_root() -> Path:
    return Path(__file__).resolve().parent.parent


def resolve_silent_python() -> str:
    """Prefer `pythonw.exe` in the repo venv on Windows for zero console flicker."""
    root = _repo_root()
    candidates = (
        [root / "venv" / "Scripts" / "pythonw.exe", root / "venv" / "Scripts" / "python.exe"]
        if sys.platform == "win32"
        else [root / "venv" / "bin" / "python", Path(sys.executable)]
    )
    for cand in candidates:
        if cand.exists():
            return str(cand)
    return sys.executable


def launch_nexus_background(extra_args: Optional[List[str]] = None) -> subprocess.Popen:
    """Spawn `main.py --ui-mode web` silently without a console window."""
    root = _repo_root()
    py_exe = resolve_silent_python()
    cmd = [py_exe, str(root / "main.py"), "--ui-mode", "web"] + list(extra_args or [])
    kwargs: dict = {"cwd": str(root)}
    if sys.platform == "win32":
        kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000) | getattr(
            subprocess, "DETACHED_PROCESS", 0x00000008
        )
    return subprocess.Popen(cmd, **kwargs)


def _run_tray(proc: subprocess.Popen) -> int:
    try:
        from PIL import Image, ImageDraw
        import pystray
    except Exception:
        return proc.wait()

    img = Image.new("RGBA", (64, 64), (5, 10, 20, 255))
    draw = ImageDraw.Draw(img)
    draw.ellipse((8, 8, 56, 56), outline=(63, 211, 255, 255), width=4)
    draw.ellipse((20, 20, 44, 44), fill=(63, 255, 176, 255))

    def _quit(icon, _item):
        try:
            proc.terminate()
        except Exception:
            pass
        icon.stop()

    menu = pystray.Menu(
        pystray.MenuItem("NEXUS AI Active", None, enabled=False),
        pystray.MenuItem("Quit NEXUS AI", _quit),
    )
    icon = pystray.Icon("nexus-ai", img, "NEXUS AI", menu)
    icon.run()
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="NEXUS AI Silent Tray Launcher")
    parser.add_argument("--tray", action="store_true", help="Attach system tray icon if available")
    args, remainder = parser.parse_known_args()
    proc = launch_nexus_background(remainder)
    if args.tray:
        return _run_tray(proc)
    return 0


if __name__ == "__main__":
    sys.exit(main())
