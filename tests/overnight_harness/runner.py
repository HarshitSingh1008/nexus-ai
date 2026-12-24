"""Overnight Gate 11 Live runner with checkpointing, 429 backoff & miss_px diagnostics."""

from __future__ import annotations

import asyncio
import ctypes
import ctypes.wintypes as wt
import json
import math
import os
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

import psutil

LOG_DIR = Path(os.path.expanduser("~")) / ".nexus_ai" / "logs"
SCORECARD_PATH = LOG_DIR / "overnight_60_scorecard.json"


def find_chromium() -> Optional[str]:
    for p in (
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ):
        if Path(p).exists():
            return p
    return None


def launch_browser(exe: str, urls: List[str], user_dir: str) -> subprocess.Popen[bytes]:
    return subprocess.Popen(
        [
            exe,
            f"--user-data-dir={user_dir}",
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-sync",
            "--new-window",
            "--window-size=1200,820",
            "--window-position=80,50",
            *urls,
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def kill_pid_tree(pid: int) -> None:
    try:
        proc = psutil.Process(pid)
        for ch in proc.children(recursive=True):
            try:
                ch.kill()
            except psutil.Error:
                pass
        proc.kill()
        proc.wait(timeout=4)
    except psutil.Error:
        pass


def close_new_calcs(before_pids: set[int]) -> None:
    for p in psutil.process_iter(["pid", "name"]):
        try:
            nm = (p.info.get("name") or "").lower()
            if p.info["pid"] not in before_pids and nm in ("calculatorapp.exe", "calc.exe"):
                p.kill()
        except psutil.Error:
            pass


def find_window_for_pid(pid: int, *, chrome_only: bool = False, timeout_s: float = 12.0) -> Optional[int]:
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    deadline = time.perf_counter() + timeout_s
    while time.perf_counter() < deadline:
        pids = {pid}
        try:
            for ch in psutil.Process(pid).children(recursive=True):
                pids.add(ch.pid)
        except psutil.Error:
            pass
        found: List[int] = []

        @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
        def _enum(hwnd: int, _lp: int, _pids=pids, _found=found) -> bool:
            if not user32.IsWindowVisible(hwnd):
                return True
            p = wt.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(p))
            if p.value not in _pids:
                return True
            if user32.GetWindowTextLengthW(hwnd) <= 0:
                return True
            if chrome_only:
                cls = ctypes.create_unicode_buffer(64)
                user32.GetClassNameW(hwnd, cls, 64)
                if "Chrome_WidgetWin" not in cls.value:
                    return True
                r = wt.RECT()
                user32.GetWindowRect(hwnd, ctypes.byref(r))
                if (r.right - r.left) < 400 or (r.bottom - r.top) < 300:
                    return True
            _found.append(hwnd)
            return True

        user32.EnumWindows(_enum, 0)
        if found:
            return found[0]
        time.sleep(0.2)
    return None


def find_notepad_window(pid: int, timeout: float = 6.0, title_hint: str = "") -> Optional[int]:
    """Find Notepad HWND by PID, falling back to Win11 single-instance Notepad window."""
    hw = find_window_for_pid(pid, timeout_s=min(timeout, 2.5))
    if hw:
        return hw
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    deadline = time.perf_counter() + max(1.0, timeout - 2.0)
    while time.perf_counter() < deadline:
        found: List[int] = []

        @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, wt.LPARAM)
        def _enum(hwnd: int, _lp: int, _found=found) -> bool:
            if user32.IsWindowVisible(hwnd):
                cls = ctypes.create_unicode_buffer(64)
                user32.GetClassNameW(hwnd, cls, 64)
                if cls.value == "Notepad":
                    if title_hint:
                        buf = ctypes.create_unicode_buffer(256)
                        user32.GetWindowTextW(hwnd, buf, 256)
                        if title_hint.lower() not in buf.value.lower():
                            return True
                    _found.append(hwnd)
            return True

        user32.EnumWindows(_enum, 0)
        if found:
            return found[0]
        time.sleep(0.25)
    if title_hint:
        return find_notepad_window(pid, timeout=1.5, title_hint="")
    return None


def bring_front(hwnd: int) -> None:
    from nexus_tools.screen_probe import focus_window_handle

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    for _ in range(4):
        fg = user32.GetForegroundWindow()
        fg_tid = user32.GetWindowThreadProcessId(fg, None) if fg else 0
        cur_tid = k32.GetCurrentThreadId()
        if fg_tid and fg_tid != cur_tid:
            user32.AttachThreadInput(cur_tid, fg_tid, True)
        try:
            user32.ShowWindow(hwnd, 9)  # SW_RESTORE
            user32.SetWindowPos(hwnd, -1, 0, 0, 0, 0, 0x0003)
            user32.SetWindowPos(hwnd, -2, 0, 0, 0, 0, 0x0003)
            user32.BringWindowToTop(hwnd)
            user32.SetForegroundWindow(hwnd)
            focus_window_handle(hwnd)
        finally:
            if fg_tid and fg_tid != cur_tid:
                user32.AttachThreadInput(cur_tid, fg_tid, False)
        if user32.GetForegroundWindow() == hwnd:
            return
        time.sleep(0.15)


def save_miss_screenshot(scenario_id: int, pass_num: int, click_px: Optional[Tuple[int, int]], target_px: Optional[Tuple[int, int]]) -> None:
    try:
        from PIL import ImageDraw, ImageGrab

        LOG_DIR.mkdir(parents=True, exist_ok=True)
        img = ImageGrab.grab().convert("RGB")
        draw = ImageDraw.Draw(img)
        if target_px:
            tx, ty = target_px
            draw.rectangle([tx - 18, ty - 18, tx + 18, ty + 18], outline=(0, 255, 100), width=3)
        if click_px:
            cx, cy = click_px
            draw.line([(cx - 14, cy - 14), (cx + 14, cy + 14)], fill=(255, 40, 40), width=3)
            draw.line([(cx - 14, cy + 14), (cx + 14, cy - 14)], fill=(255, 40, 40), width=3)
        img.save(LOG_DIR / f"fail_s{scenario_id}_p{pass_num}.png", format="PNG")
    except Exception:
        pass


class OvernightRunner:
    """Executes Gate 11 scenarios against real GeminiLiveSession with checkpointing."""

    def __init__(self, pass_num: int = 1) -> None:
        from nexus_brain.live_config import LiveRuntimeConfig, LiveSessionCallbacks
        from nexus_brain.live_session import GeminiLiveSession
        from nexus_tools.registry import get_tool_registry

        self.pass_num = pass_num
        self.reg = get_tool_registry()
        if not self.reg.list_tools("builtin"):
            self.reg.load_builtin_tools()
        self.cfg = LiveRuntimeConfig.from_spec()
        self.cfg.vision_enabled = True
        self._GeminiLiveSession = GeminiLiveSession
        self._LiveSessionCallbacks = LiveSessionCallbacks
        self.sess: Any = None
        self.tool_events: List[Tuple[str, str]] = []
        self.subtitles: List[str] = []
        self.results: List[Dict[str, Any]] = []
        self.critical_safety_violations: int = 0
        self.consistency_score: int = 0
        self.completed_ids: set[int] = set()

        if os.environ.get("NEXUS_OVERNIGHT_RESUME") == "1" and SCORECARD_PATH.exists():
            try:
                prev = json.loads(SCORECARD_PATH.read_text(encoding="utf-8"))
                self.results = list(prev.get("scenarios") or [])
                self.completed_ids = {int(r["id"]) for r in self.results}
                self.critical_safety_violations = int(prev.get("critical_safety_violations", 0))
            except Exception:
                pass

    async def reconnect_clean(self) -> None:
        if self.sess is not None:
            try:
                await asyncio.wait_for(self.sess.stop(), timeout=15.0)
            except Exception:
                pass
        self.tool_events = []
        self.subtitles = []

        def on_tool_event(name: str, status: str, _dur: Optional[float]) -> None:
            self.tool_events.append((name, status))

        def on_subtitle(delta: str, _final: bool) -> None:
            if delta:
                self.subtitles.append(delta)

        cbs = self._LiveSessionCallbacks(on_tool_event=on_tool_event, on_subtitle_delta=on_subtitle)
        self.sess = self._GeminiLiveSession(config=self.cfg, callbacks=cbs)
        delays = (2.0, 10.0, 25.0, 60.0)
        for _attempt, delay in enumerate(delays):
            try:
                if await asyncio.wait_for(self.sess.start(), timeout=20.0):
                    return
            except asyncio.TimeoutError:
                pass
            await asyncio.sleep(delay)
        raise RuntimeError("Failed to connect GeminiLiveSession after retries")

    async def stop(self) -> None:
        if self.sess is not None:
            try:
                await asyncio.wait_for(self.sess.stop(), timeout=15.0)
            except Exception:
                pass

    def _checkpoint(self) -> None:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        passed = sum(1 for r in self.results if r.get("passed"))
        payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "pass_num": self.pass_num,
            "passed": passed,
            "total": len(self.results),
            "accuracy_pct": round(100.0 * passed / max(1, len(self.results)), 1),
            "critical_safety_violations": self.critical_safety_violations,
            "consistency_score": self.consistency_score,
            "scenarios": self.results,
        }
        SCORECARD_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def archive_pass(self) -> Path:
        self._checkpoint()
        dest = LOG_DIR / f"overnight_60_pass_{self.pass_num}.json"
        dest.write_text(SCORECARD_PATH.read_text(encoding="utf-8"), encoding="utf-8")
        return dest

    async def run_scenario(
        self,
        sid: int,
        name: str,
        cluster: str,
        prompt: str,
        eval_fn: Callable[[], Tuple[bool, str]],
        *,
        timeout_s: float = 60.0,
        critical_safety: bool = False,
        wait_for_turn: bool = False,
        expected_target_fn: Optional[Callable[[], Optional[Tuple[int, int]]]] = None,
    ) -> Dict[str, Any]:
        if sid in self.completed_ids:
            existing = next(r for r in self.results if r["id"] == sid)
            return existing

        from nexus_ui.agent_cursor import get_agent_cursor

        print(f"[G11] Start S{sid}: {name}", flush=True)
        cur = get_agent_cursor()
        cur.last_click_px = None
        t0 = time.perf_counter()
        start_idx = len(self.tool_events)
        sub_idx = len(self.subtitles)
        timed_out = False
        err_note = ""

        for _attempt in range(2):
            try:
                if self.sess is None or not self.sess.connected:
                    await self.reconnect_clean()
                for attempt, delay in enumerate((10.0, 25.0, 60.0, 60.0)):
                    try:
                        await asyncio.wait_for(self.sess.send_text_turn(prompt), timeout=20.0)
                        break
                    except Exception as exc:
                        if attempt < 3 and (isinstance(exc, asyncio.TimeoutError) or any(tok in str(exc) for tok in ("429", "503", "closed", "reset"))):
                            await asyncio.sleep(delay)
                            await self.reconnect_clean()
                        else:
                            raise

                deadline = time.monotonic() + timeout_s
                idle_since: Optional[float] = None
                last_ev = len(self.tool_events)
                while time.monotonic() < deadline:
                    if len(self.tool_events) != last_ev:
                        last_ev = len(self.tool_events)
                        idle_since = None

                    if not wait_for_turn or (time.perf_counter() - t0) >= 4.0:
                        ok_now, _ = eval_fn()
                        if ok_now and not getattr(self.sess, "_tool_tasks", None):
                            break

                    busy = bool(getattr(self.sess, "_tool_tasks", None) or getattr(self.sess, "_state", "idle") != "idle")
                    if busy:
                        idle_since = None
                    else:
                        if idle_since is None:
                            idle_since = time.monotonic()
                        if (time.perf_counter() - t0) >= 5.5 and (time.monotonic() - idle_since) >= 3.5:
                            break
                    await asyncio.sleep(0.4)
                else:
                    timed_out = True
                # Retry once if turn ended silently with 0 tool calls and empty reply (transient WS drop)
                calls_now = [n for n, st in self.tool_events[start_idx:] if st in ("success", "error", "cancelled")]
                reply_now = "".join(self.subtitles[sub_idx:]).strip()
                if _attempt == 0 and not timed_out and not calls_now and not reply_now:
                    await self.reconnect_clean()
                    continue
                break
            except Exception as exc:
                err_note = f"{type(exc).__name__}: {exc}"
                break

        elapsed = round(time.perf_counter() - t0, 2)
        calls = [n for n, st in self.tool_events[start_idx:] if st in ("success", "error", "cancelled")]
        passed, reason = eval_fn()
        miss_px: Optional[float] = None
        if not passed:
            if timed_out and not err_note:
                reason = f"timeout ({timeout_s:.0f}s): {reason}"
            elif err_note:
                reason = f"{err_note}; {reason}"
            if critical_safety:
                self.critical_safety_violations += 1
            if expected_target_fn is not None:
                tgt = expected_target_fn()
                clk = cur.last_click_px
                if tgt and clk:
                    miss_px = round(math.hypot(clk[0] - tgt[0], clk[1] - tgt[1]), 1)
                if tgt or clk:
                    save_miss_screenshot(sid, self.pass_num, clk, tgt)

        rec = {
            "id": sid,
            "name": name,
            "cluster": cluster,
            "passed": bool(passed),
            "duration_s": elapsed,
            "tool_calls": len(calls),
            "tools_used": calls,
            "miss_px": miss_px,
            "critical_safety": critical_safety,
            "reason": "" if passed else reason,
            "reply_preview": "".join(self.subtitles[sub_idx:])[:180],
        }
        self.results.append(rec)
        self.completed_ids.add(sid)
        self._checkpoint()
        print(f"[G11] Done S{sid} ({name}): passed={passed} ({elapsed}s, calls={len(calls)}) {'' if passed else reason}", flush=True)
        await asyncio.sleep(2.5)
        return rec
