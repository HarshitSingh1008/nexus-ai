"""
NEXUS AI v4.0 — Enterprise Autonomous Desktop Omni-Agent
Hardware: Intel i3 7th Gen · 12GB RAM · UHD 620 · Ollama + Groq API

Hardened boot sequence:
1. Parse command-line arguments
2. Initialize configuration and logging
3. Create runtime directories
4. Run health check
5. Initialize tool registry
6. Initialize memory subsystem
7. Initialize audio subsystem
8. Initialize agent orchestrator
9. Start the UI (GUI or headless)
10. Set up crash handler
11. Enter main loop
"""

import sys
import io
import os
import logging
import signal
import subprocess
import asyncio
from pathlib import Path
from typing import Dict, Any

# Configure Windows console UTF-8 encoding inside main() so importing main never
# wraps/closes an existing stdout/stderr capture stream (e.g. pytest).
def _configure_windows_stdio() -> None:
    if sys.platform.startswith("win"):
        if sys.stdout and hasattr(sys.stdout, "buffer") and getattr(sys.stdout, "encoding", "").lower() != "utf-8":
            sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
        if sys.stderr and hasattr(sys.stderr, "buffer") and getattr(sys.stderr, "encoding", "").lower() != "utf-8":
            sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8")

# ─── Boot Constants ──────────────────────────────────────────────────────────

NEXUS_VERSION = "5.5.4"
LOG_FORMAT = "%(asctime)s | %(name)-30s | %(levelname)-8s | %(message)s"


# ─── Ollama Auto-Start ────────────────────────────────────────────────────────


def _ensure_ollama_running(settings, logger) -> bool:
    """
    Start the local Ollama server if it is installed but not reachable.

    Ollama is the primary local LLM backend. When its server is not running
    (e.g. after a reboot before the tray app starts), every LLM call wastes
    seconds on connection timeouts before falling back to Groq. Starting it
    here removes those failures from the normal boot path.

    Returns True if Ollama is reachable afterwards.
    """
    import shutil
    import time
    import urllib.request

    base_url = getattr(settings, "OLLAMA_BASE_URL", "http://localhost:11434")

    def _reachable() -> bool:
        try:
            with urllib.request.urlopen(f"{base_url}/api/tags", timeout=2) as resp:
                return resp.status == 200
        except Exception:
            return False

    if _reachable():
        return True

    # Locate the Ollama executable
    exe = shutil.which("ollama")
    if not exe and sys.platform == "win32":
        local_app_data = os.environ.get("LOCALAPPDATA", "")
        if local_app_data:
            candidate = Path(local_app_data) / "Programs" / "Ollama" / "ollama.exe"
            if candidate.exists():
                exe = str(candidate)
    if not exe:
        logger.warning(
            "Ollama not reachable at %s and no ollama executable found. "
            "Install from https://ollama.ai — cloud fallback will be used meanwhile.",
            base_url,
        )
        return False

    logger.info("Ollama server not reachable — starting it now...")
    popen_kwargs = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
    if sys.platform == "win32":
        popen_kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        subprocess.Popen([exe, "serve"], **popen_kwargs)
    except Exception as e:
        logger.warning("Failed to start Ollama: %s", e)
        return False

    for _ in range(20):  # wait up to ~10s for the server to bind
        time.sleep(0.5)
        if _reachable():
            logger.info("Ollama server started and reachable at %s", base_url)
            return True

    logger.warning("Ollama started but not reachable within 10s at %s", base_url)
    return False


def acquire_single_instance_mutex(name: str = "Local\\NexusAI_Core_SingleInstance") -> tuple[bool, Any]:
    """Acquire a Windows named mutex to enforce single-instance interactive launch."""
    if sys.platform != "win32":
        return True, None
    try:
        import ctypes
        import ctypes.wintypes as w

        kernel32 = ctypes.windll.kernel32
        if hasattr(kernel32.CreateMutexW, "restype"):
            try:
                kernel32.CreateMutexW.argtypes = [w.LPVOID, w.BOOL, w.LPCWSTR]
                kernel32.CreateMutexW.restype = w.HANDLE
                kernel32.CloseHandle.argtypes = [w.HANDLE]
                kernel32.CloseHandle.restype = w.BOOL
            except Exception:
                pass
        handle = kernel32.CreateMutexW(None, False, name)
        last_err = kernel32.GetLastError()
        if last_err == 183:  # ERROR_ALREADY_EXISTS
            if handle:
                kernel32.CloseHandle(handle)
            return False, None
        return True, handle
    except Exception:
        return True, None


def assign_kill_on_close_job(proc: Any) -> Any:
    """Attach a Windows Job Object with JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE to a child process."""
    if sys.platform != "win32" or proc is None:
        return None
    proc_handle = getattr(proc, "_handle", None)
    if not proc_handle:
        return None
    try:
        import ctypes
        import ctypes.wintypes as w

        class IO_COUNTERS(ctypes.Structure):
            _fields_ = [
                ("ReadOperationCount", ctypes.c_uint64),
                ("WriteOperationCount", ctypes.c_uint64),
                ("OtherOperationCount", ctypes.c_uint64),
                ("ReadTransferCount", ctypes.c_uint64),
                ("WriteTransferCount", ctypes.c_uint64),
                ("OtherTransferCount", ctypes.c_uint64),
            ]

        class JOBOBJECT_BASIC_LIMIT_INFORMATION(ctypes.Structure):
            _fields_ = [
                ("PerProcessUserTimeLimit", ctypes.c_int64),
                ("PerJobUserTimeLimit", ctypes.c_int64),
                ("LimitFlags", w.DWORD),
                ("MinimumWorkingSetSize", ctypes.c_size_t),
                ("MaximumWorkingSetSize", ctypes.c_size_t),
                ("ActiveProcessLimit", w.DWORD),
                ("Affinity", ctypes.c_size_t),
                ("PriorityClass", w.DWORD),
                ("SchedulingClass", w.DWORD),
            ]

        class JOBOBJECT_EXTENDED_LIMIT_INFORMATION(ctypes.Structure):
            _fields_ = [
                ("BasicLimitInformation", JOBOBJECT_BASIC_LIMIT_INFORMATION),
                ("IoInfo", IO_COUNTERS),
                ("ProcessMemoryLimit", ctypes.c_size_t),
                ("JobMemoryLimit", ctypes.c_size_t),
                ("PeakProcessMemoryUsed", ctypes.c_size_t),
                ("PeakJobMemoryUsed", ctypes.c_size_t),
            ]

        kernel32 = ctypes.windll.kernel32
        if hasattr(kernel32.CreateJobObjectW, "restype"):
            try:
                kernel32.CreateJobObjectW.argtypes = [w.LPVOID, w.LPCWSTR]
                kernel32.CreateJobObjectW.restype = w.HANDLE
                kernel32.SetInformationJobObject.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD]
                kernel32.SetInformationJobObject.restype = w.BOOL
                kernel32.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
                kernel32.AssignProcessToJobObject.restype = w.BOOL
                kernel32.CloseHandle.argtypes = [w.HANDLE]
                kernel32.CloseHandle.restype = w.BOOL
            except Exception:
                pass
        job = kernel32.CreateJobObjectW(None, None)
        if not job:
            return None
        info = JOBOBJECT_EXTENDED_LIMIT_INFORMATION()
        # Allow sandboxed child processes (e.g. WebView2) to break away while still killing on job close
        info.BasicLimitInformation.LimitFlags = 0x2000 | 0x0800 | 0x1000
        ok = kernel32.SetInformationJobObject(
            job, 9, ctypes.byref(info), ctypes.sizeof(info)
        )
        if ok and kernel32.AssignProcessToJobObject(job, w.HANDLE(int(proc_handle))):
            return job
        kernel32.CloseHandle(job)
    except Exception:
        pass
    return None


def main():
    """
    NEXUS AI boot sequence.

    Called when running `python main.py` or `nexus run`.
    """
    _configure_windows_stdio()
    # ─── Step 0: Parse CLI arguments ─────────────────────────────────────────
    import argparse

    parser = argparse.ArgumentParser(
        description=f"NEXUS AI v{NEXUS_VERSION} — Autonomous Desktop Omni-Agent"
    )
    parser.add_argument(
        "--ui-mode",
        choices=["web", "overlay", "headless"],
        default="web",
        help="UI mode: web (default React/Three.js HUD), overlay (alias for web), headless (CLI)",
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        help="Run without GUI (CLI/text mode) - alias for --ui-mode headless",
    )
    parser.add_argument(
        "--verbose", "-v", action="store_true", help="Enable verbose debug logging"
    )
    parser.add_argument(
        "--health-only", action="store_true", help="Run health check and exit"
    )
    parser.add_argument(
        "--selftest", action="store_true", help="Run audio capture selftest and exit"
    )
    parser.add_argument(
        "--webview-only",
        action="store_true",
        help=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--webview-dev",
        action="store_true",
        help=argparse.SUPPRESS,
    )
    args = parser.parse_args()

    # Fast-path: when spawned as a frozen child process for the pywebview UI,
    # run the webview loop directly without re-running core boot.
    if args.webview_only:
        from nexus_ui.webview_app import run_webui

        sys.exit(run_webui(dev=args.webview_dev, debug=args.verbose))

    try:
        from nexus_tools.win_driver.errors import enable_dpi_awareness

        enable_dpi_awareness()
    except Exception:
        pass

    # Handle --headless alias
    if args.headless:
        args.ui_mode = "headless"

    _instance_mutex = None
    if not args.selftest and not args.health_only:
        acquired, _instance_mutex = acquire_single_instance_mutex()
        if not acquired:
            print("NEXUS AI is already running.")
            sys.exit(0)

    # ─── Step 1: Configure Logging ───────────────────────────────────────────
    log_level = logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(
        level=log_level,
        format=LOG_FORMAT,
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[
            logging.StreamHandler(sys.stdout),
        ],
    )
    logger = logging.getLogger("nexus.boot")
    logger.info("NEXUS AI v%s boot sequence starting...", NEXUS_VERSION)
    logger.info("Platform: %s | Python: %s", sys.platform, sys.version.split()[0])
    logger.info("UI mode: %s", args.ui_mode)

    # ─── Step 2: Initialize Configuration ────────────────────────────────────
    from nexus_config.settings import get_settings, APP_ROOT

    settings = get_settings()
    logger.info("Configuration loaded from %s", APP_ROOT / ".env")

    # ─── Step 3: Create Runtime Directories ──────────────────────────────────
    for d in ["temp", "crash_reports", "metrics", "synthesized_tools", "workflows"]:
        (APP_ROOT / d).mkdir(parents=True, exist_ok=True)
    logger.info("Runtime directories verified")

    # ─── Step 3.5: Ensure Ollama Server Only When Offline / No Groq Key ────────
    # When connected to the net with GROQ_API_KEY configured, cloud models run
    # directly with zero local Ollama probe blocking startup.
    if not settings.GROQ_API_KEY:
        _ensure_ollama_running(settings, logger)

    # ─── Step 4: Run Health Check ────────────────────────────────────────────
    from nexus_config.health_check import run_health_check, print_health_report

    health = run_health_check(fast=not args.health_only)

    if args.health_only:
        print_health_report(health)
        sys.exit(0 if health.ok else 1)

    if not health.ok:
        logger.warning(
            "Health check found issues (%d warnings, %d errors)",
            len(health.warnings),
            len(health.errors),
        )

    if health.degraded_subsystems:
        logger.info("Degraded subsystems: %s", ", ".join(health.degraded_subsystems))

    # ─── Step 5: Set Up Crash Handler ─────────────────────────────────────────
    def global_exception_handler(exc_type, exc_value, exc_traceback):
        """Handle uncaught exceptions by writing a crash report."""
        from nexus_config.crash_reporter import write_crash_report

        write_crash_report(exc_type, exc_value, exc_traceback)
        sys.__excepthook__(exc_type, exc_value, exc_traceback)

    sys.excepthook = global_exception_handler

    # ─── Step 7: Local-First Runtime Mode ────────────────────────────────────
    logger.info("Local-first runtime initialized (no cloud license check required)")

    # ─── Step 8-11: Initialize UI & Core Subsystems (Parallel for Fast Launch) ─
    overlay_proc = None
    _overlay_job = None
    overlay_integration = None
    if args.ui_mode in ("web", "overlay") and not args.selftest and not args.health_only:
        try:
            from nexus_overlay.core_integration import get_overlay_integration

            overlay_integration = get_overlay_integration()
            overlay_integration.initialize()
            overlay_integration.start()

            cmd = (
                [sys.executable, "--webview-only"]
                if getattr(sys, "frozen", False)
                else [sys.executable, "-m", "nexus_ui.webview_app"]
            )
            if args.webview_dev:
                cmd.append("--dev")
            from nexus_config.settings import APP_ROOT

            log_dir = APP_ROOT / "logs"
            log_dir.mkdir(parents=True, exist_ok=True)
            webview_stderr_path = log_dir / "webview_stderr.log"
            webview_stderr_fh = open(webview_stderr_path, "a", encoding="utf-8", errors="replace")
            overlay_proc = subprocess.Popen(
                cmd,
                stderr=webview_stderr_fh,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            overlay_proc_ref = [overlay_proc]
            import threading as _threading
            _proc_lock = _threading.Lock()
            if "--webview-only" not in cmd:
                _overlay_job = assign_kill_on_close_job(overlay_proc)
            logger.info("Web UI process launched early (PID: %d)", overlay_proc.pid)

            def _watch_webview_startup() -> None:
                import tempfile
                import time as _time

                deadline = _time.monotonic() + 25.0
                while _time.monotonic() < deadline:
                    with _proc_lock:
                        cur = overlay_proc_ref[0]
                    if cur is not None and cur.poll() is not None:
                        break
                    ws = getattr(overlay_integration, "_ws_server", None)
                    clients = getattr(ws, "_clients", None)
                    if clients and len(clients) > 0:
                        return
                    _time.sleep(0.5)

                with _proc_lock:
                    cur = overlay_proc_ref[0]
                rc = cur.poll() if cur is not None else None
                if rc is None:
                    ws = getattr(overlay_integration, "_ws_server", None)
                    clients = getattr(ws, "_clients", None)
                    if clients and len(clients) > 0:
                        return
                try:
                    tail = webview_stderr_path.read_text(encoding="utf-8", errors="replace").splitlines()[-15:]
                except Exception:
                    tail = []
                logger.warning(
                    "Web UI did not connect within 25s (rc=%s). webview_stderr.log tail:\n%s",
                    rc,
                    "\n".join(tail) if tail else "<empty>",
                )
                try:
                    retry_env = os.environ.copy()
                    retry_env["NEXUS_OVERLAY_STORAGE_DIR"] = tempfile.mkdtemp(prefix="nexus_wv2_")
                    new_proc = subprocess.Popen(
                        cmd,
                        env=retry_env,
                        stderr=webview_stderr_fh,
                        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                    )
                    with _proc_lock:
                        overlay_proc_ref[0] = new_proc
                    logger.info("Retried Web UI launch with fresh temp storage dir (PID: %d)", new_proc.pid)
                except Exception as retry_exc:
                    logger.warning("Web UI retry launch failed: %s", retry_exc)
                    return
                if rc is None and cur is not None:
                    try:
                        cur.terminate()
                        cur.wait(timeout=2)
                    except Exception:
                        pass

            _threading.Thread(
                target=_watch_webview_startup,
                daemon=True,
                name="nexus-webview-watchdog",
            ).start()
        except Exception as e:
            logger.warning("Early overlay launch skipped: %s", e)

    logger.info("Initializing tool registry...")
    try:
        from nexus_tools.registry import get_tool_registry

        registry = get_tool_registry()
        count = registry.load_builtin_tools()
        logger.info("Tool registry initialized with %d tools", count)
        try:
            from nexus_tools.mcp_client import get_mcp_manager

            mcp_loaded = get_mcp_manager().load_configured_servers()
            if mcp_loaded:
                logger.info("Connected %d configured MCP server(s)", len(mcp_loaded))
        except Exception as mcp_err:
            logger.debug("MCP server auto-load skipped: %s", mcp_err)
    except Exception as e:
        logger.error("Tool registry initialization failed: %s", e)
        sys.exit(1)

    # ─── Step 9: Initialize Memory Subsystem (Background Warmup) ────────────
    logger.info("Initializing memory subsystem (async warmup)...")
    try:
        from nexus_memory.vector_store import get_vector_store
        from nexus_memory.memory_store import get_memory_store

        store = get_vector_store()
        store.warmup_async()
        memory = get_memory_store()
        import threading
        if os.environ.get("NEXUS_DISTILL_CRASHED_SESSIONS", "0") == "1":
            threading.Thread(
                target=lambda: asyncio.run(memory.recover_crashed_sessions()),
                daemon=True,
                name="nexus-crash-recovery",
            ).start()
        memory.prune_old_artifacts(48.0)
        logger.info("Memory subsystem scheduled for background warmup")
        try:
            from nexus_brain.task_kernel import get_task_kernel
            task_kernel = get_task_kernel()
            import asyncio as _asyncio
            _asyncio.run(task_kernel.recover_crashed_layers())
            if overlay_integration is not None:
                async def _start_task_kernel_audio():
                    task_kernel.start_audio_bus()
                overlay_integration._run_coro_threadsafe(_start_task_kernel_audio())
        except Exception as exc:
            logger.debug("TaskKernel startup recovery skipped: %s", exc)
    except Exception as e:
        logger.warning("Memory subsystem initialized with in-memory fallback: %s", e)

    # ─── Step 10: Initialize Audio Subsystem ─────────────────────────────────
    # One shared TTS engine for the orchestrator and the overlay, so every
    # spoken reply uses the same working playback path.
    from nexus_audio.tts_engine import get_tts_engine

    tts_engine = get_tts_engine()
    if settings.ENABLE_TTS:
        tts_engine.warmup_async()
    try:
        from nexus_audio.capture import get_audio_capture

        get_audio_capture().warmup_async()
    except Exception:
        pass
    if settings.ENABLE_WAKE_WORD or settings.ENABLE_TTS:
        logger.info("Initializing audio subsystem...")
        logger.info(
            "Audio subsystem ready (TTS %s, background pre-warm started)",
            "enabled" if settings.ENABLE_TTS else "disabled in settings",
        )

    # ─── Step 11: Initialize Agent Orchestrator ──────────────────────────────
    logger.info("Initializing agent orchestrator...")
    try:
        from nexus_brain.orchestrator import get_orchestrator

        orchestrator = get_orchestrator()

        async def tool_executor(
            tool_name: str, tool_input: Dict[str, Any], is_ui: bool
        ) -> str:
            try:
                if tool_name == "__list_tools__":
                    return registry.format_for_prompt()
                result = await registry.execute(tool_name, tool_input, is_ui)
                return result
            except Exception as e:
                logger.error("Tool execution failed for '%s': %s", tool_name, e)
                return f"Error executing {tool_name}: {str(e)}"

        orchestrator.set_tool_executor(tool_executor)
        orchestrator.set_tts_engine(tts_engine)
        logger.info("Agent orchestrator ready")
    except Exception as e:
        logger.error("Agent orchestrator initialization failed: %s", e)
        sys.exit(1)

    # ─── Step 11b: Attach Core Components to Ring Overlay Integration ────────
    logger.info("Wiring ring overlay integration...")
    try:
        from nexus_overlay.core_integration import get_overlay_integration
        from nexus_audio.wake_word import get_wake_word_daemon

        if overlay_integration is None:
            overlay_integration = get_overlay_integration()
            overlay_started = False
        else:
            overlay_started = True

        wake_word_daemon = get_wake_word_daemon() if settings.ENABLE_WAKE_WORD else None

        overlay_integration.initialize(
            orchestrator=orchestrator,
            wake_word_daemon=wake_word_daemon,
            tts_engine=tts_engine,
        )

        if wake_word_daemon:
            try:
                wake_word_daemon.start()
                logger.info("Wake word daemon started")
            except Exception as e:
                logger.warning("Failed to start wake word daemon: %s", e)

        if not overlay_started:
            overlay_integration.start()
        logger.info("Ring overlay integration ready")
    except Exception as e:
        logger.warning("Ring overlay initialization failed (continuing without): %s", e)
        overlay_integration = None

    # ─── Step 11c: Start Persistent Task Scheduler ──────────────────────────
    try:
        from nexus_brain.scheduler import get_task_scheduler

        task_scheduler = get_task_scheduler()

        def _on_scheduled_task(task) -> None:
            if overlay_integration is not None:
                if getattr(overlay_integration, "_current_state", "idle") != "idle":
                    return
                overlay_integration._ws_server.send_message(
                    "system", f"Scheduled task running: {task.prompt}"
                )
                overlay_integration._run_coro_threadsafe(
                    overlay_integration._process_text_input(task.prompt, input_type="scheduled")
                )

        task_scheduler.set_pause_check(
            lambda: overlay_integration is not None
            and getattr(overlay_integration, "_current_state", "idle") != "idle"
        )
        task_scheduler.set_callback(_on_scheduled_task)
        if os.environ.get("NEXUS_ENABLE_SCHEDULER", "0") == "1":
            task_scheduler.start()
    except Exception as e:
        logger.warning("Task scheduler initialization failed: %s", e)

    # ─── Step 11d: Start Privacy-Safe Foreground App Tracker ────────────────
    app_tracker = None
    if not getattr(args, "health_only", False) and not getattr(args, "selftest", False):
        try:
            from nexus_brain.app_tracker import get_app_tracker

            app_tracker = get_app_tracker()
            app_tracker.start()
        except Exception as e:
            logger.debug("App tracker skipped: %s", e)

    # ─── Shutdown handler ───
    def _shutdown() -> None:
        """Clean up overlay and background services on exit."""
        try:
            try:
                from nexus_brain.task_kernel import get_task_kernel
                kernel = get_task_kernel()
                if overlay_integration is not None:
                    overlay_integration._run_coro_threadsafe(kernel.shutdown())
                else:
                    asyncio.run(kernel.shutdown())
            except Exception:
                pass
            try:
                from nexus_ui.agent_cursor import get_agent_cursor

                get_agent_cursor().shutdown()
            except Exception:
                pass
            from nexus_memory.memory_store import get_memory_store
            try:
                asyncio.run(get_memory_store().distill_and_delete_session())
            except Exception:
                pass
            from nexus_brain.scheduler import get_task_scheduler
            from nexus_tools.mcp_client import get_mcp_manager
            from nexus_overlay.websocket_server import get_ws_server
            from nexus_overlay.audio_tap import get_audio_tap_manager

            if app_tracker is not None:
                app_tracker.stop()
            get_task_scheduler().stop()
            asyncio.run(get_mcp_manager().close_all())
            ws = get_ws_server()
            if ws.is_running:
                ws.stop()
            audio = get_audio_tap_manager()
            audio.stop()
            if overlay_proc is not None and overlay_proc.poll() is None:
                overlay_proc.terminate()
                try:
                    overlay_proc.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    overlay_proc.kill()
            if _overlay_job is not None and sys.platform == "win32":
                try:
                    import ctypes
                    ctypes.windll.kernel32.CloseHandle(_overlay_job)
                except Exception:
                    pass
        except Exception as e:
            logging.getLogger("nexus.boot").debug("Shutdown cleanup error: %s", e)

    # ─── Step 12: Handle Ctrl+C Gracefully ──────────────────────────────────
    def signal_handler(sig, frame):
        logger.info("Shutdown signal received — cleaning up...")
        _shutdown()
        sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, signal_handler)

    # ─── Step 13: Print Boot Greeting ────────────────────────────────────────
    try:
        from nexus_brain.api_key_pool import get_api_key_pool
        _slots = get_api_key_pool().slot_count()
    except Exception:
        _slots = 0
    _mode = "Overlay" if getattr(args, "ui_mode", "web") != "headless" else "Headless"
    print()
    print("╔══════════════════════════════════════════════════════════╗")
    print("║  NEXUS AI v5.5 — Sovereign HUD · Dual-Brain Cloud Agent  ║")
    print(f"║  Runtime: {_mode:<8} · Active Key Slots: {_slots:<2}                ║")
    print("╚══════════════════════════════════════════════════════════╝")
    print()

    if health.warnings:
        print(f"  ({len(health.warnings)} warnings — run 'nexus health' for details)")

    def _format_effective_config_banner() -> str:
        from nexus_config.runtime_spec import load_runtime_spec
        from nexus_overlay.config import get_overlay_config

        spec = load_runtime_spec()
        ov_cfg = get_overlay_config()
        src = getattr(spec, "source_path", None) or "defaults"
        return (
            f"Effective runtime config (source={src}): "
            f"approval_mode={spec.agents.approval_mode} "
            f"desktop_control_mode={spec.agents.desktop_control_mode} "
            f"vision_enabled={spec.live.vision_enabled} "
            f"keyless_wake_word={spec.tools_and_memory.audio.keyless_wake_word_enabled} "
            f"always_on_top={ov_cfg.always_on_top}"
        )

    try:
        logger.info(_format_effective_config_banner())
    except Exception:
        pass

    # ─── Handle selftest ─────────────────────────────────────────────────────
    if args.selftest:
        import importlib
        import json as _json

        selftest_ok = True
        required_mods = (
            "nexus_tools.win_driver",
            "nexus_brain.live_config", "nexus_brain.live_audio", "nexus_brain.live_vision",
            "nexus_brain.hydra_pool", "nexus_brain.llm_providers",
            "nexus_overlay.control_handlers", "nexus_overlay.voice_input",
            "pyautogui", "pyscreeze", "pytweening", "pygetwindow", "pyperclip",
            "PIL", "win32com.client", "pythoncom", "pywintypes", "dotenv", "comtypes",
            "requests", "huggingface_hub", "faster_whisper",
            "sounddevice", "webrtcvad", "websockets", "httpx", "groq", "google.genai",
        )
        print("=== NEXUS AI --selftest ===")
        try:
            print(_format_effective_config_banner())
        except Exception as exc:
            print(f"[WARN] effective config banner failed: {exc}")

        for mod_name in required_mods:
            try:
                importlib.import_module(mod_name)
                print(f"[PASS] import {mod_name}")
            except Exception as exc:
                print(f"[FAIL] import {mod_name}: {exc}")
                selftest_ok = False

        try:
            from nexus_tools.registry import get_tool_registry

            reg_names = get_tool_registry().list_llm_tool_names()
            if len(reg_names) == 12:
                print(f"[PASS] ToolRegistry loaded {len(reg_names)} canonical tools")
            else:
                print(f"[FAIL] ToolRegistry expected 12 tools, got {len(reg_names)}: {reg_names}")
                selftest_ok = False
        except Exception as exc:
            print(f"[FAIL] ToolRegistry check exception: {exc}")
            selftest_ok = False

        try:
            from nexus_tools.uia_worker import COMTYPES_GEN_DIR
            from nexus_tools.tools.t32_screen_probe import screen_probe

            print(f"[INFO] COMTYPES_GEN_DIR={COMTYPES_GEN_DIR}")
            probe_res = _json.loads(screen_probe(action="foreground"))
            if probe_res.get("success"):
                print("[PASS] UIA screen_probe(action='foreground')")
            else:
                print(f"[FAIL] UIA screen_probe: {probe_res}")
                selftest_ok = False
        except Exception as exc:
            print(f"[FAIL] UIA screen_probe exception: {exc}")
            selftest_ok = False

        try:
            from nexus_brain.task_kernel import get_task_kernel

            kernel = get_task_kernel()
            asyncio.run(kernel.shutdown())
        except Exception:
            pass

        sys.exit(0 if selftest_ok else 1)

    # ─── Step 14: Start UI ──────────────────────────────────────────────────
    logger.info("Starting UI (%s mode)...", args.ui_mode)

    # Get or create persistent event loop for the orchestrator
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

    if args.ui_mode in ("web", "overlay") and not args.selftest and not args.health_only:
        _run_overlay_ui(
            orchestrator,
            overlay_integration,
            overlay_proc=overlay_proc_ref if "overlay_proc_ref" in locals() else overlay_proc,
            dev=bool(getattr(args, "webview_dev", False)),
        )
    else:
        _run_headless_ui(orchestrator, loop)

    # ─── Step 15: Shutdown ──────────────────────────────────────────────────
    _shutdown()
    logger.info("NEXUS AI shutdown complete.")


def _run_overlay_ui(orchestrator, overlay_integration, overlay_proc=None, dev: bool = False):
    """Run the web UI (pywebview) as primary UI in a separate process."""
    import subprocess
    import sys
    import logging

    logger = logging.getLogger("nexus.boot")

    proc_ref = overlay_proc if isinstance(overlay_proc, list) else [overlay_proc]
    if proc_ref[0] is None:
        if getattr(sys, "frozen", False):
            cmd = [sys.executable, "--webview-only"]
        else:
            cmd = [sys.executable, "-m", "nexus_ui.webview_app"]
        if dev:
            cmd.append("--dev")

        proc_ref[0] = subprocess.Popen(
            cmd, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
        )
        logger.info("Web UI process started (PID: %d)", proc_ref[0].pid)

    try:
        while True:
            cur = proc_ref[0]
            if cur is None:
                break
            rc = cur.wait()
            # If watchdog swapped in a new WebView2 process, keep waiting on it!
            if proc_ref[0] is not cur:
                continue
            if rc != 0:
                logger.warning("Web UI process exited with code %d", rc)
            break
    except KeyboardInterrupt:
        cur = proc_ref[0]
        if cur is not None:
            cur.terminate()
            try:
                cur.wait(timeout=3)
            except Exception:
                cur.kill()


def _start_background_loop(loop: asyncio.AbstractEventLoop):
    """Run an asyncio event loop on a dedicated daemon thread until stopped."""
    import threading

    if loop.is_running():
        return None
    ready = threading.Event()

    def _runner() -> None:
        asyncio.set_event_loop(loop)
        loop.call_soon(ready.set)
        loop.run_forever()

    thread = threading.Thread(target=_runner, daemon=True, name="nexus-agent-loop")
    thread.start()
    ready.wait(timeout=2.0)
    return thread


def _stop_background_loop(loop: asyncio.AbstractEventLoop, thread) -> None:
    """Stop and close a background event loop started by _start_background_loop."""
    if thread is None:
        return
    try:
        if loop.is_running():
            loop.call_soon_threadsafe(loop.stop)
        thread.join(timeout=2.0)
        if not loop.is_running() and not loop.is_closed():
            loop.close()
    except Exception:
        pass


def _run_headless_ui(orchestrator, loop: asyncio.AbstractEventLoop):
    """Run in headless CLI mode using persistent event loop."""
    logger = logging.getLogger("nexus.boot")
    loop_thread = _start_background_loop(loop)

    print("╔══════════════════════════════════════════════════════════╗")
    print("║  NEXUS AI v5.5 — Sovereign HUD · Dual-Brain Cloud Agent  ║")
    print("║  Runtime: Headless CLI                                   ║")
    print("╚══════════════════════════════════════════════════════════╝")
    print()
    print("Type 'exit' to quit.\n")

    try:
        while True:
            try:
                user_input = input("▶  ")
            except (EOFError, KeyboardInterrupt):
                print("\nGoodbye, Sir.")
                break

            if user_input.lower() in ("exit", "quit"):
                break

            try:
                future = asyncio.run_coroutine_threadsafe(
                    orchestrator.run(user_input), loop
                )
                result = future.result(timeout=60.0)

                if result and result.get("final_response"):
                    print(result["final_response"])
                else:
                    print("No response was returned.")
            except Exception as e:
                logger.error("Orchestrator error: %s", e)
                print(f"Error: {e}")
    finally:
        _stop_background_loop(loop, loop_thread)


if __name__ == "__main__":
    main()
