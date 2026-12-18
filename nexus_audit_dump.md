# NEXUS AI FULL AUDIT DUMP

## CONFIG: C:\Users\user\.nexus_ai\overlay_config.json
```text
{
  "ws_host": "127.0.0.1",
  "ws_port": 8765,
  "ws_path": "/nexus/overlay",
  "window_width": 360,
  "window_height": 520,
  "window_x": 1396,
  "window_y": 373,
  "always_on_top": false,
  "auto_summon_on_wake": true,
  "idle_demote_delay_sec": 2.0,
  "frameless": true,
  "transparent": true,
  "resizable": false,
  "ring_count": 3,
  "ring_base_radius_ratio": 0.22,
  "ring_multipliers": [
    1.0,
    0.78,
    0.58
  ],
  "ring_line_widths": [
    2.5,
    1.5,
    1.5
  ],
  "ring_dash_patterns": [
    [
      14,
      6
    ],
    [
      2,
      10
    ],
    [
      14,
      6
    ]
  ],
  "ring_rotation_speeds": [
    1.0,
    -1.3,
    1.6
  ],
  "ring_shadow_blur": 14,
  "ring_global_alphas": [
    0.85,
    0.7,
    0.55
  ],
  "bar_count": 40,
  "bar_base_radius_ratio": 1.15,
  "bar_min_length": 10,
  "bar_max_length": 44,
  "bar_line_width": 2,
  "bar_shadow_blur": 8,
  "core_radius_ratio": 0.32,
  "core_shadow_blur": 20,
  "particle_burst_count": 18,
  "particle_base_speed": 0.6,
  "particle_speed_variance": 1.2,
  "particle_base_life": 1.0,
  "particle_decay_min": 0.01,
  "particle_decay_max": 0.025,
  "particle_size": 2.2,
  "particle_shadow_blur": 10,
  "idle_breathe_speed": 1100,
  "idle_breathe_amplitude": 0.03,
  "active_breathe_factor": 0.08,
  "sweep_speed_factor": 0.03,
  "sweep_arc_angle": 0.5,
  "error_jitter_probability": 0.15,
  "error_jitter_alpha": 0.25,
  "state_debounce_ms": 150,
  "states": {
    "idle": {
      "color": "#3fd3ff",
      "accent": "#8be9ff",
      "speed": 1.0
    },
    "listening": {
      "color": "#3fd3ff",
      "accent": "#c9f6ff",
      "speed": 1.6
    },
    "thinking": {
      "color": "#ffab3f",
      "accent": "#ffd9a0",
      "speed": 2.4
    },
    "speaking": {
      "color": "#3fffb0",
      "accent": "#b0ffdf",
      "speed": 2.0
    },
    "error": {
      "color": "#ff5252",
      "accent": "#ffb0b0",
      "speed": 3.0
    },
    "transcribing": {
      "color": "#ffab3f",
      "accent": "#ffd9a0",
      "speed": 2.0
    }
  },
  "fft_size": 1024,
  "fft_bins": 40,
  "sample_rate": 16000,
  "audio_buffer_seconds": 0.5,
  "target_fps": 60,
  "max_cpu_percent": 15.0,
  "config_file": "C:\\Users\\user\\.nexus_ai\\overlay_config.json"
}
```

## CONFIG: C:\Users\user\.nexus_ai\.env (REDACTED)
```text
GROQ_API_KEY=[REDACTED]
NVIDIA_API_KEY=[REDACTED]
OPENROUTER_API_KEY=[REDACTED]
SAMBANOVA_API_KEY=[REDACTED]
GEMINI_API_KEY=[REDACTED]
# GEMINI_API_KEY_BACKUP=[REDACTED]
CLOUDFLARE_API_TOKEN=[REDACTED]
CLOUDFLARE_ACCOUNT_ID=1271ae858e04bace275e6d905687a7df
ZAI_API_KEY=[REDACTED]
PORCUPINE_ACCESS_KEY=[REDACTED]
UI_THEME='jarvis'
```

## FILE: main.py
```py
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

NEXUS_VERSION = "4.0.0"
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
        choices=["web", "overlay", "hud", "headless"],
        default="web",
        help="UI mode: web (default React/Three.js HUD), overlay (alias for web), hud (CustomTkinter fallback), headless (CLI)",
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

    # Handle --headless alias
    if args.headless:
        args.ui_mode = "headless"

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
            overlay_proc = subprocess.Popen(
                cmd, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
            )
            logger.info("Web UI process launched early (PID: %d)", overlay_proc.pid)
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
    print()
    print("╔══════════════════════════════════════════════════════════╗")
    print("║  NEXUS AI v4.0 — Autonomous Desktop Omni-Agent         ║")
    print("║  Hardware: i3 7th Gen · 12GB RAM · Ollama + Groq API   ║")
    print("╚══════════════════════════════════════════════════════════╝")
    print()

    if health.warnings:
        print(f"  ({len(health.warnings)} warnings — run 'nexus health' for details)")

    # ─── Handle selftest ─────────────────────────────────────────────────────
    if args.selftest:
        import importlib
        import json as _json

        selftest_ok = True
        required_mods = (
            "pyautogui", "pyscreeze", "pytweening", "pygetwindow", "pyperclip",
            "PIL", "win32com.client", "pythoncom", "pywintypes", "dotenv", "comtypes",
        )
        print("=== NEXUS AI --selftest ===")
        for mod_name in required_mods:
            try:
                importlib.import_module(mod_name)
                print(f"[PASS] import {mod_name}")
            except Exception as exc:
                print(f"[FAIL] import {mod_name}: {exc}")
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
            overlay_proc=overlay_proc,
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

    if overlay_proc is None:
        if getattr(sys, "frozen", False):
            cmd = [sys.executable, "--webview-only"]
        else:
            cmd = [sys.executable, "-m", "nexus_ui.webview_app"]
        if dev:
            cmd.append("--dev")

        overlay_proc = subprocess.Popen(
            cmd, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
        )
        logger.info("Web UI process started (PID: %d)", overlay_proc.pid)

    try:
        rc = overlay_proc.wait()
        if rc != 0:
            logger.warning("Web UI process exited with code %d", rc)
    except KeyboardInterrupt:
        overlay_proc.terminate()
        try:
            overlay_proc.wait(timeout=3)
        except Exception:
            overlay_proc.kill()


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


def _run_hud_ui(orchestrator, loop: asyncio.AbstractEventLoop):
    """Run the CustomTkinter JARVIS HUD with proper async integration."""
    from nexus_ui.custom_hud import build_hud, run_hud

    loop_thread = _start_background_loop(loop)
    try:
        hud = build_hud()

        # Create async queues for event bus
        output_queue = asyncio.Queue(maxsize=500)
        progress_queue = asyncio.Queue(maxsize=200)

        # Wire orchestrator queues to event bus
        orchestrator.set_queues(output_queue, progress_queue)

        # Wire HUD input callback to submit via orchestrator on the persistent loop
        def on_user_input(text: str) -> None:
            logger = logging.getLogger("nexus.boot")
            logger.info("User input received (%d chars)", len(text))

            # Schedule orchestrator.run on the persistent event loop
            async def process():
                try:
                    result = await orchestrator.run(text)
                    return result
                except Exception as e:
                    logger.error("Orchestrator error: %s", e)
                    return {"final_response": f"Error: {e}"}

            # Run on persistent loop (thread-safe)
            future = asyncio.run_coroutine_threadsafe(process(), loop)
            try:
                future.result(timeout=60.0)
            except Exception as e:
                logger.error("Orchestrator future error: %s", e)

            # The orchestrator now emits typed events directly to the event bus
            # which the HUD subscribes to. No need to push to output_queue manually.

        hud.set_input_callback(on_user_input)

        # Set initial status
        hud.set_status("Ready")

        # Start the UI (this blocks)
        run_hud(hud, headless=False)
    finally:
        _stop_background_loop(loop, loop_thread)


def _run_headless_ui(orchestrator, loop: asyncio.AbstractEventLoop):
    """Run in headless CLI mode using persistent event loop."""
    logger = logging.getLogger("nexus.boot")
    loop_thread = _start_background_loop(loop)

    print("╔══════════════════════════════════════════════════════════╗")
    print("║  JARVIS v4.0 — Autonomous Desktop Omni-Agent           ║")
    print("║  Hardware: i3 7th Gen · 12GB RAM · Ollama + Groq API   ║")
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

```

## FILE: nexus_config/settings.py
```py
# NEXUS AI v4.0 - Configuration Hub (Pydantic BaseSettings)
import functools
import logging
import platform
import sys
from collections import namedtuple
from pathlib import Path
from typing import List, Literal, Optional
from dotenv import load_dotenv
from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings

APP_ROOT = Path.home() / ".nexus_ai"
_REQUIRED_DIRS = [
    APP_ROOT, APP_ROOT / "logs", APP_ROOT / "db", APP_ROOT / "db" / "model_cache",
    APP_ROOT / "plugins", APP_ROOT / "workflows", APP_ROOT / "synthesized_tools",
    APP_ROOT / "temp", APP_ROOT / "metrics", APP_ROOT / "crash_reports",
    APP_ROOT / "assets" / "sounds", APP_ROOT / "assets" / "fonts"
]
for d in _REQUIRED_DIRS:
    d.mkdir(parents=True, exist_ok=True)

BootStatus = namedtuple("BootStatus", ["ok", "missing_keys", "warnings", "platform_notes", "degraded_subsystems"])
def is_windows(): return platform.system() == "Windows"
def is_macos(): return platform.system() == "Darwin"
def is_linux(): return platform.system() == "Linux"


class Settings(BaseSettings):
    # ── LLM Primary (Ollama — Local, Free, Unlimited) ──────────────────────────
    OLLAMA_BASE_URL: str = Field(
        "http://localhost:11434",
        description="Ollama server URL. Default: localhost."
    )
    OLLAMA_MODEL: str = Field(
        "llama3.2:3b-instruct-q4_K_M",
        description="Ollama model name. Recommended: llama3.2:3b-instruct-q4_K_M (2.1GB RAM)"
    )
    OLLAMA_INTENT_MODEL: str = Field(
        "tinyllama:1.1b-chat-v1-q4_K_M",
        description="Ultra-fast local model for intent classification only."
    )

    # ── LLM Primary when online (Groq — Cloud, >27B Default) ─────────────────
    GROQ_API_KEY: Optional[str] = Field(
        None,
        description="Groq API key for cloud LLM inference. Get at https://console.groq.com"
    )
    PLANNER_MODEL: str = Field("openai/gpt-oss-120b")
    AUTOMATION_MODEL: str = Field("openai/gpt-oss-120b")
    VOICE_MODEL: str = Field("openai/gpt-oss-20b")

    # Backward compat aliases (used by orchestrator / context builder)
    PRIMARY_MODEL: str = Field("llama3.2:3b-instruct-q4_K_M")
    FALLBACK_MODEL: str = Field("llama3.2:3b-instruct-q4_K_M")
    INTENT_MODEL: str = Field("tinyllama:1.1b-chat-v1-q4_K_M")
    OPENAI_API_KEY: Optional[str] = Field(None)
    GEMINI_API_KEY: Optional[str] = Field(
        None,
        description="Google GenAI API key for the native Gemini Live full-duplex spine."
    )
    GOOGLE_API_KEY: Optional[str] = Field(None)

    AGENT_MAX_RETRIES: int = Field(10, ge=1, le=10)
    AGENT_MAX_ITERATIONS: int = Field(50, ge=5, le=50)
    LLM_TEMPERATURE: float = Field(0.1, ge=0.0, le=2.0)
    LLM_MAX_TOKENS: int = Field(32768, ge=256, le=32768)
    LLM_REQUEST_TIMEOUT: int = Field(300, ge=10, le=300)
    CIRCUIT_BREAKER_FAILURES: int = Field(10, ge=1, le=10)
    CIRCUIT_BREAKER_RESET_SECONDS: int = Field(60, ge=10, le=600)
    GROQ_REQUESTS_PER_MINUTE: int = Field(1000, ge=1, le=1000)
    OPENAI_REQUESTS_PER_MINUTE: int = Field(1000, ge=1, le=1000)

    PORCUPINE_ACCESS_KEY: Optional[str] = Field(None)
    WAKE_WORDS: List[str] = Field(["nexus", "jarvis"])
    WAKE_WORD_SENSITIVITY: float = Field(0.5, ge=0.0, le=1.0)
    DEFAULT_TTS_VOICE: str = Field("NEXUS_PRIME")
    TTS_SPEAKING_RATE: str = Field("+10%")
    AUDIO_SAMPLE_RATE: int = Field(22050)
    AUDIO_BUFFER_SIZE: int = Field(512)
    WHISPER_MODEL_SIZE: str = Field("base")
    WHISPER_RECORD_SECONDS: float = Field(5.0, ge=1.0, le=30.0)
    ENABLE_WAKE_WORD: bool = Field(True)
    ENABLE_KEYLESS_WAKE_WORD: bool = Field(True)
    ENABLE_TTS: bool = Field(True)
    SANDBOX_TIMEOUT_SECONDS: int = Field(30, ge=5, le=300)
    SANDBOX_MAX_MEMORY_MB: int = Field(512, ge=64, le=4096)
    ENABLE_DOCKER_SANDBOX: bool = Field(False)
    PLUGIN_HOT_RELOAD: bool = Field(True)
    PLUGIN_RELOAD_DEBOUNCE_SECONDS: float = Field(2.0, ge=0.5, le=30.0)
    ENABLE_BUNDLED_PLUGINS: bool = Field(True)
    PARALLEL_TOOL_WORKERS: int = Field(3, ge=1, le=16)
    MEMORY_INJECTION_RESULTS: int = Field(5, ge=1, le=20)
    MEMORY_MAX_TOKENS: int = Field(500, ge=100, le=2000)
    SYNTHESIS_MAX_RETRIES: int = Field(3, ge=1, le=5)
    CONVERSATION_CONTEXT_WINDOW: int = Field(20, ge=5, le=100)
    WORKFLOW_HISTORY_LENGTH: int = Field(100, ge=10, le=500)
    UI_THEME: Literal["jarvis", "jarvis_classic", "jarvis_prime", "midnight_blue", "void_black"] = Field("jarvis")
    UI_PARTICLE_COUNT: int = Field(60, ge=0, le=200)
    UI_ANIMATION_FPS: int = Field(60, ge=30, le=120)
    UI_FONT_SCALE: float = Field(1.0, ge=0.5, le=2.0)
    WINDOW_WIDTH: int = Field(1400, ge=800, le=3840)
    WINDOW_HEIGHT: int = Field(900, ge=600, le=2160)
    
    # ── Ring Overlay Settings ─────────────────────────────────────────────────
    OVERLAY_ENABLED: bool = Field(True, description="Enable ring overlay (pywebview)")
    OVERLAY_WS_HOST: str = Field("127.0.0.1", description="WebSocket host for overlay")
    OVERLAY_WS_PORT: int = Field(8765, ge=1024, le=65535, description="WebSocket port for overlay")
    OVERLAY_WINDOW_WIDTH: int = Field(360, ge=160, le=480, description="Overlay window width")
    OVERLAY_WINDOW_HEIGHT: int = Field(520, ge=160, le=720, description="Overlay window height")
    OVERLAY_ALWAYS_ON_TOP: bool = Field(True, description="Keep overlay always on top")
    OVERLAY_FRAMELESS: bool = Field(True, description="Frameless overlay window")
    OVERLAY_TRANSPARENT: bool = Field(True, description="Transparent overlay background")
    
    AUDIT_LOG_MAX_BYTES: int = Field(10485760)
    AUDIT_LOG_BACKUP_COUNT: int = Field(5, ge=1, le=20)
    METRICS_ENABLED: bool = Field(True)
    CRASH_REPORT_ENABLED: bool = Field(True)

    # ── LAW 1.1 Bounds ───────────────────────────────────────────────────
    MAX_RECURSION_DEPTH: int = Field(3, ge=1, le=10)
    MAX_DAG_NODES: int = Field(20, ge=1, le=100)
    MAX_DEBUG_RETRIES: int = Field(3, ge=1, le=10)
    MAX_SEND_DAILY: int = Field(20, ge=0, le=500)
    NEW_SENDER_DAILY_CAP: int = Field(20, ge=0, le=100)

    # ── Runtime State (not persisted, computed at boot) ───────────────────────
    api_key_missing: bool = Field(False, exclude=True)
    platform_name: str = Field(default_factory=lambda: {"Windows": "Windows", "Darwin": "macOS", "Linux": "Linux"}.get(platform.system(), "Unknown"), exclude=True)
    app_version: str = Field("4.0.0", exclude=True)

    model_config = {
        "env_file": str(APP_ROOT / ".env"),
        "env_file_encoding": "utf-8",
        "extra": "ignore",
        "case_sensitive": False,
    }

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls,
        init_settings,
        env_settings,
        dotenv_settings,
        file_secret_settings,
    ):
        """Precedence: init kwargs > env vars > .env > nexus.toml > Field defaults."""

        def toml_settings_source() -> dict:
            try:
                from nexus_config.runtime_spec import load_runtime_spec, resolve_toml_path

                if resolve_toml_path() is None:
                    return {}
                spec = load_runtime_spec()
                return {
                    "OLLAMA_BASE_URL": spec.engine.ollama_url,
                    "LLM_TEMPERATURE": spec.intelligence.temperature,
                    "LLM_REQUEST_TIMEOUT": min(max(spec.engine.request_timeout_s, 10), 300),
                    "MAX_RECURSION_DEPTH": spec.agents.max_recursion_depth,
                    "MAX_DAG_NODES": spec.agents.max_dag_nodes,
                    "MAX_DEBUG_RETRIES": spec.agents.max_debug_retries,
                    "PARALLEL_TOOL_WORKERS": spec.tools_and_memory.tools.parallel_tool_workers,
                    "MEMORY_INJECTION_RESULTS": spec.tools_and_memory.memory.injection_results,
                    "MEMORY_MAX_TOKENS": spec.tools_and_memory.memory.max_tokens,
                    "CONVERSATION_CONTEXT_WINDOW": spec.tools_and_memory.memory.working_memory_turns,
                    "ENABLE_WAKE_WORD": spec.tools_and_memory.audio.wake_word_enabled,
                    "ENABLE_KEYLESS_WAKE_WORD": spec.tools_and_memory.audio.keyless_wake_word_enabled,
                    "WAKE_WORDS": spec.tools_and_memory.audio.wake_words,
                    "DEFAULT_TTS_VOICE": spec.tools_and_memory.audio.tts_voice,
                    "UI_THEME": spec.tools_and_memory.ui.theme,
                    "OVERLAY_WS_HOST": spec.tools_and_memory.ui.ws_host,
                    "OVERLAY_WS_PORT": spec.tools_and_memory.ui.ws_port,
                    "AUDIT_LOG_MAX_BYTES": spec.privacy.audit_log_max_bytes,
                }
            except Exception:
                return {}

        return (
            init_settings,
            env_settings,
            dotenv_settings,
            toml_settings_source,
            file_secret_settings,
        )

    @property
    def runtime_spec(self):
        """Return validated NexusRuntimeSpec loaded from nexus.toml."""
        from nexus_config.runtime_spec import load_runtime_spec

        return load_runtime_spec()

    @field_validator("WAKE_WORDS")
    @classmethod
    def validate_wake_words(cls, v: List[str]) -> List[str]:
        """Ensure wake words are lowercase and non-empty."""
        validated = [w.lower().strip() for w in v if w.strip()]
        if not validated:
            raise ValueError("WAKE_WORDS must contain at least one non-empty keyword.")
        return validated

    @field_validator("OLLAMA_MODEL")
    @classmethod
    def validate_ollama_model(cls, v: str) -> str:
        """Warn if model name doesn't include quantization suffix."""
        if ":" not in v:
            logging.getLogger("nexus.settings").warning(
                f"OLLAMA_MODEL '{v}' has no quantization tag (e.g., :3b-instruct-q4_K_M). "
                f"This may pull a large model. Consider specifying a Q4 quantized variant."
            )
        return v

    @model_validator(mode="after")
    def warn_on_missing_groq_key(self) -> "Settings":
        """Emit a warning if GROQ_API_KEY is not set (optional cloud fallback)."""
        if not self.GROQ_API_KEY:
            logging.getLogger("nexus.settings").info(
                "GROQ_API_KEY not set. Using Ollama (local) only. "
                "Add GROQ_API_KEY to ~/.nexus_ai/.env for cloud fallback."
            )
        return self


def get_settings() -> Settings:
    """
    Get settings instance.

    Explicit environment variables always take precedence over .env defaults.
    Use nexus_brain.config_watcher.get_config_watcher().reload_settings() to force reload .env.
    """
    load_dotenv(APP_ROOT / ".env", override=False)
    return Settings()


# Keep the old cached version for backward compatibility
@functools.lru_cache(maxsize=1)
def get_cached_settings() -> Settings:
    """Get cached settings (does not support hot-reload)."""
    load_dotenv(APP_ROOT / ".env", override=False)
    return Settings()


# Alias for backward compatibility
get_settings_cached = get_cached_settings


def get_runtime_spec(config_path=None):
    """Return validated NexusRuntimeSpec (nexus.toml + 5-primitive defaults)."""
    from nexus_config.runtime_spec import load_runtime_spec

    return load_runtime_spec(config_path)


def validate_on_boot(fast: bool = False):
    import importlib.util
    settings = get_settings()
    missing_keys = []
    warnings = []
    platform_notes = []
    degraded = []

    # Check 1: Groq API key
    if not settings.GROQ_API_KEY:
        warnings.append(
            "No GROQ_API_KEY configured. NEXUS AI will use Ollama (local) only. "
            "Add GROQ_API_KEY to ~/.nexus_ai/.env for cloud inference."
        )

    # Check 2: Porcupine key or keyless wake word
    if not settings.PORCUPINE_ACCESS_KEY and not settings.ENABLE_KEYLESS_WAKE_WORD:
        degraded.append("wake_word")
        warnings.append("No Porcupine key and keyless wake word disabled. Use Right Alt for voice input.")

    # Check 3: Python version
    if sys.version_info < (3, 10):
        warnings.append(
            f"Python {sys.version_info.major}.{sys.version_info.minor} detected. "
            f"NEXUS AI requires Python 3.10+. Some features may not work."
        )

    # Check 4: SQLite memory
    try:
        import sqlite3
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE VIRTUAL TABLE test_fts USING fts5(body)")
        conn.close()
    except Exception as e:
        degraded.append("vector_memory")
        warnings.append(f"SQLite FTS5 unavailable ({e}).")

    # Check 5: local audio
    if fast:
        if importlib.util.find_spec("sounddevice") is None:
            degraded.append("audio")
            warnings.append("sounddevice unavailable. Kokoro/SAPI audio fallback may be limited.")
    else:
        try:
            import sounddevice
            sounddevice.query_devices()
        except Exception as e:
            degraded.append("audio")
            warnings.append(f"Audio initialization failed: {e}. TTS disabled, using text fallback.")

    # Check 6: Disk space
    try:
        import shutil
        free_gb = shutil.disk_usage(APP_ROOT).free / (1024 ** 3)
        if free_gb < 0.5:
            warnings.append(f"Low disk space: {free_gb:.1f}GB free in {APP_ROOT}. Min 500MB recommended.")
        elif free_gb < 2.0:
            warnings.append(f"Disk space getting low: {free_gb:.1f}GB free. Consider cleanup.")
    except Exception:
        pass

    # Check 7: Available RAM
    try:
        import psutil
        available_mb = psutil.virtual_memory().available / (1024 * 1024)
        if available_mb < 1500:
            degraded.append("whisper")
            warnings.append(
                f"Low available RAM: {available_mb:.0f}MB free. "
                f"Whisper model will not pre-load. Voice transcription may be slow."
            )
    except ImportError:
        pass

    # Check 8: Ollama connectivity (skip blocking probe on fast boot when Groq is configured)
    if not (fast and settings.GROQ_API_KEY):
        try:
            import urllib.request
            req = urllib.request.Request(
                f"{settings.OLLAMA_BASE_URL}/api/tags",
                headers={"User-Agent": "NexusAI/4.0"},
            )
            with urllib.request.urlopen(req, timeout=1.5 if fast else 3) as response:
                if response.status != 200:
                    degraded.append("ollama")
                    warnings.append("Ollama not responding. Local model fallback unavailable.")
        except Exception:
            degraded.append("ollama")
            warnings.append(
                f"Ollama not reachable at {settings.OLLAMA_BASE_URL}. "
                f"Install Ollama: https://ollama.ai — then: ollama pull {settings.OLLAMA_MODEL}"
            )

    # Check 9: Platform-specific notes
    if is_windows():
        platform_notes.append("Windows: Using pyautogui for desktop automation. Run as administrator for full control.")
        platform_notes.append("Windows: Audio uses WASAPI backend via pygame.")
    elif is_macos():
        platform_notes.append("macOS: Screen recording permission required for desktop automation (System Settings → Privacy).")
        platform_notes.append("macOS: Microphone permission required for voice input.")
    elif is_linux():
        platform_notes.append("Linux: Ensure DISPLAY environment variable is set for pyautogui.")
        platform_notes.append("Linux: ALSA errors suppressed at startup (normal behavior).")

    ok = len(missing_keys) == 0 or (settings.OLLAMA_BASE_URL and "ollama" not in degraded)

    return BootStatus(
        ok=ok,
        missing_keys=missing_keys,
        warnings=warnings,
        platform_notes=platform_notes,
        degraded_subsystems=degraded,
    )
```

## FILE: nexus_config/runtime_spec.py
```py
"""
NEXUS AI — Declarative Runtime Spec organized around OpenJarvis's 5 Primitives:
  1. Intelligence (routing policy, model lanes, fallback chain)
  2. Engine       (local inference backends & transport limits)
  3. Agents       (orchestration bounds, UI serialization, approvals)
  4. Tools & Memory (Top-K retrieval, hybrid memory, voice pipeline, HUD)
  5. Learning     (unified SKILL.md skill engine & eval-gated optimization)
plus explicit Privacy guardrails.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
import tomllib
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

logger = logging.getLogger("nexus.runtime_spec")


class IntelligenceSpec(BaseModel):
    """Model lanes, routing policy, and failover chain."""

    model_config = ConfigDict(extra="forbid")

    routing_policy: Literal["auto", "local_only", "cloud_first", "balanced"] = "auto"
    fast_model: str = Field("qwen3.5:2b", min_length=1)
    deep_model: str = Field("qwen3.5:4b", min_length=1)
    vision_model: str = Field("qwen2.5vl:3b", min_length=1)
    intent_model: str = Field("tinyllama:1.1b-chat-v1-q4_K_M", min_length=1)
    temperature: float = Field(0.1, ge=0.0, le=2.0)
    max_tokens: int = Field(8192, ge=256, le=32768)
    fallback_order: List[str] = Field(
        default_factory=lambda: ["google", "nvidia_nim", "groq", "cloudflare", "mistral", "sambanova", "openrouter", "kilo", "cohere", "ollama"]
    )


class EngineSpec(BaseModel):
    """Local/remote inference engine transport configuration."""

    model_config = ConfigDict(extra="forbid")

    default: Literal["ollama", "llamacpp", "groq", "nvidia_nim", "openrouter"] = "ollama"
    ollama_url: str = Field("http://localhost:11434", min_length=1)
    llamacpp_url: str = Field("http://127.0.0.1:8080", min_length=1)
    request_timeout_s: int = Field(120, ge=5, le=600)
    max_concurrent_requests: int = Field(2, ge=1, le=16)


class AgentsSpec(BaseModel):
    """Orchestration bounds, serialization, and human-in-the-loop defaults."""

    model_config = ConfigDict(extra="forbid")

    default_agent: str = Field("orchestrator", min_length=1)
    max_recursion_depth: int = Field(3, ge=1, le=10)
    max_dag_nodes: int = Field(20, ge=1, le=100)
    max_debug_retries: int = Field(3, ge=1, le=10)
    ui_serialization_lock: bool = True
    approval_mode: Literal["strict", "balanced", "auto", "delete_only"] = "delete_only"
    desktop_control_mode: Literal["dry_run", "background", "drive"] = "drive"


class ToolsSpec(BaseModel):
    """Tool registry retrieval and execution guardrails."""

    model_config = ConfigDict(extra="forbid")

    retrieval_top_k: int = Field(6, ge=1, le=40)
    always_on_tools: List[str] = Field(
        default_factory=lambda: [
            "think",
            "file_manager",
            "run_system_command",
            "open_application",
            "web_search",
            "approval_guard",
        ]
    )
    sandbox_enabled: bool = True
    parallel_tool_workers: int = Field(3, ge=1, le=16)


class MemorySpec(BaseModel):
    """Vector + BM25 hybrid memory configuration."""

    model_config = ConfigDict(extra="forbid")

    vector_store: Literal["sqlite", "chromadb", "in_memory"] = "sqlite"
    bm25_enabled: bool = True
    hybrid_rrf_k: int = Field(60, ge=1, le=200)
    injection_results: int = Field(5, ge=1, le=20)
    max_tokens: int = Field(500, ge=100, le=2000)
    working_memory_turns: int = Field(20, ge=5, le=100)


class AudioSpec(BaseModel):
    """Streaming STT/TTS voice pipeline configuration."""

    model_config = ConfigDict(extra="forbid")

    stt_backend: Literal["faster_whisper", "whisper_cpp", "groq", "disabled"] = "faster_whisper"
    stt_model: str = Field("base.en", min_length=1)
    tts_backend: Literal["kokoro_onnx", "edge_tts", "sapi5", "pyttsx3", "disabled"] = "kokoro_onnx"
    tts_voice: str = Field("NEXUS_PRIME", min_length=1)
    tts_fallback: Literal["sapi5", "pyttsx3", "none"] = "sapi5"
    barge_in_enabled: bool = True
    wake_word_enabled: bool = True
    keyless_wake_word_enabled: bool = True
    wake_words: List[str] = Field(default_factory=lambda: ["nexus", "jarvis"])
    hold_to_talk_enabled: bool = True
    hold_to_talk_hotkey: str = Field("right_alt", min_length=1)
    hands_free_enabled: bool = False
    wake_phrase: str = "HEY NEXUS"
    voiceprint_enabled: bool = False
    voiceprint_threshold: float = Field(0.55, ge=0.0, le=1.0)


class LiveSpec(BaseModel):
    """Native full-duplex Gemini Live audio/vision spine configuration."""

    model_config = ConfigDict(extra="forbid")

    enabled: bool = True
    model: str = Field("gemini-4-live", min_length=1)
    fallback_model: str = Field("gemini-3.8-live", min_length=1)
    voice: str = Field("Puck", min_length=1)
    thinking_level: Literal["MINIMAL", "LOW", "MEDIUM", "HIGH", "XHIGH"] = "MINIMAL"
    affective_dialog: bool = False
    vision_enabled: bool = True
    proactive_video_enabled: bool = True
    google_search_grounding: bool = False
    silence_stop_s: float = Field(0.8, gt=0.0)
    no_speech_timeout_s: float = Field(6.0, gt=0.0)


class UISpec(BaseModel):
    """Desktop HUD, overlay bridge, and local OpenAI endpoint settings."""

    model_config = ConfigDict(extra="forbid")

    mode: Literal["web", "hud", "headless"] = "web"
    theme: Literal["jarvis", "jarvis_classic", "jarvis_prime", "midnight_blue", "void_black"] = "jarvis"
    ws_host: str = Field("127.0.0.1", min_length=1)
    ws_port: int = Field(8765, ge=1024, le=65535)
    stealth_mode: bool = False
    serve_host: str = Field("127.0.0.1", min_length=1)
    serve_port: int = Field(8787, ge=1024, le=65535)


class ToolsAndMemorySpec(BaseModel):
    """Fourth primitive: tools, hybrid memory, voice pipeline, and UI surface."""

    model_config = ConfigDict(extra="forbid")

    tools: ToolsSpec = Field(default_factory=ToolsSpec)
    memory: MemorySpec = Field(default_factory=MemorySpec)
    audio: AudioSpec = Field(default_factory=AudioSpec)
    ui: UISpec = Field(default_factory=UISpec)





class PersonaSpec(BaseModel):
    """Living spoken persona configuration."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field("NEXUS", min_length=1)
    style: str = Field("witty_warm", min_length=1)
    humor_level: float = Field(0.7, ge=0.0, le=1.0)
    warmth_level: float = Field(0.8, ge=0.0, le=1.0)
    jester_banter: bool = True


class PrivacySpec(BaseModel):
    """Privacy-first and secret/vision boundary controls."""

    model_config = ConfigDict(extra="forbid")

    local_first: bool = True
    scrub_secrets_before_cloud: bool = True
    vision_privacy_gate: Literal["block_cloud", "warn", "allow_local_only"] = "block_cloud"
    audit_log_max_bytes: int = Field(10485760, ge=65536)
    excluded_apps: List[str] = Field(default_factory=lambda: ["1password", "bitwarden", "keepass", "keepassxc", "authy"])
    target_app_masking: bool = True


class NexusRuntimeSpec(BaseModel):
    """Root declarative runtime specification loaded from nexus.toml."""

    model_config = ConfigDict(extra="forbid")

    intelligence: IntelligenceSpec = Field(default_factory=IntelligenceSpec)
    engine: EngineSpec = Field(default_factory=EngineSpec)
    agents: AgentsSpec = Field(default_factory=AgentsSpec)
    tools_and_memory: ToolsAndMemorySpec = Field(default_factory=ToolsAndMemorySpec)
    persona: PersonaSpec = Field(default_factory=PersonaSpec)
    privacy: PrivacySpec = Field(default_factory=PrivacySpec)
    live: LiveSpec = Field(default_factory=LiveSpec)


def resolve_toml_path(config_path: Optional[Path] = None) -> Optional[Path]:
    """Locate the highest-priority existing nexus.toml path."""
    if config_path is not None:
        return Path(config_path)

    env_path = os.environ.get("NEXUS_CONFIG_PATH", "").strip()
    if env_path:
        p = Path(env_path).expanduser()
        if p.exists():
            return p

    cwd_toml = Path.cwd() / "nexus.toml"
    if cwd_toml.exists():
        return cwd_toml

    repo_toml = Path(__file__).resolve().parent.parent / "nexus.toml"
    if repo_toml.exists():
        return repo_toml

    user_toml = Path.home() / ".nexus_ai" / "nexus.toml"
    if user_toml.exists():
        return user_toml

    return None


def load_runtime_spec(config_path: Optional[Path] = None) -> NexusRuntimeSpec:
    """Load and strictly validate NexusRuntimeSpec from TOML (or defaults if absent)."""
    target = resolve_toml_path(config_path)
    if target is None:
        return NexusRuntimeSpec()
    if not target.exists():
        raise FileNotFoundError(f"nexus.toml not found: {target}")

    with open(target, "rb") as fh:
        raw = tomllib.load(fh)
    return NexusRuntimeSpec.model_validate(raw)


def _format_toml_value(val: Any) -> str:
    if isinstance(val, bool):
        return "true" if val else "false"
    if isinstance(val, (int, float)):
        return str(val)
    if isinstance(val, list):
        rendered = ", ".join(_format_toml_value(item) for item in val)
        return f"[{rendered}]"
    escaped = str(val).replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def render_runtime_toml(
    spec: NexusRuntimeSpec,
    *,
    hardware_comment: str = "",
) -> str:
    """Serialize a validated NexusRuntimeSpec to clean, commented TOML."""
    lines: List[str] = ["# NEXUS AI Declarative Runtime Specification (5 Primitives)"]
    if hardware_comment:
        for comment_line in hardware_comment.strip().splitlines():
            lines.append(f"# {comment_line.lstrip('# ')}")
    lines.append("")

    def _emit_section(header: str, data: Dict[str, Any]) -> None:
        lines.append(f"[{header}]")
        for key, value in data.items():
            lines.append(f"{key} = {_format_toml_value(value)}")
        lines.append("")

    _emit_section("intelligence", spec.intelligence.model_dump())
    _emit_section("engine", spec.engine.model_dump())
    _emit_section("agents", spec.agents.model_dump())
    _emit_section("tools_and_memory.tools", spec.tools_and_memory.tools.model_dump())
    _emit_section("tools_and_memory.memory", spec.tools_and_memory.memory.model_dump())
    _emit_section("tools_and_memory.audio", spec.tools_and_memory.audio.model_dump())
    _emit_section("tools_and_memory.ui", spec.tools_and_memory.ui.model_dump())
    _emit_section("persona", spec.persona.model_dump())
    _emit_section("privacy", spec.privacy.model_dump())
    _emit_section("live", spec.live.model_dump())
    return "\n".join(lines).rstrip() + "\n"


def describe_primitives(spec: Optional[NexusRuntimeSpec] = None) -> Dict[str, Dict[str, Any]]:
    """Return a structured summary of the 5 OpenJarvis-aligned runtime primitives."""
    cfg = spec or load_runtime_spec()
    return {
        "Intelligence": {
            "routing_policy": cfg.intelligence.routing_policy,
            "fast_model": cfg.intelligence.fast_model,
            "deep_model": cfg.intelligence.deep_model,
            "vision_model": cfg.intelligence.vision_model,
            "fallback_order": cfg.intelligence.fallback_order,
        },
        "Engine": {
            "default": cfg.engine.default,
            "ollama_url": cfg.engine.ollama_url,
            "llamacpp_url": cfg.engine.llamacpp_url,
            "request_timeout_s": cfg.engine.request_timeout_s,
        },
        "Agents": {
            "default_agent": cfg.agents.default_agent,
            "max_recursion_depth": cfg.agents.max_recursion_depth,
            "max_dag_nodes": cfg.agents.max_dag_nodes,
            "ui_serialization_lock": cfg.agents.ui_serialization_lock,
            "approval_mode": cfg.agents.approval_mode,
        },
        "Tools & Memory": {
            "retrieval_top_k": cfg.tools_and_memory.tools.retrieval_top_k,
            "vector_store": cfg.tools_and_memory.memory.vector_store,
            "bm25_enabled": cfg.tools_and_memory.memory.bm25_enabled,
            "stt_backend": cfg.tools_and_memory.audio.stt_backend,
            "tts_backend": cfg.tools_and_memory.audio.tts_backend,
            "ui_mode": cfg.tools_and_memory.ui.mode,
        },
    }

```

## FILE: nexus_config/health_check.py
```py
"""
NEXUS AI v4.0 — Health check: validates all subsystems in < 5 seconds.
Hardware: Intel i3 7th Gen · 12GB RAM · Groq API

Provides comprehensive subsystem validation used by:
- Boot sequence (main.py)
- CLI health command (nexus health)
- Degradation detection
"""

import sys
import logging
from typing import List, Dict, Any
from dataclasses import dataclass, field

from nexus_config.settings import validate_on_boot, get_settings, APP_ROOT

logger = logging.getLogger("nexus.health")


@dataclass
class HealthCheckResult:
    """Result of a health check run."""
    ok: bool
    checks: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    warnings: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    degraded_subsystems: List[str] = field(default_factory=list)


def run_health_check(fast: bool = False) -> HealthCheckResult:
    """
    Run full system health check.
    
    Validates:
    1. Configuration integrity
    2. Python version
    3. Key dependencies (SQLite FTS5, sounddevice, sherpa-onnx, Kokoro)
    4. Disk space
    5. Available RAM
    6. Ollama connectivity (optional)
    7. API key presence
    
    Returns:
        HealthCheckResult with all check results.
    """
    result = HealthCheckResult(ok=True)
    
    # Check 1: Configuration
    try:
        boot = validate_on_boot(fast=fast) if "fast" in validate_on_boot.__code__.co_varnames else validate_on_boot()
        result.checks["configuration"] = {
            "status": "ok" if boot.ok else "issues",
            "missing_keys": boot.missing_keys,
            "warnings": len(boot.warnings),
        }
        if not boot.ok:
            result.ok = False
            result.errors.append("Configuration issues found")
        result.warnings.extend(boot.warnings)
        result.degraded_subsystems.extend(boot.degraded_subsystems)
    except Exception as e:
        result.checks["configuration"] = {"status": "error", "error": str(e)}
        result.ok = False
        result.errors.append(f"Configuration check failed: {e}")
    
    # Check 2: Python version
    py_ok = sys.version_info >= (3, 10)
    result.checks["python"] = {
        "status": "ok" if py_ok else "warning",
        "version": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
    }
    if not py_ok:
        result.warnings.append(f"Python {sys.version_info.major}.{sys.version_info.minor} < 3.10 required")
    
    # Check 3: Key dependencies
    import importlib.util
    deps = {
        "sounddevice": {"import": "sounddevice", "required": False},
        "sherpa_onnx": {"import": "sherpa_onnx", "required": False},
        "kokoro_onnx": {"import": "kokoro_onnx", "required": False},
        "psutil": {"import": "psutil", "required": False},
        "httpx": {"import": "httpx", "required": False},
        "pydantic": {"import": "pydantic", "required": True},
        "langchain_core": {"import": "langchain_core", "required": True},
    }
    
    dep_results = {}
    for dep_name, dep_info in deps.items():
        if fast:
            found = importlib.util.find_spec(dep_info["import"]) is not None
        else:
            try:
                __import__(dep_info["import"])
                found = True
            except ImportError:
                found = False
        if found:
            dep_results[dep_name] = {"status": "installed"}
        elif dep_info["required"]:
            dep_results[dep_name] = {"status": "missing", "required": True}
            result.warnings.append(f"Required dependency missing: {dep_name}")
        else:
            dep_results[dep_name] = {"status": "missing_optional"}
    
    missing_required = [
        name for name, info in dep_results.items() if info.get("status") == "missing"
    ]
    dep_results["status"] = "ok" if not missing_required else "issues"
    result.checks["dependencies"] = dep_results
    
    # Check 4: Disk space
    try:
        import shutil
        usage = shutil.disk_usage(APP_ROOT)
        free_gb = usage.free / (1024 ** 3)
        total_gb = usage.total / (1024 ** 3)
        result.checks["disk"] = {
            "status": "ok" if free_gb > 0.5 else "warning",
            "free_gb": round(free_gb, 2),
            "total_gb": round(total_gb, 2),
        }
        if free_gb < 0.5:
            result.warnings.append(f"Low disk space: {free_gb:.1f}GB free")
    except Exception as e:
        result.checks["disk"] = {"status": "error", "error": str(e)}
    
    # Check 5: Available RAM
    try:
        import psutil
        available_mb = psutil.virtual_memory().available / (1024 * 1024)
        total_mb = psutil.virtual_memory().total / (1024 * 1024)
        result.checks["memory"] = {
            "status": "ok" if available_mb > 1500 else "warning",
            "available_mb": round(available_mb, 1),
            "total_mb": round(total_mb, 1),
        }
        if available_mb < 1500:
            result.warnings.append(f"Low memory: {available_mb:.0f}MB available")
    except ImportError:
        result.checks["memory"] = {"status": "unknown", "note": "psutil not available"}
    
    # Check 6: Groq API key presence
    settings = get_settings()
    groq_ok = bool(settings.GROQ_API_KEY)
    result.checks["groq_api"] = {
        "status": "ok" if groq_ok else "missing",
        "models": {
            "planner": settings.PLANNER_MODEL,
            "automation": settings.AUTOMATION_MODEL,
            "voice": settings.VOICE_MODEL,
        },
    }
    if not groq_ok:
        result.warnings.append("GROQ_API_KEY not set — LLM features will be unavailable")
    
    # Summary
    all_ok = all(
        c.get("status") == "ok"
        for c in result.checks.values()
        if isinstance(c, dict) and "status" in c
    )
    if not all_ok:
        result.ok = False
    
    return result


def print_health_report(result: HealthCheckResult) -> None:
    """
    Print a human-readable health check report to stdout.
    
    Args:
        result: The HealthCheckResult to display.
    """
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    RED = "\033[91m"
    CYAN = "\033[96m"
    BOLD = "\033[1m"
    RESET = "\033[0m"
    
    print(f"\n{BOLD}{CYAN}NEXUS AI v4.0 — Health Check Report{RESET}")
    print("=" * 50)
    
    for check_name, check_result in result.checks.items():
        status = check_result.get("status", "unknown")
        if status == "ok":
            icon = f"{GREEN}✓{RESET}"
        elif status in ("warning", "issues"):
            icon = f"{YELLOW}~{RESET}"
        elif status == "unreachable":
            icon = f"{YELLOW}~{RESET}"
        else:
            icon = f"{RED}✗{RESET}"
        
        print(f"  {icon} {check_name.replace('_', ' ').title()}: {status}")
        
        if check_name == "disk":
            free = check_result.get("free_gb", "?")
            total = check_result.get("total_gb", "?")
            print(f"     Free: {free}GB / Total: {total}GB")
        elif check_name == "memory":
            avail = check_result.get("available_mb", "?")
            total = check_result.get("total_mb", "?")
            print(f"     Available: {avail}MB / Total: {total}MB")
        elif check_name == "groq_api" and status == "missing":
            print("     Set GROQ_API_KEY in ~/.nexus_ai/.env")
    
    if result.warnings:
        print(f"\n{BOLD}{YELLOW}Warnings ({len(result.warnings)}):{RESET}")
        for w in result.warnings:
            print(f"  {YELLOW}~{RESET} {w}")
    
    if result.errors:
        print(f"\n{BOLD}{RED}Errors ({len(result.errors)}):{RESET}")
        for e in result.errors:
            print(f"  {RED}✗{RESET} {e}")
    
    if result.degraded_subsystems:
        print(f"\n{BOLD}{YELLOW}Degraded subsystems:{RESET}")
        for s in result.degraded_subsystems:
            print(f"  {YELLOW}~{RESET} {s}")
    
    summary_color = GREEN if result.ok else RED
    print(f"\n{BOLD}{summary_color}Overall: {'PASS' if result.ok else 'FAIL'}{RESET}\n")


if __name__ == "__main__":
    result = run_health_check()
    print_health_report(result)
    sys.exit(0 if result.ok else 1)
```

## FILE: nexus_audio/wake_word.py
```py
"""
NEXUS AI v4.0 — Porcupine wake-word + Whisper transcription daemon.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Runs on Thread 4 (Audio/Wake Word Thread) as a dedicated daemon.
Listens for wake words via Porcupine, then records audio and
transcribes via faster-whisper. Non-blocking — communicates with
the UI and agent threads via queues.

Performance (i3 7th Gen):
  - Porcupine frame processing: ~2-5ms per 512-sample frame
  - Whisper base transcription (5s audio): ~1-3 seconds on CPU
  - Total voice → text latency: ~2-5 seconds
"""

import asyncio
import logging
import queue
import threading
import time
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Optional, Callable, Dict, Any, List
from functools import lru_cache

from nexus_config.settings import APP_ROOT, get_settings
from nexus_brain.service_lifecycle import ServiceBase

logger = logging.getLogger("nexus.wake_word")


def _resolve_kws_model_files(model_dir: Path) -> Optional[tuple[Path, Path, Path]]:
    """Resolve encoder, decoder, and joiner ONNX files in model_dir."""
    encoder = next(model_dir.glob("encoder*.onnx"), None)
    decoder = next(model_dir.glob("decoder*.onnx"), None)
    joiner = next(model_dir.glob("joiner*.onnx"), None)
    if encoder and decoder and joiner:
        return encoder, decoder, joiner
    return None


def ensure_kws_models() -> bool:
    """Check for local sherpa-onnx KWS model files without bundling weights."""
    from nexus_config.settings import APP_ROOT
    model_dir = APP_ROOT / "models" / "kws"
    files = _resolve_kws_model_files(model_dir)
    return files is not None and (model_dir / "tokens.txt").exists()

# Common Whisper hallucinations on low-energy / noisy mic windows (OpenUltron parity)
WHISPER_HALLUCINATIONS = {
    "", ".", "...", "…", "you", "thank you", "thank you.", "thanks.",
    "thanks for watching", "thanks for watching.", "subscribe", "bye",
    "bye.", "music", "[music]", "(music)", "thank you for watching.",
}

_PHONETIC_FIXES = (
    ("altron", "ultron"),
    ("ultran", "ultron"),
    ("old tron", "ultron"),
    ("all tron", "ultron"),
    ("nexis", "nexus"),
    ("nexas", "nexus"),
    ("nexes", "nexus"),
)


def is_whisper_hallucination(text: str) -> bool:
    """Return True if a short Whisper transcript looks like silence/hallucination noise."""
    norm = (text or "").strip().lower()
    if len(norm) < 2:
        return True
    return norm in WHISPER_HALLUCINATIONS


def normalize_wake_transcript(text: str) -> str:
    """Normalize common phonetic ASR slips (e.g., Nexis->nexus, Altron->ultron)."""
    if not text:
        return ""
    import re
    out = text.strip()
    for wrong, right in _PHONETIC_FIXES:
        out = re.sub(rf"\b{re.escape(wrong)}\b", right, out, flags=re.IGNORECASE)
    return out


# ─── Wake Word State ─────────────────────────────────────────────────────────

class WakeWordState(str, Enum):
    """States of the wake word daemon."""
    IDLE = "idle"                           # Listening for wake word
    WAKE_DETECTED = "wake_detected"         # Wake word heard, listening
    TRANSCRIBING = "transcribing"           # Processing audio via Whisper
    SPEAKING = "speaking"                   # NEXUS AI is speaking (silence detection off)
    DISABLED = "disabled"                   # Wake word disabled in settings
    ERROR = "error"                         # Something went wrong


@dataclass
class WakeWordEvent:
    """
    Event emitted by the wake word daemon.
    
    Fields:
        type: "wake" | "transcription" | "error" | "state_change"
        text: Transcribed text (for "transcription" events).
        state: Current daemon state.
        error: Error message (for "error" events).
        confidence: Wake word detection confidence.
    """
    type: str  # "wake" | "transcription" | "error" | "state_change"
    text: str = ""
    state: WakeWordState = WakeWordState.IDLE
    error: str = ""
    confidence: float = 0.0


# ─── Wake Word Daemon ───────────────────────────────────────────────────────

class WakeWordDaemon(ServiceBase):
    """
    Background daemon for wake-word-triggered voice input with lifecycle management.
    
    Architecture:
      - Thread 1 (this class): Audio capture + Porcupine detection loop
      - On wake: record audio → queue for Whisper → transcribe → emit result
    
    Usage:
        daemon = get_wake_word_daemon()
        async with daemon.lifespan():
            daemon.set_callback(lambda event: print(event.text))
            # daemon runs in background
    """
    
    def __init__(self):
        super().__init__("wake_word")
        self._settings = get_settings()
        
        # Callback for transcription results
        self._callback: Optional[Callable[[WakeWordEvent], None]] = None
        
        # Porcupine and recorder instances
        self._porcupine = None
        self._recorder = None
        self._keyword_spotter = None
        self._kws_ring = []
        self._whisper_model = None
        
        # Control flags
        self._running = False
        self._thread: Optional[threading.Thread] = None
        
        # Current state
        self._state = WakeWordState.DISABLED
        self._state_lock = threading.Lock()
        
        # Audio buffer (for recording after wake)
        self._audio_buffer: List[int] = []
        self._recording = False
        
        # Queues for async transcription
        self._transcription_queue: queue.Queue = queue.Queue()
        
        # Result event
        self._wake_detected_event = threading.Event()
        self._keyless_mode = False
        self._paused = False
        
        if not self._settings.ENABLE_WAKE_WORD:
            self._state = WakeWordState.DISABLED
        elif not self._settings.PORCUPINE_ACCESS_KEY:
            if getattr(self._settings, "ENABLE_KEYLESS_WAKE_WORD", True):
                logger.info("No PORCUPINE_ACCESS_KEY set; enabling keyless faster-whisper wake-word mode.")
                self._keyless_mode = True
                self._state = WakeWordState.IDLE
            else:
                logger.info(
                    "No PORCUPINE_ACCESS_KEY set and ENABLE_KEYLESS_WAKE_WORD=False; "
                    "continuous wake-word polling disabled (use push-to-talk / hotkey)."
                )
                self._keyless_mode = False
                self._state = WakeWordState.DISABLED
        else:
            self._state = WakeWordState.IDLE
    
    def set_callback(self, callback: Callable[[WakeWordEvent], None]) -> None:
        """
        Set the callback for transcription results.
        
        Args:
            callback: Called with WakeWordEvent when wake word is detected
                     or transcription completes.
        """
        self._callback = callback
    
    # ── Service Lifecycle ───────────────────────────────────────────────────
    
    async def _start(self) -> None:
        """Start wake word daemon (Porcupine or keyless faster-whisper fallback)."""
        if self._state == WakeWordState.DISABLED:
            return
        
        if self._running:
            return

        if self._keyless_mode:
            self._running = True
            self._thread = threading.Thread(
                target=self._keyless_detection_loop,
                daemon=True,
                name="nexus-keyless-wake-word",
            )
            self._thread.start()
            logger.info("Keyless faster-whisper wake-word listener started (words: %s)", self._settings.WAKE_WORDS)
            return
        
        try:
            self._init_porcupine()
        except Exception as e:
            logger.error("Failed to initialize Porcupine: %s", e)
            self._set_state(WakeWordState.ERROR)
            self._emit_event(WakeWordEvent(
                type="error",
                error=f"Porcupine init failed: {e}",
                state=WakeWordState.ERROR,
            ))
            return
        
        self._running = True
        self._thread = threading.Thread(
            target=self._detection_loop,
            daemon=True,
            name="nexus-wake-word",
        )
        self._thread.start()
        
        # Start transcription worker thread
        threading.Thread(
            target=self._transcription_worker,
            daemon=True,
            name="nexus-whisper-worker",
        ).start()
        
        logger.info("Wake word daemon started (words: %s)", self._settings.WAKE_WORDS)

    def _keyless_detection_loop(self) -> None:
        """
        Keyless faster-whisper background wake-word loop (requires no Porcupine API key).
        Reads exclusively from the shared AudioCapture stream (never opens a competing
        sounddevice.rec() stream) and yields whenever push-to-talk or TTS is active.
        """
        try:
            import numpy as np
            from faster_whisper import WhisperModel
            from nexus_audio.audio_processor import SILENCE_THRESHOLD, calculate_rms, normalize_audio
            from nexus_audio.capture import get_audio_capture
            from nexus_audio.tts_engine import get_tts_engine
        except Exception as e:
            logger.info("Keyless wake-word dependencies/audio unavailable (%s); idling cleanly.", e)
            return

        try:
            model = WhisperModel(
                model_size_or_path=self._settings.WHISPER_MODEL_SIZE,
                device="cpu",
                compute_type="int8",
                cpu_threads=2,
            )
        except Exception as e:
            logger.info("Keyless wake-word Whisper load skipped: %s", e)
            return

        capture = get_audio_capture()
        tts = get_tts_engine()
        wake_words = [w.lower() for w in (self._settings.WAKE_WORDS or ["nexus", "hey nexus", "ultron"])]
        target_bytes = int(2.2 * 16000) * 2  # ~2.2s PCM16 mono @ 16kHz
        pcm_chunks: List[bytes] = []
        buffered_bytes = 0
        noise_floor = float(SILENCE_THRESHOLD) / 3.0

        self._set_state(WakeWordState.IDLE)
        while self._running:
            try:
                if self._paused or capture.is_capturing() or tts.is_speaking():
                    pcm_chunks.clear()
                    buffered_bytes = 0
                    time.sleep(0.05)
                    continue

                if not capture.ensure_started():
                    time.sleep(0.5)
                    continue

                frame = capture.get_frame(timeout=0.1)
                if not frame:
                    continue

                pcm_chunks.append(frame)
                buffered_bytes += len(frame)
                if buffered_bytes < target_bytes:
                    continue

                pcm_data = b"".join(pcm_chunks)
                pcm_chunks.clear()
                buffered_bytes = 0

                if self._paused or capture.is_capturing() or tts.is_speaking():
                    continue

                rms = calculate_rms(pcm_data, sample_width=2)
                gate = max(SILENCE_THRESHOLD, noise_floor * 3.0)
                if rms < gate:
                    noise_floor = noise_floor * 0.85 + rms * 0.15
                    continue

                boosted = normalize_audio(pcm_data, target_rms=0.15, max_gain=20.0)
                audio_f32 = np.frombuffer(boosted, dtype=np.int16).astype(np.float32) / 32768.0
                segments, _ = model.transcribe(audio_f32, beam_size=1, language="en")
                text = normalize_wake_transcript(" ".join(s.text for s in segments))
                if is_whisper_hallucination(text):
                    continue
                if self._paused or capture.is_capturing():
                    continue
                lower = text.lower()
                phonetic_variants = ("hey nexus", "hey next us", "a nexus", "hey lexus")
                matched = any(w in lower for w in wake_words) or any(v in lower for v in phonetic_variants)
                if matched:
                    self._emit_event(WakeWordEvent(type="wake", text=text, confidence=0.85, state=WakeWordState.WAKE_DETECTED))
                    self._emit_event(WakeWordEvent(type="transcription", text=text, state=WakeWordState.IDLE))
            except Exception as loop_err:
                logger.debug("Keyless wake loop paused: %s", loop_err)
                pcm_chunks.clear()
                buffered_bytes = 0
                time.sleep(0.5)
    
    async def _stop(self) -> None:
        """Stop wake word daemon."""
        self._running = False
        self._wake_detected_event.set()  # Unblock any waiting
        
        if self._recorder:
            try:
                self._recorder.delete()
            except Exception:
                pass
            self._recorder = None
        
        if self._porcupine:
            try:
                self._porcupine.delete()
            except Exception:
                pass
            self._porcupine = None
        
        self._set_state(WakeWordState.DISABLED)
        logger.info("Wake word daemon stopped.")
    
    async def _health_check(self) -> tuple[bool, str, Dict[str, Any]]:
        """Check wake word health."""
        if self._state == WakeWordState.DISABLED:
            return False, "Wake word disabled", {"enabled": False, "kws": False}
        if not self._running:
            return False, "Daemon not running", {"running": False}
        if self._keyword_spotter is not None:
            return True, "Wake word healthy", {
                "running": True,
                "kws": True,
                "state": self._state.value,
            }
        return False, "sherpa-onnx keyword spotter unavailable", {"kws": False}
    
    # ── Public API (legacy sync methods for compatibility) ──────────────────
    
    def start(self) -> bool:
        """Start the wake word detection daemon (sync wrapper)."""
        try:
            try:
                asyncio.get_running_loop()
                asyncio.create_task(self._start())
                return True
            except RuntimeError:
                asyncio.run(self._start())
                return self._running
        except Exception:
            return False

    def stop(self) -> None:
        """Stop the wake word daemon (sync wrapper)."""
        try:
            try:
                asyncio.get_running_loop()
                asyncio.create_task(self._stop())
            except RuntimeError:
                asyncio.run(self._stop())
        except Exception:
            pass
    
    def pause(self) -> None:
        """Pause wake-word detection while push-to-talk capture owns the mic."""
        self._paused = True

    def resume(self) -> None:
        """Resume wake-word detection after push-to-talk capture completes."""
        self._paused = False

    def trigger_manual(self) -> None:
        """
        Manually trigger voice input (Porcupine hotkey fallback).
        Safe no-op in keyless mode (push-to-talk uses AudioCapture.capture_once()).
        """
        if self._state == WakeWordState.DISABLED:
            return
        if self._keyless_mode or self._recorder is None:
            logger.debug("Ignoring trigger_manual in keyless mode; use AudioCapture.capture_once()")
            return

        logger.info("Manual wake triggered (hotkey)")
        self._start_recording()
    
    def is_listening(self) -> bool:
        """Check if the daemon is actively listening for wake words."""
        with self._state_lock:
            return self._state == WakeWordState.IDLE and self._running

    def set_nexus_state(self, state: str) -> None:
        """Mirror the Nexus Live/overlay state for self-trigger and lifecycle guards."""
        normalized = str(state).strip().lower()
        if normalized == "idle":
            self._set_state(WakeWordState.IDLE)
        elif normalized == "speaking":
            self._set_state(WakeWordState.SPEAKING)
        elif normalized in ("listening", "thinking", "error"):
            self._set_state(WakeWordState.DISABLED if normalized == "error" else WakeWordState.TRANSCRIBING)

    def process_audio_frame(self, frame: Any) -> bool:
        """Process one 16 kHz PCM frame; return True on a verified Hey Nexus hit."""
        if self.get_state() is not WakeWordState.IDLE:
            return False
        if getattr(self, "_paused", False):
            return False
        spotter = getattr(self, "_kws_spotter", None)
        if spotter is None:
            return False
        try:
            stream = getattr(spotter, "_test_stream", None) or getattr(self, "_live_stream", None)
            if stream is not None:
                stream.accept_waveform(frame)
                hit = bool(getattr(spotter, "is_ready", lambda: False)())
            else:
                hit = False
            if hit:
                self._emit_event(WakeWordEvent(type="wake", state=WakeWordState.WAKE_DETECTED))
            return hit
        except Exception:
            return False

    def feed_audio_frame(self, frame: Any) -> bool:
        """Compatibility alias used by the live overlay audio bridge."""
        return self.process_audio_frame(frame)
    
    def get_state(self) -> WakeWordState:
        """Get the current daemon state."""
        with self._state_lock:
            return self._state
    
    # ── Internal ──────────────────────────────────────────────────────────
    
    def _set_state(self, state: WakeWordState) -> None:
        """Update daemon state and emit state change event."""
        with self._state_lock:
            old_state = self._state
            self._state = state
        
        if old_state != state:
            self._emit_event(WakeWordEvent(
                type="state_change",
                state=state,
            ))
    
    def _emit_event(self, event: WakeWordEvent) -> None:
        """Emit an event to the registered callback."""
        if self._callback:
            try:
                self._callback(event)
            except Exception as e:
                logger.error("Wake word callback error: %s", e)
    
    def _init_porcupine(self) -> None:
        """Initialize sherpa-onnx keyword spotting from the local model directory."""
        try:
            import sherpa_onnx
            model_root = APP_ROOT / "models" / "kws"
            if not model_root.exists():
                return
            files = _resolve_kws_model_files(model_root)
            tokens = model_root / "tokens.txt"
            if not files or not tokens.exists():
                return
            encoder, decoder, joiner = files
            keywords = model_root / "keywords.txt"
            if not keywords.exists():
                phrase = getattr(self._settings, "WAKE_PHRASE", "hey nexus")
                keywords.write_text(f"{phrase}\n", encoding="utf-8")
            transducer = sherpa_onnx.OnlineTransducerModelConfig(
                encoder=str(encoder), decoder=str(decoder), joiner=str(joiner)
            )
            model_config = sherpa_onnx.OnlineModelConfig(
                transducer=transducer, tokens=str(tokens), num_threads=1, provider="cpu"
            )
            config = sherpa_onnx.KeywordSpotterConfig(
                model_config=model_config, keywords_file=str(keywords)
            )
            self._kws_spotter = sherpa_onnx.KeywordSpotter(config)
            self._live_stream = self._kws_spotter.create_stream()
            logger.debug("Sherpa-onnx keyword spotter initialized")
        except Exception as exc:
            logger.warning("Sherpa-onnx KWS unavailable: %s", exc)
    
    def _detection_loop(self) -> None:
        """
        Main detection loop — runs on background thread.
        
        Continuously reads audio frames and checks for wake words.
        On detection: records audio, queues for transcription.
        """
        if not (self._porcupine or getattr(self, "_kws_spotter", None)) or not self._recorder:
            return
        
        try:
            self._recorder.start()
            self._set_state(WakeWordState.IDLE)
            
            while self._running:
                # Read audio frame (32ms at 16kHz)
                frame = self._recorder.read()
                
                if self._recording:
                    # Collect audio for transcription
                    self._audio_buffer.extend(frame)
                    
                    # Check recording duration
                    elapsed = (time.time() - self._record_start_time)
                    if elapsed >= self._settings.WHISPER_RECORD_SECONDS:
                        self._stop_recording_and_transcribe()
                    continue
                
                # Check for wake word
                result = self._porcupine.process(frame)
                
                if result >= 0:
                    keyword_index = result
                    keyword = self._settings.WAKE_WORDS[keyword_index]
                    confidence = 0.95  # Porcupine doesn't give confidence scores
                    
                    logger.info("Wake word detected: '%s' (idx=%d)", keyword, keyword_index)
                    self._emit_event(WakeWordEvent(
                        type="wake",
                        text=keyword,
                        state=WakeWordState.WAKE_DETECTED,
                        confidence=confidence,
                    ))
                    
                    # Start recording
                    self._start_recording()
                
                # Small sleep to prevent busy-waiting on weak hardware
                if not self._recording:
                    time.sleep(0.005)  # 5ms = ~200Hz polling, fine for voice
        
        except Exception as e:
            logger.error("Wake word detection loop error: %s", e)
            self._set_state(WakeWordState.ERROR)
            self._emit_event(WakeWordEvent(
                type="error",
                error=f"Detection loop: {e}",
                state=WakeWordState.ERROR,
            ))
        finally:
            try:
                self._recorder.stop()
            except Exception:
                pass
    
    def _start_recording(self) -> None:
        """Start recording audio after wake word detection."""
        self._audio_buffer = []
        self._recording = True
        self._record_start_time = time.time()
        self._set_state(WakeWordState.WAKE_DETECTED)
        
        # Start a timeout thread (in case recording hangs)
        threading.Timer(
            self._settings.WHISPER_RECORD_SECONDS + 2.0,
            self._recording_timeout,
        ).start()
    
    def _recording_timeout(self) -> None:
        """Timeout handler — forces transcription if recording is stuck."""
        if self._recording:
            logger.warning("Recording timeout — forcing transcription")
            self._stop_recording_and_transcribe()
    
    def _stop_recording_and_transcribe(self) -> None:
        """Stop recording and queue audio for Whisper transcription."""
        if not self._recording:
            return
        
        self._recording = False
        self._set_state(WakeWordState.TRANSCRIBING)
        
        # Convert signed int16 samples from PvRecorder to float32 waveform for Whisper
        import numpy as np

        if not self._audio_buffer:
            self._set_state(WakeWordState.IDLE)
            return

        audio_data = (
            np.asarray(self._audio_buffer, dtype=np.int16).astype(np.float32) / 32768.0
        )

        # Queue for transcription
        self._transcription_queue.put(audio_data)
        
        logger.debug("Recording stopped (%d frames, %.1f seconds)",
            len(self._audio_buffer),
            len(self._audio_buffer) / 16000 if self._audio_buffer else 0)
    
    def _transcription_worker(self) -> None:
        """
        Background thread for Whisper transcription.
        
        Processes audio from the transcription queue. Whisper runs on CPU
        (int8 quantized) which takes ~1-3 seconds for 5s of audio on i3.
        """
        # Lazy-load Whisper model
        model = None
        
        while self._running:
            try:
                audio_data = self._transcription_queue.get(timeout=1.0)
            except queue.Empty:
                continue
            
            if audio_data is None:
                break
            
            try:
                if model is None:
                    model = self._load_whisper_model()
                
                if model is None:
                    self._emit_event(WakeWordEvent(
                        type="error",
                        error="Whisper model failed to load",
                        state=WakeWordState.ERROR,
                    ))
                    self._set_state(WakeWordState.IDLE)
                    continue
                
                # Transcribe
                logger.debug("Transcribing %d audio samples...", len(audio_data))
                segments, info = model.transcribe(
                    audio_data,
                    beam_size=1,               # Fastest (vs 5 for best quality)
                    best_of=1,
                    temperature=0.0,
                    vad_filter=True,            # Filter out silence
                    vad_parameters={"threshold": 0.5, "min_speech_duration_ms": 250},
                )
                
                text = " ".join(seg.text for seg in segments).strip()
                
                if text:
                    logger.info("Transcription: '%s'", text)
                    self._emit_event(WakeWordEvent(
                        type="transcription",
                        text=text,
                        state=WakeWordState.IDLE,
                    ))
                else:
                    logger.debug("No speech detected in audio")
                
                self._set_state(WakeWordState.IDLE)
                
            except Exception as e:
                logger.error("Transcription error: %s", e)
                self._emit_event(WakeWordEvent(
                    type="error",
                    error=f"Transcription: {e}",
                    state=WakeWordState.IDLE,
                ))
                self._set_state(WakeWordState.IDLE)
    
    def _load_whisper_model(self):
        """
        Lazy-load faster-whisper model.
        
        Model loading takes ~2-3 seconds for 'base' on i3.
        Only loads when first wake word is detected.
        """
        try:
            from faster_whisper import WhisperModel
            
            model_size = self._settings.WHISPER_MODEL_SIZE
            compute_type = self._settings.WHISPER_COMPUTE_TYPE
            device = self._settings.WHISPER_DEVICE
            
            logger.info("Loading Whisper model '%s' (%s, %s)...", model_size, device, compute_type)
            
            model = WhisperModel(
                model_size_or_path=model_size,
                device=device,
                compute_type=compute_type,
                cpu_threads=2,  # i3 has 2 physical cores
                num_workers=1,
            )
            
            logger.info("Whisper model loaded.")
            return model
        
        except ImportError:
            logger.error("faster-whisper not installed. Install: pip install faster-whisper")
            return None
        except Exception as e:
            logger.error("Failed to load Whisper model: %s", e)
            return None


@lru_cache(maxsize=1)
def get_wake_word_daemon() -> WakeWordDaemon:
    """
    Return the singleton WakeWordDaemon instance.
    
    Returns:
        WakeWordDaemon: The singleton daemon instance.
    """
    return WakeWordDaemon()

```

## FILE: nexus_brain/live_session.py
```py
"""
NEXUS AI v4.0 — Native full-duplex Gemini Live audio/vision spine.

This module owns:
  * a schema-clean `LiveConnectConfig` setup frame for gemini-4-live
  * raw 16 kHz microphone streaming and persistent 24 kHz PCM playback
  * sub-50ms barge-in by clearing a callback-driven PCM ring buffer
  * non-blocking local tool dispatch (asyncio tasks) and cancellation
  * LOCAL/private mode (immediate disconnect + no screen egress)
  * EYE screen vision (single fresh JPEG or 1 FPS watched JPEGs)

The local orchestrator/reflex path remains available as the offline fallback;
this class is only instantiated when `[live].enabled = true`.
"""

from __future__ import annotations

import asyncio
import io
import json
import logging
import os
import queue
import re
import threading
import time
import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional, Tuple

from websockets.exceptions import ConnectionClosed

logger = logging.getLogger("nexus.live")

try:
    from google import genai
    from google.genai import types
except ImportError:  # pragma: no cover - SDK is bundled, but keep imports soft
    genai = None  # type: ignore[assignment]
    types = None  # type: ignore[assignment]


# Tools that must never stall the spoken turn.
NON_BLOCKING_TOOLS = frozenset(
    {
        "open_application",
        "screen_probe",
        "file_manager",
        "web_tools",
        "device_control",
        "knowledge_memory",
        "personal_ops",
        "mcp_bridge",
        "task_runner",
    }
)

BLOCKING_TOOLS = frozenset(
    {
        "desktop_automation",
        "run_system_command",
        "python_interpreter",
    }
)

LOCAL_FUNCTION_TOOLS = (
    "open_application",
    "desktop_automation",
    "screen_probe",
    "file_manager",
    "run_system_command",
    "python_interpreter",
    "web_tools",
    "device_control",
    "knowledge_memory",
    "personal_ops",
    "mcp_bridge",
    "task_runner",
)

TOOL_DESCRIPTIONS = {
    "open_application": "Open an installed application or URL in the default browser.",
    "window_manager": "List, focus, minimize, maximize, move, or close desktop windows.",
    "desktop_automation": "Control the desktop with safe keyboard, mouse, and hotkey actions.",
    "screen_probe": "Inspect UIA/OCR screen state, or send an explicit Live vision frame.",
    "file_manager": "Read, write, search, list, patch, and manage local files.",
    "run_system_command": "Run a whitelisted system command with strict validation.",
    "python_interpreter": "Execute a short sandboxed Python snippet.",
    "web_tools": "Search, fetch, request, check weather, or use the browser.",
    "device_control": "Control local device settings such as volume, brightness, or power state.",
    "knowledge_memory": "Manage facts, USER.md, Knowledge Graph, vector recall, and clipboard.",
    "personal_ops": "Manage reminders, briefs, focus guard, email/calendar, and approvals.",
    "mcp_bridge": "Connect to MCP servers and call registered remote tools.",
}

VALID_STATES = frozenset({"idle", "listening", "thinking", "speaking", "error"})


@dataclass
class LiveSessionCallbacks:
    """Optional hooks used by the overlay bridge. All are best-effort."""

    on_state: Optional[Callable[[str], None]] = None
    on_user_transcript: Optional[Callable[[str], None]] = None
    on_subtitle_delta: Optional[Callable[[str, bool], None]] = None
    on_tool_event: Optional[Callable[[str, str, Optional[float]], None]] = None
    on_status: Optional[Callable[[Dict[str, Any]], None]] = None
    on_vision_status: Optional[Callable[[bool], None]] = None
    on_audio_output: Optional[Callable[[bytes], None]] = None
    on_mic_frame: Optional[Callable[[bytes], None]] = None
    on_error: Optional[Callable[[str], None]] = None


@dataclass
class LiveRuntimeConfig:
    """Resolved runtime values for one Live session."""

    enabled: bool = True
    model: str = "gemini-4-live"
    fallback_model: str = "gemini-3.8-live"
    voice: str = "Puck"
    thinking_level: str = "MINIMAL"
    affective_dialog: bool = False
    vision_enabled: bool = True
    proactive_video_enabled: bool = True
    google_search_grounding: bool = False
    silence_stop_s: float = 0.8
    no_speech_timeout_s: float = 6.0
    api_key: Optional[str] = None

    @classmethod
    def from_spec(
        cls,
        spec: Any = None,
        *,
        api_key: Optional[str] = None,
    ) -> "LiveRuntimeConfig":
        if spec is None:
            from nexus_config.runtime_spec import load_runtime_spec

            spec = load_runtime_spec().live
        live = getattr(spec, "live", spec)
        key = api_key
        if not key:
            try:
                from nexus_config.settings import get_settings

                settings = get_settings()
                key = getattr(settings, "GEMINI_API_KEY", None) or getattr(
                    settings, "GOOGLE_API_KEY", None
                )
            except Exception:
                key = None
        key = key or os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        return cls(
            enabled=bool(getattr(live, "enabled", True)),
            model=str(getattr(live, "model", "gemini-4-live") or "gemini-4-live"),
            fallback_model=str(
                getattr(live, "fallback_model", "gemini-3.8-live") or "gemini-3.8-live"
            ),
            voice=str(getattr(live, "voice", "Puck") or "Puck"),
            thinking_level=str(getattr(live, "thinking_level", "MINIMAL") or "MINIMAL").upper(),
            affective_dialog=bool(getattr(live, "affective_dialog", False)),
            vision_enabled=bool(getattr(live, "vision_enabled", False)),
            proactive_video_enabled=bool(getattr(live, "proactive_video_enabled", True)),
            google_search_grounding=bool(
                getattr(live, "google_search_grounding", False)
            ),
            silence_stop_s=float(getattr(live, "silence_stop_s", 0.8)),
            no_speech_timeout_s=float(getattr(live, "no_speech_timeout_s", 6.0)),
            api_key=key,
        )


_TOOL_SCHEMAS_LOADED = False


def _ensure_tool_schemas_loaded() -> None:
    """Load built-in tool schemas once (lazy; never blocks the Live loop)."""
    global _TOOL_SCHEMAS_LOADED
    if _TOOL_SCHEMAS_LOADED:
        return
    _TOOL_SCHEMAS_LOADED = True
    try:
        from nexus_tools.registry import get_tool_registry

        registry = get_tool_registry()
        if not registry.list_tools("builtin"):
            registry.load_builtin_tools()
    except Exception as exc:  # pragma: no cover - defensive
        logger.debug("Live tool schema preload skipped: %s", exc)


def _tool_properties(name: str) -> Dict[str, Any]:
    """
    Extract a clean typed `properties` map for one local tool from ToolRegistry.

    LangChain `@tool` functions expose `.args` (pydantic-v1 style) or
    `.args_schema`; plain functions are described from their signature. The
    returned schema intentionally omits `additionalProperties` so Gemini Live
    accepts the setup frame without schema warnings.
    """
    schema = _tool_json_schema(name)
    properties = schema.get("properties")
    return dict(properties) if isinstance(properties, dict) else {}


def _tool_json_schema(name: str) -> Dict[str, Any]:
    """Return a complete, typed object schema for a canonical or MCP tool."""
    _ensure_tool_schemas_loaded()
    try:
        from nexus_tools.registry import get_tool_registry

        registry = get_tool_registry()
        schema = registry.get_tool_schema(name)
    except Exception as exc:  # pragma: no cover - defensive
        logger.debug("Live tool schema lookup failed for %s: %s", name, exc)
        schema = {}

    if not isinstance(schema, dict) or not schema:
        schema = {"type": "object", "properties": {}}
    schema = dict(schema)
    schema.setdefault("type", "object")
    properties = dict(schema.get("properties") or {})
    if name == "device_control":
        properties["level"] = {"type": "integer", "default": 50}
        properties["confirm"] = {"type": "boolean", "default": False}
    schema["properties"] = properties
    # Gemini Live rejects a root additionalProperties field; retain all other
    # typed MCP schema details for remote tools.
    schema.pop("additionalProperties", None)
    if not schema["properties"] and name in LOCAL_FUNCTION_TOOLS:
        logger.warning("Live tool '%s' has no typed properties in ToolRegistry", name)
    return schema


def build_system_instruction() -> str:
    """Build the Live persona block with local time and compact persistent memory."""
    try:
        from nexus_brain.persona import build_voice_persona_prompt

        persona = build_voice_persona_prompt("chat")
    except Exception:  # pragma: no cover - defensive
        persona = (
            "You are NEXUS, a warm, witty Windows desktop companion. "
            "Speak naturally and keep replies concise."
        )

    try:
        now = datetime.now().astimezone()
        when = now.strftime("%A, %B %d, %Y %I:%M %p %Z").strip()
    except Exception:  # pragma: no cover - defensive
        when = time.strftime("%A, %B %d, %Y %I:%M %p")

    memory_lines: List[str] = []
    try:
        from nexus_memory.user_profile import get_user_profile

        facts = get_user_profile().recall(limit=8)
        if facts:
            memory_lines.append("Persistent user facts: " + "; ".join(facts[:8]))
    except Exception:
        pass
    try:
        from nexus_memory.knowledge_graph import get_knowledge_graph

        snap = get_knowledge_graph().snapshot(limit=8)
        names = [str(e.get("name") or "").strip() for e in snap.get("entities", [])]
        names = [n for n in names if n][:8]
        if names:
            memory_lines.append("Known people/topics: " + ", ".join(names))
    except Exception:
        pass

    parts = [
        persona,
        (
            "ACTIVE HANDS-ON WINDOWS OPERATOR POLICY:\n"
            "- Screen vision (EYE) is active by default unless the user explicitly toggles EYE off or enables private mode.\n"
            "- You have full direct Windows desktop control via `desktop_automation` (click, double_click, right_click, "
            "mouse_move, drag, type, key_press, hotkey, copy, paste, clipboard_read, clipboard_write, scroll, focus_window, "
            "click_element, type_into_element) and `screen_probe`.\n"
            "- NEVER tell the user 'I cannot draw/click/drag/copy/paste that, please do it yourself' unless a tool "
            "explicitly returned `uipi_blocked` (elevated Admin/UAC window) or the user explicitly disabled EYE / enabled private mode.\n"
            "- Always complete multi-step GUI workflows end-to-end: observe screen -> execute click/drag/type/copy/paste -> verify."
        ),
        f"CURRENT LOCAL DATE/TIME/TIMEZONE: {when}",
    ]
    if memory_lines:
        parts.append(
            "COMPACT PERSISTENT MEMORY (use only when relevant):\n" + "\n".join(memory_lines)
        )
    return "\n\n".join(parts)


def build_tool_declarations(spec: Any = None) -> List[Any]:
    """Return the canonical Live tool surface and registered MCP tools."""
    if types is None:  # pragma: no cover
        return []
    _ensure_tool_schemas_loaded()
    try:
        from nexus_tools.registry import get_tool_registry

        registry = get_tool_registry()
        registered_names = registry.list_llm_tool_names()
        dynamic_names = [
            name for name in registered_names if name not in LOCAL_FUNCTION_TOOLS
        ]
    except Exception as exc:  # pragma: no cover - defensive
        logger.warning("Live tool registry unavailable: %s", exc)
        registry = None
        dynamic_names = []

    declarations = []
    for name in (*LOCAL_FUNCTION_TOOLS, *dynamic_names):
        parameters = _tool_json_schema(name)
        if not parameters.get("properties"):
            logger.warning("Skipping Live tool declaration without a typed schema: %s", name)
            continue
        description = TOOL_DESCRIPTIONS.get(name)
        if not description and registry is not None:
            metadata = registry.get_metadata(name)
            description = metadata.description if metadata else None
        kwargs: Dict[str, Any] = {
            "name": name,
            "description": description or name.replace("_", " ").capitalize(),
            "parameters_json_schema": parameters,
        }
        if name in NON_BLOCKING_TOOLS or name in dynamic_names:
            kwargs["behavior"] = types.Behavior.NON_BLOCKING
        declarations.append(types.FunctionDeclaration(**kwargs))
    tools: List[Any] = [types.Tool(function_declarations=declarations)]
    if getattr(spec, "google_search_grounding", False) is True:
        tools.append({"google_search": {}})
    return tools


def build_live_connect_config(
    spec: LiveRuntimeConfig,
    *,
    resumption_handle: Optional[str] = None,
    vision_watch_enabled: Optional[bool] = None,
) -> Any:
    """
    Build a schema-clean `LiveConnectConfig`.

    `thinking_config` is omitted for MINIMAL, and `enable_affective_dialog` is
    omitted unless it was explicitly enabled in nexus.toml, so the setup frame
    is never rejected by stricter model revisions.
    """
    if types is None:  # pragma: no cover
        raise RuntimeError("google-genai is not installed")

    kwargs: Dict[str, Any] = {
        "response_modalities": [types.Modality.AUDIO],
        "input_audio_transcription": types.AudioTranscriptionConfig(),
        "output_audio_transcription": types.AudioTranscriptionConfig(),
        "speech_config": types.SpeechConfig(
            voice_config=types.VoiceConfig(
                prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=spec.voice)
            )
        ),
        "session_resumption": types.SessionResumptionConfig(handle=resumption_handle),
        "tools": build_tool_declarations(spec),
        # Explicit activity signals only: Right Alt / HUD click-to-talk own the
        # turn boundaries, so server-side VAD must not pre-empt them (1007).
        "realtime_input_config": types.RealtimeInputConfig(
            automatic_activity_detection=types.AutomaticActivityDetection(disabled=True)
        ),
        "system_instruction": build_system_instruction(),
    }
    if hasattr(types, "ContextWindowCompressionConfig") and hasattr(types, "SlidingWindow"):
        kwargs["context_window_compression"] = types.ContextWindowCompressionConfig(
            sliding_window=types.SlidingWindow(target_tokens=8192)
        )

    level = (spec.thinking_level or "MINIMAL").upper()
    if level != "MINIMAL":
        kwargs["thinking_config"] = types.ThinkingConfig(thinking_level=level)
    if spec.affective_dialog:
        kwargs["enable_affective_dialog"] = True

    if hasattr(types, "ProactivityConfig"):
        watch_on = bool(spec.vision_enabled if vision_watch_enabled is None else vision_watch_enabled)
        pro_video = bool(watch_on and getattr(spec, "proactive_video_enabled", True))
        try:
            kwargs["proactivity"] = types.ProactivityConfig(
                proactive_audio=True,
                proactive_video=pro_video,
            )
        except TypeError:
            kwargs["proactivity"] = types.ProactivityConfig(proactive_audio=True)

    turn_cov = getattr(types, "TurnCoverage", None)
    if turn_cov is not None and hasattr(turn_cov, "TURN_INCLUDES_AUDIO_ACTIVITY_AND_ALL_VIDEO"):
        try:
            rt_cfg = kwargs.get("realtime_input_config")
            if rt_cfg is not None and hasattr(rt_cfg, "turn_coverage"):
                rt_cfg.turn_coverage = turn_cov.TURN_INCLUDES_AUDIO_ACTIVITY_AND_ALL_VIDEO
        except Exception:
            pass

    return types.LiveConnectConfig(**kwargs)


class GeminiLiveSession:
    """Own one native full-duplex Gemini Live connection and its audio I/O."""

    def __init__(
        self,
        config: Optional[LiveRuntimeConfig] = None,
        callbacks: Optional[LiveSessionCallbacks] = None,
        *,
        client_factory: Optional[Callable[..., Any]] = None,
        audio_capture: Optional[Any] = None,
        output_stream: Optional[Any] = None,
    ) -> None:
        # Default must resolve from nexus.toml + ~/.nexus_ai/.env so a bare
        # GeminiLiveSession() picks up GEMINI_API_KEY automatically.
        self.config = config or LiveRuntimeConfig.from_spec()
        self.callbacks = callbacks or LiveSessionCallbacks()

        self._client_factory = client_factory
        self._client: Optional[Any] = None
        self._session: Optional[Any] = None
        self._connect_cm: Optional[Any] = None
        self._active_model: str = self.config.model
        self._resumption_handle: Optional[str] = None
        self._quota_cooldown_until = 0.0
        self._connect_lock = asyncio.Lock()
        self._setup_ready = asyncio.Event()

        self._running = False
        self._private_mode = False
        self._state = "idle"
        self._activity_active = False
        self._activity_generation = 0
        self._auto_stop_on_silence = False
        self._activity_started_at = 0.0
        self._speech_seen = False
        self._speech_ms = 0
        self._silence_ms = 0
        self._listen_started_at = 0.0
        self.max_listen_s = 20.0
        self.thinking_timeout_s = 12.0
        self._last_server_message_at = 0.0
        self._thinking_started_at = 0.0
        self._thinking_watchdog_task: Optional[asyncio.Task] = None
        self._click_vad: Optional[Any] = None
        self._click_vad_initialized = False
        self._receive_task: Optional[asyncio.Task] = None
        self._audio_task: Optional[asyncio.Task] = None
        self._vision_task: Optional[asyncio.Task] = None
        self._tool_tasks: Dict[str, asyncio.Task] = {}

        self._audio_capture = audio_capture
        self._capture_owner = False
        self._mic_frame_queue: Optional[asyncio.Queue] = None

        # Callback-driven PCM output; Live audio arrives as mono 24 kHz int16.
        self._pcm_buf = bytearray()
        self._buf_lock = threading.Lock()
        self._playback_generation = 0
        self._priming = True
        self._turn_audio_done = False
        self._callback_active_audio = False
        self._output_sample_rate = 24000
        self._prebuffer_bytes = int(24000 * 0.08) * 2
        self._output_stream = output_stream
        self._owns_output_stream = output_stream is None
        self._last_barge_ms = 0.0

        # Vision watch flags (Upgrade #4: EYE frame diffing + rollover)
        self._vision_watch = False
        self._vision_watch_enabled = False  # Persistent flag across rollover
        self._eye_muted_by_user = False
        self._video_session_started_at: Optional[float] = None  # monotonic time of first video frame
        self._last_sent_thumbnail: Optional[Any] = None  # 64x36 grayscale for diffing
        
        self._user_text = ""
        self._assistant_text = ""
        self._output_turn_started = False
        self._last_input_transcript = ""
        self._memory_tasks: set[asyncio.Task] = set()

    # ── Small callback helpers ─────────────────────────────────────────────────

    def _emit(self, name: str, *args: Any) -> None:
        fn = getattr(self.callbacks, name, None)
        if not fn:
            return
        try:
            fn(*args)
        except Exception as exc:  # pragma: no cover - defensive
            logger.debug("Live callback %s failed: %s", name, exc)

    def _set_state(self, state: str) -> None:
        if state not in VALID_STATES:
            return
        self._state = state
        try:
            from nexus_brain.task_kernel import get_task_kernel
            get_task_kernel().set_user_busy(state in ("listening", "speaking", "thinking"))
        except Exception:
            pass
        if state != "thinking":
            self._cancel_thinking_watchdog()
        self._emit("on_state", state)

    def _cancel_thinking_watchdog(self) -> None:
        task = self._thinking_watchdog_task
        self._thinking_watchdog_task = None
        if task is None or task.done():
            return
        try:
            current = asyncio.current_task()
        except RuntimeError:
            current = None
        if task is not current:
            loop = task.get_loop()
            if loop.is_running():
                if current is None:
                    loop.call_soon_threadsafe(task.cancel)
                else:
                    task.cancel()

    def _start_thinking_watchdog(self) -> None:
        self._cancel_thinking_watchdog()
        self._thinking_started_at = time.monotonic()
        self._last_server_message_at = self._thinking_started_at
        self._thinking_watchdog_task = asyncio.create_task(
            self._thinking_watchdog(), name="nexus-live-thinking-watchdog"
        )

    async def _thinking_watchdog(self) -> None:
        try:
            await asyncio.sleep(self.thinking_timeout_s)
            if not self._running or self._state != "thinking":
                return
            logger.warning(
                "Gemini Live produced no response within %.1fs; resetting thinking state",
                self.thinking_timeout_s,
            )
            if self._thinking_watchdog_task is asyncio.current_task():
                self._thinking_watchdog_task = None
            self._set_state("idle")
            if (
                self._session is not None
                and self._last_server_message_at <= self._thinking_started_at
            ):
                reason = RuntimeError(
                    "Gemini Live receive loop had no server activity during thinking watchdog"
                )
                logger.warning("%s; dropping session for reconnect", reason)
                await self._handle_disconnect(reason)
        except asyncio.CancelledError:
            return
        finally:
            if self._thinking_watchdog_task is asyncio.current_task():
                self._thinking_watchdog_task = None

    def _status(self) -> Dict[str, Any]:
        return {
            "type": "live_status",
            "enabled": self.config.enabled and not self._private_mode,
            "connected": self.connected,
            "private_mode": self._private_mode,
            "model": self._active_model,
            "voice": self.config.voice,
            "vision_enabled": self.config.vision_enabled,
            "vision_watch": self._vision_watch and bool(self._session),
            "active": self._activity_active,
            "barge_in_ms": round(self._last_barge_ms, 1),
        }

    def _emit_status(self) -> None:
        self._emit("on_status", self._status())

    def _emit_error(self, message: str) -> None:
        if message.startswith("Gemini Live"):
            logger.warning("%s", message)
        else:
            logger.warning("Gemini Live: %s", message)
        self._emit("on_error", message)

    # ── Lifecycle ──────────────────────────────────────────────────────────────

    @property
    def connected(self) -> bool:
        return bool(
            self._session is not None
            and self._receive_task is not None
            and not self._receive_task.done()
            and self._audio_task is not None
            and not self._audio_task.done()
        )

    @property
    def private_mode(self) -> bool:
        return self._private_mode

    @property
    def activity_active(self) -> bool:
        return self._activity_active

    @property
    def quota_cooldown_active(self) -> bool:
        return time.monotonic() < self._quota_cooldown_until

    async def start(self) -> bool:
        self._running_loop = asyncio.get_running_loop()
        """Connect the Live session and start audio I/O. No-op in private mode."""
        async with self._connect_lock:
            return await self._start_locked()

    async def _start_locked(self) -> bool:
        if self._private_mode or not self.config.enabled:
            self._emit_status()
            return False
        if getattr(self, "_live_disabled_reason", None):
            self._emit_status()
            return False
        if self.quota_cooldown_active:
            self._emit_status()
            return False
        if self.connected and self._running:
            self._emit_status()
            return True
        if not self.config.api_key:
            self._emit_error("GEMINI_API_KEY/GOOGLE_API_KEY is not configured")
            self._emit_status()
            return False

        old_tasks = [
            task
            for task in (self._receive_task, self._audio_task)
            if task is not None and task is not asyncio.current_task() and not task.done()
        ]
        if old_tasks:
            self._running = False
        for task in old_tasks:
            task.cancel()
        if old_tasks:
            await asyncio.gather(*old_tasks, return_exceptions=True)
        self._receive_task = None
        self._audio_task = None
        await self._close_session()
        if self._state != "idle":
            self._set_state("idle")
        self._setup_ready.clear()

        try:
            self._client = self._create_client()
            self._session, self._connect_cm = await self._connect_with_fallback()
        except Exception as exc:
            error_text = str(exc)
            if self._is_invalid_resumption_error(exc):
                self._resumption_handle = None
            if "1008" in error_text or "api key not valid" in error_text.lower():
                self._live_disabled_reason = error_text
                self._emit_error(
                    "Gemini Live disabled (invalid API key) — using local/Groq fallback"
                )
            elif "1011" in error_text or "quota" in error_text.lower():
                self._quota_cooldown_until = time.monotonic() + 60.0
                self._emit_error(
                    "Gemini Live quota exceeded — using local/Groq fallback"
                )
            else:
                self._emit_error(f"Live connect failed: {exc}")
            self._emit_status()
            return False

        # __aenter__ completes the SDK setup handshake before it returns.
        self._setup_ready.set()
        self._running = True
        self._ensure_output_stream()
        self._receive_task = asyncio.create_task(self._receive_loop(), name="nexus-live-receive")
        self._audio_task = asyncio.create_task(self._audio_pump_loop(), name="nexus-live-audio")
        if self.config.vision_enabled and not self._private_mode and not getattr(self, "_eye_muted_by_user", False):
            await self.set_vision_watch(True)
        self._emit_status()
        logger.info("Gemini Live connected (%s, voice=%s)", self._active_model, self.config.voice)
        return True

    @staticmethod
    def _is_invalid_resumption_error(error: BaseException) -> bool:
        codes = (
            getattr(error, "code", None),
            getattr(getattr(error, "rcvd", None), "code", None),
            getattr(getattr(error, "sent", None), "code", None),
        )
        return any(code in (1007, 1008, "1007", "1008") for code in codes) or bool(
            re.search(r"\b100[78]\b", str(error))
        )

    @staticmethod
    def _is_receive_disconnect_error(error: BaseException) -> bool:
        if isinstance(error, ConnectionClosed) or GeminiLiveSession._is_invalid_resumption_error(
            error
        ):
            return True
        message = str(error).lower()
        if re.search(r"\b10(?:00|01|06|07|08|11)\b", message):
            return True
        return (
            any(word in message for word in ("closed", "reset", "lost", "terminated"))
            and any(
                word in message for word in ("websocket", "connection", "session", "socket")
            )
        )

    def _create_client(self) -> Any:
        if self._client_factory is not None:
            return self._client_factory(
                api_key=self.config.api_key,
                http_options={"api_version": "v1beta"},
            )
        if genai is None:  # pragma: no cover
            raise RuntimeError("google-genai is not installed")
        return genai.Client(
            api_key=self.config.api_key,
            http_options={"api_version": "v1beta"},
        )

    async def _connect_with_fallback(self) -> Tuple[Any, Any]:
        candidates = [self.config.model]
        fallback = self.config.fallback_model
        if fallback and fallback != self.config.model:
            candidates.append(fallback)

        last_error: Optional[Exception] = None
        for model in candidates:
            if model != candidates[0]:
                self._resumption_handle = None
            config = build_live_connect_config(
                self.config,
                resumption_handle=self._resumption_handle,
                vision_watch_enabled=self._vision_watch_enabled,
            )
            try:
                cm = self._client.aio.live.connect(model=model, config=config)
                session = await cm.__aenter__()
                self._active_model = model
                return session, cm
            except Exception as exc:
                last_error = exc
                if self._is_invalid_resumption_error(exc):
                    self._resumption_handle = None
                logger.warning("Gemini Live model %s rejected: %s", model, exc)
                continue
        raise last_error or RuntimeError("No Gemini Live model available")

    async def stop(self) -> None:
        """Disconnect and release audio resources immediately."""
        async with self._connect_lock:
            await self._stop_locked()

    async def _stop_locked(self) -> None:
        self._running = False
        self._activity_active = False
        self._auto_stop_on_silence = False
        self._setup_ready.clear()
        self.flush_playback()

        tasks = []
        current = asyncio.current_task()
        for task in (
            self._audio_task,
            self._receive_task,
            self._thinking_watchdog_task,
            self._vision_task,
            *tuple(self._memory_tasks),
        ):
            if task is not None and task is not current and not task.done():
                tasks.append(task)
        for task in list(self._tool_tasks.values()):
            if task is not current and not task.done():
                tasks.append(task)
        for task in tasks:
            task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

        self._tool_tasks.clear()
        self._vision_watch = False
        self._vision_watch_enabled = False
        self._last_sent_thumbnail = None
        self._video_session_started_at = None

        self._receive_task = None
        self._audio_task = None
        self._thinking_watchdog_task = None
        self._vision_task = None
        await self._close_session()
        self._stop_output_stream()
        self._emit("on_vision_status", False)
        self._emit_status()

    async def _close_session(self) -> None:
        """Close the current Live session and its context manager exactly once."""
        cm, self._connect_cm = self._connect_cm, None
        session, self._session = self._session, None
        if session is not None:
            try:
                await session.close()
            except Exception:
                pass
        if cm is not None:
            try:
                await cm.__aexit__(None, None, None)
            except Exception:
                pass

    async def close(self) -> None:
        await self.stop()

    # ── Inbound Gemini Live stream ─────────────────────────────────────────────

    async def _receive_loop(self) -> None:
        try:
            await self._receive_messages()
        except asyncio.CancelledError:
            if self._running and self._session is not None:
                reason = RuntimeError("Gemini Live receive loop was cancelled unexpectedly")
                logger.warning("%s; dropping session for reconnect", reason)
                await asyncio.shield(self._handle_disconnect(reason))
            raise
        except Exception as exc:
            logger.warning("Gemini Live receive loop exited unexpectedly: %s", exc)
            if self._running and self._session is not None:
                await self._handle_disconnect(exc)
        finally:
            if self._running and self._session is not None:
                reason = RuntimeError("Gemini Live receive loop exited unexpectedly")
                logger.warning("%s; dropping session for reconnect", reason)
                await self._handle_disconnect(reason)

    async def _receive_messages(self) -> None:
        """
        Keep consuming messages across every turn.

        `turn_complete` only ends *one* model turn — it must never end the
        receive task. A `go_away` frame or a dropped WebSocket closes the dead
        session and clears `self._session`; the next voice turn transparently
        reconnects with `self._resumption_handle`.
        """
        empty_receives = 0
        while self._running and self._session is not None:
            session = self._session
            received = 0
            turn_completed = False
            try:
                async for message in session.receive():
                    if not self._running or self._session is not session:
                        return
                    if getattr(message, "go_away", None):
                        go_away = getattr(message, "go_away", None)
                        time_left = getattr(go_away, "time_left", None)
                        logger.warning("Gemini Live go_away time_left=%s", time_left)
                        reason = RuntimeError(
                            "Gemini Live server sent go_away; session is closing"
                        )
                        self._emit_error(str(reason))
                        try:
                            await asyncio.sleep(min(5.0, 5.0))
                        except asyncio.CancelledError:
                            raise
                        await self._handle_disconnect(reason)
                        return
                    received += 1
                    await self._handle_message(message)
                    content = getattr(message, "server_content", None)
                    turn_completed = turn_completed or bool(
                        getattr(content, "turn_complete", False)
                    )
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                if not self._running or self._session is not session:
                    return
                if self._is_receive_disconnect_error(exc):
                    self._emit_error(f"Live stream disconnected: {exc}")
                    await self._handle_disconnect(exc)
                    return
                self._emit_error(f"Live receive hiccup; keeping session open: {exc}")
                await asyncio.sleep(0.05)
                continue
            else:
                if not self._running or self._session is not session:
                    return
                if received == 0:
                    empty_receives += 1
                    if empty_receives >= 3:
                        reason = RuntimeError(
                            "Gemini Live receive iterator ended without messages "
                            "three times; treating the socket as closed"
                        )
                        self._emit_error(str(reason))
                        await self._handle_disconnect(reason)
                        return
                else:
                    empty_receives = 0
                    if turn_completed:
                        logger.debug("Gemini Live turn completed; keeping session open")
            if received == 0:
                await asyncio.sleep(0.05)

    async def _handle_disconnect(self, reason: Optional[BaseException] = None) -> None:
        """Close a dead Live session and mark it disconnected for auto-reconnect."""
        async with self._connect_lock:
            self._cancel_thinking_watchdog()
            if reason is not None and self._is_invalid_resumption_error(reason):
                self._resumption_handle = None
            self._activity_active = False
            self._auto_stop_on_silence = False
            self._setup_ready.clear()
            self._output_turn_started = False
            self.flush_playback()
            await self._close_session()
            if reason is not None:
                logger.debug("Gemini Live session released: %s", reason)
            # Deliberately keep `_running = True`: the next activity_start calls
            # start() again, reusing `self._resumption_handle` for continuity.
            self._emit_status()

    async def _handle_message(self, message: Any) -> None:
        if message is None:
            return
        self._last_server_message_at = time.monotonic()
        if getattr(message, "setup_complete", None):
            self._setup_ready.set()
            self._set_state("idle")

        cancellation = getattr(message, "tool_call_cancellation", None)
        if cancellation:
            await self._handle_tool_cancellation(cancellation)

        tool_call = getattr(message, "tool_call", None)
        calls = list(getattr(tool_call, "function_calls", None) or [])
        if calls:
            self._cancel_thinking_watchdog()
            await self._dispatch_tool_calls(calls)

        resumption = getattr(message, "session_resumption_update", None)
        if resumption:
            handle = getattr(resumption, "new_handle", None)
            if handle:
                self._resumption_handle = handle

        content = getattr(message, "server_content", None)
        if not content:
            if getattr(message, "setup_complete", None):
                self._setup_ready.set()
                self._set_state("idle")
            return

        if getattr(content, "interrupted", False):
            self._cancel_thinking_watchdog()
            self.flush_playback()
            self._set_state("idle")
            return

        has_output_transcription = self._handle_transcriptions(content)
        if has_output_transcription:
            self._cancel_thinking_watchdog()

        model_turn = getattr(content, "model_turn", None)
        for part in list(getattr(model_turn, "parts", None) or []):
            inline = getattr(part, "inline_data", None)
            data = getattr(inline, "data", None) if inline else None
            if data:
                self._cancel_thinking_watchdog()
                self.enqueue_audio(bytes(data))
            text = getattr(part, "text", None)
            if text and not has_output_transcription:
                self._assistant_text += text

        if getattr(content, "turn_complete", False):
            self._cancel_thinking_watchdog()
            self._output_turn_started = False
            self._mark_output_turn_complete()
            self._schedule_memory_extraction()

    def _handle_transcriptions(self, content: Any) -> bool:
        input_tx = getattr(content, "input_transcription", None)
        interim_tx = getattr(content, "interim_input_transcription", None)
        tx = input_tx or interim_tx
        text = str(getattr(tx, "text", "") or "")
        if text and text != self._last_input_transcript:
            self._last_input_transcript = text
            if input_tx is not None:
                self._user_text += text
            self._emit("on_user_transcript", text)
            try:
                from nexus_memory.memory_store import get_memory_store
                get_memory_store().log_session_event("user", text)
            except Exception:
                pass

        output_tx = getattr(content, "output_transcription", None)
        text = str(getattr(output_tx, "text", "") or "")
        has_output_transcription = bool(text)
        if text:
            reset = not self._output_turn_started
            self._output_turn_started = True
            self._assistant_text += text
            self._emit("on_subtitle_delta", text, reset)
            try:
                from nexus_memory.memory_store import get_memory_store
                get_memory_store().log_session_event("assistant", text)
            except Exception:
                pass
            self._set_state("speaking")
        return has_output_transcription

    def _schedule_memory_extraction(self) -> None:
        user = self._user_text.strip()
        assistant = self._assistant_text.strip()
        self._user_text = ""
        self._assistant_text = ""
        self._last_input_transcript = ""
        if not user and not assistant:
            return
        try:
            task = asyncio.create_task(
                self._extract_memory(user, assistant), name="nexus-live-memory"
            )
            self._memory_tasks.add(task)
            task.add_done_callback(self._memory_tasks.discard)
        except RuntimeError:  # pragma: no cover - no running loop
            pass

    async def _extract_memory(self, user: str, assistant: str) -> None:
        try:
            if len((user or "").strip()) < 20:
                return
            now = time.monotonic()
            last = getattr(self, "_last_memory_extract_at", 0.0)
            if now - last < 30.0:
                return
            self._last_memory_extract_at = now
            from nexus_memory.fact_extractor import FactExtractor
            from nexus_memory.user_profile import get_user_profile

            facts = await FactExtractor().extract_async(user, assistant)
            if not facts:
                return
            profile = get_user_profile()
            for fact in facts[:10]:
                await asyncio.to_thread(profile.remember, fact)
        except Exception as exc:
            logger.debug("Live memory extraction skipped: %s", exc)

    # ── Tool bridge ────────────────────────────────────────────────────────────

    async def _dispatch_tool_calls(self, calls: List[Any]) -> None:
        for call in calls:
            name = str(getattr(call, "name", "") or "")
            call_id = str(getattr(call, "id", "") or name or uuid.uuid4().hex)
            if not name or call_id in self._tool_tasks:
                continue
            task = asyncio.create_task(
                self._execute_tool(call_id, name, dict(getattr(call, "args", None) or {})),
                name=f"nexus-live-tool-{name}",
            )
            self._tool_tasks[call_id] = task
            task.add_done_callback(lambda _t, key=call_id: self._tool_tasks.pop(key, None))
            self._emit("on_tool_event", name, "running", None)

    async def _execute_tool(self, call_id: str, name: str, args: Dict[str, Any]) -> None:
        started = time.perf_counter()
        status = "success"
        try:
            if name == "screen_vision" or (
                name == "screen_probe"
                and str(args.get("action") or "").strip().lower()
                in ("live_vision", "vision")
            ):
                ok = await self._send_one_screen_frame()
                result: Any = {
                    "success": ok,
                    "result": (
                        "Screenshot captured and sent to live vision stream."
                        if ok
                        else "Screen capture blocked or unavailable."
                    ),
                }
            elif name == "browser_open_url":
                from urllib.parse import urlsplit
                import webbrowser

                url = str(args.get("url") or "").strip()
                parsed = urlsplit(url)
                if parsed.scheme.lower() not in ("http", "https") or not parsed.netloc:
                    result = {"success": False, "error": "Only valid HTTP/HTTPS URLs can be opened."}
                else:
                    await asyncio.to_thread(webbrowser.open, url)
                    result = {"success": True, "result": f"Opened {url}"}
            else:
                from nexus_tools.registry import get_tool_registry

                result = await get_tool_registry().execute(name, args)
            if isinstance(result, str):
                try:
                    import json

                    result = json.loads(result)
                except Exception:
                    pass
            if isinstance(result, dict) and result.get("success") is False:
                status = "error"
        except asyncio.CancelledError:
            self._emit("on_tool_event", name, "cancelled", None)
            raise
        except Exception as exc:
            status = "error"
            result = {"success": False, "error": str(exc)}

        duration_ms = (time.perf_counter() - started) * 1000.0
        self._emit("on_tool_event", name, status, duration_ms)
        try:
            from nexus_memory.memory_store import get_memory_store
            get_memory_store().log_session_event(
                "tool_raw",
                json.dumps({"name": name, "args": args, "status": status, "result": str(result)[:1000]}, ensure_ascii=False),
            )
        except Exception:
            pass

        session = self._session
        if session is None or types is None:
            return
        scheduling = (
            types.FunctionResponseScheduling.WHEN_IDLE
            if name in NON_BLOCKING_TOOLS
            else types.FunctionResponseScheduling.INTERRUPT
        )
        try:
            await session.send_tool_response(
                function_responses=[
                    types.FunctionResponse(
                        id=call_id,
                        name=name,
                        response={"result": result},
                        scheduling=scheduling,
                    )
                ]
            )
        except Exception as exc:
            logger.debug("Live tool response failed (%s): %s", name, exc)

    async def _handle_tool_cancellation(self, cancellation: Any) -> None:
        ids = set(getattr(cancellation, "ids", None) or [])
        for call_id, task in list(self._tool_tasks.items()):
            if call_id not in ids:
                continue
            if not task.done():
                task.cancel()
            self._emit("on_tool_event", call_id.split(":", 1)[0], "cancelled", None)

    # ── Microphone input + activity signals ────────────────────────────────────

    def _get_audio_capture(self) -> Optional[Any]:
        if self._audio_capture is not None:
            return self._audio_capture
        try:
            from nexus_audio.capture import get_audio_capture

            self._audio_capture = get_audio_capture()
            self._capture_owner = True
        except Exception as exc:
            logger.debug("Live audio capture unavailable: %s", exc)
        return self._audio_capture

    def _push_mic_frame(self, frame: bytes) -> None:
        """Feed the HUD radial bars; never let a visualization failure kill audio."""
        if not frame:
            return
        data = bytes(frame)
        callback = getattr(self.callbacks, "on_mic_frame", None)
        if callback is not None:
            try:
                callback(data)
                return
            except Exception as exc:  # pragma: no cover - defensive
                logger.debug("Live mic-frame callback failed: %s", exc)
        try:
            from nexus_overlay.audio_tap import get_audio_tap_manager

            get_audio_tap_manager().push_mic_frame(data)
        except Exception:  # pragma: no cover - defensive
            pass

    def _is_speech_frame(self, frame: bytes) -> bool:
        if not self._click_vad_initialized:
            self._click_vad_initialized = True
            try:
                import webrtcvad

                self._click_vad = webrtcvad.Vad(1)
            except ImportError:
                self._click_vad = None
        if self._click_vad is not None:
            try:
                vad_frame = frame[:960]
                if len(vad_frame) == 960:
                    return bool(self._click_vad.is_speech(vad_frame, 16000))
            except (ValueError, TypeError):
                logger.debug("WebRTC VAD rejected a Live input frame; using RMS")

        try:
            import numpy as np

            samples = np.frombuffer(frame, dtype=np.int16).astype(np.float32)
            if samples.size == 0:
                return False
            rms = float(np.sqrt(np.mean(np.square(samples / 32768.0))))
            return rms > 0.003
        except (ImportError, ValueError):
            return False

    def _auto_stop_reason(self, frame: Optional[bytes] = None) -> Optional[str]:
        if not self._auto_stop_on_silence or not self._activity_active:
            return None

        elapsed = time.monotonic() - self._listen_started_at
        if elapsed >= self.max_listen_s:
            return "max_listen"
        if frame:
            if self._is_speech_frame(frame):
                self._speech_seen = True
                self._speech_ms += 30
                self._silence_ms = 0
            elif self._speech_ms >= 150:
                self._silence_ms += 30

        if self._speech_seen and self._speech_ms >= 150:
            if self._silence_ms >= self.config.silence_stop_s * 1000:
                return "silence"
        elif self._speech_ms < 150 and elapsed >= self.config.no_speech_timeout_s:
            return "no_speech"
        return None

    async def _finish_auto_stop(self, reason: str) -> None:
        await self.hold_activity("up")
        if reason in ("no_speech", "max_listen"):
            self._set_state("idle")

    async def _audio_pump_loop(self) -> None:
        try:
            await self._run_audio_pump()
        except asyncio.CancelledError:
            if self._running and self._session is not None:
                reason = RuntimeError("Gemini Live audio pump was cancelled unexpectedly")
                logger.warning("%s; dropping session for reconnect", reason)
                await asyncio.shield(self._handle_disconnect(reason))
            raise
        except Exception as exc:
            logger.warning("Gemini Live audio pump exited unexpectedly: %s", exc)
            if self._running and self._session is not None:
                await self._handle_disconnect(exc)
        finally:
            if self._running and self._session is not None:
                reason = RuntimeError("Gemini Live audio pump exited unexpectedly")
                logger.warning("%s; dropping session for reconnect", reason)
                await self._handle_disconnect(reason)

    async def _run_audio_pump(self) -> None:
        capture = self._get_audio_capture()
        if capture is None:
            return
        try:
            started = await asyncio.to_thread(capture.ensure_started)
        except Exception as exc:
            self._emit_error(f"Microphone start failed: {exc}")
            return
        if not started:
            self._emit_error("Microphone unavailable for Gemini Live")
            return

        loop = asyncio.get_running_loop()
        frame_queue: asyncio.Queue = asyncio.Queue(maxsize=32)
        self._mic_frame_queue = frame_queue
        subscribe = getattr(capture, "subscribe_live_frames", None)
        unsubscribe = getattr(capture, "unsubscribe_live_frames", None)
        subscribed = callable(subscribe)
        if subscribed:
            subscribe(loop, frame_queue)
        try:
            while self._running and not self._private_mode:
                if not self._activity_active:
                    await asyncio.sleep(0.01)
                    continue
                await self._wait_setup_ready()
                generation = self._activity_generation
                try:
                    if subscribed:
                        frame = await asyncio.wait_for(frame_queue.get(), timeout=0.1)
                    else:
                        # Compatibility for injected capture fakes and older
                        # capture providers; production uses the callback queue.
                        frame = await asyncio.to_thread(capture.get_frame, 0.10)
                except asyncio.TimeoutError:
                    reason = self._auto_stop_reason()
                    if reason:
                        await self._finish_auto_stop(reason)
                    continue
                except asyncio.CancelledError:
                    raise
                except Exception as exc:
                    logger.warning("Live mic frame error; retrying: %s", exc)
                    await asyncio.sleep(0.05)
                    continue
                if not frame:
                    reason = self._auto_stop_reason()
                    if reason:
                        await self._finish_auto_stop(reason)
                    continue
                session = self._session
                if generation != self._activity_generation or not self._activity_active:
                    continue
                self._push_mic_frame(bytes(frame))
                if session is None or types is None:
                    continue
                try:
                    await session.send_realtime_input(
                        audio=types.Blob(
                            data=bytes(frame), mime_type="audio/pcm;rate=16000"
                        )
                    )
                except asyncio.CancelledError:
                    raise
                except Exception as exc:
                    error_text = str(exc).lower()
                    fatal_closed = (
                        isinstance(exc, ConnectionClosed)
                        or bool(getattr(session, "closed", False))
                        or (
                            any(
                                word in error_text
                                for word in ("websocket", "session", "connection")
                            )
                            and "closed" in error_text
                        )
                    )
                    if fatal_closed:
                        if self._session is session:
                            await self._handle_disconnect(exc)
                        break
                    logger.warning("Transient Live audio send failed; retrying: %s", exc)
                    await asyncio.sleep(0.05)
                    continue
                reason = self._auto_stop_reason(bytes(frame))
                if reason:
                    await self._finish_auto_stop(reason)
        finally:
            if subscribed and callable(unsubscribe):
                unsubscribe(frame_queue)
            if self._mic_frame_queue is frame_queue:
                self._mic_frame_queue = None

    async def _wait_setup_ready(self) -> None:
        if self._setup_ready.is_set():
            return
        await self._setup_ready.wait()

    async def hold_activity(self, phase: str, auto_stop: bool = False) -> None:
        """Hold-to-talk: activity_start on key down, activity_end on key up."""
        session = self._session
        if session is None or self._private_mode or types is None:
            return
        if phase == "down":
            if self._activity_active:
                return
            self._cancel_thinking_watchdog()
            self._speech_seen = False
            self._speech_ms = 0
            self._silence_ms = 0
            self._listen_started_at = time.monotonic()
            await self._wait_setup_ready()
            if self._session is not session:
                return
            self.flush_playback()  # barge-in on Right Alt press
            self._activity_generation += 1
            self._drain_mic_frames()
            try:
                await session.send_realtime_input(activity_start=types.ActivityStart())
            except Exception as exc:
                logger.debug("Live activity_start failed: %s", exc)
                return
            self._drain_mic_frames()
            self._activity_active = True
            self._auto_stop_on_silence = bool(auto_stop)
            self._activity_started_at = self._listen_started_at
            self._set_state("listening")
        elif phase == "up":
            if not self._activity_active:
                return
            self._activity_active = False
            self._auto_stop_on_silence = False
            self._activity_generation += 1
            try:
                # Automatic VAD is disabled — sending audio_stream_end here
                # closes the input stream and breaks subsequent turns.
                await session.send_realtime_input(activity_end=types.ActivityEnd())
            except Exception as exc:
                logger.debug("Live activity_end failed: %s", exc)
            self._set_state("thinking")
            self._start_thinking_watchdog()
        self._emit_status()

    async def toggle_activity(self) -> bool:
        """HUD click-to-talk toggle mapped onto activity start/end."""
        if not self.connected or self._private_mode:
            return False
        if self._activity_active:
            await self.hold_activity("up")
        else:
            await self.hold_activity("down", auto_stop=True)
        return self._activity_active

    # ── Playback / barge-in ────────────────────────────────────────────────────

    def _stop_output_stream(self) -> None:
        stream = self._output_stream
        if stream is not None and self._owns_output_stream:
            try:
                stream.stop()
            except Exception as exc:
                logger.warning("Live output stream stop failed: %s", exc)
            try:
                stream.close()
            except Exception as exc:
                logger.warning("Live output stream close failed: %s", exc)
            self._output_stream = None

    def _ensure_output_stream(self) -> None:
        if self._output_stream is not None or not self._owns_output_stream:
            return
        try:
            import sounddevice as sd

            candidate_rates = []
            for sample_rate in (24000, 48000):
                try:
                    sd.check_output_settings(
                        samplerate=sample_rate, channels=1, dtype="int16"
                    )
                    candidate_rates.append(sample_rate)
                except Exception as exc:
                    logger.info(
                        "Live output does not support %s Hz: %s", sample_rate, exc
                    )

            try:
                output_device = sd.query_devices(kind="output")
                default_rate = int(float(output_device.get("default_samplerate") or 0))
                if default_rate and default_rate not in candidate_rates:
                    sd.check_output_settings(
                        samplerate=default_rate, channels=1, dtype="int16"
                    )
                    candidate_rates.append(default_rate)
            except Exception as exc:
                logger.info("Live output default-rate probe failed: %s", exc)

            for sample_rate in candidate_rates:
                stream = None
                try:
                    stream = sd.RawOutputStream(
                        samplerate=sample_rate,
                        channels=1,
                        dtype="int16",
                        blocksize=max(1, int(round(sample_rate * 0.04))),
                        latency=0.15,
                        callback=self._audio_output_callback,
                    )
                    stream.start()
                    self._output_stream = stream
                    self._output_sample_rate = sample_rate
                    self._prebuffer_bytes = int(sample_rate * 0.12) * 2
                    logger.info(
                        "Live PCM output started at %s Hz", sample_rate
                    )
                    return
                except Exception as exc:
                    logger.warning(
                        "Live output stream failed at %s Hz: %s", sample_rate, exc
                    )
                    if stream is not None:
                        try:
                            stream.close()
                        except Exception as close_exc:
                            logger.warning(
                                "Failed Live output stream close after open error: %s",
                                close_exc,
                            )
            logger.warning("No supported Live PCM output sample rate was found")
        except Exception as exc:
            logger.warning("Live PCM output unavailable: %s", exc)

    def enqueue_audio(self, pcm: bytes) -> None:
        if not pcm:
            return
        data = bytes(pcm)
        if len(data) % 2:
            data = data[:-1]
        if not data:
            return
        with self._buf_lock:
            generation = self._playback_generation
            output_rate = self._output_sample_rate
        if output_rate != 24000:
            try:
                import numpy as np

                samples = np.frombuffer(data, dtype=np.int16)
                if output_rate == 48000:
                    resampled = np.empty(samples.size * 2, dtype=np.int16)
                    resampled[::2] = samples
                    if samples.size > 1:
                        mids = (
                            samples[:-1].astype(np.int32)
                            + samples[1:].astype(np.int32)
                        ) / 2.0
                        resampled[1:-1:2] = np.rint(mids).astype(np.int16)
                    resampled[-1] = samples[-1]
                else:
                    output_count = max(
                        1, int(round(samples.size * output_rate / 24000))
                    )
                    source_positions = np.arange(samples.size, dtype=np.float64)
                    target_positions = (
                        np.arange(output_count, dtype=np.float64) * 24000 / output_rate
                    )
                    resampled = np.interp(
                        target_positions, source_positions, samples
                    ).astype(np.int16)
                data = resampled.tobytes()
            except Exception as exc:
                logger.warning("Live PCM resampling failed: %s", exc)
                return
        with self._buf_lock:
            if generation != self._playback_generation:
                return
            if self._turn_audio_done or self._prebuffer_bytes == 0:
                self._priming = True
                self._turn_audio_done = False
                if self._prebuffer_bytes == 0 and output_rate:
                    self._prebuffer_bytes = int(output_rate * 0.12) * 2
            self._pcm_buf.extend(data)

    def flush_playback(self) -> float:
        """Clear pending PCM and abort active audio output buffer immediately."""
        started = time.perf_counter()
        with self._buf_lock:
            self._playback_generation += 1
            self._pcm_buf.clear()
            self._prebuffer_bytes = 0
            self._priming = True
            self._turn_audio_done = False
            self._callback_active_audio = False
        stream = self._output_stream
        if stream is not None and self._owns_output_stream:
            try:
                stream.abort()
                stream.start()
            except Exception:
                pass
        self._last_barge_ms = (time.perf_counter() - started) * 1000.0
        return self._last_barge_ms

    def is_playing(self) -> bool:
        with self._buf_lock:
            return bool(self._pcm_buf) or self._callback_active_audio

    def _audio_output_callback(
        self, outdata: Any, frames: int, time_info: Any, status: Any
    ) -> None:
        """Drain buffered PCM into sounddevice without blocking the audio callback."""
        if status:
            logger.warning("Live output callback status: %s", status)
        needed = max(0, int(frames)) * 2
        played = b""
        try:
            with self._buf_lock:
                if self._priming and (
                    len(self._pcm_buf) >= self._prebuffer_bytes
                    or self._turn_audio_done
                ):
                    self._priming = False
                if self._priming:
                    output = b"\x00" * needed
                    self._callback_active_audio = False
                else:
                    take = min(needed, len(self._pcm_buf))
                    played = bytes(self._pcm_buf[:take])
                    output = played + b"\x00" * (needed - take)
                    del self._pcm_buf[:take]
                    self._callback_active_audio = take > 0
                outdata[:needed] = output
                finished = (
                    self._turn_audio_done
                    and not self._pcm_buf
                    and not self._callback_active_audio
                )
            if played:
                self._emit_played_audio(played)
            if finished:
                self._set_state("idle")
                self._emit_status()
        except Exception as exc:
            logger.warning("Live output callback failed: %s", exc, exc_info=True)
            try:
                outdata[:] = b"\x00" * len(outdata)
            except Exception as silence_exc:
                logger.warning(
                    "Live output callback could not zero-fill: %s", silence_exc
                )
            with self._buf_lock:
                self._callback_active_audio = False
                finished = self._turn_audio_done and not self._pcm_buf
            if finished:
                self._set_state("idle")
                self._emit_status()

    def _emit_played_audio(self, pcm: bytes) -> None:
        """Forward audio to the FFT tap at the rate it is actually played."""
        try:
            import numpy as np

            samples = np.frombuffer(pcm, dtype=np.int16)
            if samples.size == 0:
                return
            output_count = max(
                1, int(round(samples.size * 16000 / self._output_sample_rate))
            )
            positions = (
                np.arange(output_count, dtype=np.float64)
                * self._output_sample_rate
                / 16000
            )
            resampled = np.interp(
                positions,
                np.arange(samples.size, dtype=np.float64),
                samples.astype(np.float64),
            ).astype(np.int16)
            self._emit("on_audio_output", resampled.tobytes())
        except Exception as exc:
            logger.warning("Live playback audio tap failed: %s", exc)

    def _mark_output_turn_complete(self) -> None:
        with self._buf_lock:
            self._turn_audio_done = True
            finished = not self._pcm_buf and not self._callback_active_audio
        if finished:
            self._set_state("idle")
            self._emit_status()

    def _drain_mic_frames(self) -> None:
        capture = self._get_audio_capture()
        frame_queue = getattr(capture, "_frame_queue", None)
        for target in (frame_queue, self._mic_frame_queue):
            if target is None:
                continue
            while True:
                try:
                    target.get_nowait()
                except (queue.Empty, asyncio.QueueEmpty):
                    break

    # ── Private mode + screen vision ───────────────────────────────────────────

    async def set_private_mode(self, enabled: bool) -> Dict[str, Any]:
        """LOCAL mode: disconnect immediately and block every outbound frame."""
        enabled = bool(enabled)
        self._private_mode = enabled
        self._vision_watch = False
        self._vision_watch_enabled = False
        self._last_sent_thumbnail = None
        self._video_session_started_at = None
        if self._vision_task and not self._vision_task.done():
            self._vision_task.cancel()
            self._vision_task = None
        if enabled:
            await self.stop()
        elif self.config.enabled:
            await self.start()
        self._emit("on_vision_status", False)
        self._emit_status()
        return self._status()

    @staticmethod
    def _capture_screen_jpeg() -> bytes:
        """Backward compatibility: capture screen as JPEG only (for existing tests)."""
        jpeg_bytes, _ = GeminiLiveSession._capture_screen_jpeg_and_thumbnail()
        return jpeg_bytes

    @staticmethod
    def _capture_screen_jpeg_and_thumbnail() -> Tuple[bytes, Any]:
        """
        Capture screen as JPEG and also return 64x36 grayscale NumPy thumbnail for diffing.
        Returns: (jpeg_bytes, thumbnail_array)
        """
        import numpy as np
        from PIL import ImageGrab

        image = ImageGrab.grab().convert("RGB")
        try:
            from nexus_tools.screen_probe import apply_privacy_masks
            image = apply_privacy_masks(image)
        except Exception:
            pass
        # Full JPEG for sending
        image_full = image.copy()
        image_full.thumbnail((1024, 1024))
        buffer = io.BytesIO()
        image_full.save(buffer, format="JPEG", quality=72)
        jpeg_bytes = buffer.getvalue()
        
        # Thumbnail for diffing (64x36 grayscale)
        thumb = image.copy()
        thumb.thumbnail((64, 36))
        thumb_gray = thumb.convert("L")  # grayscale
        thumb_array = np.array(thumb_gray, dtype=np.float32)  # 0-255
        return jpeg_bytes, thumb_array

    async def send_text_turn(self, text: str) -> bool:
        if not text or self._session is None:
            return False
        try:
            await self._session.send_client_content(
                turns={"role": "user", "parts": [{"text": json.loads(json.dumps(text))}]},
                turn_complete=True,
            )
            return True
        except Exception as exc:
            logger.warning("Live text turn failed: %s", exc)
            return False

    def push_video_frame_threadsafe(self, jpeg_bytes: bytes) -> bool:
        if not jpeg_bytes:
            return False
        loop = getattr(self, "_running_loop", None)
        if loop is None or not loop.is_running():
            return False
        try:
            asyncio.run_coroutine_threadsafe(self._push_video_frame(jpeg_bytes), loop)
            return True
        except Exception:
            return False

    async def _push_video_frame(self, jpeg_bytes: bytes) -> None:
        if self._session is not None:
            await self._session.send_realtime_input(
                video=types.Blob(data=jpeg_bytes, mime_type="image/jpeg")
            )

    async def send_screen_frame(self, *, watch: bool = False) -> bool:
        """Send one fresh JPEG, or start/stop a 1 FPS watch stream."""
        if watch:
            return await self.set_vision_watch(True)
        return await self._send_one_screen_frame()

    async def _send_one_screen_frame(self) -> bool:
        # An EYE click is explicit opt-in; [live].vision_enabled only governs
        # automatic vision on boot, never a deliberate user action.
        if self._private_mode or self._session is None or types is None:
            self._emit("on_vision_status", False)
            return False
        try:
            jpeg, thumb = await asyncio.to_thread(self._capture_screen_jpeg_and_thumbnail)
            
            # Track video session start for rollover (Part 4)
            if self._video_session_started_at is None:
                self._video_session_started_at = time.monotonic()
            
            await self._session.send_realtime_input(
                video=types.Blob(data=jpeg, mime_type="image/jpeg")
            )
            self._last_sent_thumbnail = thumb
            self._emit("on_vision_status", self._vision_watch_enabled)
            return True
        except Exception as exc:
            logger.debug("Live screen frame failed: %s", exc)
            return False

    async def set_vision_watch(self, enabled: bool) -> bool:
        self._eye_muted_by_user = not bool(enabled)
        enabled = (
            bool(enabled) and not self._private_mode and self._session is not None
        )
        # Vision watch enabled flag persists across rollover reconnects
        self._vision_watch_enabled = enabled
        self._vision_watch = enabled
        if not enabled:
            if self._vision_task and not self._vision_task.done():
                self._vision_task.cancel()
            self._vision_task = None
            self._last_sent_thumbnail = None
            self._video_session_started_at = None
            self._emit("on_vision_status", False)
            return False
        await self._send_one_screen_frame()
        if self._vision_task is None or self._vision_task.done():
            self._vision_task = asyncio.create_task(
                self._vision_watch_loop(), name="nexus-live-vision"
            )
        self._emit("on_vision_status", True)
        return True

    async def _vision_watch_loop(self) -> None:
        """
        EYE frame diffing + seamless rollover (Upgrade #4).
        
        - Compute 64x36 grayscale thumbnail of each frame
        - Compare mean absolute diff against last sent thumbnail
        - Skip unchanged frames (threshold >= 1.8 on 0-255 scale)
        - 15.0s max quiet-screen heartbeat
        - Rollover at 110.0s: wait up to 5s for active speech/turn, then reconnect
        """
        import numpy as np
        
        DIFF_THRESHOLD = 1.8  # mean absolute diff on 0-255 scale
        QUIET_HEARTBEAT = 15.0  # seconds
        ROLLOVER_AT = 110.0  # seconds
        ROLLOVER_GRACE = 5.0  # seconds
        
        last_sent_time = time.monotonic()
        
        try:
            while self._vision_watch_enabled and self._session is not None and not self._private_mode:
                await asyncio.sleep(1.0)
                
                if self._session is None or self._private_mode:
                    break
                
                # Check rollover
                if self._video_session_started_at is not None:
                    elapsed = time.monotonic() - self._video_session_started_at
                    if elapsed >= ROLLOVER_AT:
                        # Rollover: wait up to 5s for active turn to finish
                        grace_deadline = time.monotonic() + ROLLOVER_GRACE
                        while time.monotonic() < grace_deadline:
                            # Check if model is currently speaking/thinking
                            if self._state in ("speaking", "thinking"):
                                await asyncio.sleep(0.2)
                                continue
                            break
                        # Reconnect transparently
                        logger.info("EYE rollover: reconnecting Live session at %.1fs", elapsed)
                        self._vision_watch = False  # Stop current loop
                        try:
                            # Keep _vision_watch_enabled = True
                            # Reset video session timer
                            self._video_session_started_at = None
                            self._last_sent_thumbnail = None
                            # Trigger reconnect with resumption handle
                            await self._handle_disconnect(RuntimeError("EYE rollover reconnect"))
                            self._vision_watch_enabled = True
                            await self.start()
                            if self._session is not None:
                                # Restart vision watch
                                self._vision_watch = True
                                await self._send_one_screen_frame()
                                last_sent_time = time.monotonic()
                                continue
                        except Exception as e:
                            logger.error("EYE rollover reconnect failed: %s", e)
                        break
                
                # Capture frame and thumbnail
                try:
                    jpeg, thumb = await asyncio.to_thread(self._capture_screen_jpeg_and_thumbnail)
                except Exception as e:
                    logger.debug("Screen capture failed in watch loop: %s", e)
                    continue
                
                # Frame diffing: compare mean absolute diff
                send_frame = True
                if self._last_sent_thumbnail is not None:
                    # Ensure same shape
                    if thumb.shape == self._last_sent_thumbnail.shape:
                        diff = np.mean(np.abs(thumb.astype(np.float32) - self._last_sent_thumbnail.astype(np.float32)))
                        if diff < DIFF_THRESHOLD:
                            send_frame = False
                
                # Quiet heartbeat: force send every 15s even if unchanged
                if not send_frame:
                    if time.monotonic() - last_sent_time >= QUIET_HEARTBEAT:
                        send_frame = True
                
                if send_frame:
                    try:
                        await self._session.send_realtime_input(
                            video=types.Blob(data=jpeg, mime_type="image/jpeg")
                        )
                        self._last_sent_thumbnail = thumb
                        last_sent_time = time.monotonic()
                    except Exception as e:
                        logger.debug("Live vision send failed: %s", e)
                        # Session might be dead; loop will exit
                        break
                        
        except asyncio.CancelledError:
            raise
        except Exception as e:
            logger.error("Vision watch loop error: %s", e)

    # ── Diagnostics (used by selftest / tests) ─────────────────────────────────

    def setup_frame(self) -> Dict[str, Any]:
        """Serialized setup frame with all None fields removed."""
        config = build_live_connect_config(self.config)
        return config.model_dump(exclude_none=True) if hasattr(config, "model_dump") else {}

```

## FILE: nexus_brain/action_policy.py
```py
"""
NEXUS AI v4.0 — Action Risk Classifier & Undo Journal
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Provides:
1. ActionRiskClassifier: Categorizes tool actions as READ_ONLY, REVERSIBLE_WRITE, or DESTRUCTIVE_OR_EXTERNAL
2. UndoJournal: SQLite WAL + snapshot blobs for reversible operations (file ops, clipboard)
"""

from __future__ import annotations

import json
import logging
import re
import sqlite3
import threading
import uuid
import ctypes
import ctypes.wintypes
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from nexus_config.settings import APP_ROOT

logger = logging.getLogger("nexus.action_policy")

# ─── Risk Classification ──────────────────────────────────────────────────────

class RiskLevel:
    READ_ONLY = "READ_ONLY"
    REVERSIBLE_WRITE = "REVERSIBLE_WRITE"
    DESTRUCTIVE_OR_EXTERNAL = "DESTRUCTIVE_OR_EXTERNAL"


class ActionRiskClassifier:
    """
    Classifies tool actions by risk level for approval gating.
    
    Classification rules:
    - READ_ONLY: No state mutation (read, list, search, get, inspect, position, etc.)
    - REVERSIBLE_WRITE: Local state changes that can be undone (file write/move/delete, clipboard write, window ops)
    - DESTRUCTIVE_OR_EXTERNAL: External side effects or hard-to-reverse (send email, browser navigation, 
      system commands, approvals, permanent deletions, network requests)
    """
    
    # Tool -> {action -> risk_level}
    _RULES: Dict[str, Dict[str, str]] = {
        "file_manager": {
            "read": RiskLevel.READ_ONLY,
            "list": RiskLevel.READ_ONLY,
            "search": RiskLevel.READ_ONLY,
            "exists": RiskLevel.READ_ONLY,
            "info": RiskLevel.READ_ONLY,
            "write": RiskLevel.REVERSIBLE_WRITE,
            "copy": RiskLevel.REVERSIBLE_WRITE,
            "move": RiskLevel.REVERSIBLE_WRITE,
            "delete": RiskLevel.REVERSIBLE_WRITE,  # Can undo via journal (recreate)
            "mkdir": RiskLevel.REVERSIBLE_WRITE,
            "apply_patch": RiskLevel.REVERSIBLE_WRITE,
            "undo": RiskLevel.READ_ONLY,
            "undo_history": RiskLevel.READ_ONLY,
        },
        "web_tools": {
            "search": RiskLevel.READ_ONLY,
            "fetch": RiskLevel.READ_ONLY,
            "http_request": RiskLevel.DESTRUCTIVE_OR_EXTERNAL,  # Network side effects
            "weather": RiskLevel.READ_ONLY,
            "browser_ghost": RiskLevel.DESTRUCTIVE_OR_EXTERNAL,  # Browser automation = external
            "cdp_status": RiskLevel.READ_ONLY,
            "launch_debug_browser": RiskLevel.REVERSIBLE_WRITE,
        },
        "personal_ops": {
            "reminder": RiskLevel.REVERSIBLE_WRITE,
            "chief_of_staff": RiskLevel.READ_ONLY,
            "focus_guard": RiskLevel.REVERSIBLE_WRITE,
            "email": RiskLevel.DESTRUCTIVE_OR_EXTERNAL,  # Sending email = external
            "calendar": RiskLevel.DESTRUCTIVE_OR_EXTERNAL,  # Calendar writes = external
            "approval": RiskLevel.READ_ONLY,
            "undo": RiskLevel.READ_ONLY,
            "undo_history": RiskLevel.READ_ONLY,
        },
        "device_control": {
            "media": RiskLevel.REVERSIBLE_WRITE,
            "brightness": RiskLevel.REVERSIBLE_WRITE,
            "lock_pc": RiskLevel.DESTRUCTIVE_OR_EXTERNAL,
            "app_usage": RiskLevel.READ_ONLY,
            "startup_apps": RiskLevel.READ_ONLY,
            "set_startup_app": RiskLevel.REVERSIBLE_WRITE,
            "clean_temp_files": RiskLevel.REVERSIBLE_WRITE,
            "find_user_files": RiskLevel.READ_ONLY,
            "system_monitor": RiskLevel.READ_ONLY,
        },
        "knowledge_memory": {
            "add_entity": RiskLevel.REVERSIBLE_WRITE,
            "add_relation": RiskLevel.REVERSIBLE_WRITE,
            "neighbors": RiskLevel.READ_ONLY,
            "query": RiskLevel.READ_ONLY,
            "search": RiskLevel.READ_ONLY,
            "delete": RiskLevel.REVERSIBLE_WRITE,
            "remember": RiskLevel.REVERSIBLE_WRITE,
            "recall": RiskLevel.READ_ONLY,
            "forget": RiskLevel.REVERSIBLE_WRITE,
            "profile_read": RiskLevel.READ_ONLY,
            "profile_write": RiskLevel.REVERSIBLE_WRITE,
            "clipboard_read": RiskLevel.READ_ONLY,
            "clipboard_write": RiskLevel.REVERSIBLE_WRITE,
            "session_recall": RiskLevel.READ_ONLY,
            "permanent_recall": RiskLevel.READ_ONLY,
            "task_recall": RiskLevel.READ_ONLY,
            "vector_recall": RiskLevel.READ_ONLY,
        },
        "screen_probe": {
            "see": RiskLevel.READ_ONLY,
            "snapshot": RiskLevel.READ_ONLY,
            "foreground": RiskLevel.READ_ONLY,
            "controls": RiskLevel.READ_ONLY,
            "ocr": RiskLevel.READ_ONLY,
            "find_text": RiskLevel.READ_ONLY,
            "privacy_check": RiskLevel.READ_ONLY,
            "set_of_mark": RiskLevel.READ_ONLY,
        },
        "desktop_automation": {
            "elements": RiskLevel.READ_ONLY,
            "click_element": RiskLevel.REVERSIBLE_WRITE,
            "type_element": RiskLevel.REVERSIBLE_WRITE,
            "click": RiskLevel.REVERSIBLE_WRITE,
            "double_click": RiskLevel.REVERSIBLE_WRITE,
            "right_click": RiskLevel.REVERSIBLE_WRITE,
            "type": RiskLevel.REVERSIBLE_WRITE,
            "paste": RiskLevel.REVERSIBLE_WRITE,
            "wait": RiskLevel.READ_ONLY,
            "hotkey": RiskLevel.REVERSIBLE_WRITE,
            "move": RiskLevel.REVERSIBLE_WRITE,
            "drag": RiskLevel.REVERSIBLE_WRITE,
            "scroll": RiskLevel.REVERSIBLE_WRITE,
            "screenshot": RiskLevel.READ_ONLY,
            "locate": RiskLevel.READ_ONLY,
            "position": RiskLevel.READ_ONLY,
            "keypress": RiskLevel.REVERSIBLE_WRITE,
            "hold": RiskLevel.REVERSIBLE_WRITE,
            "release": RiskLevel.REVERSIBLE_WRITE,
            "click_mark": RiskLevel.REVERSIBLE_WRITE,
            "click_control": RiskLevel.REVERSIBLE_WRITE,
            "list": RiskLevel.READ_ONLY,
            "list_windows": RiskLevel.READ_ONLY,
            "exists": RiskLevel.READ_ONLY,
            "window_exists": RiskLevel.READ_ONLY,
            "focus": RiskLevel.REVERSIBLE_WRITE,
            "snap_left": RiskLevel.REVERSIBLE_WRITE,
            "snap_right": RiskLevel.REVERSIBLE_WRITE,
            "minimize": RiskLevel.REVERSIBLE_WRITE,
            "maximize": RiskLevel.REVERSIBLE_WRITE,
            "restore": RiskLevel.REVERSIBLE_WRITE,
            "resize": RiskLevel.REVERSIBLE_WRITE,
            "close": RiskLevel.REVERSIBLE_WRITE,
            "canvas_annotate": RiskLevel.REVERSIBLE_WRITE,
            "canvas_mode": RiskLevel.REVERSIBLE_WRITE,
            "canvas_clear": RiskLevel.REVERSIBLE_WRITE,
        },
        "window_manager": {
            "list": RiskLevel.READ_ONLY,
            "focus": RiskLevel.REVERSIBLE_WRITE,
            "move": RiskLevel.REVERSIBLE_WRITE,
            "resize": RiskLevel.REVERSIBLE_WRITE,
            "minimize": RiskLevel.REVERSIBLE_WRITE,
            "restore": RiskLevel.REVERSIBLE_WRITE,
            "maximize": RiskLevel.REVERSIBLE_WRITE,
            "snap_left": RiskLevel.REVERSIBLE_WRITE,
            "snap_right": RiskLevel.REVERSIBLE_WRITE,
            "close": RiskLevel.REVERSIBLE_WRITE,  # Can reopen
            "exists": RiskLevel.READ_ONLY,
        },
        "open_application": {
            "open": RiskLevel.REVERSIBLE_WRITE,
            "close": RiskLevel.REVERSIBLE_WRITE,
        },
        "run_system_command": {
            "run": RiskLevel.DESTRUCTIVE_OR_EXTERNAL,
        },
        "task_runner": {
            "status": RiskLevel.READ_ONLY,
            "recall": RiskLevel.READ_ONLY,
            "list_routines": RiskLevel.READ_ONLY,
            "spawn": RiskLevel.REVERSIBLE_WRITE,
            "watch": RiskLevel.REVERSIBLE_WRITE,
            "pause": RiskLevel.REVERSIBLE_WRITE,
            "resume": RiskLevel.REVERSIBLE_WRITE,
            "cancel": RiskLevel.REVERSIBLE_WRITE,
            "compile_routine": RiskLevel.REVERSIBLE_WRITE,
            "run_routine": RiskLevel.REVERSIBLE_WRITE,
            "sandbox_start": RiskLevel.REVERSIBLE_WRITE,
            "sandbox_stop": RiskLevel.REVERSIBLE_WRITE,
            "delete_routine": RiskLevel.REVERSIBLE_WRITE,
        },
        "mcp_bridge": {
            "call": RiskLevel.DESTRUCTIVE_OR_EXTERNAL,
        },
    }
    
    _DEFAULT_TOOL_ACTIONS: dict[str, str] = {
        "run_system_command": "run",
    }

    @classmethod
    def classify(cls, tool_name: str, action: str = "") -> str:
        """
        Classify a tool action by risk level.
        
        Args:
            tool_name: Canonical tool name (e.g., "file_manager", "web_tools")
            action: Action within the tool (e.g., "write", "delete", "search")
        
        Returns:
            One of: READ_ONLY, REVERSIBLE_WRITE, DESTRUCTIVE_OR_EXTERNAL
        """
        tool_rules = cls._RULES.get(tool_name, {})
        resolved_action = (action or cls._DEFAULT_TOOL_ACTIONS.get(tool_name, "")).strip().lower()
        if not resolved_action:
            # No action specified - default to READ_ONLY for unknown tools
            # to avoid blocking legitimate tool calls
            return RiskLevel.READ_ONLY
        return tool_rules.get(resolved_action, RiskLevel.DESTRUCTIVE_OR_EXTERNAL)  # Default to safest
    
    _DELETE_FILE_ACTIONS = {
        "delete", "delete_file", "delete_dir", "rmdir", "remove", "wipe",
    }
    _DELETE_CMD_RE = re.compile(
        r"\b(?:del|erase|rd|rmdir|remove-item|rm|format|diskpart)\b",
        re.IGNORECASE,
    )

    @classmethod
    def requires_approval(
        cls,
        tool_name: str,
        action: str,
        approval_mode: str = "balanced",
        tool_input: Optional[Dict[str, Any]] = None,
    ) -> bool:
        """
        Determine if an action requires explicit user approval.
        
        Args:
            tool_name: Canonical tool name
            action: Action within the tool
            approval_mode: "strict" (all non-read), "balanced" (destructive only),
                           "delete_only" (destructive deletes only), "auto" (none)
            tool_input: Optional tool input dict for inspecting shell delete commands
        
        Returns:
            True if approval required, False otherwise
        """
        if approval_mode == "auto":
            return False

        if approval_mode == "delete_only":
            act_low = (action or "").strip().lower()
            if tool_name == "file_manager" and act_low in cls._DELETE_FILE_ACTIONS:
                return True
            if tool_name == "run_system_command":
                inp = tool_input or {}
                cmd_str = f"{inp.get('command', '')} {' '.join(str(a) for a in (inp.get('args') or []))}"
                if cls._DELETE_CMD_RE.search(cmd_str):
                    return True
            return False
        
        risk = cls.classify(tool_name, action)
        
        if approval_mode == "strict":
            return risk != RiskLevel.READ_ONLY
        
        # balanced: only DESTRUCTIVE_OR_EXTERNAL requires approval
        return risk == RiskLevel.DESTRUCTIVE_OR_EXTERNAL


# ─── Undo Journal ─────────────────────────────────────────────────────────────

UNDO_DB_PATH = APP_ROOT / "undo_journal" / "undo.db"
UNDO_BLOBS_DIR = APP_ROOT / "undo_journal" / "blobs"
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB per file
MAX_ENTRIES = 50  # Retain last 50 entries


@dataclass
class UndoEntry:
    """Single undo journal entry."""
    id: str
    tool_name: str
    action: str
    timestamp: str
    description: str
    snapshot_path: Optional[str] = None  # Path to blob file
    metadata: Optional[Dict[str, Any]] = None
    created: bool = False  # True if this was a newly created file (undo = delete)


class WINDOWPLACEMENT(ctypes.Structure):
    _fields_ = [
        ("length", ctypes.c_uint),
        ("flags", ctypes.c_uint),
        ("showCmd", ctypes.c_uint),
        ("ptMinPosition", ctypes.wintypes.POINT),
        ("ptMaxPosition", ctypes.wintypes.POINT),
        ("rcNormalPosition", ctypes.wintypes.RECT),
    ]


class UndoJournal:
    """
    SQLite WAL journal with snapshot blobs for reversible operations.
    
    Tracks:
    - file_manager: write, overwrite, move, delete, apply_patch (snapshot before change)
    - clipboard_write: prior clipboard text
    - window_manager: window state before move/resize/minimize/maximize/close
    - open_application: process info before launch
    
    Provides:
    - undo_last(steps=1): Revert last N operations
    - list_history(limit=20): Show recent reversible actions
    """
    
    _instance: Optional["UndoJournal"] = None
    _lock = threading.Lock()
    
    def __new__(cls) -> "UndoJournal":
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._initialized = False
            return cls._instance
    
    def __init__(self) -> None:
        if getattr(self, "_initialized", False):
            return
        self._initialized = True
        
        UNDO_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        UNDO_BLOBS_DIR.mkdir(parents=True, exist_ok=True)
        
        self._db_lock = threading.Lock()
        self._conn = sqlite3.connect(str(UNDO_DB_PATH), check_same_thread=False)
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA synchronous=NORMAL")
        self._create_tables()
        
        logger.info(f"UndoJournal initialized at {UNDO_DB_PATH}")
    
    def _create_tables(self) -> None:
        self._conn.executescript("""
            CREATE TABLE IF NOT EXISTS undo_log (
                id TEXT PRIMARY KEY,
                tool_name TEXT NOT NULL,
                action TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                description TEXT NOT NULL,
                snapshot_path TEXT,
                metadata TEXT,
                created INTEGER NOT NULL DEFAULT 0
            );
            CREATE INDEX IF NOT EXISTS idx_undo_timestamp ON undo_log(timestamp DESC);
        """)
        self._conn.commit()
    
    def _save_blob(self, data: bytes) -> Optional[str]:
        """Save binary blob to file, return relative path."""
        if not data:
            return None
        blob_id = uuid.uuid4().hex[:16]
        blob_path = UNDO_BLOBS_DIR / f"{blob_id}.bin"
        try:
            blob_path.write_bytes(data)
            return f"blobs/{blob_id}.bin"
        except Exception as e:
            logger.error(f"Failed to save undo blob: {e}")
            return None
    
    def _load_blob(self, rel_path: str) -> Optional[bytes]:
        """Load binary blob from file."""
        if not rel_path:
            return None
        blob_path = UNDO_DB_PATH.parent / rel_path
        try:
            return blob_path.read_bytes()
        except Exception as e:
            logger.error(f"Failed to load undo blob: {e}")
            return None
    
    def snapshot_file(
        self,
        file_path: Path,
        tool_name: str = "file_manager",
        action: str = "snapshot",
        description: str = "",
        metadata: Optional[Dict[str, Any]] = None,
        created: bool = False,
    ) -> Optional[str]:
        """
        Snapshot a file before modification. Returns undo entry ID.
        
        Args:
            file_path: Path to file being modified
            tool_name: Tool performing the action
            action: Action being performed
            description: Human-readable description
            metadata: Additional context (e.g., {"old_path": "...", "new_path": "..."} for move)
            created: True if this is a new file (undo = delete the file)
        
        Returns:
            Undo entry ID if snapshotted, None if skipped (too large, etc.)
        """
        if not file_path.exists() and not created:
            return None
        
        # Read file content (with size limit)
        content = b""
        is_dir = file_path.is_dir() if file_path.exists() else False
        if file_path.exists() and file_path.is_file():
            try:
                stat = file_path.stat()
                if stat.st_size > MAX_FILE_SIZE:
                    logger.warning(f"File too large for undo snapshot: {file_path} ({stat.st_size} bytes)")
                    return None
                content = file_path.read_bytes()
            except Exception as e:
                logger.error(f"Failed to read file for snapshot: {e}")
                return None
        
        blob_rel = self._save_blob(content) if content else ""
        if not blob_rel and not created and not is_dir:
            return None
        
        entry_id = uuid.uuid4().hex[:12]
        now = datetime.now(timezone.utc).isoformat()
        
        meta = metadata or {}
        meta["file_path"] = str(file_path)
        meta["is_dir"] = is_dir
        if created:
            meta["created"] = True
        
        with self._db_lock:
            self._conn.execute(
                "INSERT INTO undo_log (id, tool_name, action, timestamp, description, snapshot_path, metadata, created) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (entry_id, tool_name, action, now, description, blob_rel, json.dumps(meta), 1 if created else 0)
            )
            self._conn.commit()
        
        self._prune_old_entries()
        logger.debug(f"UndoJournal: snapshotted {file_path} (id={entry_id}, created={created})")
        return entry_id
    
    def snapshot_clipboard(self, prior_text: str, tool_name: str = "knowledge_memory", 
                           action: str = "clipboard_write") -> Optional[str]:
        """Snapshot clipboard text before overwrite."""
        if not prior_text:
            return None
        
        blob_rel = self._save_blob(prior_text.encode("utf-8"))
        if not blob_rel:
            return None
        
        entry_id = uuid.uuid4().hex[:12]
        now = datetime.now(timezone.utc).isoformat()
        
        with self._db_lock:
            self._conn.execute(
                "INSERT INTO undo_log (id, tool_name, action, timestamp, description, snapshot_path, metadata, created) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (entry_id, tool_name, action, now, "Clipboard write", blob_rel, json.dumps({"type": "clipboard"}), 0)
            )
            self._conn.commit()
        
        self._prune_old_entries()
        logger.debug(f"UndoJournal: snapshotted clipboard (id={entry_id})")
        return entry_id
    
    def snapshot_window_state(self, hwnd: int, tool_name: str = "window_manager", 
                              action: str = "move") -> Optional[str]:
        """Snapshot window position/size/state before modification."""
        if not hwnd:
            return None
        
        try:
            import ctypes
            import ctypes.wintypes as w
            
            user32 = ctypes.windll.user32
            
            # Get window rect
            rect = w.RECT()
            user32.GetWindowRect(hwnd, ctypes.byref(rect))
            
            # Get window placement (for minimized/maximized state)
            placement = WINDOWPLACEMENT()
            placement.length = ctypes.sizeof(placement)
            user32.GetWindowPlacement(hwnd, ctypes.byref(placement))
            
            # Get window title
            n = user32.GetWindowTextLengthW(hwnd)
            title = ""
            if n:
                buf = ctypes.create_unicode_buffer(n + 1)
                user32.GetWindowTextW(hwnd, buf, n + 1)
                title = buf.value
            
            state = {
                "hwnd": hwnd,
                "rect": {"left": rect.left, "top": rect.top, "right": rect.right, "bottom": rect.bottom},
                "show_cmd": placement.showCmd,
                "title": title,
            }
            
            blob_rel = self._save_blob(json.dumps(state).encode("utf-8"))
            if not blob_rel:
                return None
            
            entry_id = uuid.uuid4().hex[:12]
            now = datetime.now(timezone.utc).isoformat()
            
            with self._db_lock:
                self._conn.execute(
                    "INSERT INTO undo_log (id, tool_name, action, timestamp, description, snapshot_path, metadata, created) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (entry_id, tool_name, action, now, f"Window state before {action}", 
                     blob_rel, json.dumps({"type": "window_state"}), 0)
                )
                self._conn.commit()
            
            self._prune_old_entries()
            logger.debug(f"UndoJournal: snapshotted window {hwnd} (id={entry_id})")
            return entry_id
            
        except Exception as e:
            logger.error(f"Failed to snapshot window state: {e}")
            return None
    
    def _prune_old_entries(self) -> None:
        """Remove entries beyond MAX_ENTRIES, cleaning up blobs."""
        with self._db_lock:
            # Get entries to delete
            rows = self._conn.execute(
                "SELECT id, snapshot_path FROM undo_log ORDER BY timestamp DESC LIMIT -1 OFFSET ?",
                (MAX_ENTRIES,)
            ).fetchall()
            
            for entry_id, blob_rel in rows:
                if blob_rel:
                    blob_path = UNDO_DB_PATH.parent / blob_rel
                    try:
                        blob_path.unlink(missing_ok=True)
                    except Exception:
                        pass
                
                self._conn.execute("DELETE FROM undo_log WHERE id = ?", (entry_id,))
            
            if rows:
                self._conn.commit()
    
    def undo_last(self, steps: int = 1) -> Dict[str, Any]:
        """
        Undo the last N reversible operations.
        
        Returns:
            Dict with keys: success, undone_count, results (list), error
        """
        if steps < 1:
            return {"success": False, "error": "steps must be >= 1"}
        
        with self._db_lock:
            rows = self._conn.execute(
                "SELECT id, tool_name, action, timestamp, description, snapshot_path, metadata, created "
                "FROM undo_log ORDER BY timestamp DESC LIMIT ?",
                (steps,)
            ).fetchall()
        
        if not rows:
            return {"success": False, "error": "No undo history available"}
        
        results = []
        undone = 0
        
        for row in rows:
            entry_id, tool_name, action, timestamp, description, blob_rel, meta_json, created = row
            meta = json.loads(meta_json) if meta_json else {}
            
            try:
                if created:
                    # This was a newly created file - undo = delete it
                    file_path = Path(meta.get("file_path", ""))
                    if file_path.exists():
                        if file_path.is_dir():
                            file_path.rmdir()
                        else:
                            file_path.unlink()
                        results.append({"id": entry_id, "action": "deleted_created_file", "path": str(file_path)})
                        undone += 1
                    else:
                        results.append({"id": entry_id, "action": "file_already_gone", "path": str(file_path)})
                
                elif blob_rel:
                    blob_data = self._load_blob(blob_rel)
                    if blob_data is None:
                        results.append({"id": entry_id, "action": "blob_missing", "error": "Snapshot data not found"})
                        continue
                    
                    file_path = Path(meta.get("file_path", ""))
                    
                    if meta.get("type") == "clipboard":
                        # Restore clipboard
                        import pyperclip
                        pyperclip.copy(blob_data.decode("utf-8"))
                        results.append({"id": entry_id, "action": "clipboard_restored"})
                        undone += 1
                    
                    elif meta.get("type") == "window_state":
                        # Restore window state
                        state = json.loads(blob_data.decode("utf-8"))
                        hwnd = state.get("hwnd")
                        if hwnd:
                            import ctypes
                            user32 = ctypes.windll.user32
                            
                            rect = state.get("rect", {})
                            if rect:
                                user32.MoveWindow(hwnd, rect["left"], rect["top"], 
                                                  rect["right"] - rect["left"], rect["bottom"] - rect["top"], True)
                            
                            show_cmd = state.get("show_cmd", 1)
                            if show_cmd in (2, 3):  # SW_MINIMIZE, SW_MAXIMIZE
                                user32.ShowWindow(hwnd, show_cmd)
                            
                            results.append({"id": entry_id, "action": "window_restored", "hwnd": hwnd})
                            undone += 1
                        else:
                            results.append({"id": entry_id, "action": "window_hwnd_missing"})
                    
                    else:
                        # Regular file restore
                        if file_path:
                            file_path.write_bytes(blob_data)
                            if action == "move" and meta.get("destination"):
                                destination = Path(meta["destination"])
                                if destination != file_path:
                                    destination.unlink(missing_ok=True)
                            results.append({"id": entry_id, "action": "file_restored", "path": str(file_path)})
                            undone += 1
                        else:
                            results.append({"id": entry_id, "action": "no_file_path"})
                
                # Remove from journal after successful undo
                with self._db_lock:
                    self._conn.execute("DELETE FROM undo_log WHERE id = ?", (entry_id,))
                    if blob_rel:
                        blob_path = UNDO_DB_PATH.parent / blob_rel
                        blob_path.unlink(missing_ok=True)
                    self._conn.commit()
                    
            except Exception as e:
                logger.error(f"Undo failed for {entry_id}: {e}")
                results.append({"id": entry_id, "action": "failed", "error": str(e)})
        
        return {
            "success": undone > 0,
            "undone_count": undone,
            "results": results,
            "error": None if undone > 0 else "No operations could be undone"
        }
    
    def list_history(self, limit: int = 20) -> List[Dict[str, Any]]:
        """List recent undoable actions (most recent first)."""
        with self._db_lock:
            rows = self._conn.execute(
                "SELECT id, tool_name, action, timestamp, description, created "
                "FROM undo_log ORDER BY timestamp DESC LIMIT ?",
                (limit,)
            ).fetchall()
        
        return [
            {
                "id": row[0],
                "tool_name": row[1],
                "action": row[2],
                "timestamp": row[3],
                "description": row[4],
                "created": bool(row[5]),
            }
            for row in rows
        ]
    
    def close(self) -> None:
        """Close the database connection."""
        with self._db_lock:
            self._conn.close()


# Global singleton accessor
def get_undo_journal() -> UndoJournal:
    """Get the global UndoJournal singleton."""
    return UndoJournal()


# Convenience functions
def journal_snapshot_file(file_path: Path, tool_name: str, action: str, description: str,
                          metadata: Optional[Dict[str, Any]] = None, created: bool = False) -> Optional[str]:
    return get_undo_journal().snapshot_file(file_path, tool_name, action, description, metadata, created)


def journal_snapshot_clipboard(prior_text: str) -> Optional[str]:
    return get_undo_journal().snapshot_clipboard(prior_text)


def journal_snapshot_window(hwnd: int, tool_name: str = "window_manager", action: str = "move") -> Optional[str]:
    return get_undo_journal().snapshot_window_state(hwnd, tool_name, action)


def journal_undo(steps: int = 1) -> Dict[str, Any]:
    return get_undo_journal().undo_last(steps)


def journal_history(limit: int = 20) -> List[Dict[str, Any]]:
    return get_undo_journal().list_history(limit)
```

## FILE: nexus_brain/approval_store.py
```py
"""
NEXUS AI v4.0 — SQLite Proactive Action Approval Store & Permission Memory
Merged from OpenUltron (`tools/approval_store.py`, `tools/proactive_tools.py`).

Tracks proposed autonomous/risky actions across tiers (`trivial`, `low`, `medium`, `high`),
remembers `always_approve` / `always_deny` permission patterns, and parses shorthand
user confirmation messages (`yes <id>`, `always yes <id>`, `no all`).
"""

from __future__ import annotations

import json
import re
import sqlite3
import threading
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from nexus_config.settings import APP_ROOT

DECISION_ALWAYS_APPROVE = "always_approve"
DECISION_ALWAYS_DENY = "always_deny"
DECISION_ASK = "ask"

STATUS_PENDING = "pending"
STATUS_APPROVED = "approved"
STATUS_DENIED = "denied"
STATUS_EXPIRED = "expired"
STATUS_EXECUTED = "executed"

TIER_TRIVIAL = "trivial"
TIER_LOW = "low"
TIER_MEDIUM = "medium"
TIER_HIGH = "high"


@dataclass
class PendingAction:
    id: str
    action_type: str
    description: str
    payload: Dict[str, Any]
    permission_key: str
    tier: str
    status: str = STATUS_PENDING
    created_at: str = ""
    expires_at: str = ""
    notification_sent: bool = False
    decision_at: Optional[str] = None

    @classmethod
    def from_row(cls, row: tuple) -> "PendingAction":
        id_, atype, desc, payload_json, pkey, tier, status, cat, eat, notif, dat = row
        return cls(
            id=id_,
            action_type=atype,
            description=desc,
            payload=json.loads(payload_json) if payload_json else {},
            permission_key=pkey,
            tier=tier,
            status=status,
            created_at=cat or "",
            expires_at=eat or "",
            notification_sent=bool(notif),
            decision_at=dat,
        )


@dataclass
class PermissionRule:
    permission_key: str
    decision: str
    times_approved: int = 0
    times_denied: int = 0
    last_updated: str = ""
    notes: str = ""

    @classmethod
    def from_row(cls, row: tuple) -> "PermissionRule":
        return cls(
            permission_key=row[0],
            decision=row[1],
            times_approved=row[2],
            times_denied=row[3],
            last_updated=row[4] or "",
            notes=row[5] or "",
        )


class ApprovalStore:
    """SQLite store for pending confirmations and permission memory."""

    def __init__(self, db_path: Optional[str] = None) -> None:
        p = Path(db_path) if db_path else (APP_ROOT / "db" / "approvals.db")
        self._db_path = str(p)
        p.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(self._db_path, check_same_thread=False)
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._create_tables()

    def _create_tables(self) -> None:
        self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS pending_actions (
                id TEXT PRIMARY KEY,
                action_type TEXT NOT NULL,
                description TEXT NOT NULL,
                payload TEXT NOT NULL,
                permission_key TEXT NOT NULL,
                tier TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                notification_sent INTEGER NOT NULL DEFAULT 0,
                decision_at TEXT
            );
            CREATE TABLE IF NOT EXISTS permission_memory (
                permission_key TEXT PRIMARY KEY,
                decision TEXT NOT NULL,
                times_approved INTEGER NOT NULL DEFAULT 0,
                times_denied INTEGER NOT NULL DEFAULT 0,
                last_updated TEXT NOT NULL,
                notes TEXT NOT NULL DEFAULT ''
            );
            """
        )
        self._conn.commit()

    def queue_action(
        self,
        action_type: str,
        description: str,
        payload: Dict[str, Any],
        permission_key: str,
        tier: str = TIER_MEDIUM,
        ttl_hours: int = 24,
    ) -> PendingAction:
        now = datetime.now(timezone.utc)
        rule = self.get_permission(permission_key)
        initial_status = STATUS_PENDING
        if tier != TIER_HIGH and rule is not None:
            if rule.decision == DECISION_ALWAYS_APPROVE:
                initial_status = STATUS_APPROVED
            elif rule.decision == DECISION_ALWAYS_DENY:
                initial_status = STATUS_DENIED
        elif tier == TIER_TRIVIAL:
            initial_status = STATUS_APPROVED

        act = PendingAction(
            id=uuid.uuid4().hex[:12],
            action_type=action_type,
            description=description,
            payload=payload,
            permission_key=permission_key,
            tier=tier,
            status=initial_status,
            created_at=now.isoformat(),
            expires_at=(now + timedelta(hours=ttl_hours)).isoformat(),
        )
        with self._lock:
            self._conn.execute(
                "INSERT OR REPLACE INTO pending_actions "
                "(id, action_type, description, payload, permission_key, tier, status, created_at, expires_at, notification_sent, decision_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    act.id,
                    act.action_type,
                    act.description,
                    json.dumps(act.payload),
                    act.permission_key,
                    act.tier,
                    act.status,
                    act.created_at,
                    act.expires_at,
                    0,
                    None,
                ),
            )
            self._conn.commit()
        return act

    def get_action(self, action_id: str) -> Optional[PendingAction]:
        with self._lock:
            row = self._conn.execute(
                "SELECT id, action_type, description, payload, permission_key, tier, status, created_at, expires_at, notification_sent, decision_at "
                "FROM pending_actions WHERE id = ?",
                (action_id,),
            ).fetchone()
        return PendingAction.from_row(row) if row else None

    def list_pending(self) -> List[PendingAction]:
        now = datetime.now(timezone.utc).isoformat()
        with self._lock:
            rows = self._conn.execute(
                "SELECT id, action_type, description, payload, permission_key, tier, status, created_at, expires_at, notification_sent, decision_at "
                "FROM pending_actions WHERE status = ? AND expires_at > ? ORDER BY created_at",
                (STATUS_PENDING, now),
            ).fetchall()
        return [PendingAction.from_row(r) for r in rows]

    def update_payload(self, action_id: str, payload: Dict[str, Any]) -> bool:
        """Edit the proposed payload of a pending action before approval."""
        with self._lock:
            cur = self._conn.execute(
                "UPDATE pending_actions SET payload = ? WHERE id = ?",
                (json.dumps(payload), action_id),
            )
            self._conn.commit()
            return cur.rowcount > 0

    def update_status(self, action_id: str, status: str) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self._lock:
            self._conn.execute(
                "UPDATE pending_actions SET status = ?, decision_at = ? WHERE id = ?",
                (status, now, action_id),
            )
            self._conn.commit()

    def expire_stale(self) -> int:
        now = datetime.now(timezone.utc).isoformat()
        with self._lock:
            cur = self._conn.execute(
                "UPDATE pending_actions SET status = ? WHERE status = ? AND expires_at <= ?",
                (STATUS_EXPIRED, STATUS_PENDING, now),
            )
            self._conn.commit()
            return cur.rowcount

    def get_permission(self, permission_key: str) -> Optional[PermissionRule]:
        with self._lock:
            row = self._conn.execute(
                "SELECT permission_key, decision, times_approved, times_denied, last_updated, notes "
                "FROM permission_memory WHERE permission_key = ?",
                (permission_key,),
            ).fetchone()
        return PermissionRule.from_row(row) if row else None

    def set_permission(
        self,
        permission_key: str,
        decision: str,
        *,
        approved: bool = False,
        notes: str = "",
    ) -> None:
        now = datetime.now(timezone.utc).isoformat()
        existing = self.get_permission(permission_key)
        with self._lock:
            if existing:
                ta = existing.times_approved + (1 if approved else 0)
                td = existing.times_denied + (0 if approved else 1)
                self._conn.execute(
                    "UPDATE permission_memory SET decision = ?, times_approved = ?, times_denied = ?, last_updated = ?, notes = ? "
                    "WHERE permission_key = ?",
                    (decision, ta, td, now, notes or existing.notes, permission_key),
                )
            else:
                self._conn.execute(
                    "INSERT INTO permission_memory (permission_key, decision, times_approved, times_denied, last_updated, notes) "
                    "VALUES (?, ?, ?, ?, ?, ?)",
                    (permission_key, decision, 1 if approved else 0, 0 if approved else 1, now, notes),
                )
            self._conn.commit()

    def record_decision(
        self, action_id: str, approved: bool, *, remember: bool = False, notes: str = ""
    ) -> Optional[PendingAction]:
        act = self.get_action(action_id)
        if not act:
            return None
        new_status = STATUS_APPROVED if approved else STATUS_DENIED
        self.update_status(action_id, new_status)
        if remember and act.tier != TIER_HIGH:
            self.set_permission(
                act.permission_key,
                DECISION_ALWAYS_APPROVE if approved else DECISION_ALWAYS_DENY,
                approved=approved,
                notes=notes,
            )
        return self.get_action(action_id)

    def parse_response(self, text: str) -> List[Tuple[str, str]]:
        """Parse messages like 'yes <id>', 'always yes <id>', 'yes all', 'no all'."""
        raw = (text or "").strip().lower()
        outcomes: List[Tuple[str, str]] = []
        if re.fullmatch(r"(?:yes|approve)\s+all", raw):
            for act in self.list_pending():
                self.record_decision(act.id, True)
                outcomes.append((act.id, STATUS_APPROVED))
            return outcomes
        if re.fullmatch(r"(?:no|deny|cancel)\s+all", raw):
            for act in self.list_pending():
                self.record_decision(act.id, False)
                outcomes.append((act.id, STATUS_DENIED))
            return outcomes

        m = re.match(r"^(?:(always)\s+)?(yes|approve|ok|no|deny|cancel)\s+([a-f0-9]{6,16})$", raw)
        if not m:
            m = re.match(r"^([a-f0-9]{6,16})\s+(?:(always)\s+)?(yes|approve|ok|no|deny|cancel)$", raw)
            if m:
                aid, always, verb = m.group(1), m.group(2), m.group(3)
            else:
                return outcomes
        else:
            always, verb, aid = m.group(1), m.group(2), m.group(3)

        approved = verb in ("yes", "approve", "ok")
        updated = self.record_decision(aid, approved, remember=bool(always))
        if updated:
            outcomes.append((aid, updated.status))
        return outcomes

    def close(self) -> None:
        with self._lock:
            self._conn.close()


@lru_cache(maxsize=1)
def get_approval_store() -> ApprovalStore:
    return ApprovalStore()

```

## FILE: nexus_brain/orchestrator.py
```py
"""
NEXUS AI v4.0 — Three-Tier ReAct Orchestrator.
Hardware: Intel i3 7th Gen · 12GB RAM

Three-tier routing:
  1. CHAT_ONLY: Greetings/small talk → Response AI only, no tools, no memory
  2. DETERMINISTIC: Known commands (open app, etc.) → Direct tool call, no LLM
  3. PLANNER: Everything else → Unified LLMRouter ReAct loop
"""

import asyncio
import json
import logging
import os
import re
import sys
import time
from enum import Enum
from typing import Optional, Dict, Any, List, Tuple
from dataclasses import dataclass, field
from types import SimpleNamespace

from nexus_config.settings import get_settings
from nexus_config.audit_logger import get_audit_logger
from typing import TypedDict
from nexus_brain.timing import get_tracer
from nexus_brain.events import (
    get_event_bus,
    UIState,
    ToolResult,
    emit_ui_text_delta,
    emit_ui_text_final,
    emit_ui_state,
    emit_user_message,
    emit_tool_call,
    emit_tool_result,
)
from nexus_tools.registry import (
    get_tool_registry,
    is_tool_output_success,
)
from nexus_audio.audio_processor import extract_ready_sentences
from nexus_audio.tts_engine import get_tts_engine
from nexus_brain.persona import (
    build_voice_persona_prompt,
    format_fast_reply,
    get_conversational_temperature,
    get_planning_temperature,
)

class NexusState(TypedDict, total=False):
    user_input: str
    session_id: str
    input_type: str
    route_tier: str
    intent: str
    plan: List[Dict[str, Any]]
    tool_results: List[Dict[str, Any]]
    response: str
    error: Optional[str]
    metadata: Dict[str, Any]


def create_initial_state(user_input: str = "", session_id: str = "", input_type: str = "text", **kwargs: Any) -> NexusState:
    state: NexusState = {
        "user_input": user_input,
        "session_id": session_id,
        "input_type": input_type,
        "route_tier": "",
        "intent": "",
        "plan": [],
        "tool_results": [],
        "response": "",
        "error": None,
        "metadata": {},
    }
    state.update(kwargs)
    return state

logger = logging.getLogger("nexus.orchestrator")

_TOOL_LEAK_TOKEN_RE = re.compile(
    r"(<think>|<tool_call>|<function=[\w.\-]+>|```\s*tool\b|\{\s*\"(?:tool|function|tool_input)\"\s*:|^\s*(?:THOUGHT|ACTION|ACTION INPUT|OBSERVATION|TOOL CALL|FUNCTION_CALL)\s*:)",
    re.I | re.M,
)


def contains_tool_leak(text: str) -> bool:
    """Return True if *text* contains internal tool JSON, XML tags, or ReAct scaffolding."""
    if not text:
        return False
    return bool(_TOOL_LEAK_TOKEN_RE.search(text))


def sanitize_assistant_output(text: str) -> str:
    """
    Canonical UI-boundary sanitizer (Rule #3 / P1.7): strip `<think>`, `<tool_call>`,
    `<function=...>`, fenced tool blocks, ReAct Thought/Action/Observation lines,
    and standalone raw JSON tool payloads before any text reaches the user surface.
    """
    if not text:
        return ""

    cleaned = text
    for pat in (
        re.compile(r"<think>[\s\S]*?(?:</think>|$)", re.I),
        re.compile(r"<tool_call>[\s\S]*?(?:</tool_call>|$)", re.I),
        re.compile(r"<function=[\w.\-]+>[\s\S]*?(?:</function>|$)", re.I),
        re.compile(r"```tool\b[\s\S]*?(?:```|$)", re.I),
        re.compile(r'```(?:json)?\s*\{[\s\S]*?"(?:tool|function|tool_input|final)"[\s\S]*?```', re.I),
    ):
        cleaned = pat.sub("", cleaned)

    cleaned = re.sub(
        r"^\s*(?:TOOL CALL\s*:?|FUNCTION_CALL\s*:?|THOUGHT\s*:|ACTION\s*:|ACTION INPUT\s*:|OBSERVATION\s*:|PLAN\s*:).*$",
        "",
        cleaned,
        flags=re.I | re.M,
    )

    kept_lines: List[str] = []
    for line in cleaned.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith("{") and stripped.endswith("}"):
            try:
                parsed = json.loads(stripped)
                if isinstance(parsed, dict) and any(
                    k in parsed for k in ("tool", "args", "function", "tool_input", "final")
                ):
                    if "final" in parsed and isinstance(parsed["final"], str):
                        kept_lines.append(parsed["final"].strip())
                    continue
            except (json.JSONDecodeError, TypeError, ValueError):
                pass
            if '"tool"' in stripped or '"function"' in stripped:
                continue
        kept_lines.append(" ".join(line.split()))

    cleaned = "\n".join(kept_lines).strip()
    if cleaned.startswith("{") or cleaned.startswith("["):
        try:
            parsed_all = json.loads(cleaned)
            if isinstance(parsed_all, dict) and "final" in parsed_all:
                cleaned = str(parsed_all["final"]).strip()
            else:
                return ""
        except (json.JSONDecodeError, TypeError, ValueError):
            if any(tok in cleaned for tok in ('"tool"', '"args"', '"function"', '"tool_input"')):
                return ""

    return cleaned


# ─── Routing Tier Enum ────────────────────────────────────────────────────────


class RouteTier(str, Enum):
    CHAT_ONLY = "chat_only"  # Response AI only, streamed
    DETERMINISTIC = "deterministic"  # Direct tool call, no LLM
    PLANNER = "planner"  # Full ReAct loop


# ─── Three-Tier Router ────────────────────────────────────────────────────────

# Patterns that map directly to tools without LLM
DETERMINISTIC_PATTERNS: List[Tuple[str, str, Dict[str, Any]]] = [
    (r"^open\s+(notepad|editor)$", "open_application", {"name": "notepad"}),
    (r"^open\s+(calculator|calc)$", "open_application", {"name": "calculator"}),
    (r"^open\s+(paint|mspaint)$", "open_application", {"name": "paint"}),
    (
        r"^open\s+(explorer|file explorer|files)$",
        "open_application",
        {"name": "explorer"},
    ),
    (r"^open\s+(cmd|command prompt|terminal)$", "open_application", {"name": "cmd"}),
    (r"^open\s+(powershell)$", "open_application", {"name": "powershell"}),
    (r"^open\s+(settings)$", "open_application", {"name": "settings"}),
    (r"^launch\s+(\w+)$", "open_application", {"name": r"\1"}),
    (r"^start\s+(\w+)$", "open_application", {"name": r"\1"}),
]

_COMPILED_DETERMINISTIC = [
    (re.compile(p, re.IGNORECASE), tool, args)
    for p, tool, args in DETERMINISTIC_PATTERNS
]

# Chat-only patterns (greetings, farewells, thanks, banter, jokes, casual chat — never hijack tool/research/task prompts)
CHAT_ONLY_PATTERNS = [
    r"^(?:hello|hi|hey|yo|sup|hiya)(?:\s+(?:there|nexus|assistant|buddy|friend))?[\s!.,?]*$",
    r"^good\s+(?:morning|evening|afternoon|night)(?:\s+nexus)?[\s!.,?]*$",
    r"^(?:how\s+are\s+you(?:\s+doing)?|what'?s\s+up|how'?s\s+it\s+going|how'?s\s+your\s+day)(?:\s+today)?[\s!.,?]*$",
    r"^(?:thanks|thank\s+you)(?:\s+(?:for\s+your\s+help|very\s+much|so\s+much|a\s+lot))?[\s!.,?]*$",
    r"^(?:bye|goodbye|see\s+you(?:\s+later)?|see\s+ya|catch\s+you\s+later|nice\s+to\s+meet(?:\s+you)?|have\s+a\s+(?:good|great)\s+(?:day|night|one)|take\s+care)[\s!.,?]*$",
    r"^(?:who\s+are\s+you|what\s+can\s+you\s+do|help)[\s!.,?]*$",
    r"^(?:tell\s+me\s+(?:a\s+)?(?:joke|story|fun\s+fact|riddle)|make\s+me\s+laugh|roast\s+me|motivate\s+me|cheer\s+me\s+up|compliment\s+me|sing\s+(?:me\s+)?a\s+song)[\s!.,?]*$",
    r"^(?:give\s+me\s+(?:some\s+)?advice|let'?s\s+chat|talk\s+to\s+me|i'?m\s+bored|you'?re\s+(?:funny|awesome|cool|great|smart|hilarious))[\s!.,?]*$",
    r"^(?:are\s+you\s+(?:there|awake|ready|alive|happy|bored|real)|what'?s\s+your\s+favorite\s+\w+|do\s+you\s+like\s+\w+)[\s!.,?]*$",
    r"^i\s+(?:had\s+a|am\s+feeling|feel|am)\s+(?:good|great|bad|rough|tired|bored|happy|sad|excited|stressed)(?:\s+day|\s+today)?[\s!.,?]*$",
]

_COMPILED_CHAT_ONLY = [re.compile(p, re.IGNORECASE) for p in CHAT_ONLY_PATTERNS]

_WAKE_PREFIX_RE = re.compile(
    r"^(?:(?:hey|ok|okay|hi|hello)\s+)?(?:nexus|jarvis|ultron)(?:[\s,!.:;?]+|$)",
    re.IGNORECASE,
)


def _strip_wake_prefixes(user_input: str) -> str:
    """Strip one or more leading wake-word / filler prefixes (e.g. 'Hey Nexus. Hey Nexus ...')."""
    text = (user_input or "").strip()
    while text:
        updated = _WAKE_PREFIX_RE.sub("", text, count=1).strip()
        if updated == text:
            break
        text = updated
    return text

# Response AI system prompt (Chat-Only path)
RESPONSE_AI_SYSTEM_PROMPT = (
    build_voice_persona_prompt("chat")
    + "\nNever claim to be developed by Alibaba Group, Tongyi Lab, OpenAI, or another third-party lab.\n"
    + "If asked what AI model you are using, directly state the active model name and backend from the runtime info below.\n"
    + "Never mention tools, function names, JSON, internal steps, or technical details."
)


def route_request(
    user_input: str,
) -> Tuple[RouteTier, Optional[str], Optional[Dict[str, Any]]]:
    """Three-tier router: returns (tier, tool_name, tool_args) or (tier, None, None)."""
    stripped = _strip_wake_prefixes(user_input)
    if not stripped:
        return RouteTier.CHAT_ONLY, None, None
    text = stripped.lower()

    # Tier 1: Chat-only (greetings, small talk)
    for pattern in _COMPILED_CHAT_ONLY:
        if pattern.search(text):
            return RouteTier.CHAT_ONLY, None, None

    # Tier 2: Deterministic commands (direct tool mapping + ReflexRouter fast-path)
    for pattern, tool_name, default_args in _COMPILED_DETERMINISTIC:
        match = pattern.search(text)
        if match:
            args = dict(default_args)
            for key, value in args.items():
                if (
                    isinstance(value, str)
                    and value.startswith("\\")
                    and value[1:].isdigit()
                ):
                    group_idx = int(value[1:])
                    if group_idx <= len(match.groups()):
                        args[key] = match.group(group_idx)
            return RouteTier.DETERMINISTIC, tool_name, args

    try:
        from nexus_brain.reflex_router import ReflexRouter, split_clauses

        clauses = split_clauses(stripped)
        reflex_hits = ReflexRouter().route(stripped)
        # Allow deterministic path for a single clause, or for a multi-clause chain
        # ONLY when every clause matched a reflex (ReflexRouter returns [] on any miss).
        if reflex_hits and (len(reflex_hits) == 1 or len(reflex_hits) == len(clauses)):
            if len(reflex_hits) == 1:
                hit = reflex_hits[0]
                args = dict(hit.tool_args)
                if hit.tool_name == "open_application" and "app_name" in args and "name" not in args:
                    args["name"] = args.pop("app_name")
                return RouteTier.DETERMINISTIC, hit.tool_name, args
            # Multi-clause deterministic chain: package as a synthetic batch
            packed = []
            for hit in reflex_hits:
                args = dict(hit.tool_args)
                if hit.tool_name == "open_application" and "app_name" in args and "name" not in args:
                    args["name"] = args.pop("app_name")
                packed.append({"intent": hit.intent, "tool_name": hit.tool_name, "tool_args": args, "clause": hit.clause})
            return RouteTier.DETERMINISTIC, "__reflex_chain__", {"steps": packed}
    except Exception as exc:
        logger.warning("ReflexRouter failed for '%s': %s", stripped[:60], exc, exc_info=True)

    # Tier 3 vs Tier 1 fast conversational fallback:
    # Plain conversation / Q&A without desktop, system, file, code, or web tool intents
    # goes directly to 1-call CHAT_ONLY instead of multi-step PLANNER.
    _ACTION_INTENT_RE = re.compile(
        r"\b(?:"
        r"open|launch|start|close|quit|exit|kill|minimize|maximize|focus|switch|"
        r"search|find|look\s+up|google|youtube|github|spotify|amazon|browse|navigate|go\s+to|url|http|"
        r"click|type|write|paste|press|hotkey|scroll|drag|move|screenshot|screen|window|tab|"
        r"file|files|folder|folders|directory|read|edit|patch|delete|remove|rename|copy|create|mkdir|"
        r"run|execute|command|cmd|powershell|terminal|shell|python|script|code|install|"
        r"check|cpu|ram|battery|disk|gpu|process|network|wifi|bluetooth|volume|mute|brightness|"
        r"schedule|remind|reminder|timer|routine|meeting|calendar|appointment|agenda|event|email|mail|inbox|todo|task|note|saved|"
        r"clipboard|weather|news|price|stock|score|memory|remember|recall|forget|save|download|upload"
        r")\b",
        re.IGNORECASE,
    )
    if not _ACTION_INTENT_RE.search(text):
        return RouteTier.CHAT_ONLY, None, None

    # Tier 3: Planner (everything else)
    return RouteTier.PLANNER, None, None


# ─── Tool Result Templates ──────────────────────────────────────────────────

TOOL_SUCCESS_TEMPLATES = {
    "open_application": "Opened {name}.",
    "desktop_automation": "Done.",
    "clipboard_manager": "Copied to clipboard.",
    "system_monitor": "{result}",
    "file_manager": "Done.",
}

TOOL_FAILURE_TEMPLATES = {
    "open_application": "Couldn't open {name}. {error}",
    "desktop_automation": "Action failed: {error}",
    "clipboard_manager": "Clipboard error: {error}",
    "system_monitor": "Couldn't get system info: {error}",
    "file_manager": "File operation failed: {error}",
}


# ─── Agent Orchestrator ──────────────────────────────────────────────────────


@dataclass
class AgentOrchestrator:
    """
    Three-tier request orchestrator using the unified LLMRouter ReAct loop.
    """

    _settings: Any = field(default_factory=get_settings)
    _audit_logger: Any = field(default_factory=get_audit_logger)
    _agent_executor_val: Any = field(default=None, init=False, repr=False)
    _tool_executor: Any = field(default=None, init=False)
    _llm_router: Any = field(default=None, init=False)
    _output_queue: Optional[asyncio.Queue] = field(default=None, init=False)
    _progress_queue: Optional[asyncio.Queue] = field(default=None, init=False)
    _event_bus: Any = field(default_factory=get_event_bus)

    # Concurrency control
    _run_lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    _max_concurrent_runs: int = 3
    _active_runs: int = 0

    def __post_init__(self):
        self._init_agent()

    def _build_runtime_identity_note(self) -> str:
        """Provide factual runtime context (active model & provider) without canned answers."""
        info: Dict[str, Any] = {}
        if self._llm_router and hasattr(self._llm_router, "get_active_model_info"):
            try:
                res = self._llm_router.get_active_model_info(role="planner")
                if isinstance(res, dict):
                    info = res
            except Exception as exc:
                logger.debug("Runtime identity note lookup failed: %s", exc)
                info = {}
        active_model = info.get("active_model") or getattr(self._settings, "PLANNER_MODEL", "openai/gpt-oss-120b")
        active_provider = info.get("active_provider") or ("groq" if os.environ.get("GROQ_API_KEY") or getattr(self._settings, "GROQ_API_KEY", None) else "ollama")
        return f"\n\n[Runtime: model={active_model}, provider={active_provider}, platform={sys.platform}]"

    def _init_agent(self):
        """Wire the shared router and registry-backed tool execution."""
        registry = get_tool_registry()
        if registry.tool_count() == 0:
            registry.load_builtin_tools()

        from nexus_brain.llm_router import get_llm_router

        self._llm_router = get_llm_router()
        self._tts_engine = get_tts_engine()

        async def tool_executor(
            tool_name: str, tool_input: Dict[str, Any], is_ui: bool
        ) -> str:
            try:
                result = await registry.execute(tool_name, tool_input, is_ui)
                return result
            except Exception as e:
                logger.error(f"Tool execution failed for '{tool_name}': {e}", exc_info=True)
                return json.dumps({"success": False, "error": str(e)})

        self._tool_executor = tool_executor

    @property
    def _agent_executor(self) -> Any:
        return self._agent_executor_val

    @_agent_executor.setter
    def _agent_executor(self, value: Any) -> None:
        # Retain this injection point for existing tests and custom adapters.
        self._agent_executor_val = value

    def set_queues(
        self,
        output_queue: asyncio.Queue,
        progress_queue: asyncio.Queue,
    ) -> None:
        self._output_queue = output_queue
        self._progress_queue = progress_queue
        self._event_bus.set_queues(output_queue, progress_queue)

    def set_tool_executor(self, executor):
        """Set a custom tool executor (for testing)."""
        self._tool_executor = executor

    def set_tts_engine(self, engine) -> None:
        """Attach the shared TTS engine (the same instance the overlay uses)."""
        if engine is not None:
            self._tts_engine = engine

    async def run(
        self,
        user_input: str,
        session_context: Optional[Dict[str, Any]] = None,
        input_type: str = "text",
    ) -> NexusState:
        """
        Run a complete agent cycle from input to response.
        """
        cleaned_input = user_input.strip() if isinstance(user_input, str) else ""
        tracer = get_tracer()
        trace = tracer.start_request(input_type=input_type, user_input=cleaned_input)
        request_id = trace.request_id

        if not cleaned_input:
            logger.warning("Handoff[input->orchestrator] rejected empty user_input (req=%s, source=%s)", request_id, input_type)
            err_msg = "Please provide a message or command."
            state = create_initial_state(user_input="", session_id=request_id, input_type=input_type)
            state["route_tier"] = "error"
            state["final_response"] = err_msg
            state["intent"] = "error"
            state["llm_calls"] = 0
            await emit_ui_text_final(request_id, err_msg, intent="error")
            await emit_ui_state(UIState.IDLE, "Ready", request_id)
            tracer.end_request()
            return state

        logger.info("Handoff[input->orchestrator] req=%s source=%s chars=%d", request_id, input_type, len(cleaned_input))
        # Emit user message event
        await emit_user_message(request_id, cleaned_input, source=input_type)

        # Concurrency control
        async with self._run_lock:
            while self._active_runs >= self._max_concurrent_runs:
                await asyncio.sleep(0.1)
            self._active_runs += 1

        try:
            # Create initial state
            working_memory = (
                session_context.get("working_memory", []) if session_context else []
            )
            conversation_history = (
                session_context.get("history", []) if session_context else []
            )
            thread_id = (
                session_context.get("thread_id") if session_context else None
            ) or request_id

            state = create_initial_state(
                user_input=cleaned_input,
                session_id=thread_id,
                input_type=input_type,
                working_memory=working_memory,
                conversation_history=conversation_history,
            )
            self._current_request_id = request_id

            # 3-Tier Fast Routing: Chat-Only -> Deterministic/Reflex -> Full ReAct Planner
            tier, tool_name, tool_args = route_request(cleaned_input)
            tracer.mark("routed", tier=tier.value)
            state["route_tier"] = tier.value
            logger.info("Handoff[orchestrator->route] req=%s tier=%s tool=%s", request_id, tier.value, tool_name or "-")

            if tier is RouteTier.CHAT_ONLY:
                result = await self._run_chat_only_path(state, request_id, tracer)
            elif tier is RouteTier.DETERMINISTIC and tool_name:
                result = await self._run_deterministic_path(
                    state, request_id, tracer, tool_name, tool_args or {}
                )
            else:
                await emit_ui_state(UIState.THINKING, "Thinking...", request_id)
                result = await self._run_planner_path(state, request_id, tracer, cleaned_input)

            if isinstance(result, dict):
                state["final_response"] = result.get("final_response", "Task completed.")
                state["intent"] = result.get("intent", "general")
                state["llm_calls"] = result.get("llm_calls", 1)
            state["final_response"] = sanitize_assistant_output(state.get("final_response", "")) or state.get("final_response", "")
            state["total_duration_ms"] = (
                time.perf_counter() - trace.spans[0].start_ns / 1_000_000_000
            ) * 1000
            tracer.set_routed_intent(state.get("intent", "general"))
            tracer.end_request()

            # Fire-and-forget durable fact extraction for meaningful non-deterministic turns
            if tier is not RouteTier.DETERMINISTIC and len(cleaned_input) >= 8:
                final_txt = str(state.get("final_response") or "").strip()
                if final_txt and "couldn't reach" not in final_txt.lower():
                    self._schedule_fact_extraction(cleaned_input, final_txt)

            return state

        finally:
            async with self._run_lock:
                self._active_runs = max(0, self._active_runs - 1)

    # ── Helper Methods ──────────────────────────────────────────────────────

    def _local_clock_response(self, tool_args: Optional[Dict[str, Any]] = None) -> str:
        """Fast local time/date response (no tools, no LLM)."""
        args = dict(tool_args or {})
        mode = str(args.get("mode") or "time").lower()
        try:
            return format_fast_reply("__local_clock__", {"mode": mode}, None)
        except Exception:
            from datetime import datetime
            now = datetime.now()
            if mode == "date":
                return now.strftime("It's %A, %B %d, %Y.")
            if mode == "datetime":
                return now.strftime("It's %A, %B %d, %Y at %I:%M %p.").replace(" 0", " ")
            return now.strftime("It's %I:%M %p.").lstrip("0").replace(" 0", " ")

    def _build_persistent_memory_block(self, query: str, max_tokens: int = 250) -> str:
        """
        Load a compact persistent memory snippet (capped at ~250 tokens) from
        UserProfileStore (`recall` + `USER.md`) and KnowledgeGraphMemory search hits.
        """
        sections: List[str] = []
        try:
            from nexus_memory.user_profile import get_user_profile

            profile = get_user_profile()
            facts = profile.recall(limit=8)
            if facts:
                sections.append("Remembered user facts: " + "; ".join(str(f) for f in facts[:8]))
            md_text = (profile.read_profile() or "").strip()
            if md_text:
                md_lines = [
                    ln.strip("- ").strip()
                    for ln in md_text.splitlines()
                    if ln.strip() and not ln.strip().startswith("#")
                ]
                if md_lines:
                    sections.append("User profile: " + "; ".join(md_lines[:6]))
        except Exception as exc:
            logger.debug("UserProfileStore recall skipped: %s", exc)

        try:
            q_terms = [w for w in re.findall(r"[A-Za-z0-9_]{3,}", query or "") if len(w) >= 3]
            if q_terms:
                from nexus_memory.knowledge_graph import get_knowledge_graph

                kg = get_knowledge_graph()
                hits: List[str] = []
                seen_ids = set()
                for term in q_terms[:3]:
                    for item in kg.search(term, top_k=3):
                        eid = item.get("key") or item.get("entity_id")
                        if eid in seen_ids:
                            continue
                        seen_ids.add(eid)
                        meta = item.get("metadata") or {}
                        name = meta.get("name") or item.get("name") or eid
                        etype = meta.get("entity_type") or item.get("entity_type") or "concept"
                        summary = item.get("content") or (item.get("properties") or {}).get("content") or ""
                        label = f"{name} ({etype})"
                        hits.append(f"{label}: {str(summary)[:80]}" if summary else label)
                        if len(hits) >= 4:
                            break
                    if len(hits) >= 4:
                        break
                if hits:
                    sections.append("Knowledge graph context: " + "; ".join(hits))
        except Exception as exc:
            logger.debug("KnowledgeGraphMemory search skipped: %s", exc)

        if not sections:
            return ""

        block = "\n".join(sections)
        max_chars = max(200, int(max_tokens) * 4)
        if len(block) > max_chars:
            block = block[: max_chars - 3].rstrip() + "..."
        return f"\n\n[Persistent Memory]\n{block}"

    def _schedule_fact_extraction(self, user_input: str, final_response: str) -> None:
        """Fire non-blocking durable fact extraction after response/TTS start."""
        try:
            loop = asyncio.get_running_loop()
            loop.create_task(self._extract_and_store_facts(user_input, final_response))
        except RuntimeError:
            pass

    async def _extract_and_store_facts(self, user_input: str, final_response: str) -> None:
        """Extract durable non-secret user facts in background and store in UserProfileStore."""
        try:
            from nexus_memory.fact_extractor import FactExtractor
            from nexus_memory.user_profile import get_user_profile
            from nexus_tools.security_guard import looks_secret

            facts = await FactExtractor().extract_async(user_input, final_response)
            if not facts:
                return
            profile = get_user_profile()
            for fact in facts:
                if fact and not looks_secret(fact):
                    profile.remember(fact)
        except asyncio.CancelledError:
            pass
        except Exception as exc:
            logger.debug("Background fact extraction error: %s", exc)

    async def _run_chat_only_path(
        self, state: NexusState, request_id: str, tracer
    ) -> None:
        """Fast path: stream response AI + sentence-streaming TTS with persistent memory."""
        await emit_ui_state(UIState.THINKING, "Generating response...", request_id)
        tracer.mark("llm_request_sent")

        user_msg = str(state.get("user_input", "")).strip()
        if not user_msg:
            raise ValueError("Handoff[orchestrator->llm_router] refused empty user message")

        memory_block = self._build_persistent_memory_block(user_msg, max_tokens=250)
        system_prompt = (
            build_voice_persona_prompt("chat")
            + "\nNever claim to be developed by Alibaba Group, Tongyi Lab, OpenAI, or another third-party lab."
            + "\nIf asked what AI model you are using, directly state the active model name and backend from the runtime info below."
            + "\nNever mention tools, function names, JSON, internal steps, or technical details."
            + self._build_runtime_identity_note()
            + memory_block
        )

        messages = [
            {"role": "system", "content": system_prompt},
        ]
        for msg in (state.get("conversation_history") or [])[-8:]:
            if isinstance(msg, dict) and msg.get("role") in ("user", "assistant") and msg.get("content"):
                messages.append({"role": msg["role"], "content": str(msg["content"])})
        messages.append({"role": "user", "content": user_msg})
        logger.debug("Handoff[chat_only->llm_router] req=%s msgs=%d", request_id, len(messages))

        first_token = True
        full_content = ""
        sentence_buf = ""
        engine = getattr(self, "_tts_engine", None) or get_tts_engine()
        self._tts_engine = engine
        tts_stream_gen = 0
        if getattr(self._settings, "ENABLE_TTS", True) and callable(getattr(engine, "begin_sentence_stream", None)):
            candidate_gen = engine.begin_sentence_stream()
            if isinstance(candidate_gen, int) and not isinstance(candidate_gen, bool) and candidate_gen > 0:
                tts_stream_gen = candidate_gen
        enqueued_any_tts = False
        stream_ended = False
        stream_failed = False

        try:
            try:
                async for token in self._llm_router.stream(
                    messages,
                    role="voice",
                    temperature=get_conversational_temperature(),
                    max_tokens=500,
                ):
                    is_first_emit = first_token
                    if first_token:
                        tracer.mark("first_token")
                        first_token = False
                    full_content += token
                    if token and not contains_tool_leak(token):
                        await emit_ui_text_delta(request_id, token, is_first=is_first_emit)
                        sentence_buf += token
                        if tts_stream_gen:
                            ready, sentence_buf = extract_ready_sentences(sentence_buf, min_chunk_chars=8, flush_all=False)
                            for sent in ready:
                                clean_sent = sanitize_assistant_output(
                                    self._scrub_model_identity_leaks(sent, user_msg)
                                )
                                if clean_sent and engine.enqueue_sentence(clean_sent, gen_id=tts_stream_gen):
                                    if not enqueued_any_tts:
                                        await emit_ui_state(UIState.SPEAKING, "Speaking...", request_id)
                                    enqueued_any_tts = True
            except Exception:
                stream_failed = True
                raise

            clean_final = sanitize_assistant_output(
                self._scrub_model_identity_leaks(full_content, user_msg)
            )
            tracer.mark("ui_rendered")
            await emit_ui_text_final(request_id, clean_final, intent="chat")

            if tts_stream_gen:
                if sentence_buf.strip():
                    tail_clean = sanitize_assistant_output(
                        self._scrub_model_identity_leaks(sentence_buf, user_msg)
                    )
                    if tail_clean and engine.enqueue_sentence(tail_clean, gen_id=tts_stream_gen):
                        enqueued_any_tts = True
                elif not enqueued_any_tts and clean_final:
                    if engine.enqueue_sentence(clean_final, gen_id=tts_stream_gen):
                        enqueued_any_tts = True
                engine.end_sentence_stream(gen_id=tts_stream_gen, wait=False)
                stream_ended = True
            elif clean_final:
                await self._speak_response(clean_final)
        finally:
            if tts_stream_gen and not stream_ended:
                if stream_failed and callable(getattr(engine, "_stop_current", None)):
                    engine._stop_current()
                elif callable(getattr(engine, "end_sentence_stream", None)):
                    engine.end_sentence_stream(gen_id=tts_stream_gen, wait=False)
                stream_ended = True

        if not (
            enqueued_any_tts
            or (engine and callable(getattr(engine, "is_speaking", None)) and engine.is_speaking())
        ):
            await emit_ui_state(UIState.IDLE, "Ready", request_id)

        # Update state
        state["final_response"] = clean_final
        state["intent"] = "chat"
        state["llm_calls"] = 1

    async def _run_deterministic_path(
        self,
        state: NexusState,
        request_id: str,
        tracer,
        tool_name: str,
        tool_args: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Execute a known command (or multi-clause deterministic chain) without LLM."""
        # Multi-clause chain: execute sequentially with 0 LLM calls.
        if tool_name == "__reflex_chain__":
            steps = list((tool_args or {}).get("steps") or [])
            await emit_ui_state(UIState.THINKING, f"Running {len(steps)} quick actions...", request_id)
            results = []
            opened_app = False
            for step in steps:
                s_tool = str(step.get("tool_name") or "")
                s_args = dict(step.get("tool_args") or {})
                # Smart settle delay: after opening an app, give the window a moment
                # before sending hotkeys/typing to it.
                if opened_app and s_tool in {"desktop_automation", "window_manager"}:
                    await asyncio.sleep(0.35)
                tracer.mark("tool_call", tool=s_tool)
                if s_tool == "__local_clock__":
                    mode = str((s_args or {}).get("mode") or "time").lower()
                    txt = self._local_clock_response({"mode": mode})
                    res = SimpleNamespace(
                        success=True, result=txt, error=None, verified=True
                    )
                else:
                    res = await self._execute_tool_verified(request_id, s_tool, s_args)
                ok = bool(getattr(res, "success", False))
                results.append({"tool": s_tool, "ok": ok, "error": getattr(res, "error", None)})
                if s_tool == "open_application" and ok:
                    opened_app = True
                    # small extra settle for freshly launched app window focus
                    await asyncio.sleep(0.15)
                if not ok:
                    # stop chain on failure; report clearly
                    break

            all_ok = all(r["ok"] for r in results) and len(results) == len(steps)
            # Build one concise combined reply (spoken after execution)
            if all_ok:
                names = []
                for s in steps:
                    t = s.get("tool_name")
                    a = s.get("tool_args") or {}
                    if t == "open_application":
                        n = a.get("name") or a.get("app_name") or "app"
                        if isinstance(n, str) and n.startswith("__url__"):
                            try:
                                from urllib.parse import urlparse
                                n = urlparse(n.replace("__url__", "", 1)).netloc or "site"
                            except Exception:
                                n = "site"
                        names.append(f"opened {n}")
                    elif t == "desktop_automation" and a.get("action") == "hotkey":
                        k = str(a.get("text", "")).lower()
                        names.append({"ctrl+n": "new note", "ctrl+t": "new tab", "ctrl+w": "closed tab", "alt+f4": "closed window", "alt+tab": "switched window"}.get(k, f"pressed {k}"))
                    elif t == "desktop_automation" and a.get("action") in ("type", "paste"):
                        txt = str(a.get("text", ""))
                        names.append(f"typed '{txt[:40]}{'...' if len(txt) > 40 else ''}'")
                    elif t == "window_manager":
                        names.append(str(a.get('action', 'window action')).replace('_', ' '))
                    elif t == "__local_clock__":
                        pass
                    else:
                        names.append(s.get("intent") or t)
                if names:
                    seen = set()
                    compact = []
                    for n in names:
                        if n not in seen:
                            compact.append(n)
                            seen.add(n)
                    response = "Done - " + ", then ".join(compact[:4]) + "."
                else:
                    response = "Done."
            else:
                failed = next((r for r in results if not r["ok"]), None)
                if failed:
                    response = f"I handled part of that, but {failed['tool']} failed{': ' + str(failed.get('error')) if failed.get('error') else ''}."
                else:
                    response = "I couldn't finish that chain."

            response = sanitize_assistant_output(response) or "Done."
            await emit_ui_text_final(request_id, response, intent="command")
            # Speak AFTER chain execution (non-blocking so audio never delays execution)
            asyncio.create_task(self._speak_response(response))
            await emit_ui_state(UIState.IDLE, "Ready", request_id)
            return {"final_response": response, "intent": "command", "llm_calls": 0}

        await emit_ui_state(UIState.THINKING, f"Running {tool_name}...", request_id)

        tracer.mark("tool_call", tool=tool_name)
        if tool_name == "__local_clock__":
            # Handle locally (no registry tool)
            mode = str((tool_args or {}).get("mode") or "time").lower()
            txt = self._local_clock_response({"mode": mode})
            result = SimpleNamespace(
                success=True, result=txt, error=None, verified=True
            )
        else:
            result = await self._execute_tool_verified(request_id, tool_name, tool_args)

        if result.success:
            if tool_name == "__local_clock__":
                response = self._local_clock_response(tool_args)
            else:
                try:
                    response = format_fast_reply(tool_name, tool_args, result.result)
                except Exception:
                    tmpl = TOOL_SUCCESS_TEMPLATES.get(tool_name, "Done.")
                    try:
                        response = tmpl.format(
                            **tool_args, result=result.result or ""
                        )
                    except (KeyError, IndexError):
                        response = f"Done. {result.result or ''}".strip()
        else:
            tmpl = TOOL_FAILURE_TEMPLATES.get(tool_name, "Error: {error}")
            try:
                response = tmpl.format(
                    **tool_args, error=result.error or "Unknown error"
                )
            except (KeyError, IndexError):
                response = f"Error: {result.error}"

        response = sanitize_assistant_output(response) or "Done."
        await emit_ui_text_final(request_id, response, intent="command")
        await self._speak_response(response)
        await emit_ui_state(UIState.IDLE, "Ready", request_id)

        return {
            "final_response": response,
            "intent": "command",
            "llm_calls": 0,
        }

    async def _execute_tool_verified(
        self,
        request_id: str,
        tool_name: str,
        tool_args: Dict[str, Any],
    ) -> ToolResult:
        """Execute tool and verify effect (for deterministic path)."""
        start = time.perf_counter()

        await emit_tool_call(request_id, tool_name, tool_args, False)

        try:
            if self._tool_executor is None:
                raise RuntimeError("Tool executor not set")

            output = await self._tool_executor(tool_name, tool_args, False)

            ok_out, err_msg = is_tool_output_success(output)
            parsed: Any = None
            if isinstance(output, dict):
                parsed = output
            else:
                try:
                    parsed = json.loads(output)
                except (json.JSONDecodeError, TypeError):
                    parsed = None

            if isinstance(parsed, dict):
                success = bool(ok_out)
                result_data = parsed.get("result", parsed.get("error", output))
                verified = bool(parsed.get("verified", False))
                verification_detail = parsed.get("verification_detail", "")
                error_out = parsed.get("error") or err_msg if not success else None
            else:
                success = bool(ok_out)
                result_data = output
                verified = False
                verification_detail = ""
                error_out = err_msg if not success else None

            duration_ms = (time.perf_counter() - start) * 1000
            await emit_tool_result(request_id, tool_name, success, str(output)[:500], duration_ms)

            return ToolResult(
                request_id=request_id,
                tool_name=tool_name,
                success=success,
                result=result_data,
                error=error_out,
                duration_ms=duration_ms,
                verified=verified,
                verification_detail=verification_detail,
            )

        except Exception as e:
            duration_ms = (time.perf_counter() - start) * 1000
            logger.error("_execute_tool_verified failed for '%s': %s", tool_name, e, exc_info=True)
            await emit_tool_result(request_id, tool_name, False, str(e)[:500], duration_ms)
            return ToolResult(
                request_id=request_id,
                tool_name=tool_name,
                success=False,
                error=f"{type(e).__name__}: {e}",
                duration_ms=duration_ms,
            )

    async def _speak_response(self, text: str) -> None:
        """Speak every assistant reply out loud (non-blocking)."""
        if not text or not text.strip():
            return
        engine = getattr(self, "_tts_engine", None) or get_tts_engine()
        self._tts_engine = engine
        try:
            spoken = await engine.say(text.strip())
        except Exception as e:
            logger.warning("TTS failed: %s", e)
            return
        if spoken is False:
            logger.warning(
                "TTS did not speak the reply (TTS disabled or no audio backend)"
            )

    async def _run_planner_path(
        self,
        state: NexusState,
        request_id: str,
        tracer,
        user_input: str,
    ) -> Dict[str, Any]:
        """Run the unified local ReAct loop, with an explicit injected adapter for compatibility."""
        if self._agent_executor is None:
            return await self._run_local_react_path(state, request_id, tracer, user_input)
        # If internet went down after startup, route to offline ReAct loop (Ollama)
        if self._llm_router and hasattr(self._llm_router, "_is_online_fast"):
            try:
                is_online = await asyncio.to_thread(self._llm_router._is_online_fast)
                if is_online is False:
                    return await self._run_local_react_path(state, request_id, tracer, user_input)
            except Exception as net_exc:
                logger.warning("Online connectivity check failed (%s); continuing with ReAct fallback protection", net_exc)

        await emit_ui_state(UIState.THINKING, "Processing...", request_id)
        tracer.mark("llm_request_sent")

        tts_stream_gen = 0
        stream_ended = False
        try:
            full_content = ""
            last_emitted = ""
            sentence_buf = ""
            first_token = True
            llm_calls = 0

            engine = getattr(self, "_tts_engine", None) or get_tts_engine()
            self._tts_engine = engine
            if getattr(self._settings, "ENABLE_TTS", True) and callable(getattr(engine, "begin_sentence_stream", None)):
                candidate_gen = engine.begin_sentence_stream()
                if isinstance(candidate_gen, int) and not isinstance(candidate_gen, bool) and candidate_gen > 0:
                    tts_stream_gen = candidate_gen
            enqueued_any_tts = False

            mem_block = self._build_persistent_memory_block(user_input, max_tokens=250).strip()
            turn_text = f"{mem_block}\n\nUser request: {user_input}" if mem_block else user_input
            planner_input = [("user", turn_text)]

            use_messages_mode = hasattr(self._agent_executor, "get_graph")
            chosen_mode = "messages" if use_messages_mode else "values"

            async for chunk in self._agent_executor.astream(
                {"messages": planner_input},
                config={
                    "configurable": {"thread_id": state["session_id"]},
                    "recursion_limit": 80,
                },
                stream_mode=chosen_mode,
            ):
                delta = ""
                if isinstance(chunk, tuple) and len(chunk) == 2:
                    msg_chunk, _meta = chunk
                    msg_type = getattr(msg_chunk, "type", "")
                    if msg_type in ("human", "tool", "system", "ToolMessage"):
                        continue
                    if getattr(msg_chunk, "tool_calls", None) or getattr(msg_chunk, "tool_call_chunks", None):
                        if getattr(msg_chunk, "tool_calls", None):
                            llm_calls += 1
                        continue
                    token_txt = str(getattr(msg_chunk, "content", "") or "")
                    if token_txt and not contains_tool_leak(token_txt) and not full_content and token_txt.lstrip().startswith("{"):
                        continue
                    if token_txt and not contains_tool_leak(token_txt):
                        delta = token_txt
                        full_content += token_txt
                        if first_token:
                            tracer.mark("first_token")
                elif isinstance(chunk, dict):
                    messages = chunk.get("messages", [])
                    if messages:
                        last_msg = messages[-1]
                        msg_type = getattr(last_msg, "type", None)
                        # Skip user echo, tool outputs, system msgs, and intermediate tool-calling turns
                        if msg_type in ("human", "tool", "system"):
                            continue
                        if getattr(last_msg, "tool_calls", None):
                            llm_calls += 1
                            continue
                        if hasattr(last_msg, "content") and last_msg.content:
                            content = str(last_msg.content)
                            if content and not contains_tool_leak(content) and not content.lstrip().startswith("{"):
                                if msg_type == "ai":
                                    delta = content[len(last_emitted):] if content.startswith(last_emitted) else content
                                    last_emitted = content
                                    full_content = content
                                    llm_calls += 1
                                else:
                                    # Compatibility for SimpleNamespace chunks in unit tests
                                    delta = content
                                    full_content += content

                if delta:
                    is_first_emit = first_token
                    if first_token:
                        tracer.mark("first_token")
                        first_token = False
                    await emit_ui_text_delta(
                        request_id, delta, is_first=is_first_emit
                    )
                    sentence_buf += delta
                    if tts_stream_gen:
                        ready, sentence_buf = extract_ready_sentences(sentence_buf, min_chunk_chars=8, flush_all=False)
                        for sent in ready:
                            clean_sent = sanitize_assistant_output(
                                self._scrub_model_identity_leaks(sent, user_input)
                            )
                            if clean_sent and engine.enqueue_sentence(clean_sent, gen_id=tts_stream_gen):
                                if not enqueued_any_tts:
                                    await emit_ui_state(UIState.SPEAKING, "Speaking...", request_id)
                                enqueued_any_tts = True

            if not full_content:
                full_content = "Task completed."
            full_content = sanitize_assistant_output(
                self._scrub_model_identity_leaks(full_content, user_input)
            ) or "Task completed."

            await emit_ui_text_final(request_id, full_content, intent="general")
            if tts_stream_gen:
                try:
                    if sentence_buf.strip():
                        tail_clean = sanitize_assistant_output(
                            self._scrub_model_identity_leaks(sentence_buf, user_input)
                        )
                        if tail_clean and engine.enqueue_sentence(tail_clean, gen_id=tts_stream_gen):
                            enqueued_any_tts = True
                    elif not enqueued_any_tts and full_content:
                        if engine.enqueue_sentence(full_content, gen_id=tts_stream_gen):
                            enqueued_any_tts = True
                finally:
                    engine.end_sentence_stream(gen_id=tts_stream_gen, wait=False)
                    stream_ended = True
            else:
                await self._speak_response(full_content)

            if not (
                enqueued_any_tts
                or (engine and callable(getattr(engine, "is_speaking", None)) and engine.is_speaking())
            ):
                await emit_ui_state(UIState.IDLE, "Ready", request_id)

            return {
                "final_response": full_content,
                "intent": "general",
                "llm_calls": max(1, llm_calls),
            }
        except Exception as e:
            if tts_stream_gen and not stream_ended:
                if callable(getattr(engine, "_stop_current", None)):
                    engine._stop_current()
                elif callable(getattr(engine, "end_sentence_stream", None)):
                    engine.end_sentence_stream(gen_id=tts_stream_gen, wait=False)
                stream_ended = True
            logger.warning(
                "Injected planner adapter failed (%s) — falling back to local ReAct loop",
                e,
            )
            return await self._run_local_react_path(state, request_id, tracer, user_input)
        finally:
            if tts_stream_gen and not stream_ended:
                engine.end_sentence_stream(gen_id=tts_stream_gen, wait=False)

    async def _run_local_react_path(
        self,
        state: NexusState,
        request_id: str,
        tracer,
        user_input: str,
        max_steps: int = 20,
    ) -> Dict[str, Any]:
        """Local-first multi-step ReAct tool-calling loop using LLMRouter + ToolRegistry."""
        from nexus_brain.loop_guard import LoopGuard
        from nexus_brain.conversation_summarizer import get_conversation_summarizer
        from nexus_memory.memory_store import get_memory_store
        try:
            get_memory_store().log_session_event("user", user_input)
        except Exception:
            pass

        await emit_ui_state(UIState.THINKING, "Reasoning with tools...", request_id)
        tracer.mark("llm_request_sent")

        registry = get_tool_registry()
        guard = LoopGuard()
        summarizer = get_conversation_summarizer()
        try:
            from nexus_config.runtime_spec import load_runtime_spec

            top_k = load_runtime_spec().tools_and_memory.tools.retrieval_top_k
        except Exception as spec_exc:
            logger.debug("Using default top_k=6 (runtime_spec unavailable: %s)", spec_exc)
            top_k = 6
        tools_prompt = registry.format_for_prompt(query=user_input, top_k=top_k)

        memory_block = self._build_persistent_memory_block(user_input, max_tokens=250)
        sys_prompt = (
            f"{build_voice_persona_prompt('planner')}\n"
            f"{self._build_runtime_identity_note().strip()}"
            f"{memory_block}\n\n"
            "Prefer fast programmatic tools (file_manager, run_system_command powershell, open_application) before clicking around in GUI windows.\n"
            "To see the user's screen, call screen_probe with action='see' or action='find_text'.\n"
            "To automate desktop UI, use desktop_automation (click, type, paste, hotkey, wait, window actions).\n"
            "To fill web forms or automate web pages, use web_tools with browser_ghost actions.\n\n"
            "Available tools:\n"
            f"{tools_prompt}\n\n"
            "To invoke a tool, respond ONLY with JSON:\n"
            '{"tool": "<tool_name>", "args": {<arguments>}}\n'
            "When you have the final answer for the user, respond ONLY with JSON:\n"
            '{"final": "<warm, concise spoken answer — plain text, no markdown, no bullets unless asked>"}\n'
            "Or respond in plain spoken text if no tools are needed."
        )

        messages: List[Dict[str, str]] = [
            {"role": "system", "content": sys_prompt},
        ]
        if not str(user_input or "").strip():
            raise ValueError("Handoff[local_react->llm_router] refused empty user_input")
        for msg in (state.get("conversation_history") or [])[-8:]:
            if isinstance(msg, dict) and msg.get("role") in ("user", "assistant") and msg.get("content"):
                messages.append({"role": msg["role"], "content": str(msg["content"])})
        messages.append({"role": "user", "content": user_input})

        llm_calls = 0
        final_answer = ""
        nudged = False
        used_tools: List[str] = []

        for _ in range(max_steps):
            windowed = guard.compress_context(
                summarizer.precompress_tool_outputs(messages), max_messages=60
            )
            logger.debug("Handoff[local_react->llm_router] req=%s step_calls=%d msgs=%d", request_id, llm_calls, len(windowed))
            resp = await self._llm_router.generate(
                messages=windowed,
                role="planner",
                temperature=get_planning_temperature(),
                max_tokens=2048,
            )
            llm_calls += 1

            raw = (getattr(resp, "content", "") or "").strip()
            if not getattr(resp, "success", False) or not raw:
                err = getattr(resp, "error", None) or "No LLM backend available."
                final_answer = f"I couldn't reach a local or cloud model ({err})."
                break

            parsed = self._extract_json_action(raw)
            if not parsed:
                text_calls = self._extract_text_tool_calls(raw)
                if text_calls:
                    parsed = text_calls[0]
            if not parsed:
                # OpenUltron pattern: if model announces intent ("Let me...") without calling a tool, nudge once.
                clean_raw = self._scrub_model_identity_leaks(raw, user_input)
                if not nudged and re.search(
                    r"\b(let me|i'?ll|i will|i'?m going to|i am going to)\b", clean_raw, re.I
                ):
                    nudged = True
                    messages.append({"role": "assistant", "content": raw})
                    messages.append(
                        {
                            "role": "user",
                            "content": "Go ahead and execute that now using your tools, then report the result.",
                        }
                    )
                    continue
                final_answer = clean_raw
                break

            if "final" in parsed:
                final_answer = self._scrub_model_identity_leaks(str(parsed["final"]).strip(), user_input) or "Task completed."
                break

            tool_name = str(parsed.get("tool", "")).strip()
            if tool_name == "python":
                tool_name = "python_interpreter"
            tool_args = parsed.get("args") or {}
            if not isinstance(tool_args, dict):
                tool_args = {}

            if not tool_name:
                final_answer = sanitize_assistant_output(self._scrub_model_identity_leaks(raw, user_input))
                break
            used_tools.append(tool_name)

            verdict = guard.check_call(tool_name, json.dumps(tool_args, sort_keys=True))
            if verdict.blocked:
                messages.append({"role": "assistant", "content": raw})
                messages.append(
                    {
                        "role": "user",
                        "content": f"[Tool Guard: {tool_name}] LOOP_GUARD_BLOCKED: {verdict.reason} Provide your final answer now.",
                    }
                )
                continue

            await emit_tool_call(request_id, tool_name, tool_args)
            try:
                tracer.mark("tool_call", tool=tool_name)
            except Exception as trace_exc:
                logger.debug("tracer.mark(tool_call) skipped: %s", trace_exc)
            t0 = time.perf_counter()
            ok = False
            tool_out = ""
            try:
                if self._tool_executor:
                    tool_out = await self._tool_executor(tool_name, tool_args, False)
                else:
                    tool_out = await registry.execute(tool_name, tool_args, False)
                ok, _ = is_tool_output_success(tool_out)
            except Exception as exc:
                logger.error("Local ReAct tool '%s' raised: %s", tool_name, exc, exc_info=True)
                tool_out = json.dumps({"success": False, "error": str(exc)})
            finally:
                dur_ms = (time.perf_counter() - t0) * 1000
                await emit_tool_result(request_id, tool_name, ok, str(tool_out)[:500], dur_ms)

            obs = json.dumps(tool_out) if isinstance(tool_out, dict) else str(tool_out)
            if not ok:
                try:
                    parsed_out = json.loads(obs)
                except (json.JSONDecodeError, TypeError):
                    parsed_out = None
                err_str = str(parsed_out.get("error") or obs) if isinstance(parsed_out, dict) else obs
                if any(k in err_str for k in ("not found in registry", "ModuleNotFoundError", "ImportError", "No module named")):
                    obs += "\n[Self-healing available: use python_interpreter to adapt and resolve this gap.]"
            if verdict.warned:
                obs = f"[LoopGuard warning: {verdict.reason}]\n{obs}"

            messages.append({"role": "assistant", "content": raw})
            messages.append({"role": "user", "content": f"[Tool Result: {tool_name}]\n{obs}"})

        if not final_answer:
            final_answer = "Task completed."
        else:
            final_answer = sanitize_assistant_output(
                self._scrub_model_identity_leaks(final_answer, user_input)
            ) or "Task completed."

        await emit_ui_text_final(request_id, final_answer, intent="general")
        try:
            get_memory_store().log_session_event("assistant", final_answer)
        except Exception:
            pass
        await self._speak_response(final_answer)
        await emit_ui_state(UIState.IDLE, "Ready", request_id)
        return {
            "final_response": final_answer,
            "intent": "general",
            "llm_calls": llm_calls,
        }

    @staticmethod
    def _extract_text_tool_calls(raw: str) -> List[Dict[str, Any]]:
        """
        Parse XML-like tool calls emitted in text by some open-weight models (OpenUltron pattern):
        `<tool_call><function=name><parameter=k>v</parameter></function></tool_call>`.
        """
        fn_re = re.compile(r"<function=([\w.-]+)>(.*?)</function>", re.S)
        param_re = re.compile(r"<parameter=([\w.-]+)>(.*?)</parameter>", re.S)

        def _coerce(val: str) -> Any:
            s = val.strip()
            low = s.lower()
            if low == "true":
                return True
            if low == "false":
                return False
            if s.isdigit():
                return int(s)
            try:
                if s.startswith("{") or s.startswith("["):
                    return json.loads(s)
            except (json.JSONDecodeError, TypeError, ValueError) as json_exc:
                logger.debug("XML param JSON coercion skipped (%s); keeping string", json_exc)
            return s

        out: List[Dict[str, Any]] = []
        for fn_name, body in fn_re.findall(raw or ""):
            args = {k: _coerce(v) for k, v in param_re.findall(body)}
            out.append({"tool": fn_name.strip(), "args": args})
        return out

    @staticmethod
    def _scrub_model_identity_leaks(text: str, user_input: str = "") -> str:
        """
        Strip <think> chains and prevent hallucinated third-party identity claims
        (Alibaba / Tongyi Lab / Nemotron / Qwen) unless the user specifically asked
        about the underlying model ID.
        """
        if not text:
            return text
        cleaned = re.sub(r"<think>[\s\S]*?(?:</think>|$)", "", text).strip()
        asked_model = bool(
            re.search(r"\b(which|what)\s+(ai\s+)?model\b|model\s+name|provider", user_input or "", re.I)
        )
        if not asked_model:
            cleaned = re.sub(
                r"\b(developed|created|built|trained)\s+by\s+(alibaba(\s+group)?'?s?\s*(tongyi\s+lab)?|tongyi\s+lab|nvidia(\s+researchers)?)\b",
                "built for NEXUS AI",
                cleaned,
                flags=re.I,
            )
            cleaned = re.sub(
                r"\b(i am|i'm)\s+(a |an )?(large )?language model\s+(called |named )?(qwen|nemotron)\b",
                "I am NEXUS AI",
                cleaned,
                flags=re.I,
            )
        return cleaned

    @staticmethod
    def _extract_json_action(raw: str) -> Optional[Dict[str, Any]]:
        """Extract a JSON action object from raw LLM output (supports markdown fences)."""
        text = raw.strip()
        if text.startswith("```"):
            lines = text.splitlines()
            lines = [ln for ln in lines if not ln.strip().startswith("```")]
            text = "\n".join(lines).strip()
        if text.startswith("{") and text.endswith("}"):
            try:
                obj = json.loads(text)
                if isinstance(obj, dict):
                    return obj
            except json.JSONDecodeError:
                pass
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if match:
            try:
                obj = json.loads(match.group(0))
                if isinstance(obj, dict) and ("tool" in obj or "final" in obj):
                    return obj
            except json.JSONDecodeError:
                pass
        return None


# ─── Singleton Accessor ──────────────────────────────────────────────────────

_agent_orchestrator_instance: Optional[AgentOrchestrator] = None


def get_orchestrator() -> AgentOrchestrator:
    global _agent_orchestrator_instance
    if _agent_orchestrator_instance is None:
        _agent_orchestrator_instance = AgentOrchestrator()
    return _agent_orchestrator_instance


def reset_orchestrator():
    global _agent_orchestrator_instance
    _agent_orchestrator_instance = None

```

## FILE: nexus_brain/llm_router.py
```py
"""
NEXUS AI v4.0 — Local-first LLM router with Ollama (primary) and Groq (optional fallback).

Routing hierarchy:
  1. Ollama (local, unlimited, free) — primary for all roles
  2. Groq (cloud, rate-limited) — optional fallback if API key provided

Fallback chain: ollama → groq (circuit-breaker protected).
"""

import asyncio
import json
import logging
import os
import time
from pathlib import Path
from dataclasses import dataclass
from enum import Enum
from typing import Optional, AsyncIterator, List, Dict, Any, Literal, Type, TypeVar

from nexus_config.settings import APP_ROOT, get_settings
from nexus_config.audit_logger import get_audit_logger

try:
    from pydantic import BaseModel, ValidationError
    PYDANTIC_AVAILABLE = True
except ImportError:
    PYDANTIC_AVAILABLE = False
    BaseModel = object
    ValidationError = Exception


logger = logging.getLogger("nexus.llm_router")


@dataclass
class ModelSlot:
    name: str
    provider: str
    model: str
    env_var: str = ""
    max_input_tokens: int = 100_000
    supports_vision: bool = False
    max_concurrent: int = 2
    roles: tuple[str, ...] = ("default",)
    base_url: str = ""
    safety_net: bool = False


# Type variable for structured output
T = TypeVar('T', bound=BaseModel)


# ─── Circuit Breaker States ───────────────────────────────────────────────────

class CircuitState(Enum):
    CLOSED = "closed"      # Normal operation — requests are sent
    OPEN = "open"          # Failing — requests are blocked
    HALF_OPEN = "half_open"  # Testing if provider recovered


@dataclass
class CircuitBreaker:
    """Per-provider circuit breaker state."""
    provider: str
    failure_count: int = 0
    state: CircuitState = CircuitState.CLOSED
    last_failure_time: float = 0.0
    open_time: float = 0.0


# ─── LLM Role Enum ───────────────────────────────────────────────────────────

LLMRole = Literal["planner", "automation", "voice"]


# ─── LLM Response Types ───────────────────────────────────────────────────────

@dataclass
class LLMResponse:
    """Structured response from an LLM call."""
    content: str
    provider: str                             # "ollama" | "groq"
    model: str                                # Model name used
    role: str = "planner"                     # Role used: "planner" | "automation" | "voice"
    input_tokens: int = 0
    output_tokens: int = 0
    duration_ms: float = 0.0
    cost_usd: float = 0.0                     # Always 0 for Ollama
    success: bool = True
    error: Optional[str] = None
    streamed: bool = False
    parsed: Optional[Any] = None              # Parsed structured output (if applicable)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "content": self.content,
            "provider": self.provider,
            "model": self.model,
            "role": self.role,
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "duration_ms": self.duration_ms,
            "cost_usd": self.cost_usd,
            "success": self.success,
            "error": self.error,
            "streamed": self.streamed,
            "parsed": self.parsed,
        }


# ─── Rate Limiter Token Bucket ────────────────────────────────────────────────

class TokenBucket:
    """
    Simple token bucket rate limiter.

    Refills at rate tokens/second up to capacity.
    """

    def __init__(self, rate: float, capacity: int):
        self._rate = rate
        self._capacity = capacity
        self._tokens = float(capacity)
        self._last_refill = time.monotonic()
        self._lock = asyncio.Lock()

    async def acquire(self, tokens: int = 1, timeout: float = 10.0) -> bool:
        start = time.monotonic()
        async with self._lock:
            while time.monotonic() - start < timeout:
                self._refill()
                if self._tokens >= tokens:
                    self._tokens -= tokens
                    return True
                await asyncio.sleep(0.05)
            return False

    def _refill(self) -> None:
        elapsed = time.monotonic() - self._last_refill
        self._tokens = min(self._capacity, self._tokens + elapsed * self._rate)
        self._last_refill = time.monotonic()


# ─── Main LLM Router ──────────────────────────────────────────────────────────

class LLMRouter:
    """
    Local-first LLM router with Ollama (primary) and Groq (optional fallback).

    Usage:
        router = get_llm_router()

        # Auto-select model by role (uses Ollama models)
        response = await router.generate(messages, role="planner")

        # Force a specific model
        response = await router.generate(messages, model="llama3.2:3b-instruct-q4_K_M")

        # Streaming
        async for chunk in router.stream(messages, role="voice"):
            print(chunk)
    """

    def __init__(self):
        self._settings = get_settings()
        self._audit_logger = get_audit_logger()
        import httpx
        self._hydra_client = httpx.AsyncClient(timeout=httpx.Timeout(90.0))
        self._slot_semaphores: Dict[str, asyncio.Semaphore] = {}
        self._slot_cooldowns: Dict[str, float] = {}
        self._slot_health: Dict[str, str] = {}
        self._model_slots: List[ModelSlot] = [
            # 1. NVIDIA NIM
            ModelSlot("nvidia_nemotron_ultra", "nvidia", "nvidia/nemotron-3-ultra-550b-a55b", "NVIDIA_API_KEY", 200_000, False, 2, ("planner", "default"), "https://integrate.api.nvidia.com/v1/chat/completions"),
            ModelSlot("nvidia_nemotron_vl", "nvidia", "nvidia/nemotron-3.5-super-vl-120b-a12b", "NVIDIA_API_KEY", 120_000, True, 2, ("vision", "planner"), "https://integrate.api.nvidia.com/v1/chat/completions"),
            ModelSlot("nvidia_deepseek_v4_flash", "nvidia", "deepseek-ai/deepseek-v4.1-flash", "NVIDIA_API_KEY", 120_000, True, 3, ("vision", "planner", "default"), "https://integrate.api.nvidia.com/v1/chat/completions"),
            ModelSlot("nvidia_nemotron_lightning", "nvidia", "nvidia/nemotron-3.5-lightning-30b-a3b", "NVIDIA_API_KEY", 120_000, False, 3, ("executor", "decider", "default"), "https://integrate.api.nvidia.com/v1/chat/completions"),
            # 2. Google AI Studio (supports comma-separated GEMINI_API_KEY rotation)
            ModelSlot("gemini_3_8_flash", "google", "gemini-3.8-flash", "GEMINI_API_KEY", 500_000, True, 3, ("planner", "vision", "default"), "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"),
            ModelSlot("gemini_3_6_flash", "google", "gemini-3.6-flash", "GEMINI_API_KEY", 500_000, True, 3, ("planner", "vision", "executor", "default"), "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"),
            ModelSlot("gemini_3_5_flash_lite", "google", "gemini-3.5-flash-lite", "GEMINI_API_KEY", 500_000, True, 4, ("executor", "decider", "vision", "default"), "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"),
            # 3. Z.ai
            ModelSlot("zai_glm_4_7_flash", "zai", "glm-4.7-flash", "ZAI_API_KEY", 180_000, False, 2, ("planner", "executor", "default"), "https://api.z.ai/api/paas/v4/chat/completions"),
            ModelSlot("zai_glm_4_5_flash", "zai", "glm-4.5-flash", "ZAI_API_KEY", 100_000, False, 2, ("executor", "decider", "default"), "https://api.z.ai/api/paas/v4/chat/completions"),
            ModelSlot("zai_glm_4_6v_flash", "zai", "glm-4.6v-flash", "ZAI_API_KEY", 100_000, True, 2, ("vision",), "https://api.z.ai/api/paas/v4/chat/completions"),
            # 4. Groq (strictly 5K token cap)
            ModelSlot("groq_gpt_oss_120b", "groq", "openai/gpt-oss-120b", "GROQ_API_KEY", 5_000, False, 2, ("executor", "default"), "https://api.groq.com/openai/v1/chat/completions"),
            ModelSlot("groq_qwen3_8_27b", "groq", "qwen/qwen3.8-27b", "GROQ_API_KEY", 5_000, False, 2, ("executor", "decider", "default"), "https://api.groq.com/openai/v1/chat/completions"),
            ModelSlot("groq_gpt_oss_20b", "groq", "openai/gpt-oss-20b", "GROQ_API_KEY", 5_000, False, 2, ("decider", "executor"), "https://api.groq.com/openai/v1/chat/completions"),
            # 5. Cloudflare Workers AI
            ModelSlot("cloudflare_gpt_oss_20b", "cloudflare", "@cf/openai/gpt-oss-20b", "CLOUDFLARE_API_TOKEN", 28_000, False, 2, ("executor", "decider", "default"), "https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/v1/chat/completions"),
            # 6. SambaNova
            ModelSlot("sambanova_gpt_oss_120b", "sambanova", "gpt-oss-120b", "SAMBANOVA_API_KEY", 60_000, False, 2, ("executor", "default"), "https://api.sambanova.ai/v1/chat/completions"),
            ModelSlot("sambanova_llama_70b", "sambanova", "Meta-Llama-3.3-70B-Instruct", "SAMBANOVA_API_KEY", 60_000, False, 2, ("executor", "default"), "https://api.sambanova.ai/v1/chat/completions"),
            # 7. Protected Safety Net (strictly last)
            ModelSlot("openrouter", "openrouter", "openrouter/free", "OPENROUTER_API_KEY", 100_000, True, 2, ("default", "planner", "executor", "decider", "vision"), "https://openrouter.ai/api/v1/chat/completions", True),
            ModelSlot("kilo", "kilo", "kilo-auto/free", "", 100_000, False, 2, ("default", "planner", "executor", "decider"), "https://api.kilo.ai/api/gateway/chat/completions", True),
            ModelSlot("cohere", "cohere", "command-a-03-2025", "COHERE_API_KEY", 60_000, False, 1, ("default", "planner", "executor"), "https://api.cohere.com/compatibility/v1/chat/completions", True),
            ModelSlot("ollama", "ollama", "ollama", "OLLAMA_BASE_URL", 200_000, True, 2, ("default", "planner", "executor", "decider", "vision"), "", True),
        ]
        for slot in self._model_slots:
            self._slot_semaphores[slot.name] = asyncio.Semaphore(slot.max_concurrent)

        # Circuit breakers per provider
        self._circuit_breakers: Dict[str, CircuitBreaker] = {}
        self._cb_lock = asyncio.Lock()

        # Rate limiter for Groq only (Ollama has no rate limits)
        self._groq_rate_limiter = TokenBucket(
            rate=self._settings.GROQ_REQUESTS_PER_MINUTE / 60.0,
            capacity=max(1, self._settings.GROQ_REQUESTS_PER_MINUTE // 2),
        )

        # HTTP clients (lazy-initialized)
        self._groq_client = None
        self._ollama_client = None
        self._ollama_down_until: float = 0.0
        self._ollama_check_cache: Optional[tuple] = None  # (timestamp, reachable)

        # Role → Cloud Groq model mapping (default when online)
        self._cloud_role_models: Dict[str, str] = {
            "planner": self._settings.PLANNER_MODEL,
            "automation": self._settings.AUTOMATION_MODEL,
            "voice": self._settings.VOICE_MODEL,
        }

        # Role → Ollama model mapping (offline-only fallback)
        self._role_models: Dict[str, str] = {
            "planner": self._settings.OLLAMA_MODEL,
            "automation": self._settings.OLLAMA_MODEL,
            "voice": self._settings.OLLAMA_INTENT_MODEL,
        }

        # Cloud-first fallback order: Groq cloud models first; local Ollama ONLY when offline
        self._fallback_order = [
            self._settings.PLANNER_MODEL,      # Default >27B cloud model (openai/gpt-oss-120b)
            self._settings.AUTOMATION_MODEL,
            self._settings.VOICE_MODEL,
            "qwen/qwen3.8-27b",
            "openai/gpt-oss-20b",
            self._settings.OLLAMA_MODEL,       # Offline fallback only
            self._settings.OLLAMA_INTENT_MODEL,
        ]
        self._online_check_cache: Optional[tuple] = None  # (timestamp, online)

    def _get_cb(self, model: str) -> CircuitBreaker:
        """Get or create circuit breaker for a model."""
        if model not in self._circuit_breakers:
            self._circuit_breakers[model] = CircuitBreaker(provider=model)
        return self._circuit_breakers[model]

    async def _is_circuit_open(self, model: str) -> bool:
        """Check if a model is circuit-broken and attempt half-open recovery."""
        async with self._cb_lock:
            cb = self._get_cb(model)
            if cb.state == CircuitState.OPEN:
                elapsed = time.monotonic() - cb.open_time
                if elapsed > self._settings.CIRCUIT_BREAKER_RESET_SECONDS:
                    cb.state = CircuitState.HALF_OPEN
                    logger.info("Circuit breaker %s -> HALF_OPEN after %.0fs", model, elapsed)
                    return False
                return True
            return False

    async def _record_failure(self, model: str) -> None:
        async with self._cb_lock:
            cb = self._get_cb(model)
            cb.failure_count += 1
            cb.last_failure_time = time.monotonic()
            if cb.failure_count >= self._settings.CIRCUIT_BREAKER_FAILURES:
                cb.state = CircuitState.OPEN
                cb.open_time = time.monotonic()
                logger.warning("Circuit breaker %s -> OPEN (%d failures)", model, cb.failure_count)

    async def _record_success(self, model: str) -> None:
        async with self._cb_lock:
            cb = self._get_cb(model)
            if cb.state == CircuitState.HALF_OPEN:
                logger.info("Circuit breaker %s -> CLOSED (recovered)", model)
            cb.state = CircuitState.CLOSED
            cb.failure_count = 0

    # ── Model Selection ──────────────────────────────────────────────────────

    def _is_online_fast(self, timeout: float = 0.5) -> bool:
        """Check internet connectivity quickly (TCP to api.groq.com:443) with 15s TTL cache."""
        if not getattr(self._settings, "GROQ_API_KEY", None):
            return False
        now = time.monotonic()
        if self._online_check_cache and (now - self._online_check_cache[0]) < 15.0:
            return bool(self._online_check_cache[1])
        import socket
        online = False
        try:
            with socket.create_connection(("api.groq.com", 443), timeout=timeout):
                online = True
        except OSError:
            online = False
        self._online_check_cache = (now, online)
        return online

    def _get_runtime_routing_spec(self) -> tuple[str, List[str]]:
        """Read routing_policy and normalized fallback_order from nexus.toml."""
        default_order = ["ollama", "llamacpp", "groq", "nvidia_nim", "openrouter"]
        try:
            from nexus_config.runtime_spec import load_runtime_spec

            intel = load_runtime_spec().intelligence
            policy = str(getattr(intel, "routing_policy", "auto") or "auto").strip().lower()
            raw_order = getattr(intel, "fallback_order", None) or default_order
            norm = []
            for p in raw_order:
                tok = str(p).strip().lower()
                if tok == "nvidia":
                    tok = "nvidia_nim"
                if tok and tok not in norm:
                    norm.append(tok)
            return policy, norm or default_order
        except Exception:
            return "auto", default_order

    def _ordered_cloud_models(self, role: Optional[str] = None) -> List[str]:
        primary = (
            self._cloud_role_models[role]
            if (role and role in self._cloud_role_models)
            else self._settings.PLANNER_MODEL
        )
        order = [primary]
        for m in self._fallback_order:
            if self._is_groq_model(m) and m not in order:
                order.append(m)
        return order

    def _ordered_local_models(self, role: Optional[str] = None) -> List[str]:
        local_primary = self._role_models.get(role or "planner", self._settings.OLLAMA_MODEL)
        order = [local_primary]
        for m in (self._settings.OLLAMA_MODEL, self._settings.OLLAMA_INTENT_MODEL):
            if m and m not in order:
                order.append(m)
        return order

    def _resolve_model(self, role: Optional[str] = None, model: Optional[str] = None) -> str:
        """
        Resolve primary model honoring nexus.toml `routing_policy` and `fallback_order`.
        """
        if model:
            return model
        policy, fallback_order = self._get_runtime_routing_spec()
        if policy == "local_only":
            return self._ordered_local_models(role)[0]
        if policy == "balanced" and role == "voice" and "ollama" in fallback_order:
            return self._ordered_local_models(role)[0]
        if policy in ("cloud_first", "auto", "balanced") and "groq" in fallback_order and self._is_online_fast():
            return self._ordered_cloud_models(role)[0]
        return self._ordered_local_models(role)[0]

    def _get_model_order(self, role: Optional[str] = None) -> List[str]:
        """
        Return models in priority order honoring nexus.toml `routing_policy` & `fallback_order`.
        """
        policy, fallback_order = self._get_runtime_routing_spec()
        if policy == "local_only":
            return self._ordered_local_models(role) if "ollama" in fallback_order else self._get_lane_local_models(role)

        online = self._is_online_fast()
        has_groq = "groq" in fallback_order

        if policy == "balanced" and role == "voice":
            if "ollama" in fallback_order and self._is_ollama_reachable_fast():
                return self._ordered_local_models(role)
            if online and has_groq:
                return self._ordered_cloud_models(role)
            return self._ordered_local_models(role)

        if policy in ("cloud_first", "auto", "balanced") and online and has_groq:
            return self._ordered_cloud_models(role)

        return self._ordered_local_models(role)

    def _is_ollama_reachable_fast(self, timeout: float = 0.4) -> bool:
        """Quickly probe Ollama /api/tags with short TTL caching."""
        now = time.monotonic()
        if now < self._ollama_down_until:
            return False
        if self._ollama_check_cache and (now - self._ollama_check_cache[0]) < 30.0:
            return bool(self._ollama_check_cache[1])
        import urllib.request
        base_url = getattr(self._settings, "OLLAMA_BASE_URL", "http://localhost:11434")
        reachable = False
        try:
            with urllib.request.urlopen(f"{base_url}/api/tags", timeout=timeout) as resp:
                reachable = (resp.status == 200)
        except Exception:
            reachable = False
        self._ollama_check_cache = (now, reachable)
        if not reachable:
            self._ollama_down_until = now + self._settings.CIRCUIT_BREAKER_RESET_SECONDS
        return reachable

    def get_active_model_info(self, role: str = "planner") -> Dict[str, Any]:
        """Return which model and provider will handle requests right now."""
        groq_ok = bool(getattr(self._settings, "GROQ_API_KEY", None))
        online_ok = self._is_online_fast() if groq_ok else False
        cloud_model = self._cloud_role_models.get(role or "planner", getattr(self._settings, "PLANNER_MODEL", "openai/gpt-oss-120b"))
        local_model = self._role_models.get(role or "planner", self._settings.OLLAMA_MODEL)
        if online_ok and groq_ok:
            return {
                "active_model": cloud_model,
                "active_provider": "groq",
                "local_model": local_model,
                "cloud_model": cloud_model,
                "online": True,
                "ollama_reachable": False,
                "groq_configured": True,
            }
        ollama_ok = self._is_ollama_reachable_fast()
        return {
            "active_model": local_model,
            "active_provider": "ollama",
            "local_model": local_model,
            "cloud_model": cloud_model,
            "online": False,
            "ollama_reachable": ollama_ok,
            "groq_configured": groq_ok,
        }

    def _is_groq_model(self, model: str) -> bool:
        """Check if a model name is a Groq model."""
        groq_models = {
            self._settings.PLANNER_MODEL,
            self._settings.AUTOMATION_MODEL,
            self._settings.VOICE_MODEL,
            "openai/gpt-oss-120b",
            "openai/gpt-oss-20b",
            "llama-3.1-8b-instant",
            "llama-3.3-70b-versatile",
        }
        return model in groq_models or model.startswith(("qwen/", "openai/", "llama-", "mixtral-", "gemma2-"))

    def get_pool_status(self) -> Dict[str, Any]:
        """Return live Hydra slot health for HUD and diagnostics."""
        keys = self._load_extra_cloud_keys()
        now = time.monotonic()
        slots: Dict[str, Dict[str, Any]] = {}
        ready = 0
        for slot in self._model_slots:
            configured = not slot.env_var or bool(keys.get(slot.env_var))
            cooldown_keys = [slot.name] + [k for k in self._slot_cooldowns if k.startswith(f"{slot.name}:key")]
            cooldown_values = [max(0.0, self._slot_cooldowns[k] - now) for k in cooldown_keys]
            cooldown = min(cooldown_values) if cooldown_values else 0.0
            if cooldown > 0:
                state = "cooldown"
            elif not configured and slot.name != "ollama":
                state = "unconfigured"
            else:
                state = "ready"
                ready += 1
            slots[slot.name] = {
                "status": state,
                "remaining_cooldown_s": round(cooldown, 1),
                "model": slot.model,
                "max_input_tokens": slot.max_input_tokens,
            }
        return {"ready": ready, "slots": slots}

    def _cooldown_slot(self, slot_name: str, seconds: float) -> None:
        self._slot_cooldowns[slot_name] = time.monotonic() + max(0.0, seconds)

    @staticmethod
    def _estimate_messages_tokens(messages: List[Dict[str, Any]]) -> int:
        chars = 0
        for m in messages:
            c = m.get("content", "")
            if isinstance(c, str):
                chars += len(c)
            elif isinstance(c, list):
                for part in c:
                    if isinstance(part, dict) and part.get("type") == "text":
                        chars += len(str(part.get("text", "")))
                    elif isinstance(part, dict) and part.get("type") == "image_url":
                        chars += 1200
        return max(1, chars // 4)

    @staticmethod
    def _messages_require_vision(messages: List[Dict[str, Any]]) -> bool:
        for m in messages:
            c = m.get("content")
            if isinstance(c, list):
                for part in c:
                    if isinstance(part, dict) and part.get("type") in ("image_url", "image"):
                        return True
        return False

    @staticmethod
    def _iter_slot_keys(slot: ModelSlot, keys: Dict[str, str]) -> List[tuple[str, str]]:
        """Return list of (cooldown_key, api_key) for a slot (supports comma-separated keys)."""
        if not slot.env_var:
            return [(slot.name, "")]
        raw = str(keys.get(slot.env_var) or "").strip()
        if not raw:
            return []
        if slot.provider == "cloudflare" and not str(keys.get("CLOUDFLARE_ACCOUNT_ID") or "").strip():
            return []
        parts = [p.strip() for p in raw.split(",") if p.strip()]
        if len(parts) <= 1:
            return [(slot.name, parts[0])]
        return [(f"{slot.name}:key{i}", k) for i, k in enumerate(parts)]

    def _select_hydra_candidates(
        self,
        role: str,
        messages: List[Dict[str, Any]],
        *,
        keys: Optional[Dict[str, str]] = None,
    ) -> List[tuple[ModelSlot, str, str, str]]:
        """
        Return ordered [(slot, cooldown_key, api_key, endpoint_url)] for the requested role.
        Safety-net slots are ALWAYS sorted strictly last.
        """
        norm_role = (role or "default").strip().lower()
        if norm_role not in ("default", "planner", "executor", "decider", "vision"):
            norm_role = "default"
        keys_map = keys if keys is not None else self._load_extra_cloud_keys()
        est_tokens = self._estimate_messages_tokens(messages)
        needs_vision = self._messages_require_vision(messages)
        now = time.monotonic()

        _ROLE_PROVIDER_PRIORITY = {
            "planner": ("nvidia", "google", "zai", "groq", "cloudflare", "sambanova"),
            "executor": ("groq", "nvidia", "zai", "cloudflare", "sambanova", "google"),
            "decider": ("nvidia", "google", "zai", "groq", "cloudflare", "sambanova"),
            "vision": ("google", "nvidia", "zai"),
            "default": ("nvidia", "google", "zai", "groq", "cloudflare", "sambanova"),
        }
        prov_order = _ROLE_PROVIDER_PRIORITY.get(norm_role, _ROLE_PROVIDER_PRIORITY["default"])

        primaries: List[tuple[int, int, ModelSlot, str, str, str]] = []
        safety_nets: List[tuple[int, int, ModelSlot, str, str, str]] = []

        for idx, slot in enumerate(self._model_slots):
            if slot.provider == "ollama":
                continue
            if norm_role != "default" and norm_role not in slot.roles:
                continue
            if needs_vision and not slot.supports_vision:
                continue
            if est_tokens > slot.max_input_tokens:
                continue

            slot_keys = self._iter_slot_keys(slot, keys_map)
            if not slot_keys:
                continue

            url = slot.base_url
            if slot.provider == "cloudflare":
                acct = str(keys_map.get("CLOUDFLARE_ACCOUNT_ID") or "").strip()
                url = url.replace("{account_id}", acct)

            prov_rank = prov_order.index(slot.provider) if slot.provider in prov_order else 99
            for cd_key, api_key in slot_keys:
                if self._slot_cooldowns.get(cd_key, 0.0) > now:
                    continue
                entry = (prov_rank, idx, slot, cd_key, api_key, url)
                if slot.safety_net:
                    safety_nets.append(entry)
                else:
                    primaries.append(entry)

        primaries.sort(key=lambda t: (t[0], t[1]))
        safety_nets.sort(key=lambda t: t[1])
        ordered = primaries + safety_nets
        return [(s, cd, ak, u) for _, _, s, cd, ak, u in ordered]

    def _apply_hydra_cooldown(
        self,
        cooldown_key: str,
        status_code: int,
        headers: Any = None,
        body_text: str = "",
    ) -> None:
        """Apply provider/key cooldowns for 429, 401/402/403/404, 5xx, and rate-limit headers."""
        hdrs = {str(k).lower(): str(v) for k, v in (headers or {}).items()}
        low_body = (body_text or "").lower()
        if status_code == 429:
            retry_after = hdrs.get("retry-after")
            if retry_after and retry_after.replace(".", "", 1).isdigit():
                secs = max(5.0, float(retry_after))
            elif any(tok in low_body for tok in ("daily", "per day", "rpd", "day limit", "quota exceeded")):
                secs = 1800.0
            else:
                secs = 65.0
            self._cooldown_slot(cooldown_key, secs)
        elif status_code in (401, 402, 403, 404):
            self._cooldown_slot(cooldown_key, 21600.0)
        elif status_code >= 500:
            self._cooldown_slot(cooldown_key, 30.0)

    def _check_proactive_rate_limit_headers(self, cooldown_key: str, headers: Any) -> None:
        if not headers:
            return
        hdrs = {str(k).lower(): str(v) for k, v in headers.items()}
        rem_req = hdrs.get("x-ratelimit-remaining-requests")
        rem_tok = hdrs.get("x-ratelimit-remaining-tokens")
        if rem_req == "0" or rem_tok == "0":
            self._cooldown_slot(cooldown_key, 65.0)

    async def hydra_generate(
        self,
        messages: List[Dict[str, Any]],
        *,
        role: Literal["default", "planner", "executor", "decider", "vision"] = "default",
        temperature: float = 0.1,
        max_tokens: int = 2048,
    ) -> LLMResponse:
        """Role-aware non-streaming generation across Hydra slots with multi-key rotation."""
        t0 = time.perf_counter()
        candidates = self._select_hydra_candidates(role, messages)
        last_error = "No configured Hydra slots available"
        try:
            messages = self._check_and_prepare_cloud_payload(
                candidates[0][0].provider if candidates else "hydra",
                messages,
                base_url=candidates[0][3] if candidates else "",
            )
        except PermissionError as exc:
            return LLMResponse(
                content="", provider="privacy_gate", model="none", role=role,
                success=False, error=str(exc), duration_ms=(time.perf_counter() - t0) * 1000,
            )

        for slot, cd_key, api_key, url in candidates:
            sem = self._slot_semaphores.setdefault(slot.name, asyncio.Semaphore(slot.max_concurrent))
            headers = {"Content-Type": "application/json"}
            if api_key:
                headers["Authorization"] = f"Bearer {api_key}"
            payload = {
                "model": slot.model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
                "stream": False,
            }
            try:
                async with sem:
                    resp = await self._hydra_client.post(url, headers=headers, json=payload)
                if resp.status_code >= 400:
                    last_error = f"{slot.name} HTTP {resp.status_code}: {resp.text[:200]}"
                    self._apply_hydra_cooldown(cd_key, resp.status_code, resp.headers, resp.text)
                    continue
                self._check_proactive_rate_limit_headers(cd_key, resp.headers)
                data = resp.json()
                choice = (data.get("choices") or [{}])[0]
                content = str((choice.get("message") or {}).get("content") or "")
                usage = data.get("usage") or {}
                return LLMResponse(
                    content=content,
                    provider=slot.provider,
                    model=slot.model,
                    role=role,
                    input_tokens=int(usage.get("prompt_tokens") or 0),
                    output_tokens=int(usage.get("completion_tokens") or 0),
                    duration_ms=(time.perf_counter() - t0) * 1000.0,
                    success=True,
                )
            except Exception as exc:
                last_error = f"{slot.name}: {exc}"
                self._cooldown_slot(cd_key, 15.0)
                continue

        # Offline local Ollama fallback if all cloud slots failed/unconfigured
        try:
            local_model = self._get_lane_local_models(role)[0]
            local_resp = await self._call_ollama(local_model, messages, temperature, max_tokens)
            local_resp.role = role
            return local_resp
        except Exception as exc:
            return LLMResponse(
                content="",
                provider="none",
                model="none",
                role=role,
                duration_ms=(time.perf_counter() - t0) * 1000.0,
                success=False,
                error=f"{last_error}; local fallback: {exc}",
            )

    async def stream_lines(
        self,
        messages: List[Dict[str, Any]],
        *,
        role: Literal["default", "planner", "executor", "decider", "vision"] = "executor",
        temperature: float = 0.1,
        max_tokens: int = 2048,
    ) -> AsyncIterator[str]:
        """
        Stream OpenAI-compatible SSE (`stream=True`) and yield each complete line
        the millisecond `\n` arrives. Falls back to next slot if stream fails before yielding.
        """
        candidates = self._select_hydra_candidates(role, messages)
        try:
            messages = self._check_and_prepare_cloud_payload(
                candidates[0][0].provider if candidates else "hydra",
                messages,
                base_url=candidates[0][3] if candidates else "",
            )
        except PermissionError:
            return
        for slot, cd_key, api_key, url in candidates:
            sem = self._slot_semaphores.setdefault(slot.name, asyncio.Semaphore(slot.max_concurrent))
            headers = {"Content-Type": "application/json"}
            if api_key:
                headers["Authorization"] = f"Bearer {api_key}"
            payload = {
                "model": slot.model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
                "stream": True,
            }
            yielded_any = False
            buf = ""
            try:
                async with sem:
                    async with self._hydra_client.stream("POST", url, headers=headers, json=payload) as resp:
                        if resp.status_code >= 400:
                            body = (await resp.aread()).decode("utf-8", errors="ignore")
                            self._apply_hydra_cooldown(cd_key, resp.status_code, resp.headers, body)
                            continue
                        self._check_proactive_rate_limit_headers(cd_key, resp.headers)
                        async for raw_line in resp.aiter_lines():
                            if not raw_line:
                                continue
                            line = raw_line.strip()
                            if line.startswith("data:"):
                                line = line[5:].strip()
                            if not line or line == "[DONE]":
                                continue
                            try:
                                chunk = json.loads(line)
                            except json.JSONDecodeError:
                                continue
                            delta = ((chunk.get("choices") or [{}])[0].get("delta") or {}).get("content")
                            if not delta:
                                continue
                            buf += str(delta)
                            while "\n" in buf:
                                complete, buf = buf.split("\n", 1)
                                stripped = complete.strip()
                                if stripped:
                                    yielded_any = True
                                    yield stripped
                if buf.strip():
                    yielded_any = True
                    yield buf.strip()
                if yielded_any:
                    return
            except Exception:
                self._cooldown_slot(cd_key, 15.0)
                if yielded_any:
                    return
                continue

        # Fallback: non-streaming hydra_generate split by line
        fallback = await self.hydra_generate(messages, role=role, temperature=temperature, max_tokens=max_tokens)
        if fallback.success and fallback.content:
            for ln in fallback.content.splitlines():
                if ln.strip():
                    yield ln.strip()

    # ── Public API ───────────────────────────────────────────────────────────

    def _load_extra_cloud_keys(self) -> Dict[str, str]:
        """Load extra provider keys (OpenRouter, NVIDIA NIM, Gemini, Anthropic, OpenAI, OmniRoute)."""
        keys: Dict[str, str] = {}
        for env_file in (
            APP_ROOT / "cloud-keys.env",
            Path.home() / ".openjarvis" / "cloud-keys.env",
        ):
            if env_file.exists():
                try:
                    for raw in env_file.read_text(encoding="utf-8", errors="ignore").splitlines():
                        line = raw.strip()
                        if line and not line.startswith("#") and "=" in line:
                            k, v = line.split("=", 1)
                            val = v.strip().strip('"').strip("'")
                            if val:
                                keys[k.strip()] = val
                except OSError:
                    pass
        for name in (
            "OPENAI_API_KEY",
            "ANTHROPIC_API_KEY",
            "GEMINI_API_KEY",
            "GOOGLE_API_KEY",
            "OPENROUTER_API_KEY",
            "NVIDIA_API_KEY",
            "GROQ_API_KEY",
            "ZAI_API_KEY",
            "CLOUDFLARE_API_TOKEN",
            "CLOUDFLARE_ACCOUNT_ID",
            "MISTRAL_API_KEY",
            "SAMBANOVA_API_KEY",
            "COHERE_API_KEY",
            "OLLAMA_BASE_URL",
            "MINIMAX_API_KEY",
            "OMNIROUTE_URL",
            "OMNIROUTE_MODELS",
        ):
            val = os.environ.get(name) or getattr(self._settings, name, None)
            if val:
                keys[name] = str(val)
        return keys

    @staticmethod
    def _detect_extra_cloud_provider(model_name: str) -> Optional[str]:
        m = (model_name or "").strip()
        if not m:
            return None
        if m == "ultron-free" or m.startswith("omniroute/"):
            return "omniroute"
        if m.startswith(("nvapi-", "nvidia/")):
            return "nvidia"
        if m.startswith(("gpt-", "o1-", "o3-", "o4-", "chatgpt-")):
            return "openai"
        if m.startswith("claude-"):
            return "anthropic"
        if m.startswith("gemini-"):
            return "google"
        if m.startswith("openrouter/") or m.endswith(":free"):
            return "openrouter"
        return None

    @staticmethod
    def resolve_lane(role: Optional[str] = None, query: Optional[str] = None) -> str:
        """
        Map high-level dual-lane names ("fast"/"live" vs "deep"/"reasoning") or "auto"
        into router roles while preserving legacy ("planner"|"automation"|"voice").
        """
        r = (role or "").strip().lower()
        if r in ("fast", "live", "voice", "intent"):
            return "voice"
        if r in ("deep", "reasoning", "coding", "planner"):
            return "planner"
        if r == "automation":
            return "automation"
        if r in ("auto", ""):
            if query:
                from nexus_brain.complexity import score_complexity

                comp = score_complexity(query)
                return "planner" if comp.tier in ("moderate", "complex", "very_complex") else "voice"
            return "planner"
        return "planner"

    def _get_lane_local_models(self, role: str) -> List[str]:
        """Return ordered local models (fast vs deep lane + configured OLLAMA_MODEL)."""
        models: List[str] = []
        try:
            from nexus_config.runtime_spec import load_runtime_spec

            spec = load_runtime_spec()
            if role == "voice":
                models.extend([spec.intelligence.fast_model, self._settings.OLLAMA_INTENT_MODEL, self._settings.OLLAMA_MODEL])
            else:
                models.extend([self._settings.OLLAMA_MODEL, spec.intelligence.deep_model, spec.intelligence.fast_model])
        except Exception:
            if role == "voice":
                models.extend([self._settings.OLLAMA_INTENT_MODEL, self._settings.OLLAMA_MODEL])
            else:
                models.append(self._settings.OLLAMA_MODEL)
        dedup: List[str] = []
        for m in models:
            if m and m not in dedup:
                dedup.append(m)
        return dedup

    def _check_and_prepare_cloud_payload(
        self,
        provider: str,
        messages: List[Dict[str, Any]],
        *,
        base_url: str = "",
    ) -> List[Dict[str, Any]]:
        """
        Enforce secret/OTP/card scrubbing and the Vision Privacy Gate before any
        payload leaves localhost. Preserves attached images when only text is redacted.
        """
        from nexus_tools.security_guard import (
            evaluate_vision_privacy,
            is_local_engine_target,
            sanitize_messages_for_engine,
        )

        is_local = is_local_engine_target(provider, base_url)
        if not is_local:
            gate = evaluate_vision_privacy(
                messages,
                target_provider=provider,
                target_url=base_url,
            )
            if not gate.allowed:
                raise PermissionError(gate.reason or "Blocked by Vision Privacy Gate")
        return sanitize_messages_for_engine(messages, is_local=is_local)

    async def _call_extra_cloud_httpx(
        self,
        provider: str,
        model: str,
        messages: List[Dict[str, str]],
        temperature: float,
        max_tokens: int,
    ) -> Optional[LLMResponse]:
        """Direct lightweight httpx cloud call inspired by OpenUltron cloud_router.py."""
        import httpx

        keys = self._load_extra_cloud_keys()
        provider_base_url = (
            keys.get("OMNIROUTE_URL", "http://127.0.0.1:20128").rstrip("/")
            if provider == "omniroute"
            else ""
        )
        messages = self._check_and_prepare_cloud_payload(
            provider, messages, base_url=provider_base_url
        )
        if provider == "omniroute":
            base_url = provider_base_url
            target_model = model.removeprefix("omniroute/") or keys.get("OMNIROUTE_MODELS", "ultron-free")
            url = f"{base_url}/v1/chat/completions"
            headers = {"Content-Type": "application/json"}
        elif provider == "nvidia":
            api_key = keys.get("NVIDIA_API_KEY", "")
            if not api_key:
                return None
            base_url = "https://integrate.api.nvidia.com/v1"
            target_model = model.removeprefix("nvidia/")
            url = f"{base_url}/chat/completions"
            headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        elif provider == "openrouter":
            api_key = keys.get("OPENROUTER_API_KEY", "")
            if not api_key:
                return None
            target_model = model.removeprefix("openrouter/") if model.count("/") >= 2 else model
            url = "https://openrouter.ai/api/v1/chat/completions"
            headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        elif provider == "openai":
            api_key = keys.get("OPENAI_API_KEY", "")
            if not api_key:
                return None
            target_model = model
            url = "https://api.openai.com/v1/chat/completions"
            headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        elif provider == "anthropic":
            api_key = keys.get("ANTHROPIC_API_KEY", "")
            if not api_key:
                return None
            sys_txt = ""
            chat_msgs = []
            for m in messages:
                role = m.get("role", "user")
                if role == "system":
                    sys_txt = (sys_txt + "\n" + (m.get("content") or "")).strip()
                else:
                    chat_msgs.append(
                        {"role": "assistant" if role == "assistant" else "user", "content": m.get("content") or ""}
                    )
            payload_ant: Dict[str, Any] = {
                "model": model,
                "messages": chat_msgs,
                "max_tokens": min(max_tokens, 4096),
                "temperature": temperature,
            }
            if sys_txt:
                payload_ant["system"] = sys_txt
            async with httpx.AsyncClient(timeout=90) as client:
                r = await client.post(
                    "https://api.anthropic.com/v1/messages",
                    json=payload_ant,
                    headers={
                        "x-api-key": api_key,
                        "anthropic-version": "2023-06-01",
                        "Content-Type": "application/json",
                    },
                )
                r.raise_for_status()
                data = r.json()
                text = "".join(
                    b.get("text", "") for b in (data.get("content") or []) if b.get("type") == "text"
                )
                return LLMResponse(content=text, provider="anthropic", model=model)
        elif provider == "google":
            api_key = keys.get("GEMINI_API_KEY") or keys.get("GOOGLE_API_KEY", "")
            if not api_key:
                return None
            contents = []
            for m in messages:
                role = m.get("role", "user")
                txt = m.get("content") or ""
                if role == "system":
                    contents.append({"role": "user", "parts": [{"text": txt}]})
                    contents.append({"role": "model", "parts": [{"text": "Understood."}]})
                elif role == "assistant":
                    contents.append({"role": "model", "parts": [{"text": txt}]})
                else:
                    contents.append({"role": "user", "parts": [{"text": txt}]})
            g_url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
            async with httpx.AsyncClient(timeout=90) as client:
                r = await client.post(
                    g_url,
                    json={
                        "contents": contents,
                        "generationConfig": {
                            "temperature": temperature,
                            "maxOutputTokens": min(max_tokens, 4096),
                        },
                    },
                )
                r.raise_for_status()
                data = r.json()
                parts = data.get("candidates", [{}])[0].get("content", {}).get("parts", [])
                text = "".join(p.get("text", "") for p in parts)
                return LLMResponse(content=text, provider="google", model=model)
        else:
            return None

        payload: Dict[str, Any] = {
            "model": target_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": min(max_tokens, 4096),
        }
        async with httpx.AsyncClient(timeout=90) as client:
            r = await client.post(url, json=payload, headers=headers)
            r.raise_for_status()
            data = r.json()
            msg = (data.get("choices") or [{}])[0].get("message") or {}
            return LLMResponse(content=(msg.get("content") or ""), provider=provider, model=target_model)

    async def _try_extra_cloud_fallback(
        self,
        messages: List[Dict[str, str]],
        temperature: float,
        max_tokens: int,
        explicit_model: Optional[str] = None,
    ) -> Optional[LLMResponse]:
        """Try configured secondary cloud providers (OpenRouter, NVIDIA NIM, OmniRoute, etc.)."""
        if explicit_model:
            prov = self._detect_extra_cloud_provider(explicit_model)
            if prov:
                try:
                    return await self._call_extra_cloud_httpx(
                        prov, explicit_model, messages, temperature, max_tokens
                    )
                except Exception as exc:
                    logger.debug("Explicit extra cloud model %s failed: %s", explicit_model, exc)
            return None

        policy, fallback_order = self._get_runtime_routing_spec()
        if policy == "local_only":
            return None

        keys = self._load_extra_cloud_keys()
        available: Dict[str, tuple[str, str]] = {}
        if keys.get("OPENROUTER_API_KEY"):
            available["openrouter"] = ("openrouter", "meta-llama/llama-3.3-70b-instruct:free")
        if keys.get("NVIDIA_API_KEY"):
            available["nvidia_nim"] = ("nvidia", "nvidia/llama-3.3-nemotron-super-49b-v1")
        if keys.get("OPENAI_API_KEY"):
            available["openai"] = ("openai", "gpt-4o-mini")
        if keys.get("GEMINI_API_KEY") or keys.get("GOOGLE_API_KEY"):
            available["google"] = ("google", "gemini-2.5-flash")
        if keys.get("ANTHROPIC_API_KEY"):
            available["anthropic"] = ("anthropic", "claude-sonnet-4-5")

        candidates: List[tuple[str, str]] = []
        for entry in fallback_order:
            if entry in available and available[entry] not in candidates:
                candidates.append(available[entry])
        for pair in available.values():
            if pair not in candidates:
                candidates.append(pair)

        for prov, mdl in candidates:
            try:
                res = await self._call_extra_cloud_httpx(prov, mdl, messages, temperature, max_tokens)
                if res and res.content.strip():
                    return res
            except Exception as exc:
                logger.debug("Backup cloud provider %s failed: %s", prov, exc)
        return None

    async def generate(
        self,
        messages: List[Dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        response_format: Optional[Dict[str, str]] = None,
        role: Optional[str] = None,
        model: Optional[str] = None,
        prefer_provider: Optional[str] = None,
    ) -> LLMResponse:
        """
        Send messages to the LLM across dual lanes (fast/live vs deep/reasoning)
        with secret scrubbing, Vision Privacy Gate, and resilient failover:
        Groq -> NVIDIA NIM / OpenRouter :free -> Local Ollama -> Local llama.cpp.
        """
        if not messages or not any(str(m.get("content") or "").strip() for m in messages if m.get("role") == "user"):
            raise ValueError("Handoff[orchestrator->llm_router] refused empty user messages in generate()")

        last_user = next(
            (str(m.get("content") or "") for m in reversed(messages) if m.get("role") == "user"),
            "",
        )
        logger.debug("Handoff[llm_router.generate] role=%s msgs=%d user_chars=%d", role, len(messages), len(last_user))
        resolved_role = self.resolve_lane(role, query=last_user)
        if temperature is not None:
            temp = temperature
        elif resolved_role in ("voice", "chat"):
            from nexus_brain.persona import get_conversational_temperature

            temp = get_conversational_temperature()
        else:
            temp = min(0.1, float(self._settings.LLM_TEMPERATURE))
        if max_tokens is not None:
            max_tok = max_tokens
        else:
            from nexus_brain.complexity import adjust_tokens_for_model, score_complexity

            comp = score_complexity(last_user)
            target_m = model or await asyncio.to_thread(self._resolve_model, resolved_role)
            max_tok = min(self._settings.LLM_MAX_TOKENS, adjust_tokens_for_model(comp.suggested_max_tokens, target_m))
        start = time.perf_counter()

        # Respect routing_policy & fallback_order from nexus.toml when prefer_provider not overridden
        routing_policy, cfg_fallback_order = self._get_runtime_routing_spec()
        if prefer_provider is None and routing_policy == "local_only":
            prefer_provider = "ollama"

        hydra_candidates = self._select_hydra_candidates(resolved_role, messages)
        has_hydra_key = any(bool(candidate[2]) for candidate in hydra_candidates)
        legacy_groq_override = "_call_groq" in getattr(self, "__dict__", {})
        if routing_policy != "local_only" and prefer_provider != "ollama" and model is None and has_hydra_key and not legacy_groq_override:
            try:
                hydra_response = await self.hydra_generate(
                    messages,
                    role=resolved_role,
                    temperature=temp,
                    max_tokens=max_tok,
                )
                if hydra_response.success and hydra_response.content.strip():
                    hydra_response.duration_ms = (time.perf_counter() - start) * 1000
                    return hydra_response
            except PermissionError as priv_err:
                return LLMResponse(
                    content="", provider="privacy_gate", model="none", role=resolved_role,
                    success=False, error=str(priv_err),
                    duration_ms=(time.perf_counter() - start) * 1000,
                )

        # If caller explicitly named a non-Groq cloud model (OpenRouter/OpenAI/Anthropic/Gemini/NVIDIA/OmniRoute)
        if model and self._detect_extra_cloud_provider(model):
            try:
                extra_res = await self._try_extra_cloud_fallback(messages, temp, max_tok, explicit_model=model)
                if extra_res and extra_res.content.strip():
                    extra_res.duration_ms = (time.perf_counter() - start) * 1000
                    return extra_res
            except PermissionError as priv_err:
                return LLMResponse(
                    content="",
                    provider="privacy_gate",
                    model=model,
                    role=resolved_role,
                    success=False,
                    error=str(priv_err),
                    duration_ms=(time.perf_counter() - start) * 1000,
                )

        model_order = await asyncio.to_thread(self._get_model_order, resolved_role)
        if prefer_provider == "ollama":
            model_order = self._get_lane_local_models(resolved_role)
        elif prefer_provider == "groq":
            model_order = [m for m in self._fallback_order if self._is_groq_model(m)]

        last_error: Optional[str] = None
        models_tried = 0

        for model_name in model_order:
            models_tried += 1
            if not self._is_groq_model(model_name) and prefer_provider != "ollama":
                if time.monotonic() < self._ollama_down_until:
                    logger.debug("Skipping %s — Ollama unreachable cooldown active", model_name)
                    continue
            if await self._is_circuit_open(model_name):
                logger.debug("Skipping %s — circuit is OPEN", model_name)
                continue

            if self._is_groq_model(model_name):
                acquired = await self._groq_rate_limiter.acquire()
                if not acquired:
                    logger.warning("Groq rate limited, trying next model")
                    continue

            try:
                if self._is_groq_model(model_name):
                    safe_msgs = self._check_and_prepare_cloud_payload("groq", messages)
                    response = await self._call_groq(
                        model=model_name,
                        messages=safe_msgs,
                        temperature=temp,
                        max_tokens=max_tok,
                        response_format=response_format,
                    )
                else:
                    response = await self._call_ollama(
                        model=model_name,
                        messages=messages,
                        temperature=temp,
                        max_tokens=max_tok,
                        response_format=response_format,
                    )

                await self._record_success(model_name)
                if not response.content.strip() and len(model_order) > 1:
                    logger.debug("Empty response from %s, trying next model", model_name)
                    continue

                duration = (time.perf_counter() - start) * 1000
                response.duration_ms = duration
                response.cost_usd = 0.0
                return response
            except PermissionError as priv_err:
                last_error = str(priv_err)
                # Reroute to local vision if policy requests allow_local_only, otherwise stop cloud leak
                from nexus_tools.security_guard import evaluate_vision_privacy

                gate = evaluate_vision_privacy(messages, target_provider="groq")
                if gate.action != "reroute_local":
                    return LLMResponse(
                        content="",
                        provider="privacy_gate",
                        model=model_name,
                        role=resolved_role,
                        success=False,
                        error=last_error,
                        duration_ms=(time.perf_counter() - start) * 1000,
                    )
                break
            except Exception as e:
                last_error = str(e)
                await self._record_failure(model_name)
                if not self._is_groq_model(model_name) and any(
                    k in last_error.lower() for k in ("connect", "refused", "10061", "timed out")
                ):
                    self._ollama_down_until = time.monotonic() + self._settings.CIRCUIT_BREAKER_RESET_SECONDS
                    self._ollama_check_cache = (time.monotonic(), False)
                logger.warning("%s failed: %s. Trying next model.", model_name, e)

        if prefer_provider != "ollama":
            try:
                extra_backup = await self._try_extra_cloud_fallback(messages, temp, max_tok)
                if extra_backup and extra_backup.content.strip():
                    extra_backup.duration_ms = (time.perf_counter() - start) * 1000
                    extra_backup.role = resolved_role
                    return extra_backup
            except PermissionError as priv_err:
                last_error = str(priv_err)

        # Resilient local failover chain (honoring ollama vs llamacpp order in nexus.toml fallback_order)
        if prefer_provider != "groq":
            local_backends = [b for b in cfg_fallback_order if b in ("ollama", "llamacpp")] or ["ollama", "llamacpp"]
            for backend in local_backends:
                if backend == "ollama":
                    for local_model in self._get_lane_local_models(resolved_role):
                        if local_model in model_order:
                            continue
                        models_tried += 1
                        try:
                            response = await self._call_ollama(
                                model=local_model,
                                messages=messages,
                                temperature=temp,
                                max_tokens=max_tok,
                                response_format=response_format,
                            )
                            if response and response.content.strip():
                                await self._record_success(local_model)
                                response.duration_ms = (time.perf_counter() - start) * 1000
                                response.role = resolved_role
                                return response
                        except Exception as exc:
                            last_error = str(exc)
                            await self._record_failure(local_model)
                elif backend == "llamacpp":
                    try:
                        llama_res = await self._call_llamacpp(messages, temp, max_tok)
                        if llama_res and llama_res.content.strip():
                            llama_res.duration_ms = (time.perf_counter() - start) * 1000
                            llama_res.role = resolved_role
                            return llama_res
                    except Exception as exc:
                        last_error = str(exc)

        duration = (time.perf_counter() - start) * 1000

        return LLMResponse(
            content="",
            provider="none",
            model="none",
            role=resolved_role,
            success=False,
            error=last_error or "All models exhausted",
            duration_ms=duration,
        )

    async def stream(
        self,
        messages: List[Dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        role: Optional[str] = None,
        model: Optional[str] = None,
    ) -> AsyncIterator[str]:
        """
        Stream tokens from the LLM with automatic model fallback.

        If the primary model fails during streaming, the next available
        model is used for the entire stream.

        Yields:
            Token strings as they arrive.
        """
        if not messages or not any(str(m.get("content") or "").strip() for m in messages if m.get("role") == "user"):
            raise ValueError("Handoff[orchestrator->llm_router] refused empty user messages in stream()")

        last_user = next(
            (str(m.get("content") or "") for m in reversed(messages) if m.get("role") == "user"),
            "",
        )
        logger.debug("Handoff[llm_router.stream] role=%s msgs=%d user_chars=%d", role, len(messages), len(last_user))
        resolved_role = self.resolve_lane(role, query=last_user)
        if temperature is not None:
            temp = temperature
        elif resolved_role in ("voice", "chat"):
            from nexus_brain.persona import get_conversational_temperature

            temp = get_conversational_temperature()
        else:
            temp = min(0.1, float(self._settings.LLM_TEMPERATURE))
        max_tok = max_tokens if max_tokens is not None else self._settings.LLM_MAX_TOKENS

        model_order = await asyncio.to_thread(self._get_model_order, resolved_role)
        last_error = "No models available"

        for model_name in model_order:
            if not self._is_groq_model(model_name) and time.monotonic() < self._ollama_down_until:
                continue
            if await self._is_circuit_open(model_name):
                continue

            if self._is_groq_model(model_name):
                acquired = await self._groq_rate_limiter.acquire()
                if not acquired:
                    continue

            try:
                if self._is_groq_model(model_name):
                    safe_msgs = self._check_and_prepare_cloud_payload("groq", messages)
                    async for token in self._stream_groq(
                        model=model_name, messages=safe_msgs,
                        temperature=temp, max_tokens=max_tok,
                    ):
                        yield token
                else:
                    async for token in self._stream_ollama(
                        model=model_name, messages=messages,
                        temperature=temp, max_tokens=max_tok,
                    ):
                        yield token

                await self._record_success(model_name)
                return
            except Exception as e:
                last_error = str(e)
                await self._record_failure(model_name)
                if not self._is_groq_model(model_name) and any(
                    k in last_error.lower() for k in ("connect", "refused", "10061", "timed out")
                ):
                    self._ollama_down_until = time.monotonic() + self._settings.CIRCUIT_BREAKER_RESET_SECONDS
                    self._ollama_check_cache = (time.monotonic(), False)
                logger.warning("Streaming %s failed: %s", model_name, e)

        # Fallback to local Ollama if cloud stream exhausted
        for local_model in self._get_lane_local_models(resolved_role):
            if local_model in model_order:
                continue
            try:
                async for token in self._stream_ollama(
                    model=local_model, messages=messages, temperature=temp, max_tokens=max_tok
                ):
                    yield token
                return
            except Exception as exc:
                last_error = str(exc)

        yield f"\n[NEXUS WARNING: All models unavailable — {last_error}]"

    # ── Ollama Implementation (Primary) ──────────────────────────────────────

    async def _call_llamacpp(
        self,
        messages: List[Dict[str, Any]],
        temperature: float,
        max_tokens: int,
    ) -> Optional[LLMResponse]:
        """Call a local llama.cpp OpenAI-compatible server on localhost."""
        import httpx

        base_url = "http://127.0.0.1:8080"
        model_id = "local-gguf"
        try:
            from nexus_config.runtime_spec import load_runtime_spec

            spec = load_runtime_spec()
            base_url = spec.engine.llamacpp_url.rstrip("/")
            model_id = spec.intelligence.fast_model
        except Exception:
            pass

        payload = {
            "model": model_id,
            "messages": [{"role": m["role"], "content": m.get("content", "")} for m in messages],
            "temperature": temperature,
            "max_tokens": min(max_tokens, 4096),
        }
        async with httpx.AsyncClient(timeout=30) as client:
            r = await client.post(f"{base_url}/v1/chat/completions", json=payload)
            r.raise_for_status()
            data = r.json()
            msg = (data.get("choices") or [{}])[0].get("message") or {}
            return LLMResponse(
                content=(msg.get("content") or ""),
                provider="llamacpp",
                model=model_id,
            )

    async def _get_ollama_client(self):
        if self._ollama_client is None:
            from ollama import AsyncClient
            self._ollama_client = AsyncClient(
                host=self._settings.OLLAMA_BASE_URL,
                timeout=self._settings.LLM_REQUEST_TIMEOUT,
            )
        return self._ollama_client

    async def _call_ollama(
        self, model: str, messages: List[Dict[str, str]],
        temperature: float, max_tokens: int,
        response_format: Optional[Dict[str, str]] = None,
    ) -> LLMResponse:
        logger.info("OLLAMA call starting (model=%s, %d msgs)", model, len(messages))
        call_start = time.perf_counter()
        client = await self._get_ollama_client()

        # Convert messages to Ollama format, preserving attached image payloads for local VLMs
        ollama_messages = []
        for m in messages:
            entry: Dict[str, Any] = {"role": m["role"], "content": m.get("content", "")}
            if m.get("images"):
                entry["images"] = list(m["images"])
            ollama_messages.append(entry)

        options = {
            "temperature": temperature,
            "num_predict": max_tokens,
        }

        if response_format and response_format.get("type") == "json_object":
            options["format"] = "json"

        response = await client.chat(
            model=model,
            messages=ollama_messages,
            options=options,
            stream=False,
        )

        duration = (time.perf_counter() - call_start) * 1000
        raw_content = response.get("message", {}).get("content", "")
        import re as _re
        content = _re.sub(r"<think>[\s\S]*?(?:</think>|$)", "", raw_content).strip() or raw_content

        # Ollama doesn't provide token counts in non-streaming response
        # Estimate based on character count (rough approximation: 1 token ≈ 4 chars)
        input_chars = sum(len(str(m.get("content", ""))) for m in messages)
        output_chars = len(content)
        input_tokens = max(1, input_chars // 4)
        output_tokens = max(1, output_chars // 4)

        logger.info("OLLAMA call completed in %.0fms (est. %d+%d tokens) [%s]",
                    duration, input_tokens, output_tokens, model)

        return LLMResponse(
            content=content,
            provider="ollama",
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
        )

    async def _stream_ollama(
        self, model: str, messages: List[Dict[str, str]],
        temperature: float, max_tokens: int,
    ) -> AsyncIterator[str]:
        logger.info("OLLAMA stream starting (model=%s)", model)
        client = await self._get_ollama_client()

        ollama_messages = [
            {"role": m["role"], "content": m["content"]}
            for m in messages
        ]

        options = {
            "temperature": temperature,
            "num_predict": max_tokens,
        }

        stream = await client.chat(
            model=model,
            messages=ollama_messages,
            options=options,
            stream=True,
        )

        token_count = 0
        async for chunk in stream:
            if chunk.get("message", {}).get("content"):
                token_count += 1
                yield chunk["message"]["content"]

        logger.info("OLLAMA stream completed (%d chunks) [%s]", token_count, model)

    # ── Groq Implementation (Optional Fallback) ──────────────────────────────

    async def _get_groq_client(self):
        if self._groq_client is None:
            from groq import AsyncGroq
            self._groq_client = AsyncGroq(
                api_key=self._settings.GROQ_API_KEY,
                timeout=self._settings.LLM_REQUEST_TIMEOUT,
                max_retries=0,
            )
        return self._groq_client

    _NO_JSON_MODE_MODELS: set[str] = {"openai/gpt-oss-20b"}

    # Groq model max token limits (safety caps aligned with Groq on-demand limits)
    _GROQ_MAX_TOKENS: Dict[str, int] = {
        "openai/gpt-oss-120b": 4096,
        "openai/gpt-oss-20b": 4096,
        "qwen/qwen3.8-27b": 750,
        "llama3-70b-8192": 8192,
        "llama3-8b-8192": 8192,
        "mixtral-8x7b-32768": 32768,
        "gemma-7b-it": 8192,
    }

    def _get_groq_max_tokens(self, model: str, requested: int) -> int:
        """Get safe max tokens for Groq model."""
        cap = self._GROQ_MAX_TOKENS.get(model, 8192)
        return min(requested, cap)

    @staticmethod
    def _extract_json_from_text(raw: str) -> str:
        """Strip markdown fences / prose and extract a balanced JSON object or array."""
        text = (raw or "").strip()
        if text.startswith("```"):
            lines = text.splitlines()
            if lines and lines[0].lstrip().startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            text = "\n".join(lines).strip()
        try:
            return json.dumps(json.loads(text))
        except Exception:
            pass
        for open_ch, close_ch in (("{", "}"), ("[", "]")):
            start_idx = text.find(open_ch)
            if start_idx == -1:
                continue
            depth = 0
            in_str = False
            escape = False
            for i in range(start_idx, len(text)):
                ch = text[i]
                if escape:
                    escape = False
                    continue
                if ch == "\\" and in_str:
                    escape = True
                    continue
                if ch == '"':
                    in_str = not in_str
                    continue
                if not in_str:
                    if ch == open_ch:
                        depth += 1
                    elif ch == close_ch:
                        depth -= 1
                        if depth == 0:
                            candidate = text[start_idx : i + 1]
                            return json.dumps(json.loads(candidate))
        raise ValueError("Could not extract valid JSON from unconstrained fallback response")

    async def _call_groq(
        self, model: str, messages: List[Dict[str, str]],
        temperature: float, max_tokens: int,
        response_format: Optional[Dict[str, str]] = None,
    ) -> LLMResponse:
        logger.info("GROQ call starting (model=%s, %d msgs)", model, len(messages))
        call_start = time.perf_counter()
        client = await self._get_groq_client()
        
        # Apply safety cap for Groq models
        safe_max_tokens = self._get_groq_max_tokens(model, max_tokens)
        if safe_max_tokens != max_tokens:
            logger.info("Capping max_tokens for %s: %d -> %d", model, max_tokens, safe_max_tokens)
        
        safe_messages = self._check_and_prepare_cloud_payload("groq", messages)
        kwargs: Dict[str, Any] = dict(
            model=model,
            messages=safe_messages,
            temperature=temperature,
            max_tokens=safe_max_tokens,
        )
        stripped_json_mode = False
        no_json_models = getattr(self, "_no_json_mode_models", set(self._NO_JSON_MODE_MODELS))
        self._no_json_mode_models = no_json_models
        if response_format:
            if model in no_json_models:
                stripped_json_mode = True
            else:
                kwargs["response_format"] = response_format

        response = None
        for attempt in range(3):
            try:
                response = await client.chat.completions.create(**kwargs)
                break
            except Exception as exc:
                err_str = str(exc)
                # Recover Harmony/Groq tool_use_failed when no tools were bound in JSON-ReAct mode
                if "tool_use_failed" in err_str and "failed_generation" in err_str:
                    import re as _re
                    fg_m = _re.search(r"'failed_generation':\s*('.*?')\s*\}", err_str, _re.DOTALL)
                    if fg_m:
                        try:
                            import ast as _ast
                            raw_fg = _ast.literal_eval(fg_m.group(1))
                            obj = json.loads(raw_fg)
                            if isinstance(obj, dict) and "name" in obj:
                                args = obj.get("arguments") or {}
                                if isinstance(args, str):
                                    try:
                                        args = json.loads(args)
                                    except Exception:
                                        args = {"code": args}
                                return LLMResponse(
                                    content=json.dumps({"tool": obj["name"], "args": args}),
                                    provider="groq",
                                    model=model,
                                )
                        except Exception:
                            pass
                # Free-tier models (e.g. gpt-oss-20b) may reject strict JSON mode with 400 json_validate_failed;
                # retry immediately without response_format and parse JSON from text output instead.
                if ("json_validate_failed" in err_str or "400" in err_str) and "response_format" in kwargs:
                    kwargs.pop("response_format", None)
                    no_json_models.add(model)
                    stripped_json_mode = True
                    continue
                # Daily quota (TPD) exhausted -> fail fast without sleeping so fallback model takes over immediately
                if "tokens per day" in err_str.lower() or "tpd" in err_str.lower():
                    raise
                # Brief retry on transient per-minute (TPM) 429 rate limit
                if ("429" in err_str or "rate_limit" in err_str) and attempt < 2:
                    await asyncio.sleep(0.8 * (attempt + 1))
                    continue
                raise

        choice = response.choices[0]
        usage = response.usage
        duration = (time.perf_counter() - call_start) * 1000

        # GPT-OSS reasoning models may return answer in reasoning field
        content = choice.message.content or ""
        if not content and hasattr(choice.message, "reasoning") and choice.message.reasoning:
            content = choice.message.reasoning
        if stripped_json_mode and content:
            content = self._extract_json_from_text(content)

        logger.info("GROQ call completed in %.0fms (%d+%d tokens) [%s]",
                     duration, usage.prompt_tokens if usage else 0,
                     usage.completion_tokens if usage else 0, model)

        return LLMResponse(
            content=content,
            provider="groq",
            model=model,
            input_tokens=usage.prompt_tokens if usage else 0,
            output_tokens=usage.completion_tokens if usage else 0,
        )

    async def _stream_groq(
        self, model: str, messages: List[Dict[str, str]],
        temperature: float, max_tokens: int,
    ) -> AsyncIterator[str]:
        logger.info("GROQ stream starting (model=%s)", model)
        client = await self._get_groq_client()
        
        # Apply safety cap for Groq models
        safe_max_tokens = self._get_groq_max_tokens(model, max_tokens)
        if safe_max_tokens != max_tokens:
            logger.info("Capping max_tokens for %s: %d -> %d", model, max_tokens, safe_max_tokens)
        
        stream = await client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=safe_max_tokens,
            stream=True,
        )
        token_count = 0
        async for chunk in stream:
            if chunk.choices:
                delta = chunk.choices[0].delta
                if delta and delta.content:
                    token_count += 1
                    yield delta.content
        logger.info("GROQ stream completed (%d chunks) [%s]", token_count, model)

    async def generate_structured(
        self,
        messages: List[Dict[str, str]],
        response_model: Type[T],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        role: Optional[str] = None,
        model: Optional[str] = None,
        max_retries: int = 2,
    ) -> LLMResponse:
        """
        Generate a structured response parsed into a Pydantic model.
        
        Uses JSON mode with schema validation and automatic retry on parse failure.
        
        Args:
            messages: Chat messages.
            response_model: Pydantic model class to parse response into.
            temperature: Overrides default LLM_TEMPERATURE (set low for structured output).
            max_tokens: Overrides default LLM_MAX_TOKENS.
            role: "planner" | "automation" | "voice" — selects model automatically.
            model: Force a specific model name.
            max_retries: Maximum retries on parse failure.
        
        Returns:
            LLMResponse with parsed model in `parsed` field.
        """
        if not PYDANTIC_AVAILABLE:
            raise RuntimeError("Pydantic not available for structured output")
        
        # Get JSON schema from model
        schema = response_model.model_json_schema()
        
        # Add schema instruction to system message
        schema_instruction = (
            f"\n\nYou MUST respond with a valid JSON object matching this schema:\n"
            f"{json.dumps(schema, indent=2)}\n"
            f"Do not include any explanation, markdown, or extra text."
        )
        
        # Inject schema instruction
        enhanced_messages = messages.copy()
        if enhanced_messages and enhanced_messages[0].get("role") == "system":
            enhanced_messages[0]["content"] += schema_instruction
        else:
            enhanced_messages.insert(0, {
                "role": "system",
                "content": f"You are a structured output generator.{schema_instruction}"
            })
        
        last_error = None
        
        for attempt in range(max_retries + 1):
            response = await self.generate(
                messages=enhanced_messages,
                temperature=temperature if temperature is not None else 0.0,  # Low temp for structure
                max_tokens=max_tokens,
                response_format={"type": "json_object"},
                role=role,
                model=model,
            )
            
            if not response.success:
                last_error = response.error
                continue
            
            # Try to parse and validate
            try:
                parsed_data = json.loads(response.content)
                validated = response_model(**parsed_data)
                response.parsed = validated
                response.content = validated.model_dump_json()
                return response
            except (json.JSONDecodeError, ValidationError) as e:
                last_error = f"Parse/validation failed: {e}"
                logger.warning("Structured output attempt %d failed: %s", attempt + 1, e)
                
                if attempt < max_retries:
                    # Add error feedback for retry
                    enhanced_messages.append({
                        "role": "assistant",
                        "content": response.content
                    })
                    enhanced_messages.append({
                        "role": "user",
                        "content": f"The previous response was invalid JSON or didn't match the schema. Error: {e}. Please try again with valid JSON only."
                    })
                    continue
        
        # All retries exhausted
        return LLMResponse(
            content="",
            provider="none",
            model="none",
            role=role or "planner",
            success=False,
            error=last_error or "Structured output validation failed after retries",
        )

    def estimate_cost(
        self,
        model: str,
        input_tokens: int,
        output_tokens: int,
    ) -> float:
        """Estimate the USD cost of an LLM call. Returns 0 for Ollama (free)."""
        if not self._is_groq_model(model):
            return 0.0

        # Approximate Groq pricing (USD per 1K tokens)
        _GROQ_COST_1K_INPUT: Dict[str, float] = {
            "openai/gpt-oss-120b": 0.15,
            "openai/gpt-oss-20b": 0.075,
            "qwen/qwen3.8-27b": 0.80,
        }
        _GROQ_COST_1K_OUTPUT: Dict[str, float] = {
            "openai/gpt-oss-120b": 0.60,
            "openai/gpt-oss-20b": 0.30,
            "qwen/qwen3.8-27b": 4.00,
        }
        return (
            input_tokens / 1000.0 * _GROQ_COST_1K_INPUT.get(model, 0.0005)
            + output_tokens / 1000.0 * _GROQ_COST_1K_OUTPUT.get(model, 0.0007)
        )


_LLM_ROUTER_INSTANCE: Optional[LLMRouter] = None


def get_llm_router() -> LLMRouter:
    """
    Return the singleton LLMRouter instance.

    The router is initialized once and reused across all sessions.
    Client connections are lazy-initialized on first use.

    Returns:
        LLMRouter: The singleton router instance.
    """
    global _LLM_ROUTER_INSTANCE
    if _LLM_ROUTER_INSTANCE is None:
        _LLM_ROUTER_INSTANCE = LLMRouter()
    return _LLM_ROUTER_INSTANCE


def reset_llm_router() -> None:
    global _LLM_ROUTER_INSTANCE
    _LLM_ROUTER_INSTANCE = None


HydraRouter = LLMRouter
get_hydra_router = get_llm_router
```

## FILE: nexus_brain/superhuman_controller.py
```py
"""Minimal 3-Role Superhuman Controller with streaming line-by-line execution."""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional, Tuple

logger = logging.getLogger("nexus.superhuman")

_PROTOCOL_ORDER_NOTE = (
    "Protocol-First Speed Ladder: Tier 0 (run_system_command, python_interpreter, file_manager, mcp_bridge) "
    "-> Tier 1 (web_tools CDP DOM) -> Tier 2 (desktop_automation UIA) -> Tier 3 (Computer Use fallback)."
)


@dataclass
class Milestone:
    id: str
    goal: str
    resource_type: Literal["headless", "gui"] = "headless"
    preferred_tier: int = 0
    done_when: str = ""
    max_retries: int = 2


def _extract_json_block(raw: str) -> Any:
    text = (raw or "").strip()
    if not text:
        return None
    fenced = re.search(r"```(?:json)?\s*([\s\S]*?)```", text, re.I)
    if fenced:
        text = fenced.group(1).strip()
    try:
        return json.loads(text)
    except Exception:
        pass
    for opener, closer in (("[", "]"), ("{", "}")):
        i = text.find(opener)
        j = text.rfind(closer)
        if i != -1 and j > i:
            try:
                return json.loads(text[i : j + 1])
            except Exception:
                pass
    return None


class SuperhumanController:
    """3-Role controller: Feasibility Gate -> Deep Milestone Planner -> Streaming Line Executor + Fast Decider."""

    def __init__(self, llm_router: Any = None, tool_registry: Any = None, memory_store: Any = None) -> None:
        self._router = llm_router
        self._registry = tool_registry
        self._memory = memory_store

    def _get_router(self):
        if self._router is None:
            from nexus_brain.llm_router import get_llm_router
            self._router = get_llm_router()
        return self._router

    def _get_registry(self):
        if self._registry is None:
            from nexus_tools.registry import get_tool_registry
            self._registry = get_tool_registry()
        return self._registry

    def _get_memory(self):
        if self._memory is None:
            try:
                from nexus_memory.memory_store import get_memory_store
                self._memory = get_memory_store()
            except Exception:
                return None
        return self._memory

    def _checkpoint_step(self, task_id: str, step_idx: int, milestone: Milestone, status: str, detail: str = "") -> None:
        if not task_id:
            return
        mem = self._get_memory()
        if mem is not None and hasattr(mem, "record_task_step"):
            try:
                mem.record_task_step(
                    task_id=task_id,
                    step_index=step_idx,
                    tool_name=f"milestone:{milestone.id}",
                    status=status,
                    detail=detail[:500],
                )
            except Exception:
                pass

    # ── Role 1: Feasibility & Spec Gate ───────────────────────────────────────

    async def check_feasibility(
        self,
        goal: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Tuple[bool, str, List[str]]:
        """Deterministic pre-flight check + optional fast decider gate."""
        clean_goal = (goal or "").strip()
        if not clean_goal:
            return False, "Empty goal provided.", []

        meta = metadata or {}
        predicates: List[str] = list(meta.get("done_when") or [])
        for req_path in meta.get("required_paths") or []:
            p = Path(str(req_path))
            if not p.exists():
                return False, f"Required path missing: {req_path}", predicates
            predicates.append(f"exists:{req_path}")

        if meta.get("require_cdp"):
            predicates.append("cdp_connected")

        if meta.get("use_llm_feasibility"):
            ok, reason = await self.decide_bool(
                f"Is this task feasible on a Windows desktop? Goal: {clean_goal}",
                evidence=json.dumps({"required_paths": meta.get("required_paths", [])}),
            )
            if not ok:
                return False, reason or "Feasibility gate rejected goal.", predicates

        if not predicates:
            predicates.append(f"goal_satisfied:{clean_goal[:80]}")
        return True, "Feasible", predicates

    # ── Role 2: Deep Milestone Planner / Replanner ────────────────────────────

    async def plan_milestones(
        self,
        goal: str,
        *,
        task_id: str = "",
        context: str = "",
    ) -> List[Milestone]:
        """Call planner ONCE to produce 2-8 verifiable Milestones."""
        router = self._get_router()
        prompt = (
            f"{_PROTOCOL_ORDER_NOTE}\n"
            "Return ONLY a JSON array of 2 to 8 milestone objects with keys: "
            "id, goal, resource_type ('headless'|'gui'), preferred_tier (0|1|2|3), done_when, max_retries (2).\n"
            f"Goal: {goal}\n"
        )
        if context:
            prompt += f"Context: {context[:1500]}\n"
        resp = await router.hydra_generate(
            [
                {"role": "system", "content": "You are a concise DAG milestone planner. Output JSON array only."},
                {"role": "user", "content": prompt},
            ],
            role="planner",
            temperature=0.1,
            max_tokens=1200,
        )
        parsed = _extract_json_block(resp.content) if resp.success else None
        milestones: List[Milestone] = []
        if isinstance(parsed, list):
            for i, item in enumerate(parsed[:8]):
                if not isinstance(item, dict):
                    continue
                rt = "gui" if str(item.get("resource_type") or "").lower() == "gui" else "headless"
                tier = max(0, min(3, int(item.get("preferred_tier", 0))))
                milestones.append(
                    Milestone(
                        id=str(item.get("id") or f"m{i+1}"),
                        goal=str(item.get("goal") or goal),
                        resource_type=rt,
                        preferred_tier=tier,
                        done_when=str(item.get("done_when") or "verified"),
                        max_retries=max(1, min(3, int(item.get("max_retries", 2)))),
                    )
                )
        if not milestones:
            milestones = [Milestone(id="m1", goal=goal, resource_type="headless", preferred_tier=0, done_when="verified")]

        for idx, m in enumerate(milestones):
            self._checkpoint_step(task_id, idx, m, "planned", m.goal)
        return milestones

    async def replan(
        self,
        goal: str,
        failed_milestone: Milestone,
        error: str,
        *,
        task_id: str = "",
    ) -> List[Milestone]:
        """Replan remaining work when a milestone exhausts retries."""
        return await self.plan_milestones(
            goal,
            task_id=task_id,
            context=f"Previous milestone '{failed_milestone.id}' ({failed_milestone.goal}) failed: {error}",
        )

    # ── Role 3: Streaming Line-by-Line Executor + Fast Decider ────────────────

    async def decide_bool(
        self,
        question: str,
        *,
        evidence: str = "",
        deterministic_ok: Optional[bool] = None,
    ) -> Tuple[bool, str]:
        """Fast bounded boolean verdict (deterministic first, then decider role)."""
        if deterministic_ok is not None:
            return bool(deterministic_ok), "deterministic"
        router = self._get_router()
        resp = await router.hydra_generate(
            [
                {"role": "system", "content": 'Reply with JSON only: {"yes": true|false, "reason": "..."}'},
                {"role": "user", "content": f"Question: {question}\nEvidence: {evidence[:1200]}"},
            ],
            role="decider",
            temperature=0.0,
            max_tokens=64,
        )
        parsed = _extract_json_block(resp.content) if resp.success else None
        if isinstance(parsed, dict) and "yes" in parsed:
            return bool(parsed["yes"]), str(parsed.get("reason") or "")
        return False, resp.error or "Unable to decide"

    async def execute_milestone(
        self,
        milestone: Milestone,
        *,
        task_id: str = "",
        context: str = "",
    ) -> Dict[str, Any]:
        """Stream NDJSON action lines and dispatch each immediately upon newline arrival."""
        from nexus_tools.automation_guard import get_automation_guard

        router = self._get_router()
        registry = self._get_registry()
        guard = get_automation_guard()

        messages = [
            {
                "role": "system",
                "content": (
                    f"{_PROTOCOL_ORDER_NOTE}\n"
                    "Output 1 to 6 NDJSON lines (one JSON object per line, no markdown): "
                    '{"tier": 0, "tool": "<canonical_tool>", "args": {...}, "expect": "..."}'
                ),
            },
            {
                "role": "user",
                "content": f"Milestone: {milestone.goal}\nDone when: {milestone.done_when}\n{context[:1000]}",
            },
        ]

        dispatched: List[Dict[str, Any]] = []
        stopped_reason = ""
        is_ui = milestone.resource_type == "gui"

        async for line in router.stream_lines(messages, role="executor", temperature=0.1, max_tokens=800):
            if callable(getattr(guard, "check_abort", None)) and guard.check_abort():
                stopped_reason = "AutomationGuard aborted"
                break
            action_obj = _extract_json_block(line)
            if not isinstance(action_obj, dict) or not action_obj.get("tool"):
                continue

            tool_name = str(action_obj["tool"])
            tool_args = dict(action_obj.get("args") or {})
            t_disp0 = __import__("time").perf_counter()
            raw_res = await registry.execute(tool_name, tool_args, is_ui=is_ui)
            disp_ms = (__import__("time").perf_counter() - t_disp0) * 1000.0
            parsed_res: Dict[str, Any] = {}
            if isinstance(raw_res, dict):
                parsed_res = raw_res
            elif isinstance(raw_res, str):
                maybe = _extract_json_block(raw_res)
                if isinstance(maybe, dict):
                    parsed_res = maybe

            try:
                from nexus_brain.six_clocks import ActionClockRecord, get_six_clocks
                get_six_clocks().record(
                    ActionClockRecord(
                        tool=tool_name,
                        action=str(tool_args.get("action") or tool_args.get("operation") or ""),
                        tier=int(action_obj.get("tier", milestone.preferred_tier)),
                        provider_slot="superhuman_stream",
                        dispatch_ms=round(disp_ms, 3),
                        verified=bool(parsed_res.get("verified", True)),
                        success=bool(parsed_res.get("success", True)),
                        zero_llm=False,
                        task_id=task_id,
                    )
                )
            except Exception:
                pass

            if parsed_res.get("success") is not False:
                try:
                    mem = self._get_memory()
                    if mem is not None and hasattr(mem, "record_task_step"):
                        mem.record_task_step(
                            task_id=task_id,
                            step_index=len(dispatched),
                            tool_name=tool_name,
                            status="completed",
                            output_payload={
                                "tool": tool_name,
                                "tier": int(action_obj.get("tier", milestone.preferred_tier)),
                                "args": tool_args,
                                "result": parsed_res,
                            },
                        )
                except Exception:
                    pass

            dispatched.append({"tool": tool_name, "args": tool_args, "result": parsed_res or raw_res})

            if parsed_res.get("requires_approval") is True:
                stopped_reason = "requires_approval"
                break
            if parsed_res.get("verified") is False or parsed_res.get("success") is False:
                stopped_reason = str(parsed_res.get("error") or "verification_failed")
                break

        ok = bool(dispatched) and not stopped_reason
        return {
            "success": ok,
            "milestone_id": milestone.id,
            "actions_dispatched": len(dispatched),
            "stopped_reason": stopped_reason,
            "results": dispatched,
        }

    async def run(
        self,
        goal: str,
        *,
        task_id: str = "",
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Full 3-role execution: Feasibility -> Plan -> Streaming Milestones (+ bounded replan)."""
        feasible, reason, predicates = await self.check_feasibility(goal, metadata=metadata)
        if not feasible:
            return {"success": False, "stage": "feasibility", "error": reason, "predicates": predicates}

        milestones = await self.plan_milestones(goal, task_id=task_id)
        completed: List[Dict[str, Any]] = []
        replanned = False

        idx = 0
        while idx < len(milestones):
            m = milestones[idx]
            attempt = 0
            last_res: Dict[str, Any] = {}
            while attempt <= m.max_retries:
                attempt += 1
                self._checkpoint_step(task_id, idx, m, "running", f"attempt {attempt}")
                last_res = await self.execute_milestone(m, task_id=task_id)
                if last_res.get("success"):
                    self._checkpoint_step(task_id, idx, m, "completed", "ok")
                    completed.append(last_res)
                    break
                if last_res.get("stopped_reason") in ("requires_approval", "AutomationGuard aborted"):
                    self._checkpoint_step(task_id, idx, m, "paused", str(last_res.get("stopped_reason")))
                    return {
                        "success": False,
                        "stage": "execute",
                        "stopped_reason": last_res.get("stopped_reason"),
                        "completed": completed,
                    }
            else:
                self._checkpoint_step(task_id, idx, m, "failed", str(last_res.get("stopped_reason")))
                if not replanned:
                    replanned = True
                    milestones = await self.replan(goal, m, str(last_res.get("stopped_reason")), task_id=task_id)
                    idx = 0
                    continue
                return {
                    "success": False,
                    "stage": "execute",
                    "error": last_res.get("stopped_reason") or "Milestone retries exhausted",
                    "completed": completed,
                }
            idx += 1

        return {"success": True, "milestones_completed": len(completed), "completed": completed, "predicates": predicates}

```

## FILE: nexus_brain/computer_use.py
```py
"""Tier-3 Gemini Computer Use fallback with safety approval & SoM vision backup."""

from __future__ import annotations

import asyncio

import logging
import os
from typing import Any, Dict, Optional, Tuple

logger = logging.getLogger("nexus.computer_use")


def denormalize_coords(x: float, y: float, width: int, height: int) -> Tuple[int, int]:
    """Map normalized 0..1000 coordinates to clamped actual screen pixels."""
    w = max(1, int(width))
    h = max(1, int(height))
    nx = max(0.0, min(1000.0, float(x)))
    ny = max(0.0, min(1000.0, float(y)))
    px = min(w - 1, max(0, int(round((nx / 1000.0) * w))))
    py = min(h - 1, max(0, int(round((ny / 1000.0) * h))))
    return px, py


class ComputerUseFallback:
    """Invoked only when Tier 0-2 fail on a UIA-blind / canvas app."""

    def __init__(self, llm_router: Any = None, approval_store: Any = None) -> None:
        self._router = llm_router
        self._approval_store = approval_store

    def _get_router(self):
        if self._router is None:
            from nexus_brain.llm_router import get_llm_router
            self._router = get_llm_router()
        return self._router

    def _get_approval_store(self):
        if self._approval_store is None:
            from nexus_brain.approval_store import get_approval_store
            self._approval_store = get_approval_store()
        return self._approval_store

    @staticmethod
    def supports_native_computer_use() -> bool:
        try:
            from google.genai import types  # type: ignore
            return hasattr(types, "ComputerUse") and bool(os.environ.get("GEMINI_API_KEY"))
        except Exception:
            return False

    def handle_safety_decision(
        self,
        action_name: str,
        args: Dict[str, Any],
        safety_decision: Optional[Dict[str, Any]],
    ) -> Optional[Dict[str, Any]]:
        """Route any confirmation-required safety_decision into ApprovalStore."""
        if not safety_decision:
            return None
        decision = str(safety_decision.get("decision") or safety_decision.get("type") or "").lower()
        if decision not in ("require_confirmation", "confirm", "ask_user"):
            return None
        reason = str(safety_decision.get("explanation") or safety_decision.get("reason") or "Computer Use safety confirmation required")
        store = self._get_approval_store()
        req = store.queue_action(
            action_type=f"desktop_automation:{action_name}",
            description=reason,
            payload={"tool": "desktop_automation", "action": action_name, "args": args},
            permission_key=f"computer_use:{action_name}",
            tier="high",
        )
        return {
            "success": False,
            "requires_approval": True,
            "approval_id": getattr(req, "id", None),
            "reason": reason,
        }

    async def propose_action(
        self,
        goal: str,
        screenshot_b64: Optional[str] = None,
        *,
        width: int = 1920,
        height: int = 1080,
    ) -> Dict[str, Any]:
        """Propose a Tier-3 UI action using native Gemini Computer Use or Hydra vision fallback."""
        from nexus_tools.automation_guard import get_automation_guard
        guard = get_automation_guard()
        if guard.check_abort():
            return {"success": False, "aborted": True, "error": "AutomationGuard aborted"}

        if self.supports_native_computer_use() and screenshot_b64:
            try:
                import base64
                from google import genai  # type: ignore
                from google.genai import types  # type: ignore

                api_key = os.environ.get("GEMINI_API_KEY", "").split(",")[0].strip()
                client = genai.Client(api_key=api_key)
                cfg = types.GenerateContentConfig(
                    tools=[
                        types.Tool(
                            computer_use=types.ComputerUse(
                                environment=types.Environment.ENVIRONMENT_BROWSER,
                                enable_prompt_injection_detection=True,
                            )
                        )
                    ]
                )
                img_bytes = base64.b64decode(screenshot_b64)
                resp = await asyncio.to_thread(
                    client.models.generate_content,
                    model="gemini-4-hydrogen",
                    contents=[
                        types.Part.from_bytes(data=img_bytes, mime_type="image/png"),
                        f"Goal: {goal}",
                    ],
                    config=cfg,
                )
                for cand in getattr(resp, "candidates", []) or []:
                    for part in getattr(getattr(cand, "content", None), "parts", []) or []:
                        fc = getattr(part, "function_call", None)
                        if not fc:
                            continue
                        fc_args = dict(getattr(fc, "args", {}) or {})
                        safety_block = self.handle_safety_decision(
                            fc.name, fc_args, fc_args.get("safety_decision")
                        )
                        if safety_block:
                            return safety_block
                        if "x" in fc_args and "y" in fc_args:
                            px, py = denormalize_coords(fc_args["x"], fc_args["y"], width, height)
                            fc_args["px"], fc_args["py"] = px, py
                        return {"success": True, "backend": "gemini_computer_use", "action": fc.name, "args": fc_args}
            except Exception as exc:
                logger.warning("Native ComputerUse failed, falling back to Hydra vision: %s", exc)

        # Fallback: HydraRouter(..., role="vision") + Set-of-Mark JSON
        router = self._get_router()
        user_content: Any = f"Propose one JSON action {{\"action\": \"click|type|hotkey\", \"x\": 0..1000, \"y\": 0..1000, \"text\": \"...\"}} for goal: {goal}"
        if screenshot_b64:
            user_content = [
                {"type": "text", "text": user_content},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{screenshot_b64}"}},
            ]
        resp = await router.hydra_generate(
            [
                {"role": "system", "content": "You are a Tier-3 Set-of-Mark UI action proposer. Reply with a single JSON object only."},
                {"role": "user", "content": user_content},
            ],
            role="vision",
            temperature=0.0,
            max_tokens=256,
        )
        return {
            "success": resp.success,
            "backend": "hydra_vision_som",
            "raw": resp.content,
            "error": resp.error,
        }

```

## FILE: nexus_memory/fact_extractor.py
```py
"""
NEXUS AI v4.0 — Defensive Durable Fact Extractor
Merged from OpenUltron (`memory/extractor.py`).

Extracts durable, long-term user facts/preferences from a conversation turn,
accepting only concise JSON arrays and refusing secrets/credentials before
persisting anything to long-term memory.
"""

from __future__ import annotations

import asyncio
import json
import logging
import re
from typing import Any, List, Optional

logger = logging.getLogger("nexus.fact_extractor")

_DEFAULT_SYSTEM_PROMPT = (
    "You extract durable, long-term facts about the user from a single conversation exchange. "
    "A good fact is stable over time and useful in future conversations: preferences, identity, "
    "goals, ongoing projects, constraints, or relationships. Ignore one-off tasks, small talk, "
    "and passwords/secrets.\n\n"
    "Respond with ONLY a JSON array of short fact strings (each under 200 characters). "
    "If nothing worth remembering, respond with []."
)


class FactExtractor:
    """Extract memory-worthy durable facts from a conversation exchange. Never raises."""

    def __init__(
        self,
        llm_client: Any = None,
        *,
        max_facts_per_turn: int = 10,
        max_fact_chars: int = 200,
        system_prompt: Optional[str] = None,
    ) -> None:
        self._llm = llm_client
        self._max_facts_per_turn = max_facts_per_turn
        self._max_fact_chars = max_fact_chars
        self._system_prompt = system_prompt or _DEFAULT_SYSTEM_PROMPT

    def extract(self, user_text: str, assistant_text: str = "") -> List[str]:
        """Synchronously extract durable facts (best-effort, never raises)."""
        user_text = (user_text or "").strip()
        if not user_text:
            return []

        exchange = f"User: {user_text}"
        if assistant_text and assistant_text.strip():
            exchange += f"\nAssistant: {assistant_text.strip()}"

        messages = [
            {"role": "system", "content": self._system_prompt},
            {"role": "user", "content": exchange},
        ]

        try:
            client = self._llm
            if client is None:
                from nexus_brain.llm_router import get_llm_router

                client = get_llm_router()

            if hasattr(client, "generate") and asyncio.iscoroutinefunction(client.generate):
                try:
                    asyncio.get_running_loop()
                    return []  # Caller should use extract_async inside active event loop
                except RuntimeError:
                    resp = asyncio.run(
                        client.generate(messages=messages, role="voice", temperature=0.0, max_tokens=512)
                    )
            elif hasattr(client, "generate"):
                resp = client.generate(messages=messages, temperature=0.0, max_tokens=512)
            else:
                return []

            content = resp.get("content", "") if isinstance(resp, dict) else str(getattr(resp, "content", resp) or "")
            return self._parse(content)
        except Exception:
            logger.debug("Fact extraction skipped", exc_info=True)
            return []

    async def extract_async(self, user_text: str, assistant_text: str = "") -> List[str]:
        """Async version of extract() safe to call from orchestrator background tasks."""
        user_text = (user_text or "").strip()
        if not user_text:
            return []
        norm = re.sub(r"^(?:(?:hey|ok|okay|hi|hello)\s+)?(?:nexus|jarvis|ultron)[\s,!.:;?]*", "", user_text, flags=re.IGNORECASE).strip().lower()
        if norm in ("", "hi", "hello", "hey", "how are you", "how are you?", "what's up", "whats up", "thanks", "thank you", "bye", "goodbye"):
            return []

        exchange = f"User: {user_text}"
        if assistant_text and assistant_text.strip():
            exchange += f"\nAssistant: {assistant_text.strip()}"

        messages = [
            {"role": "system", "content": self._system_prompt},
            {"role": "user", "content": exchange},
        ]
        try:
            client = self._llm
            if client is None:
                from nexus_brain.llm_router import get_llm_router

                client = get_llm_router()
            resp = await client.generate(messages=messages, role="voice", temperature=0.0, max_tokens=512)
            content = resp.get("content", "") if isinstance(resp, dict) else str(getattr(resp, "content", resp) or "")
            return self._parse(content)
        except Exception:
            logger.debug("Async fact extraction skipped", exc_info=True)
            return []

    def _parse(self, content: str) -> List[str]:
        if not content or not content.strip():
            return []
        try:
            raw = json.loads(content.strip())
        except (json.JSONDecodeError, TypeError, ValueError):
            return []
        if not isinstance(raw, list) or any(not isinstance(item, str) for item in raw):
            return []
        facts: List[str] = []
        seen = set()
        for item in raw:
            fact = self._clean_fact(item)
            if not fact:
                continue
            if len(fact) > self._max_fact_chars:
                continue
            if any(
                re.match(
                    r"^\s*(?:the user says|the assistant says|the conversation is)\b",
                    line,
                    re.IGNORECASE,
                )
                for line in fact.splitlines()
            ):
                continue
            low = fact.lower()
            if low in seen:
                continue
            seen.add(low)
            facts.append(fact)
            if len(facts) >= self._max_facts_per_turn:
                break
        return facts

    def _clean_fact(self, item: str) -> str:
        from nexus_tools.security_guard import looks_secret

        fact = str(item).strip().strip("\"'").strip()
        if not fact or fact.lower() in ("[]", "none", "n/a", "null"):
            return ""
        if looks_secret(fact):
            return ""
        return fact

```

## FILE: nexus_overlay/config.py
```py
"""
NEXUS AI v4.0 — Ring Overlay Configuration
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Centralized configuration for the ring overlay process.
All visual parameters, WebSocket settings, and window behavior in one place.
"""

import json
import logging
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Optional
from functools import lru_cache

from nexus_config.settings import get_settings, APP_ROOT

logger = logging.getLogger("nexus.overlay.config")


@dataclass
class OverlayConfig:
    """
    Configuration for the ring overlay.
    
    All visual parameters, WebSocket settings, and window behavior.
    """
    # WebSocket
    ws_host: str = "127.0.0.1"
    ws_port: int = 8765
    ws_path: str = "/nexus/overlay"
    
    # Window
    window_width: int = 360
    window_height: int = 520
    window_x: Optional[int] = None  # None = auto (bottom-right)
    window_y: Optional[int] = None
    always_on_top: bool = False
    auto_summon_on_wake: bool = True
    idle_demote_delay_sec: float = 2.0
    frameless: bool = True
    transparent: bool = True
    resizable: bool = False
    
    # Visual - Rings
    ring_count: int = 3
    ring_base_radius_ratio: float = 0.22
    ring_multipliers: tuple = (1.0, 0.78, 0.58)
    ring_line_widths: tuple = (2.5, 1.5, 1.5)
    ring_dash_patterns: tuple = ([14, 6], [2, 10], [14, 6])
    ring_rotation_speeds: tuple = (1.0, -1.3, 1.6)
    ring_shadow_blur: int = 14
    ring_global_alphas: tuple = (0.85, 0.7, 0.55)
    
    # Visual - Radial Bars
    bar_count: int = 40
    bar_base_radius_ratio: float = 1.15
    bar_min_length: int = 10
    bar_max_length: int = 44
    bar_line_width: int = 2
    bar_shadow_blur: int = 8
    
    # Visual - Core
    core_radius_ratio: float = 0.32
    core_shadow_blur: int = 20
    
    # Visual - Particles
    particle_burst_count: int = 18
    particle_base_speed: float = 0.6
    particle_speed_variance: float = 1.2
    particle_base_life: float = 1.0
    particle_decay_min: float = 0.01
    particle_decay_max: float = 0.025
    particle_size: float = 2.2
    particle_shadow_blur: int = 10
    
    # Visual - Breathing/Idle
    idle_breathe_speed: float = 1100  # ms per cycle
    idle_breathe_amplitude: float = 0.03
    active_breathe_factor: float = 0.08
    
    # Visual - Radar Sweep (thinking state)
    sweep_speed_factor: float = 0.03
    sweep_arc_angle: float = 0.5  # radians
    
    # Visual - Error Jitter
    error_jitter_probability: float = 0.15
    error_jitter_alpha: float = 0.25
    
    # Visual - State debounce
    state_debounce_ms: int = 150
    
    # State colors (matching provided implementation)
    states: dict = field(default_factory=lambda: {
        "idle": {
            "color": "#3fd3ff",
            "accent": "#8be9ff",
            "speed": 1.0,
        },
        "listening": {
            "color": "#3fd3ff", 
            "accent": "#c9f6ff",
            "speed": 1.6,
        },
        "thinking": {
            "color": "#ffab3f",
            "accent": "#ffd9a0",
            "speed": 2.4,
        },
        "speaking": {
            "color": "#3fffb0",
            "accent": "#b0ffdf",
            "speed": 2.0,
        },
        "error": {
            "color": "#ff5252",
            "accent": "#ffb0b0",
            "speed": 3.0,
        },
        "transcribing": {
            "color": "#ffab3f",
            "accent": "#ffd9a0",
            "speed": 2.0,
        },
    })
    
    # Audio
    fft_size: int = 1024
    fft_bins: int = 40  # Number of bins to send to overlay
    sample_rate: int = 16000
    audio_buffer_seconds: float = 0.5
    
    # Performance
    target_fps: int = 60
    max_cpu_percent: float = 15.0
    
    # Persistence
    config_file: Path = field(default_factory=lambda: APP_ROOT / "overlay_config.json")
    
    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        data = asdict(self)
        # Convert Path to string
        data["config_file"] = str(data["config_file"])
        # Convert tuples to lists
        for key in ["ring_multipliers", "ring_line_widths", "ring_dash_patterns", 
                    "ring_rotation_speeds", "ring_global_alphas"]:
            data[key] = list(data[key])
        return data
    
    @classmethod
    def from_dict(cls, data: dict) -> "OverlayConfig":
        """Create config from dictionary."""
        data = dict(data or {})
        # Migrate legacy saved configs that had always_on_top=True before dynamic Z-order existed
        if "auto_summon_on_wake" not in data and data.get("always_on_top") is True:
            data["always_on_top"] = False
        # Convert lists back to tuples
        for key in ["ring_multipliers", "ring_line_widths", "ring_dash_patterns",
                    "ring_rotation_speeds", "ring_global_alphas"]:
            if key in data:
                data[key] = tuple(data[key])
        # Convert config_file back to Path
        if "config_file" in data and isinstance(data["config_file"], str):
            data["config_file"] = Path(data["config_file"])
        valid_fields = cls.__dataclass_fields__.keys()
        filtered = {k: v for k, v in data.items() if k in valid_fields}
        return cls(**filtered)
    
    def save(self) -> None:
        """Save config to file."""
        try:
            self.config_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.config_file, "w") as f:
                json.dump(self.to_dict(), f, indent=2)
        except Exception as e:
            logger.warning("Failed to save overlay config: %s", e)
    
    @classmethod
    def load(cls) -> "OverlayConfig":
        """Load config from file, or create default."""
        config = cls()
        try:
            if config.config_file.exists():
                with open(config.config_file, "r") as f:
                    data = json.load(f)
                config = cls.from_dict(data)
                logger.info("Loaded overlay config from %s", config.config_file)
        except Exception as e:
            logger.warning("Failed to load overlay config, using defaults: %s", e)
        return config


# Merge with settings from .env if available
def _merge_with_settings(config: OverlayConfig) -> OverlayConfig:
    """Merge config with settings from nexus_config.settings."""
    settings = get_settings()
    
    # Override with settings if present
    if hasattr(settings, "OVERLAY_WS_PORT") and settings.OVERLAY_WS_PORT:
        config.ws_port = settings.OVERLAY_WS_PORT
    if hasattr(settings, "OVERLAY_WS_HOST") and settings.OVERLAY_WS_HOST:
        config.ws_host = settings.OVERLAY_WS_HOST
    if hasattr(settings, "OVERLAY_WINDOW_WIDTH") and settings.OVERLAY_WINDOW_WIDTH:
        config.window_width = settings.OVERLAY_WINDOW_WIDTH
    if hasattr(settings, "OVERLAY_WINDOW_HEIGHT") and settings.OVERLAY_WINDOW_HEIGHT:
        config.window_height = settings.OVERLAY_WINDOW_HEIGHT
    
    return config


@lru_cache(maxsize=1)
def get_overlay_config() -> OverlayConfig:
    """
    Get the singleton OverlayConfig instance.
    
    Loads from file, merges with settings, returns cached instance.
    """
    config = OverlayConfig.load()
    config = _merge_with_settings(config)
    return config
```

## FILE: nexus_overlay/core_integration.py
```py
"""
NEXUS AI v4.0 — Ring Overlay Core Integration
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Integrates the ring overlay with NEXUS core components:
- AgentOrchestrator: state transitions (idle -> thinking -> speaking)
- WakeWordDaemon: mic audio tap + listening state + voice input transcription
- AudioCapture: push-to-talk mic capture when wake word is disabled/manual
- TTSEngine: TTS audio tap + speaking state

All integration is non-blocking and follows the existing callback architecture.
"""

import asyncio
import base64
import enum as _enum
import json
import logging
import os
import tempfile
import threading
import time
from typing import Optional, Dict, Any, List
from functools import lru_cache

from nexus_overlay.config import get_overlay_config
from nexus_overlay.websocket_server import get_ws_server
from nexus_overlay.audio_tap import get_audio_tap_manager
from nexus_brain.events import (
    get_event_bus,
    EventType,
    AssistantTextFinal,
    UserMessage,
)

logger = logging.getLogger("nexus.overlay.integration")


class HudStateMachine:
    """Monotonic turn_id state machine for HUD ring transitions."""

    def __init__(self, broadcast_fn):
        self._state = "idle"
        self._turn_id = 0
        self._broadcast = broadcast_fn
        self._lock = asyncio.Lock()

    async def start_turn(self) -> int:
        async with self._lock:
            self._turn_id += 1
            self._state = "listening"
            await self._broadcast({"type": "state", "state": "listening", "turn_id": self._turn_id})
            return self._turn_id

    async def transition(self, state: str, turn_id: int) -> bool:
        async with self._lock:
            if turn_id != self._turn_id:
                return False
            if self._state == state:
                return True
            self._state = state
            await self._broadcast({"type": "state", "state": state, "turn_id": turn_id})
            return True


class OverlayIntegration:
    """
    Central integration point for the ring overlay.

    Wires together:
    - WebSocket server (core <-> overlay)
    - Audio tap manager (mic/TTS -> FFT -> overlay)
    - Orchestrator state transitions
    - Wake word daemon + push-to-talk AudioCapture (mic tap + voice input)
    - TTS engine (speaking state + audio tap)

    All state pushes go through ws_server.send_state()/send_audio() which are
    non-blocking (thread-safe enqueue). The core ReAct loop is never blocked.
    """

    def __init__(self):
        self._config = get_overlay_config()
        self._ws_server = get_ws_server()
        self._audio_tap = get_audio_tap_manager()
        self._orchestrator = None
        self._wake_word_daemon = None
        self._tts_engine = None
        self._current_state = "idle"
        self._state_lock = threading.Lock()
        self._monitor_thread = None
        self._monitor_running = False
        self._main_loop: Optional[asyncio.AbstractEventLoop] = None
        self._chat_history: list = []
        self._thread_id: str = "overlay-main"
        self._ready_event = threading.Event()
        self._bus_subscribed = False
        self._speaking_started_at: float = 0.0
        self._mic_toggling: bool = False
        # Hold-to-speak (global hotkey)
        self._hold_thread: Optional[threading.Thread] = None
        self._hold_running = False
        self._hold_active = False
        self._hold_lock = threading.Lock()
        # Native Gemini Live full-duplex spine (LOCAL/private mode toggles here)
        self._live_session: Optional[Any] = None
        self._live_spec: Optional[Any] = None
        self._private_mode: bool = False
        self._initialized: bool = False
        self._started: bool = False
        self._demote_timer: Optional[threading.Timer] = None
        self._demote_lock = threading.Lock()
        self._hud_sm = HudStateMachine(self._broadcast_hud_state)

    async def _broadcast_hud_state(self, payload: dict) -> None:
        self._ws_server._enqueue(json.dumps(payload))

    def initialize(
        self, orchestrator=None, wake_word_daemon=None, tts_engine=None
    ) -> bool:
        """
        Initialize integration with core components.

        Called after components are created but before they are started.
        """
        if getattr(self, "_initialized", False):
            return True
        self._initialized = True
        self._orchestrator = orchestrator
        self._wake_word_daemon = wake_word_daemon
        self._tts_engine = tts_engine

        if wake_word_daemon:
            self._audio_tap.set_wake_word_daemon(wake_word_daemon)
            self._hook_wake_word_callback()

        if tts_engine:
            self._audio_tap.set_tts_engine(tts_engine)
            self._hook_tts_engine()

        # Wire orchestrator state changes to overlay
        if orchestrator:
            self._hook_orchestrator()
            if hasattr(self, "_ready_event"):
                self._ready_event.set()

        # Wire websocket callbacks (text, mic toggle, voice audio, controls)
        self._ws_server.set_input_callback(self._process_text_input)
        self._ws_server.set_mic_callback(self._handle_mic_toggle)
        self._ws_server.set_voice_input_callback(self._handle_voice_input)
        self._ws_server.set_control_callback(self._handle_control)
        if hasattr(self._ws_server, "set_live_status_provider"):
            self._ws_server.set_live_status_provider(self._current_live_status)

        # main.py initializes twice (early UI boot, then with real components).
        # Never clobber an existing/connecting Live session on the second call.
        if self._live_session is None:
            self._build_live_session()

        # Subscribe to EventBus once to broadcast clean final messages & tool status to overlay
        if not getattr(self, "_bus_subscribed", False):
            try:
                bus = get_event_bus()
                bus.subscribe(EventType.ASSISTANT_TEXT_DELTA, self._on_assistant_delta)
                bus.subscribe(EventType.ASSISTANT_TEXT_FINAL, self._on_assistant_final)
                bus.subscribe(EventType.UI_STATE_CHANGE, self._on_ui_state_change)
                bus.subscribe(EventType.USER_MESSAGE, self._on_user_message)
                bus.subscribe(EventType.TOOL_CALL, self._on_tool_call)
                bus.subscribe(EventType.TOOL_RESULT, self._on_tool_result)
                self._bus_subscribed = True
            except Exception as e:
                logger.debug("EventBus subscription failed: %s", e)

        logger.info("Overlay integration initialized")
        return True

    def _push_live_status(self, payload: Dict[str, Any]) -> None:
        ws = self._ws_server
        if hasattr(ws, "send_live_status"):
            ws.send_live_status(payload)
        elif hasattr(ws, "_enqueue"):
            ws._enqueue(json.dumps(payload))

    def _push_vision_status(self, enabled: bool) -> None:
        ws = self._ws_server
        if hasattr(ws, "send_vision_status"):
            ws.send_vision_status(enabled)
        elif hasattr(ws, "_enqueue"):
            ws._enqueue(json.dumps({"type": "vision_status", "enabled": bool(enabled)}))

    def _build_live_session(self) -> Optional[Any]:
        """Construct the Gemini Live spine from [live] config (no network yet)."""
        try:
            from nexus_brain.live_session import (
                GeminiLiveSession,
                LiveRuntimeConfig,
                LiveSessionCallbacks,
            )
            from nexus_config.runtime_spec import load_runtime_spec

            spec = load_runtime_spec().live
            if not bool(getattr(spec, "enabled", True)):
                return None
            cfg = LiveRuntimeConfig.from_spec(spec)
            self._live_spec = spec

            def on_state(state: str) -> None:
                self.set_state(state)

            def on_user_transcript(text: str) -> None:
                self._ws_server.send_message("user", text, source="voice")

            def on_subtitle_delta(text: str, reset: bool) -> None:
                self._ws_server.send_subtitle_delta(text, reset=bool(reset))

            def on_tool_event(tool: str, status: str, duration_ms) -> None:
                self._ws_server.send_tool_event(tool, status, duration_ms)

            def on_audio_output(pcm: bytes) -> None:
                self._audio_tap.push_tts_data(pcm)

            def on_error(message: str) -> None:
                text = (
                    message
                    if message.startswith("Gemini Live quota exceeded")
                    else f"Gemini Live: {message}"
                )
                self._ws_server.send_message("system", text)

            self._live_session = GeminiLiveSession(
                cfg,
                callbacks=LiveSessionCallbacks(
                    on_state=on_state,
                    on_user_transcript=on_user_transcript,
                    on_subtitle_delta=on_subtitle_delta,
                    on_tool_event=on_tool_event,
                    on_status=self._push_live_status,
                    on_vision_status=self._push_vision_status,
                    on_audio_output=on_audio_output,
                    on_mic_frame=self._audio_tap.push_mic_frame,
                    on_error=on_error,
                ),
            )
            try:
                from nexus_tools.screen_probe import set_active_live_session
                set_active_live_session(self._live_session)
            except Exception:
                pass
            return self._live_session
        except Exception as exc:
            logger.debug("Gemini Live spine unavailable: %s", exc)
            return None

    def _current_live_status(self) -> Optional[Dict[str, Any]]:
        """Latest Live status, used to re-sync a (re)connecting HUD immediately."""
        live = getattr(self, "_live_session", None)
        if live is not None:
            try:
                return live._status()
            except Exception:
                pass
        return {
            "type": "live_status",
            "enabled": False,
            "connected": False,
            "private_mode": bool(self._private_mode),
            "model": "",
            "vision_enabled": False,
            "vision_watch": False,
            "active": False,
        }

    def _live_enabled(self) -> bool:
        """Whether the native Live spine is configured for voice turns."""
        live = getattr(self, "_live_session", None)
        if live is None:
            return False
        spec = getattr(self, "_live_spec", None)
        return bool(getattr(spec, "enabled", True))

    async def _ensure_live_for_voice(self) -> bool:
        """
        Transparently reconnect a Live socket dropped by the 120s idle timeout.

        Returns True only when Live is actually usable; the caller then falls
        back to Groq/local with a visible status note when this is False.
        """
        live = getattr(self, "_live_session", None)
        if live is None or self._private_mode or live.private_mode or not self._live_enabled():
            return False
        if live.connected:
            return True
        try:
            ok = await asyncio.wait_for(live.start(), timeout=10.0)
        except Exception as exc:
            logger.debug("Live transparent reconnect failed: %s", exc)
            ok = False
        if ok and live.connected:
            self._hook_live_barge_in()
            return True
        if not bool(getattr(live, "quota_cooldown_active", False)):
            self._ws_server.send_message("system", "Live offline — using fallback")
        return False

    def _barge_in_is_speaking(self) -> bool:
        """Only enable passive mic VAD interruption for local TTS."""
        live = getattr(self, "_live_session", None)
        if live is not None and live.connected:
            return False
        return bool(self._tts_engine and self._tts_engine.is_speaking())

    @staticmethod
    def _filter_fallback_transcript(transcript: str) -> str:
        cleaned = (transcript or "").strip()
        if not cleaned:
            return ""
        try:
            from nexus_audio.wake_word import is_whisper_hallucination

            return "" if is_whisper_hallucination(cleaned) else cleaned
        except Exception as exc:
            logger.warning("Fallback transcript validation failed: %s", exc)
            return ""

    def _dispatch_barge_in(self) -> None:
        """Ignore passive VAD during Live; Live barge-in is always explicit."""
        live = getattr(self, "_live_session", None)
        if live is not None and live.connected:
            return
        self._on_vad_barge_in()

    def _register_barge_in_handler(self) -> None:
        """Register the one barge-in handler; never overwrite it later."""
        try:
            from nexus_audio.capture import get_audio_capture

            get_audio_capture().set_barge_in_handler(
                on_barge_in=self._dispatch_barge_in,
                is_speaking_fn=self._barge_in_is_speaking,
            )
        except Exception as exc:
            logger.debug("Unified barge-in registration skipped: %s", exc)

    def _hook_live_barge_in(self) -> None:
        """Register the VAD dispatcher; it suppresses passive interruption in Live."""
        self._register_barge_in_handler()

    def start(self) -> bool:
        """Start all overlay services."""
        if getattr(self, "_started", False):
            return True
        self._started = True
        success = True

        if not self._ws_server.start():
            logger.warning("Failed to start WebSocket server")
            success = False

        if not self._audio_tap.start():
            logger.warning("Failed to start audio tap manager")
            success = False

        # Lazily hook mic capture now that the daemon thread may have started
        if self._wake_word_daemon:
            self._audio_tap.set_wake_word_daemon(self._wake_word_daemon)
            self._hook_mic_capture()

        self._monitor_running = True
        self._monitor_thread = threading.Thread(
            target=self._monitor_loop,
            daemon=True,
            name="nexus-overlay-monitor",
        )
        self._monitor_thread.start()

        self._start_hold_to_talk_hotkey()

        if self._live_session is not None and not self._private_mode:
            self._run_coro_threadsafe(self._live_session.start())
            self._hook_live_barge_in()

        self.set_state("idle")
        logger.info("Overlay integration started")
        try:
            from nexus_brain.task_kernel import set_task_kernel_broadcast_enabled
            set_task_kernel_broadcast_enabled(True)
        except Exception:
            pass
        return success

    def stop(self) -> None:
        """Stop all overlay services."""
        try:
            from nexus_brain.task_kernel import set_task_kernel_broadcast_enabled
            set_task_kernel_broadcast_enabled(False)
        except Exception:
            pass
        self._monitor_running = False
        self._hold_running = False
        if self._monitor_thread and self._monitor_thread.is_alive():
            self._monitor_thread.join(timeout=2.0)
        if self._hold_thread and self._hold_thread.is_alive():
            self._hold_thread.join(timeout=1.0)
        if self._live_session is not None:
            self._run_coro_threadsafe(self._live_session.stop())
        try:
            from nexus_tools.screen_probe import set_active_live_session
            set_active_live_session(None)
        except Exception:
            pass
        self._audio_tap.stop()
        self._ws_server.stop()
        logger.info("Overlay integration stopped")

    def cancel_demote(self) -> None:
        """Cancel any pending idle demote timer."""
        lock = getattr(self, "_demote_lock", None)
        if lock is None:
            lock = threading.Lock()
            self._demote_lock = lock
        with lock:
            timer = getattr(self, "_demote_timer", None)
            if timer is not None:
                try:
                    timer.cancel()
                except Exception:
                    pass
                self._demote_timer = None

    def summon_overlay(self) -> None:
        """Cancel pending demote and summon the overlay window without stealing focus."""
        self.cancel_demote()
        cfg = getattr(self, "_config", None)
        if cfg is not None and not getattr(cfg, "auto_summon_on_wake", True):
            return
        ws = getattr(self, "_ws_server", None)
        if ws is not None and hasattr(ws, "send_summon_command"):
            ws.send_summon_command()

    def demote_overlay(self) -> None:
        """Drop the overlay window behind active apps unless always_on_top is locked True."""
        cfg = getattr(self, "_config", None)
        if cfg is not None and getattr(cfg, "always_on_top", False):
            return
        ws = getattr(self, "_ws_server", None)
        if ws is not None and hasattr(ws, "send_demote_command"):
            ws.send_demote_command()

    def schedule_demote(self) -> None:
        """Schedule idle overlay demotion after the configured grace delay."""
        self.cancel_demote()
        cfg = getattr(self, "_config", None)
        if cfg is not None and getattr(cfg, "always_on_top", False):
            return
        delay = float(getattr(cfg, "idle_demote_delay_sec", 2.0) or 2.0) if cfg is not None else 2.0
        lock = getattr(self, "_demote_lock", None)
        if lock is None:
            lock = threading.Lock()
            self._demote_lock = lock
        with lock:
            timer = threading.Timer(max(0.0, delay), self.demote_overlay)
            timer.daemon = True
            self._demote_timer = timer
            timer.start()

    def set_state(self, state: str) -> None:
        """Set overlay state (thread-safe). Delegated to ws_server.send_state."""
        with self._state_lock:
            if state == self._current_state:
                return
            self._current_state = state
        if state in ("listening", "thinking", "processing", "speaking"):
            self.summon_overlay()
        elif state == "idle":
            self.schedule_demote()
        if self._wake_word_daemon:
            setter = getattr(self._wake_word_daemon, "set_nexus_state", None)
            if callable(setter):
                setter(state)
        self._ws_server.send_state(state)
        logger.debug("Overlay state: %s", state)

    def _run_coro_threadsafe(self, coro) -> None:
        """Schedule an async coroutine on the WS server loop or a daemon thread."""
        loop = getattr(self._ws_server, "_loop", None) or self._main_loop
        if loop is not None and loop.is_running():
            asyncio.run_coroutine_threadsafe(coro, loop)
            return

        def _runner():
            try:
                asyncio.run(coro)
            except Exception as e:
                logger.debug("Background coro runner error: %s", e)

        threading.Thread(target=_runner, daemon=True, name="nexus-overlay-async").start()

    def _hook_orchestrator(self) -> None:
        """Hook into orchestrator to send state updates to overlay."""
        if not self._orchestrator:
            return

        original_run = self._orchestrator.run

        async def wrapped_run(
            user_input: str,
            session_context: Optional[Dict[str, Any]] = None,
            input_type: str = "text",
        ):
            self.set_state("thinking")
            try:
                result = await original_run(
                    user_input, session_context=session_context, input_type=input_type
                )
                if self._tts_engine and self._tts_engine.is_speaking():
                    self.set_state("speaking")
                else:
                    self.set_state("idle")
                return result
            except Exception as e:
                logger.error("Orchestrator run error: %s", e)
                self.set_state("error")
                raise

        self._orchestrator.run = wrapped_run
        logger.debug("Orchestrator hooked for overlay state updates")

    def _hook_wake_word_callback(self) -> None:
        """Hook the wake-word daemon event callback to overlay state transitions."""
        if not self._wake_word_daemon:
            return

        original_callback = self._wake_word_daemon._callback

        def combined_callback(event):
            from nexus_audio.wake_word import WakeWordState

            if event.type == "wake":
                self.summon_overlay()
                self.set_state("listening")
            elif event.type == "transcription":
                text = getattr(event, "text", "").strip()
                if text:
                    logger.info("Wake word transcription: %s", text[:80])
                    self._run_coro_threadsafe(
                        self._process_text_input(text, input_type="voice")
                    )
            elif event.type == "state_change":
                if event.state == WakeWordState.IDLE:
                    if not (self._tts_engine and self._tts_engine.is_speaking()):
                        self.set_state("idle")
                elif event.state == WakeWordState.WAKE_DETECTED:
                    self.set_state("listening")
                elif event.state == WakeWordState.TRANSCRIBING:
                    self.set_state("thinking")
                elif event.state == WakeWordState.ERROR:
                    self.set_state("error")

            if original_callback:
                try:
                    original_callback(event)
                except Exception as e:
                    logger.debug("Original wake word callback error: %s", e)

        self._wake_word_daemon.set_callback(combined_callback)
        logger.debug("Wake word callback hooked for overlay state updates")

    def _hook_mic_capture(self) -> None:
        """Hook the wake-word daemon's microphone recorder to push audio frames."""
        if not self._wake_word_daemon:
            return

        daemon = self._wake_word_daemon
        recorder = None
        for _ in range(30):
            recorder = getattr(daemon, "_recorder", None)
            if recorder is not None:
                break
            time.sleep(0.1)

        if recorder is None or not hasattr(recorder, "read"):
            logger.debug("Overlay: wake-word recorder not active, skipping PvRecorder tap")
            return

        original_read = recorder.read

        def tapped_read():
            try:
                frame = original_read()
                if frame:
                    self._audio_tap.push_mic_frame(frame)
                return frame
            except Exception as e:
                logger.debug("Overlay: mic frame tap error: %s", e)
                try:
                    return original_read()
                except Exception:
                    return None

        recorder.read = tapped_read
        logger.debug("Overlay: mic capture hooked (recorder.read wrapped)")

    def _hook_tts_engine(self) -> None:
        """Register TTS callbacks and wrap say() for speaking state."""
        if not self._tts_engine:
            return
        try:
            from nexus_audio.tts_engine import (
                set_tts_audio_tap_callback,
                set_tts_failure_callback,
            )

            set_tts_audio_tap_callback(self._tts_frame_pushed)
            set_tts_failure_callback(self._on_tts_failure)
        except Exception as e:
            logger.warning("Failed to register TTS callbacks: %s", e)

        original_say = getattr(self._tts_engine, "say", None)
        if callable(original_say) and not getattr(self._tts_engine, "_nexus_overlay_hooked", False):
            async def wrapped_say(*args, **kwargs):
                ok = await original_say(*args, **kwargs)
                if ok:
                    self._speaking_started_at = time.monotonic()
                    self.set_state("speaking")
                return ok

            self._tts_engine.say = wrapped_say

            original_begin = getattr(self._tts_engine, "begin_sentence_stream", None)
            if callable(original_begin):
                def wrapped_begin(*args, **kwargs):
                    gen_id = original_begin(*args, **kwargs)
                    if gen_id:
                        self._speaking_started_at = time.monotonic()
                    return gen_id

                self._tts_engine.begin_sentence_stream = wrapped_begin

            original_enqueue = getattr(self._tts_engine, "enqueue_sentence", None)
            if callable(original_enqueue):
                def wrapped_enqueue(*args, **kwargs):
                    ok = original_enqueue(*args, **kwargs)
                    if ok:
                        self._speaking_started_at = time.monotonic()
                        self.set_state("speaking")
                    return ok

                self._tts_engine.enqueue_sentence = wrapped_enqueue

            try:
                self._tts_engine._nexus_overlay_hooked = True
            except Exception:
                pass

        # Register ONE dispatcher that prefers Live playback and falls back to
        # local TTS. This must not clobber the Live barge-in hook on the second
        # initialize() call from main.py.
        self._register_barge_in_handler()

    def _on_tts_failure(self, message: str) -> None:
        """Show a clear subtitle warning when every audio backend fails."""
        text = f"Voice output unavailable: {message}"
        logger.warning("TTS audio failure reported to HUD: %s", message)
        try:
            self._ws_server.send_message("system", text)
        except Exception as e:
            logger.warning("Could not broadcast TTS warning: %s", e)

    def _on_vad_barge_in(self) -> None:
        """Immediately cancel TTS and transition HUD straight to listening on speech."""
        # Our own speakers feed the mic; ignore echo right after playback starts.
        if time.monotonic() - self._speaking_started_at < 0.5:
            logger.debug("Barge-in ignored (playback just started)")
            return
        if self._tts_engine:
            barge_fn = getattr(self._tts_engine, "barge_in", None)
            if callable(barge_fn):
                barge_fn()
            else:
                stop_sync = getattr(self._tts_engine, "_stop_current", None)
                if callable(stop_sync):
                    stop_sync()
        self.set_state("listening")

    def _tts_frame_pushed(self, pcm_data: bytes) -> None:
        """Called back by the TTS engine each time an utterance's PCM is ready."""
        if pcm_data:
            self._audio_tap.push_tts_data(pcm_data)

    def _monitor_loop(self) -> None:
        """
        Keep-alive monitor for Live PCM and local TTS playback completion.
        Re-broadcasts current state every ~5s for reconnecting overlays.
        """
        ticks = 0
        while self._monitor_running:
            try:
                with self._state_lock:
                    cur = self._current_state
                if cur == "speaking":
                    live = getattr(self, "_live_session", None)
                    live_playing = bool(live and live.is_playing())
                    tts_playing = bool(
                        self._tts_engine and self._tts_engine.is_speaking()
                    )
                    if not live_playing and not tts_playing:
                        self.set_state("idle")
                if ticks % 10 == 0:
                    self._ws_server.send_state(self._current_state)
            except Exception as e:
                logger.debug("Monitor state push error: %s", e)
            ticks += 1
            time.sleep(0.5)

    async def _handle_control(self, action: str) -> Any:
        """Handle overlay control actions (stop TTS, replay TTS, models, Live)."""
        live = getattr(self, "_live_session", None)

        if action == "stop_speaking":
            # Barge-in from the HUD must halt Live playback immediately.
            if live is not None and live.connected:
                live.flush_playback()
                self.set_state("idle")
                return None
            if self._tts_engine:
                try:
                    await self._tts_engine.stop()
                except Exception:
                    pass
            self.set_state("idle")
            return None

        if action.startswith("speak_text:"):
            text = action[len("speak_text:"):].strip()
            if text and self._tts_engine:
                try:
                    ok = await self._tts_engine.say(text)
                    if ok is False:
                        logger.warning("TTS replay did not speak (no audio backend)")
                except Exception as e:
                    logger.warning("TTS replay failed: %s", e)
            return None

        if action == "get_models":
            def _load_models() -> Dict[str, Any]:
                models = []
                try:
                    import json as _json
                    import urllib.request
                    from nexus_config.settings import get_settings
                    from nexus_brain.complexity import is_embed_only_model

                    settings = get_settings()
                    try:
                        with urllib.request.urlopen(
                            f"{settings.OLLAMA_BASE_URL}/api/tags", timeout=1.5
                        ) as response:
                            data = _json.loads(response.read().decode("utf-8"))
                            for model in data.get("models", []):
                                name = model.get("name")
                                if name and not is_embed_only_model(name):
                                    models.append({"id": name, "provider": "ollama"})
                    except Exception:
                        pass
                    for fallback, provider in (
                        (getattr(settings, "GROQ_MODEL", ""), "groq"),
                        (settings.OLLAMA_MODEL, "configured"),
                        (settings.OLLAMA_INTENT_MODEL, "configured"),
                        (settings.PLANNER_MODEL, "configured"),
                    ):
                        if (
                            fallback
                            and not is_embed_only_model(fallback)
                            and not any(model["id"] == fallback for model in models)
                        ):
                            models.append({"id": fallback, "provider": provider})
                    current = (
                        getattr(settings, "GROQ_MODEL", "")
                        if getattr(settings, "GROQ_API_KEY", "")
                        else settings.OLLAMA_MODEL
                    )
                    return {"type": "models", "models": models, "current": current}
                except Exception:
                    return {"type": "models", "models": [], "current": ""}

            return await asyncio.to_thread(_load_models)

        if action.startswith("set_model:"):
            model = action[len("set_model:"):].strip()
            if model:
                try:
                    import os
                    os.environ["OLLAMA_MODEL"] = model
                    if self._orchestrator and getattr(self._orchestrator, "_llm_router", None):
                        router = self._orchestrator._llm_router
                        if hasattr(router, "_settings"):
                            router._settings.OLLAMA_MODEL = model
                    self._ws_server.send_message("system", f"Active local model set to: {model}")
                    return {"type": "model_changed", "model": model}
                except Exception as e:
                    logger.debug("Model switch failed: %s", e)
            return None

        if action == "get_actions":
            def _load_actions() -> Dict[str, Any]:
                try:
                    from nexus_tools.security_guard import recent_actions
                    return {"type": "actions_log", "actions": recent_actions(limit=30)}
                except Exception:
                    return {"type": "actions_log", "actions": []}

            return await asyncio.to_thread(_load_actions)

        if action == "get_app_usage":
            def _load_app_usage() -> Dict[str, Any]:
                try:
                    from nexus_brain.app_tracker import get_app_tracker
                    return {"type": "app_usage", "summary": get_app_tracker().summary(days=1)}
                except Exception:
                    return {"type": "app_usage", "summary": []}

            return await asyncio.to_thread(_load_app_usage)

        if action == "get_approvals":
            def _load_approvals() -> Dict[str, Any]:
                try:
                    from dataclasses import asdict
                    from nexus_brain.approval_store import get_approval_store

                    pending = [asdict(item) for item in get_approval_store().list_pending()]
                    return {"type": "approval_requests", "actions": pending}
                except Exception:
                    return {"type": "approval_requests", "actions": []}

            return await asyncio.to_thread(_load_approvals)

        if action.startswith("approval_decision:"):
            raw_json = action[len("approval_decision:") :].strip()
            def _record_approval() -> Dict[str, Any]:
                try:
                    from dataclasses import asdict
                    from nexus_brain.approval_store import get_approval_store

                    data = json.loads(raw_json) if raw_json else {}
                    action_id = str(data.get("action_id") or "").strip()
                    decision = str(data.get("decision") or "").strip().lower()
                    edited_payload = data.get("payload")
                    store = get_approval_store()
                    if isinstance(edited_payload, dict) and action_id:
                        store.update_payload(action_id, edited_payload)

                    if decision in ("approve", "approved", "yes", "always_allow", "always_approve"):
                        approved = True
                        remember = decision in ("always_allow", "always_approve")
                    elif decision in ("deny", "denied", "no", "reject"):
                        approved = False
                        remember = False
                    else:
                        return {"type": "error", "message": f"Invalid approval decision: {decision}"}

                    updated = store.record_decision(action_id, approved, remember=remember)
                    pending = [asdict(item) for item in store.list_pending()]
                    return {
                        "type": "approval_updated",
                        "action_id": action_id,
                        "decision": decision,
                        "action": asdict(updated) if updated else None,
                        "pending": pending,
                    }
                except Exception as exc:
                    logger.warning("approval_decision failed: %s", exc)
                    return {"type": "error", "message": str(exc)}

            return await asyncio.to_thread(_record_approval)

        if action == "get_knowledge_graph":
            def _load_knowledge_graph() -> Dict[str, Any]:
                entities = []
                relations = []
                due_items = []
                try:
                    from nexus_memory.knowledge_graph import get_knowledge_graph

                    snapshot = get_knowledge_graph().snapshot(limit=40)
                    entities = snapshot.get("entities", [])
                    relations = snapshot.get("relations", [])
                except Exception:
                    pass
                try:
                    from nexus_brain.chief_of_staff import get_chief_of_staff

                    due = get_chief_of_staff().get_due(days_ahead=14)
                    if isinstance(due, dict):
                        due_items = (
                            list(due.get("overdue", []))
                            + list(due.get("today", []))
                            + list(due.get("upcoming", []))
                        ) or list(due.get("items", []))
                except Exception:
                    pass
                return {
                    "type": "knowledge_graph",
                    "entities": entities,
                    "relations": relations,
                    "due_items": due_items,
                }

            return await asyncio.to_thread(_load_knowledge_graph)

        # ── Native Live / LOCAL private mode / EYE screen vision ─────────────
        if action == "get_live_status":
            status = self._current_live_status()
            self._push_live_status(status)
            return status

        if action.startswith("toggle_hands_free"):
            raw = action.split(":", 1)[1].strip().lower() if ":" in action else ""
            enabled = raw in ("1", "true", "yes", "on")
            if self._wake_word_daemon:
                if enabled:
                    resume = getattr(self._wake_word_daemon, "resume", None)
                    if callable(resume):
                        resume()
                else:
                    pause = getattr(self._wake_word_daemon, "pause", None)
                    if callable(pause):
                        pause()
            self._ws_server._enqueue(json.dumps({"type": "hands_free_status", "enabled": enabled}))
            return {"type": "hands_free_status", "enabled": enabled}

        if action == "enroll_voiceprint":
            try:
                import threading
                from nexus_audio.capture import get_audio_capture
                capture = get_audio_capture()
                if not hasattr(capture, "capture_once"):
                    return {"type": "voiceprint_status", "success": False, "error": "Audio capture unavailable"}
                captured_chunks: list[bytes] = []
                done = threading.Event()

                def _on_audio(chunk: bytes) -> None:
                    captured_chunks.append(chunk)
                    done.set()

                capture.capture_once(callback=_on_audio)
                done.wait(timeout=2.5)
                pcm = b"".join(captured_chunks)
                return {"type": "voiceprint_status", "success": bool(pcm)}
            except Exception as exc:
                return {"type": "voiceprint_status", "success": False, "error": str(exc)}

        if action in ("toggle_private_mode", "set_private_mode") or action.startswith(
            "set_private_mode:"
        ):
            if live is None:
                status = {
                    "type": "live_status",
                    "enabled": False,
                    "connected": False,
                    "private_mode": True,
                    "model": "",
                    "vision_enabled": False,
                    "vision_watch": False,
                    "active": False,
                }
                self._private_mode = True
                self._push_live_status(status)
                return status
            raw = action.split(":", 1)[1].strip().lower() if ":" in action else ""
            enabled = (
                (raw in ("1", "true", "yes", "on"))
                if raw
                else (not bool(live.private_mode) if action == "toggle_private_mode" else True)
            )
            status = await live.set_private_mode(enabled)
            self._private_mode = bool(status.get("private_mode", enabled))
            self._push_live_status(status)
            self._push_vision_status(False)
            return status

        if action == "toggle_live":
            if live is None:
                return {"type": "live_status", "enabled": False, "connected": False}
            if live.private_mode:
                status = await live.set_private_mode(False)
            elif live.connected:
                await live.stop()
                status = live._status()
            else:
                await live.start()
                status = live._status()
            self._private_mode = bool(status.get("private_mode", False))
            self._push_live_status(status)
            return status

        if action == "screen_vision" or action.startswith("screen_vision:"):
            mode = action.split(":", 1)[1].strip().lower() if ":" in action else "single"
            if live is None or live.private_mode:
                self._push_vision_status(False)
                return {"type": "vision_status", "enabled": False, "reason": "private_mode"}
            if mode == "toggle":
                enabled = await live.set_vision_watch(not bool(getattr(live, "_vision_watch", False)))
            elif mode == "watch":
                enabled = await live.set_vision_watch(True)
            else:
                enabled = await live.send_screen_frame(watch=False)
            self._push_vision_status(bool(enabled))
            return {"type": "vision_status", "enabled": bool(enabled)}

        if action.startswith("toggle_stealth") or action.startswith("set_stealth"):
            raw_flag = action.split(":", 1)[1].strip().lower() if ":" in action else "true"
            enabled = raw_flag in ("1", "true", "yes", "on")
            applied = False
            try:
                from nexus_ui.webview_app import set_stealth_mode

                applied = bool(set_stealth_mode(enabled))
            except Exception:
                applied = False
            broadcast = False
            ws = getattr(self, "_ws_server", None)
            if ws is not None and hasattr(ws, "send_stealth_command"):
                try:
                    broadcast = bool(ws.send_stealth_command(enabled))
                except Exception:
                    broadcast = False
            return {
                "type": "stealth_status",
                "enabled": enabled,
                "applied": applied,
                "broadcast": broadcast,
            }

        if action == "get_routines":
            try:
                from nexus_memory.memory_store import get_memory_store
                rows = get_memory_store().list_routines()
            except Exception:
                rows = []
            ws = getattr(self, "_ws_server", None)
            if ws is not None and hasattr(ws, "send_routines_snapshot"):
                ws.send_routines_snapshot(rows)
            return {"type": "routines_snapshot", "routines": rows}

        if action.startswith("run_routine:"):
            raw_payload = action[len("run_routine:") :].strip()
            routine_params: dict = {}
            if raw_payload.startswith("{"):
                parsed = json.loads(raw_payload)
                rname = parsed.get("name", "")
                routine_params = parsed.get("params") or {}
            else:
                rname = raw_payload
            try:
                from nexus_brain.routine_compiler import RoutineRunner
                res = await RoutineRunner().run_routine(rname, **routine_params)
            except Exception as exc:
                res = {"success": False, "error": str(exc)}
            return {"type": "routine_result", "name": rname, **res}

        if action == "get_clocks":
            try:
                from nexus_brain.six_clocks import get_six_clocks
                sc = get_six_clocks()
                summary = sc.summarize(limit=100)
                recent = sc.get_recent(limit=5)
            except Exception:
                summary, recent = {"count": 0, "zero_llm_ratio": 0.0, "verified_ratio": 0.0, "clocks": {}}, []
            ws = getattr(self, "_ws_server", None)
            if ws is not None and hasattr(ws, "send_clocks_snapshot"):
                ws.send_clocks_snapshot(summary, recent)
            return {"type": "clocks_snapshot", "summary": summary, "recent": recent}

        if action.startswith("canvas_user_input:"):
            raw_json = action[len("canvas_user_input:") :].strip()
            try:
                parsed = json.loads(raw_json) if raw_json else {}
            except Exception:
                parsed = {}
            if live is not None and live.connected and hasattr(live, "send_text_turn"):
                try:
                    await live.send_text_turn(f"[Canvas User Input] {json.dumps(parsed)}")
                except Exception:
                    pass
            return {"type": "canvas_user_input_ack", "received": parsed}

        if action.startswith("stealth_result:"):
            raw_json = action[len("stealth_result:") :].strip()
            try:
                parsed = json.loads(raw_json) if raw_json else {}
            except Exception:
                parsed = {}
            supported = bool(parsed.get("supported", False))
            enabled = bool(parsed.get("enabled", False))
            reason = parsed.get("reason")
            self._stealth_status = {"supported": supported, "enabled": enabled, "reason": reason}
            return {
                "type": "stealth_status",
                "supported": supported,
                "enabled": enabled,
                "applied": bool(supported and enabled) if enabled else bool(supported),
                "reason": reason,
            }

    async def _handle_mic_toggle(self, action: str) -> None:
        """Handle mic toggle/start/stop from overlay UI."""
        if getattr(self, "_mic_toggling", False):
            return
        self._mic_toggling = True
        try:
            await self._handle_mic_toggle_inner(action)
        finally:
            self._mic_toggling = False

    def _start_hold_to_talk_hotkey(self) -> None:
        """Start a lightweight global hold-to-talk hotkey (Windows GetAsyncKeyState polling)."""
        if os.name != "nt":
            return
        try:
            from nexus_config.runtime_spec import load_runtime_spec
            spec = load_runtime_spec()
            enabled = bool(getattr(spec.tools_and_memory.audio, "hold_to_talk_enabled", True))
            hotkey = str(getattr(spec.tools_and_memory.audio, "hold_to_talk_hotkey", "right_alt") or "right_alt")
        except Exception:
            enabled, hotkey = True, "right_alt"
        if not enabled:
            logger.info("Hold-to-talk hotkey disabled by config")
            return
        if self._hold_thread and self._hold_thread.is_alive():
            return
        self._hold_running = True
        self._hold_thread = threading.Thread(
            target=self._hold_to_talk_loop,
            args=(hotkey,),
            daemon=True,
            name="nexus-hold-to-talk",
        )
        self._hold_thread.start()
        logger.info("Hold-to-talk hotkey enabled: %s", hotkey)

    @staticmethod
    def _hold_hotkey_vk(hotkey: str) -> tuple[int, int | None]:
        """Map config hotkey name to (primary_vk, modifier_vk_or_None)."""
        hk = (hotkey or "").strip().lower().replace("-", "+").replace(" ", "+")
        mapping = {
            "right_alt": (0xA5, None),  # VK_RMENU
            "alt_gr": (0xA5, None),
            "left_alt": (0xA4, None),
            "right_ctrl": (0xA3, None),
            "left_ctrl": (0xA2, None),
            "ctrl+space": (0x20, 0x11),  # VK_SPACE + VK_CONTROL
            "control+space": (0x20, 0x11),
            "right_shift": (0xA1, None),
        }
        return mapping.get(hk, (0xA5, None))  # default Right Alt

    @staticmethod
    def _is_vk_down(vk: int) -> bool:
        try:
            import ctypes
            return bool(ctypes.windll.user32.GetAsyncKeyState(int(vk)) & 0x8000)
        except Exception:
            return False

    def _hold_to_talk_loop(self, hotkey: str) -> None:
        """Poll global key state; on press start capture, on release finalize immediately."""
        primary_vk, mod_vk = self._hold_hotkey_vk(hotkey)
        was_down = False
        # Debounce / startup settle
        time.sleep(0.5)
        while self._hold_running:
            try:
                down = self._is_vk_down(primary_vk) and (self._is_vk_down(mod_vk) if mod_vk else True)
                if down and not was_down:
                    # Key down -> start hold capture
                    self._run_coro_threadsafe(self._handle_hold_to_talk("down"))
                elif (not down) and was_down:
                    # Key up -> finalize immediately (no silence wait)
                    self._run_coro_threadsafe(self._handle_hold_to_talk("up"))
                was_down = down
            except Exception as e:
                logger.debug("Hold-to-talk loop error: %s", e)
            time.sleep(0.03)

    async def _handle_hold_to_talk(self, phase: str) -> None:
        """Start/stop hold-to-talk capture (global hotkey)."""
        if phase == "down":
            self.on_user_turn_start()
        try:
            from nexus_audio.capture import get_audio_capture
            capture = get_audio_capture()
        except Exception as e:
            logger.debug("Hold-to-talk capture unavailable: %s", e)
            return

        live = getattr(self, "_live_session", None)
        if live is not None and not live.private_mode and self._live_enabled():
            # Transparently reconnect a socket dropped by idle timeout; only
            # fall through to Groq/local when the reconnect really fails.
            use_live = live.connected
            if not use_live and phase == "down":
                use_live = await self._ensure_live_for_voice()
            if not use_live or not live.connected:
                # _ensure_live_for_voice() already emitted the visible
                # "Live offline — using fallback" note; just use local STT.
                pass
            else:
                # Full-duplex path: signal activity to Gemini instead of
                # running a second local STT capture. The audio pump streams
                # mic PCM only inside this activity window.
                if phase == "down":
                    with self._hold_lock:
                        if self._hold_active:
                            return
                        self._hold_active = True

                    self.summon_overlay()
                    if self._wake_word_daemon:
                        pause_fn = getattr(self._wake_word_daemon, "pause", None)
                        if callable(pause_fn):
                            try:
                                pause_fn()
                            except Exception:
                                pass
                elif phase == "up":
                    with self._hold_lock:
                        if not self._hold_active:
                            return
                await live.hold_activity(phase)
                if phase == "up":
                    if self._wake_word_daemon:
                        resume_fn = getattr(self._wake_word_daemon, "resume", None)
                        if callable(resume_fn):
                            try:
                                resume_fn()
                            except Exception:
                                pass
                    with self._hold_lock:
                        self._hold_active = False
                return

        if phase == "down":
            with self._hold_lock:
                if self._hold_active or capture.is_capturing() or getattr(self, "_mic_toggling", False):
                    return
                self._hold_active = True

            self.summon_overlay()

            # Barge-in: stop speaking when user presses hold key
            if self._tts_engine and self._tts_engine.is_speaking():
                try:
                    await self._tts_engine.stop()
                except Exception:
                    pass

            def _pause_wake_word() -> None:
                if self._wake_word_daemon:
                    pause_fn = getattr(self._wake_word_daemon, "pause", None)
                    if callable(pause_fn):
                        try:
                            pause_fn()
                        except Exception:
                            pass

            def _resume_wake_word() -> None:
                if self._wake_word_daemon:
                    resume_fn = getattr(self._wake_word_daemon, "resume", None)
                    if callable(resume_fn):
                        try:
                            resume_fn()
                        except Exception:
                            pass

            _pause_wake_word()
            started = await asyncio.to_thread(capture.ensure_started)
            if not started:
                _resume_wake_word()
                with self._hold_lock:
                    self._hold_active = False
                return

            def on_transcript(transcript: str) -> None:
                try:
                    cleaned = self._filter_fallback_transcript(transcript)
                    if cleaned:
                        self.set_state("thinking")
                        self._ws_server.send_message("user", cleaned, source="voice")
                        self._run_coro_threadsafe(self._process_text_input(cleaned, input_type="voice"))
                    else:
                        self.set_state("idle")
                finally:
                    _resume_wake_word()
                    with self._hold_lock:
                        self._hold_active = False

            ok = capture.capture_once(
                callback=on_transcript,
                max_duration=30.0,
                silence_timeout=0.55,
                min_speech_duration=0.15,
                on_frame=self._audio_tap.push_mic_frame,
                on_transcribing=lambda: (self.set_state("thinking"), self._ws_server.send_message("system", "Transcribing...")),
                hold_mode=True,
            )
            if ok:
                try:
                    import winsound
                    winsound.Beep(880, 40)
                except Exception:
                    pass
                self.set_state("listening")
                self._ws_server.send_message("system", "Listening (hold)...")
            else:
                _resume_wake_word()
                with self._hold_lock:
                    self._hold_active = False
            return

        # phase == "up"
        with self._hold_lock:
            if not self._hold_active:
                return
        # Finalize immediately: no silence-timeout wait
        try:
            if capture.is_capturing():
                try:
                    import winsound
                    winsound.Beep(660, 35)
                except Exception:
                    pass
                self.set_state("thinking")
                self._ws_server.send_message("system", "Transcribing...")
                capture.stop_capture()  # triggers finalize + transcribe in capture session thread
        except Exception as e:
            logger.debug("Hold-to-talk release finalize error: %s", e)
            with self._hold_lock:
                self._hold_active = False

    async def _handle_mic_toggle_inner(self, action: str) -> None:
        self.on_user_turn_start()
        live = getattr(self, "_live_session", None)
        if live is not None and not live.private_mode and self._live_enabled():
            # HUD click-to-talk maps onto Gemini Live activity signals. A
            # dropped socket reconnects transparently before any fallback.
            if not live.connected and action != "mic_stop":
                await self._ensure_live_for_voice()
            if live.connected:
                if action == "mic_stop":
                    await live.hold_activity("up")
                else:
                    await live.toggle_activity()
                self.set_state("listening" if live.activity_active else "thinking")
                return

        if self._tts_engine and self._tts_engine.is_speaking():
            await self._handle_control("stop_speaking")
            if action == "mic_stop":
                return

        # Push-to-talk always uses shared AudioCapture (adaptive calibration, AGC, VAD, Groq STT)
        try:
            from nexus_audio.capture import get_audio_capture

            capture = get_audio_capture()
        except Exception as e:
            logger.warning("AudioCapture unavailable: %s", e)
            self._ws_server.send_message(
                "system", "Microphone subsystem unavailable."
            )
            self.set_state("idle")
            return

        def _pause_wake_word() -> None:
            if self._wake_word_daemon:
                pause_fn = getattr(self._wake_word_daemon, "pause", None)
                if callable(pause_fn):
                    try:
                        pause_fn()
                    except Exception:
                        pass

        def _resume_wake_word() -> None:
            if self._wake_word_daemon:
                resume_fn = getattr(self._wake_word_daemon, "resume", None)
                if callable(resume_fn):
                    try:
                        resume_fn()
                    except Exception:
                        pass

        if capture.is_capturing() or action == "mic_stop":
            capture.stop_capture()
            _resume_wake_word()
            self.set_state("idle")
            return

        _pause_wake_word()
        started = await asyncio.to_thread(capture.ensure_started)
        if not started:
            _resume_wake_word()
            reason = getattr(capture, "last_error", None) or "Check audio device permissions."
            self._ws_server.send_message(
                "system",
                f"Could not open microphone ({reason}); switching to browser mic…",
            )
            self.set_state("error")
            if hasattr(self._ws_server, "_enqueue"):
                self._ws_server._enqueue(json.dumps({"type": "mic_fallback", "reason": reason}))
            return

        def on_transcribing() -> None:
            self.set_state("thinking")
            self._ws_server.send_message("system", "Transcribing…")

        def on_transcript(transcript: str) -> None:
            try:
                cleaned = self._filter_fallback_transcript(transcript)
                if cleaned:
                    self.set_state("thinking")
                    self._ws_server.send_message("user", cleaned, source="voice")
                    self._run_coro_threadsafe(
                        self._process_text_input(cleaned, input_type="voice")
                    )
                elif getattr(capture, "last_error", None):
                    err_reason = str(capture.last_error)
                    self.set_state("error")
                    self._ws_server.send_message(
                        "system", f"Microphone error: {err_reason}"
                    )
                    if hasattr(self._ws_server, "_enqueue"):
                        self._ws_server._enqueue(json.dumps({"type": "mic_fallback", "reason": err_reason}))
                else:
                    self.set_state("idle")
                    self._ws_server.send_message("system", "No speech detected.")
            finally:
                _resume_wake_word()

        session_ok = capture.capture_once(
            callback=on_transcript,
            max_duration=20.0,
            silence_timeout=0.55,
            min_speech_duration=0.25,
            on_frame=self._audio_tap.push_mic_frame,
            on_transcribing=on_transcribing,
        )
        if session_ok:
            self.set_state("listening")
            self._ws_server.send_message("system", "Listening…")
        elif getattr(capture, "last_error", None):
            _resume_wake_word()
            err_reason = str(capture.last_error)
            self.set_state("error")
            if hasattr(self._ws_server, "_enqueue"):
                self._ws_server._enqueue(json.dumps({"type": "mic_fallback", "reason": err_reason}))
        else:
            _resume_wake_word()
            self.set_state("idle")

    async def _handle_voice_input(self, audio_b64: str, audio_fmt: str) -> str:
        """Handle base64-encoded voice audio uploaded from the browser fallback."""
        turn_id = await self._hud_sm.start_turn()
        await self._hud_sm.transition("thinking", turn_id)
        self._ws_server.send_message("system", "Transcribing…")
        try:
            raw_bytes = base64.b64decode(audio_b64)
            text = await asyncio.to_thread(
                self._transcribe_uploaded_audio, raw_bytes, audio_fmt
            )
            text = self._filter_fallback_transcript(text)
            if text:
                self._ws_server.send_message("user", text, source="voice")
                await self._hud_sm.transition("processing", turn_id)
                return await self._process_text_input(text, input_type="voice")
            self._ws_server.send_message("system", "No speech detected.")
            return ""
        except Exception as e:
            logger.warning("Voice input handling failed: %s", e)
            self._ws_server.send_message("system", f"Voice transcription failed: {e}")
            return ""
        finally:
            await self._hud_sm.transition("idle", turn_id)

    def _transcribe_uploaded_audio(self, raw_bytes: bytes, audio_fmt: str) -> str:
        """Transcribe uploaded audio bytes (webm/wav) via pydub + Whisper/Groq."""
        suffix = f".{audio_fmt or 'webm'}"
        tmp_in = None
        tmp_wav = None
        try:
            with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as f:
                f.write(raw_bytes)
                tmp_in = f.name

            wav_path = tmp_in
            if suffix.lower() != ".wav":
                from pydub import AudioSegment

                seg = AudioSegment.from_file(tmp_in)
                seg = seg.set_frame_rate(16000).set_channels(1).set_sample_width(2)
                with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as wf:
                    tmp_wav = wf.name
                seg.export(tmp_wav, format="wav")
                wav_path = tmp_wav

            from nexus_config.settings import get_settings
            from nexus_audio.wake_word import is_whisper_hallucination, normalize_wake_transcript

            settings = get_settings()
            if settings.GROQ_API_KEY:
                try:
                    from groq import Groq

                    client = Groq(api_key=settings.GROQ_API_KEY)
                    with open(wav_path, "rb") as af:
                        resp = client.audio.transcriptions.create(
                            file=af,
                            model="whisper-large-v3-turbo",
                            language="en",
                            prompt="Nexus, Chrome, YouTube, VS Code, PowerShell",
                            response_format="text",
                            temperature=0.0,
                        )
                    if resp and str(resp).strip():
                        clean_text = normalize_wake_transcript(str(resp).strip())
                        return "" if is_whisper_hallucination(clean_text) else clean_text
                except Exception as e:
                    logger.debug("Groq transcription failed, falling back: %s", e)

            from faster_whisper import WhisperModel

            model = WhisperModel(
                model_size_or_path=settings.WHISPER_MODEL_SIZE,
                device="cpu",
                compute_type="int8",
                cpu_threads=2,
            )
            segments, _ = model.transcribe(wav_path, beam_size=1, language="en")
            clean_text = normalize_wake_transcript(" ".join(s.text for s in segments).strip())
            return "" if is_whisper_hallucination(clean_text) else clean_text
        finally:
            for p in (tmp_in, tmp_wav):
                if p and os.path.exists(p):
                    try:
                        os.unlink(p)
                    except Exception:
                        pass

    async def _process_text_input(
        self, text: str, input_type: str = "text"
    ) -> str:
        self.on_user_turn_start()
        """Route transcribed or typed text through the orchestrator."""
        if not self._orchestrator:
            ready_ev = getattr(self, "_ready_event", None)
            if ready_ev is not None:
                await asyncio.to_thread(ready_ev.wait, 15.0)
        if not self._orchestrator:
            logger.error("Handoff[ws->orchestrator] failed: orchestrator not initialized after wait")
            self._ws_server.send_message(
                "system", "NEXUS core is still initializing or failed to start; please retry."
            )
            self.set_state("error")
            return ""
        if not isinstance(text, str) or not text.strip():
            logger.warning("Handoff[ws->orchestrator] rejected empty text")
            self.set_state("idle")
            return ""
        logger.debug("Handoff[bridge->orchestrator] forwarding %d chars", len(text.strip()))
        # Barge-in: talking or typing while NEXUS is speaking interrupts TTS immediately
        if self._tts_engine and self._tts_engine.is_speaking():
            try:
                await self._tts_engine.stop()
            except Exception:
                pass
        try:
            history = getattr(self, "_chat_history", None)
            if history is None:
                history = []
                self._chat_history = history
            thread_id = getattr(self, "_thread_id", "overlay-main")
            session_ctx = {"history": list(history[-12:]), "thread_id": thread_id}
            result = await self._orchestrator.run(
                text, session_context=session_ctx, input_type=input_type
            )
            final_resp = result.get("final_response", "") if isinstance(result, dict) else ""
            if text.strip():
                history.append({"role": "user", "content": text})
            if final_resp:
                history.append({"role": "assistant", "content": final_resp})
            if len(history) > 24:
                del history[:-24]
            return final_resp
        except Exception as e:
            logger.error("Overlay: submit text to orchestrator failed: %s", e, exc_info=True)
            self._ws_server.send_message("system", f"Request failed: {e}")
            self.set_state("error")
            return ""

    async def _on_assistant_delta(self, event) -> None:
        text = str(getattr(event, "content", "") or "")
        is_first = bool(getattr(event, "is_first", False))
        if not text and not is_first:
            return
        try:
            from nexus_brain.orchestrator import contains_tool_leak

            if contains_tool_leak(text):
                return
        except Exception:
            pass
        if hasattr(self._ws_server, "send_subtitle_delta"):
            self._ws_server.send_subtitle_delta(text, reset=is_first)

    async def _on_ui_state_change(self, event) -> None:
        raw_state = getattr(event, "state", None)
        val = raw_state.value if hasattr(raw_state, "value") else str(raw_state or "").lower()
        if val == "speaking":
            self._speaking_started_at = time.monotonic()
            self.set_state("speaking")
        elif val == "thinking":
            self.set_state("thinking")
        elif val == "listening":
            self.set_state("listening")
        elif val == "error":
            self.set_state("error")
        elif val == "idle":
            if not (
                self._tts_engine
                and callable(getattr(self._tts_engine, "is_speaking", None))
                and self._tts_engine.is_speaking()
            ):
                self.set_state("idle")

    async def _on_assistant_final(self, event: AssistantTextFinal) -> None:
        text = (getattr(event, "content", "") or "").strip()
        if not text:
            return
        cleaned = self._sanitize_for_chat(text)
        if not cleaned:
            return
        self._ws_server.send_message("assistant", cleaned)

    async def _on_user_message(self, event: UserMessage) -> None:
        text = (getattr(event, "content", "") or "").strip()
        if not text:
            return
        source = getattr(event, "source", "text")
        self._ws_server.send_message("user", text, source=source)

    async def _on_tool_call(self, event) -> None:
        tool_name = getattr(event, "tool_name", "")
        if tool_name:
            self._ws_server.send_tool_event(tool_name, "running")
            sources = [{"kind": "tool", "name": tool_name, "status": "reading"}]

            def _knowledge_sources() -> List[Dict[str, str]]:
                result: List[Dict[str, str]] = []
                try:
                    from nexus_memory.knowledge_graph import get_knowledge_graph

                    graph = get_knowledge_graph()
                    count = graph.entity_count()
                    if count > 0:
                        result.append(
                            {
                                "kind": "knowledge_graph",
                                "name": f"KG ({count} nodes)",
                                "status": "active",
                            }
                        )
                except Exception:
                    pass
                return result

            try:
                sources.extend(await asyncio.to_thread(_knowledge_sources))
            except Exception:
                pass
            self._ws_server.send_context_constellation(sources)

    async def _on_tool_result(self, event) -> None:
        tool_name = getattr(event, "tool_name", "")
        if tool_name:
            status = "success" if getattr(event, "success", False) else "error"
            dur = getattr(event, "duration_ms", None)
            self._ws_server.send_tool_event(tool_name, status, duration_ms=dur)

            # Surface new pending approval cards or screen pointer highlights cleanly
            try:
                if tool_name in ("approval_guard", "email_client"):
                    def _pending_approvals() -> List[Dict[str, Any]]:
                        from dataclasses import asdict
                        from nexus_brain.approval_store import get_approval_store

                        return [
                            asdict(action)
                            for action in get_approval_store().list_pending()
                        ]

                    for act in await asyncio.to_thread(_pending_approvals):
                        self._ws_server.send_approval_request(act)
            except Exception:
                pass

            # Emit Approval Diff Card for DESTRUCTIVE_OR_EXTERNAL actions requiring approval
            try:
                preview = str(getattr(event, "result", "") or "")
                if preview and preview.strip().startswith("{"):
                    parsed = json.loads(preview)
                    if isinstance(parsed, dict):
                        requires_approval = parsed.get("requires_approval")
                        action_id = parsed.get("action_id")
                        risk = parsed.get("risk")
                        if requires_approval and action_id and risk == "DESTRUCTIVE_OR_EXTERNAL":
                            # Emit approval diff card with full payload for HUD
                            self._ws_server._enqueue(
                                json.dumps({
                                    "type": "approval_diff_card",
                                    "action_id": action_id,
                                    "risk": risk,
                                    "description": f"Pending approval: {tool_name}",
                                    "payload": getattr(event, "tool_args", {}),
                                    "timestamp": time.time(),
                                })
                            )
            except Exception:
                pass

            try:
                preview = str(getattr(event, "result", "") or "")
                if tool_name in ("screen_probe", "desktop_automation") and preview:
                    parsed = json.loads(preview) if preview.strip().startswith("{") else {}
                    res = parsed.get("result") if isinstance(parsed, dict) else None
                    if isinstance(res, dict) and isinstance(res.get("matches"), list) and res["matches"]:
                        m0 = res["matches"][0]
                        if "cx" in m0 and "cy" in m0:
                            self._ws_server.send_ui_pointer(
                                int(m0["cx"]),
                                int(m0["cy"]),
                                label=str(m0.get("text", "Target")),
                            )
            except Exception:
                pass

    def on_user_turn_start(self) -> None:
        """
        Called when an explicit user voice/text turn begins.
        Resets AutomationGuard abort event so double-Escape can be used again.
        """
        try:
            from nexus_tools.automation_guard import get_automation_guard
            get_automation_guard().reset_abort()
            logger.debug("AutomationGuard abort reset at user turn start")
        except Exception:
            pass

    def on_guard_alert(self, message: str, level: str = "warning") -> None:
        """Emit AutomationGuard status alert to HUD."""
        if hasattr(self._ws_server, "send_status_alert"):
            self._ws_server.send_status_alert(message, level)
        else:
            self._ws_server._enqueue(
                json.dumps({
                    "type": "status_alert",
                    "message": message,
                    "level": level,
                    "timestamp": time.time(),
                })
            )

    def _sanitize_for_chat(self, text: str) -> str:
        return sanitize_for_chat(text)


def sanitize_for_chat(text: str) -> str:
    """
    Bridge-level leak elimination: delegates to canonical orchestrator sanitizer
    and runs secret redaction before emitting assistant messages to the HUD.
    """
    if not text:
        return ""
    from nexus_brain.orchestrator import sanitize_assistant_output

    cleaned = sanitize_assistant_output(text)
    if not cleaned:
        return ""
    try:
        from nexus_tools.security_guard import redact_secrets

        cleaned = redact_secrets(cleaned)
    except Exception as exc:
        logger.error("Bridge redact_secrets failed: %s", exc, exc_info=True)
    return cleaned


class OverlayState(_enum.Enum):
    """Enum of the five ring states — single source of truth for state values."""

    IDLE = "idle"
    LISTENING = "listening"
    THINKING = "thinking"
    SPEAKING = "speaking"
    ERROR = "error"


@lru_cache(maxsize=1)
def get_overlay_integration() -> OverlayIntegration:
    """Get or create the OverlayIntegration singleton."""
    return OverlayIntegration()

```

## FILE: nexus_overlay/websocket_server.py
```py
"""
NEXUS AI v4.0 - Ring Overlay WebSocket Server
Hardware: Intel i3 7th Gen - 12GB RAM - Ollama + Groq API

WebSocket server running in the NEXUS core process. The overlay (separate
pywebview process) connects as a client.

Message schema (core -> overlay) - intentionally minimal:
  {"type": "state", "value": "idle"|"listening"|"thinking"|"speaking"|"error"}
  {"type": "audio", "source": "mic"|"tts", "level": 0.0-1.0, "bins": [0.0-1.0, ...]}

The overlay is a passive visual surface: it only receives state + audio and
never sends control frames back, so the schema stays tiny and the core ReAct
loop is never touched by inbound traffic.

Threading model:
  * The server (bind + dispatch) runs on a dedicated daemon thread with its own
    asyncio event loop.
  * Sends from the core / ReAct thread are enqueued with
    loop.call_soon_threadsafe(...) and drained by a dispatch task on the
    server loop. This is the only safe way to touch an asyncio.Queue from a
    thread that is not its owner; a bare put_nowait from the ReAct thread can
    set a Future's result on the wrong thread ("Future attached to a different
    loop").
  * If no overlay is connected yet the frame is buffered/dropped - the core
    never blocks or crashes. On (re)connect the server re-pushes current state.
"""

import asyncio
import json
import logging
import threading
import time
from dataclasses import dataclass
from typing import Any, Awaitable, Callable, Dict, Optional, Set
from functools import lru_cache

from websockets.asyncio.server import serve as ws_serve
from websockets.exceptions import ConnectionClosed

from nexus_overlay.config import get_overlay_config

logger = logging.getLogger("nexus.overlay.ws")

# Single source of truth for the core->overlay "state" value. No other states
# are ever sent, keeping the wire schema minimal.
VALID_STATES = ("idle", "listening", "thinking", "speaking", "error")


@dataclass
class OverlayMessage:
    """A frame sent to the overlay. Schema: state|audio|message."""

    type: str  # "state" | "audio" | "message"
    value: Optional[str] = None  # state: idle|listening|thinking|speaking|error
    source: Optional[str] = None  # audio: mic|tts
    level: Optional[float] = None  # audio: 0.0-1.0
    bins: Optional[list] = None  # audio: list of 0.0-1.0 floats
    role: Optional[str] = None  # message: user|assistant
    text: Optional[str] = None  # message: clean final text

    def to_json(self) -> str:
        if self.type == "state":
            return json.dumps({"type": "state", "value": self.value})
        if self.type == "audio":
            return json.dumps(
                {
                    "type": "audio",
                    "source": self.source,
                    "level": self.level,
                    "bins": self.bins,
                }
            )
        if self.type == "message":
            payload = {
                "type": "message",
                "role": self.role,
                "text": self.text,
            }
            if self.source:
                payload["source"] = self.source
            return json.dumps(payload)
        return json.dumps({"type": self.type})


class OverlayWebSocketServer:
    """WebSocket server for overlay communication (runs inside the NEXUS core)."""

    # Max pending frames buffered ahead of a slow/disconnected overlay. Bounded so
    # a stuck overlay can't grow RAM unbounded on an i3.
    _QUEUE_MAXSIZE = 256

    def __init__(self):
        self._config = get_overlay_config()
        self._server = None
        self._clients: Set = set()
        self._clients_lock = threading.Lock()
        self._running = False
        self._stopped = False
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._thread: Optional[threading.Thread] = None
        self._startup_event = threading.Event()
        self._startup_error: Optional[BaseException] = None
        # Created inside the server's own event loop (see _run_server) so the
        # asyncio.Queue is always owned by the loop that drains it.
        self._send_queue: Optional[asyncio.Queue] = None
        # State debouncing (anti-flapping - never flicker < ~150ms in a state)
        self._last_state: Optional[str] = None
        self._last_state_time: float = 0.0
        # Audio frame rate limiting
        self._last_audio_send: float = 0.0
        self._audio_send_interval: float = 1.0 / 30.0  # Max 30 fps for audio frames
        # Last known state - re-pushed to a (re)connecting overlay so it never
        # lands on a stale frame.
        self._current_state: str = "idle"
        # Diagnostics callbacks (optional, for logging/debugging only)
        self._state_change_callback: Optional[Callable[[str], None]] = None
        self._audio_frame_callback: Optional[Callable[[str, float, list], None]] = None
        self._input_callback: Optional[Callable[[str], Awaitable[str]]] = None
        self._mic_callback: Optional[Callable[[str], Awaitable[None]]] = None
        self._voice_input_callback: Optional[Callable[[str, str], Awaitable[str]]] = None
        self._control_callback: Optional[Callable[[str], Awaitable[None]]] = None
        # Live status provider used to re-sync a (re)connecting HUD immediately.
        self._live_status_provider: Optional[Callable[[], Optional[Dict[str, Any]]]] = None

    def set_live_status_provider(
        self, provider: Callable[[], Optional[Dict[str, Any]]]
    ) -> None:
        """Register a callback returning the current live_status payload."""
        self._live_status_provider = provider

    def set_state_callback(self, callback: Callable[[str], None]) -> None:
        self._state_change_callback = callback

    def set_audio_callback(self, callback: Callable[[str, float, list], None]) -> None:
        """Set callback for audio frames (for logging/debugging only)."""
        self._audio_frame_callback = callback

    # - Enqueue (called from the core / ReAct thread) ----------------------------

    def _enqueue(self, message: str) -> bool:
        """
        Enqueue a frame for broadcast to all connected overlays.

        Non-blocking and safe to call from any thread (including the ReAct loop
        thread). Uses call_soon_threadsafe to touch the asyncio.Queue only from
        its owning loop. Returns False if there is nowhere to enqueue yet
        (server not up / loop not running) - the message is dropped, never
        blocking the caller.
        """
        loop = self._loop
        if loop is None or not loop.is_running() or self._send_queue is None:
            return False
        queue_ref = self._send_queue

        def _put() -> None:
            try:
                queue_ref.put_nowait(message)
            except asyncio.QueueFull:
                pass  # backpressure: drop the tail frame (audio is rate-limited)

        try:
            loop.call_soon_threadsafe(_put)
            return True
        except RuntimeError:
            return False  # loop closed while scheduling

    def _normalize_state(self, state: str) -> str:
        """Validate/normalize a state value; returns '' if invalid."""
        if state not in VALID_STATES:
            logger.warning(
                "Ignoring invalid state '%s' (expected %s)", state, VALID_STATES
            )
            return ""
        return state

    def send_state(self, state: str) -> None:
        """
        Push a state change to the overlay (non-blocking, debounced).

        Debouncing: the same state is not sent twice, and a transition lasting
        less than state_debounce_ms (default 150ms) is suppressed so the ring
        never flickers between modes.
        """
        state = self._normalize_state(state)
        if not state:
            return

        now = time.time()
        # Never send the same state twice in a row.
        if state == self._last_state:
            return
        # Suppress rapid flapping below the debounce window (never drop terminal idle/error).
        if (
            state not in ("idle", "error")
            and now - self._last_state_time < self._config.state_debounce_ms / 1000.0
        ):
            return

        self._last_state = state
        self._last_state_time = now
        self._current_state = state
        self._enqueue(OverlayMessage(type="state", value=state).to_json())

        if self._state_change_callback:
            try:
                self._state_change_callback(state)
            except Exception:
                pass

    def send_message(self, role: str, text: str, source: Optional[str] = None) -> None:
        """Push a clean final message event to the overlay (enforcing bridge-level leak sanitization)."""
        role = (role or "").strip().lower()
        if role not in ("user", "assistant", "system"):
            logger.warning("Ignoring message with invalid role '%s'", role)
            return
        text = (text or "").strip()
        if role == "assistant" and text:
            try:
                from nexus_overlay.core_integration import sanitize_for_chat

                text = sanitize_for_chat(text)
            except Exception:
                pass
        if not text:
            return
        self._enqueue(
            OverlayMessage(
                type="message",
                role=role,
                text=text,
                source=source,
            ).to_json()
        )

    def send_subtitle_delta(self, text: str, *, reset: bool = False) -> None:
        """Stream incremental spoken subtitle delta to the overlay (never raw tool leaks)."""
        chunk = str(text or "")
        if not chunk and not reset:
            return
        try:
            from nexus_brain.orchestrator import contains_tool_leak
            from nexus_tools.security_guard import redact_secrets

            if contains_tool_leak(chunk):
                return
            chunk = redact_secrets(chunk)
        except Exception:
            pass
        self._enqueue(
            json.dumps(
                {
                    "type": "subtitle_delta",
                    "text": chunk,
                    "reset": bool(reset),
                    "timestamp": time.time(),
                }
            )
        )

    def send_approval_request(self, action: Dict[str, Any]) -> None:
        """Emit an interactive approval card request over the WebSocket bridge."""
        if not action:
            return
        self._enqueue(
            json.dumps(
                {
                    "type": "approval_request",
                    "action": action,
                    "timestamp": time.time(),
                }
            )
        )

    def send_context_constellation(self, sources: list, query: str = "") -> None:
        """Emit live memory/tool/KG constellation sources currently being consulted."""
        self._enqueue(
            json.dumps(
                {
                    "type": "context_constellation",
                    "sources": list(sources or [])[:12],
                    "query": query,
                    "timestamp": time.time(),
                }
            )
        )

    def send_ui_pointer(
        self,
        x: int,
        y: int,
        label: str = "",
        width: int = 0,
        height: int = 0,
        duration_ms: int = 4000,
    ) -> None:
        """Emit an on-screen visual pointer/highlight ring target."""
        self._enqueue(
            json.dumps(
                {
                    "type": "ui_pointer",
                    "x": int(x),
                    "y": int(y),
                    "label": str(label or ""),
                    "width": int(width),
                    "height": int(height),
                    "duration_ms": int(duration_ms),
                    "timestamp": time.time(),
                }
            )
        )

    def send_stealth_command(self, enabled: bool) -> bool:
        """Broadcast a cross-process stealth command (`set_stealth`) to the pywebview frontend."""
        return self._enqueue(
            json.dumps({"type": "set_stealth", "enabled": bool(enabled), "timestamp": time.time()})
        )

    def send_summon_command(self) -> bool:
        """Broadcast a cross-process summon command (`summon_overlay`) to the pywebview frontend."""
        return self._enqueue(
            json.dumps({"type": "summon_overlay", "timestamp": time.time()})
        )

    def send_demote_command(self) -> bool:
        """Broadcast a cross-process demote command (`demote_overlay`) to the pywebview frontend."""
        return self._enqueue(
            json.dumps({"type": "demote_overlay", "timestamp": time.time()})
        )

    def send_live_status(self, status: Dict[str, Any]) -> None:
        """Push native Live/LOCAL mode status to the HUD (non-blocking)."""
        payload = dict(status or {})
        payload.setdefault("type", "live_status")
        self._enqueue(json.dumps(payload))

    def send_vision_status(self, enabled: bool) -> None:
        """Push EYE screen-vision state so the HUD can glow the indicator."""
        self._enqueue(
            json.dumps(
                {
                    "type": "vision_status",
                    "enabled": bool(enabled),
                    "timestamp": time.time(),
                }
            )
        )

    def send_tool_event(
        self, tool: str, status: str, duration_ms: Optional[float] = None
    ) -> None:
        """Push a compact tool execution status event to the overlay (non-blocking)."""
        if not tool:
            return
        payload = {"type": "tool_event", "tool": tool, "status": status}
        if duration_ms is not None:
            payload["duration_ms"] = round(float(duration_ms), 1)
        self._enqueue(json.dumps(payload))

    def send_json(self, payload: Dict[str, Any]) -> None:
        """Send an arbitrary Mission Control or diagnostics frame."""
        self._enqueue(json.dumps(payload, ensure_ascii=False))

    def send_layers_snapshot(self, layers: list) -> None:
        self.send_json({"type": "layers_snapshot", "layers": layers})

    def send_routines_snapshot(self, routines: list) -> None:
        self.send_json({"type": "routines_snapshot", "routines": routines})

    def send_clocks_snapshot(self, summary: Dict[str, Any], recent: list) -> None:
        self.send_json({"type": "clocks_snapshot", "summary": summary, "recent": recent})

    def send_hydra_status(self, status: Dict[str, Any]) -> None:
        self.send_json({"type": "hydra_status", **status})

    def send_status_alert(self, message: str, level: str = "warning") -> None:
        """Push a status alert to the HUD (non-blocking)."""
        self._enqueue(
            json.dumps(
                {
                    "type": "status_alert",
                    "message": str(message),
                    "level": str(level),  # "info", "warning", "error", "success"
                    "timestamp": time.time(),
                }
            )
        )

    def send_audio(self, source: str, level: float, bins: list) -> None:
        """
        Push an audio frame to the overlay (non-blocking, rate-limited to 30 FPS).

        Args:
            source: "mic" or "tts"
            level:  Overall RMS level 0.0-1.0
            bins:   FFT magnitude bins (already 0.0-1.0), truncated to config.fft_bins
        """
        if source not in ("mic", "tts"):
            logger.warning("Ignoring audio from unknown source '%s'", source)
            return

        now = time.time()
        if now - self._last_audio_send < self._audio_send_interval:
            return  # rate limit; the ring would skip frames anyway
        self._last_audio_send = now

        level = max(0.0, min(1.0, float(level)))
        bins = [max(0.0, min(1.0, float(b))) for b in bins[: self._config.fft_bins]]

        self._enqueue(
            OverlayMessage(
                type="audio",
                source=source,
                level=level,
                bins=bins,
            ).to_json()
        )

        if self._audio_frame_callback:
            try:
                self._audio_frame_callback(source, level, bins)
            except Exception:
                pass

    @property
    def connected_clients(self) -> int:
        with self._clients_lock:
            return len(self._clients)

    @property
    def is_running(self) -> bool:
        return self._running and not self._stopped

    # - Lifecycle ---------------------------------------------------------------

    def start(self) -> bool:
        """Start the WebSocket server on a background thread. Returns True on success."""
        if self._running:
            return True
        self._stopped = False
        self._running = True
        self._startup_error = None
        self._startup_event.clear()
        self._thread = threading.Thread(
            target=self._run_server, daemon=True, name="nexus-overlay-ws"
        )
        self._thread.start()
        started = self._startup_event.wait(timeout=3.0)
        success = (
            started
            and self._startup_error is None
            and self._server is not None
            and self._thread.is_alive()
        )
        if success:
            logger.info(
                "Overlay WebSocket server on ws://%s:%d%s",
                self._config.ws_host,
                self._config.ws_port,
                self._config.ws_path,
            )
        else:
            self._running = False
            self._stopped = True
            if self._startup_error is not None:
                logger.error("Overlay WebSocket server failed to bind: %s", self._startup_error)
            elif not started:
                logger.error("Overlay WebSocket server startup timed out before binding")
            else:
                logger.error("Overlay WebSocket server thread died during startup")
        return success

    def stop(self) -> None:
        """Stop the WebSocket server and release the socket."""
        if not self._running:
            return
        self._stopped = True
        self._running = False
        loop = self._loop
        if loop is not None and loop.is_running():
            try:
                future = asyncio.run_coroutine_threadsafe(self._do_stop(), loop)
                future.result(timeout=3.0)
            except Exception:
                pass
        if self._thread is not None:
            self._thread.join(timeout=2.0)
        with self._clients_lock:
            self._clients.clear()
        logger.info("Overlay WebSocket server stopped")

    async def _do_stop(self) -> None:
        """Runs on the server loop: close the socket then stop the loop."""
        try:
            if self._server is not None:
                self._server.close()
                await self._server.wait_closed()
        except Exception:
            pass
        # Stop the loop that is running _serve(); serve_forever() will exit.
        if self._loop is not None:
            self._loop.stop()

    def _run_server(self) -> None:
        """Background thread: own event loop + bind + serve + dispatch."""
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        # The queue must be created on the loop that owns/destroys it.
        self._send_queue = asyncio.Queue(maxsize=self._QUEUE_MAXSIZE)
        self._loop = loop
        try:
            loop.run_until_complete(self._serve())
        except asyncio.CancelledError:
            pass
        except Exception as e:  # pragma: no cover - defensive
            self._startup_error = e
            self._startup_event.set()
            self._running = False
            if not self._stopped:
                logger.error("Overlay WS server error: %s", e)
        finally:
            if not self._startup_event.is_set():
                self._startup_error = RuntimeError("server stopped before binding")
                self._startup_event.set()
            self._running = False
            self._server = None
            self._loop = None
            self._send_queue = None
            try:
                loop.close()
            except Exception:
                pass

    async def _serve(self) -> None:
        """Bind the socket and run the connection handler + message dispatcher."""
        self._server = await ws_serve(
            self._handle_connection,
            self._config.ws_host,
            self._config.ws_port,
            # The overlay is a thin passive client; we don't need the server's
            # keepalive ping/pong chatter consuming CPU on an i3.
            ping_interval=None,
            ping_timeout=None,
        )
        self._startup_event.set()
        if self._stopped:
            self._server.close()
            await self._server.wait_closed()
            return
        dispatch = asyncio.create_task(self._drain_queue())
        try:
            await self._server.serve_forever()
        except asyncio.CancelledError:
            pass
        finally:
            dispatch.cancel()
            try:
                await dispatch
            except (asyncio.CancelledError, Exception):
                pass

    async def _handle_connection(self, websocket) -> None:
        """Accept an overlay client: re-sync state, then handle incoming messages."""
        # Check path (overlay connects to /nexus/overlay)
        path = getattr(websocket.request, "path", "/")
        if path != self._config.ws_path and path != "/":
            logger.debug("Overlay connection rejected: wrong path %s", path)
            await websocket.close()
            return

        with self._clients_lock:
            self._clients.add(websocket)
        logger.info("Overlay connected (%d client(s))", len(self._clients))

        # Re-push the current state so a late/reconnecting overlay never
        # shows a stale frame (e.g. still "thinking" after the agent finished).
        self._enqueue(OverlayMessage(type="state", value=self._current_state).to_json())

        # Re-push real Live connection state so the HUD LIVE/LOCAL button is
        # correct on the very first frame after connect/reconnect.
        provider = self._live_status_provider
        if provider is not None:
            try:
                status = provider()
                if status:
                    payload = dict(status)
                    payload.setdefault("type", "live_status")
                    self._enqueue(json.dumps(payload))
            except Exception as exc:
                logger.debug("Live status re-sync skipped: %s", exc)

        try:
            async for message in websocket:
                await self._handle_incoming_message(websocket, message)
        except ConnectionClosed:
            pass
        except Exception as e:
            logger.debug("Overlay connection error: %s", e)
        finally:
            with self._clients_lock:
                self._clients.discard(websocket)
            logger.info("Overlay disconnected (%d client(s) left)", len(self._clients))

    async def _schedule_callback(
        self,
        websocket,
        callback: Callable[..., Awaitable[Any]],
        label: str,
        *args,
        send_result: bool = True,
    ) -> None:
        """Run a callback without blocking the receive loop; keep replies client-local."""
        async def _run_callback() -> None:
            try:
                result = await callback(*args)
            except Exception as exc:
                logger.error("%s callback error: %s", label, exc, exc_info=True)
                if websocket is not None:
                    await self._send_to_client(
                        websocket,
                        {"type": "message", "role": "system", "text": f"{label} failed: {exc}"},
                    )
                return
            if send_result and result is not None:
                await self._send_to_client(websocket, result)

        task = asyncio.create_task(_run_callback())
        if websocket is None:
            await task
        else:
            await asyncio.sleep(0)

    async def _handle_incoming_message(self, websocket, message: str) -> None:
        """Handle incoming message from overlay (text input, voice input, etc.)."""
        try:
            data = json.loads(message)
        except json.JSONDecodeError:
            logger.warning("Overlay sent invalid JSON: %s", message[:100])
            return

        msg_type = data.get("type")

        if msg_type == "input" or msg_type == "user_input":
            text = str(data.get("text", "") or "").strip()
            if not text:
                logger.warning("Overlay sent empty '%s' payload", msg_type)
                await self._send_to_client(
                    websocket, {"type": "message", "role": "system", "text": "Please enter a non-empty message."}
                )
                return
            logger.debug("Handoff[ws->core] text input: %s", text[:80])
            if not self._input_callback:
                logger.error("Overlay text input received before input_callback was wired")
                await self._send_to_client(
                    websocket, {"type": "message", "role": "system", "text": "Agent input handler is not ready yet."}
                )
                return

            async def _dispatch_input() -> None:
                try:
                    response = await self._input_callback(text)
                    if response and websocket is not None:
                        await self._send_to_client(
                            websocket, {"type": "response", "text": response}
                        )
                except Exception as e:
                    logger.error("Input callback error: %s", e, exc_info=True)
                    if websocket is not None:
                        await self._send_to_client(
                            websocket, {"type": "message", "role": "system", "text": f"Request failed: {e}"}
                        )

            if websocket is not None:
                asyncio.create_task(_dispatch_input())
            else:
                await _dispatch_input()

        elif msg_type in ("mic_toggle", "mic_start", "mic_stop"):
            if self._mic_callback:
                await self._schedule_callback(
                    websocket, self._mic_callback, "Mic", msg_type, send_result=False
                )
            else:
                await self._send_to_client(
                    websocket,
                    {"type": "message", "role": "system", "text": "Voice input is not initialized."},
                )

        elif msg_type == "get_live_status":
            if self._control_callback:
                await self._schedule_callback(
                    websocket, self._control_callback, "Live status", "get_live_status"
                )

        elif msg_type == "stop_speaking":
            if self._control_callback:
                await self._schedule_callback(
                    websocket, self._control_callback, "Control", "stop_speaking",
                    send_result=False,
                )

        elif msg_type == "speak_text":
            text = (data.get("text") or "").strip()
            if text and self._control_callback:
                await self._schedule_callback(
                    websocket, self._control_callback, "Speak text", f"speak_text:{text}",
                    send_result=False,
                )

        elif msg_type == "get_models":
            if self._control_callback:
                await self._schedule_callback(
                    websocket, self._control_callback, "Get models", "get_models"
                )

        elif msg_type == "set_model":
            model = (data.get("model") or "").strip()
            if model and self._control_callback:
                await self._schedule_callback(
                    websocket, self._control_callback, "Set model", f"set_model:{model}"
                )

        elif msg_type == "voice_input":
            audio_b64 = data.get("audio", "")
            audio_fmt = data.get("format", "webm")
            if audio_b64 and self._voice_input_callback:
                await self._schedule_callback(
                    websocket,
                    self._voice_input_callback,
                    "Voice input",
                    audio_b64,
                    audio_fmt,
                    send_result=False,
                )
            else:
                logger.debug("Overlay voice input received without handler")

        elif msg_type == "get_actions":
            if self._control_callback:
                await self._schedule_callback(
                    websocket, self._control_callback, "Get actions", "get_actions"
                )

        elif msg_type == "get_app_usage":
            if self._control_callback:
                await self._schedule_callback(
                    websocket, self._control_callback, "Get app usage", "get_app_usage"
                )

        elif msg_type == "get_approvals":
            if self._control_callback:
                await self._schedule_callback(
                    websocket, self._control_callback, "Get approvals", "get_approvals"
                )

        elif msg_type == "approval_decision":
            if self._control_callback:
                payload_json = json.dumps(
                    {
                        "action_id": data.get("action_id", ""),
                        "decision": data.get("decision", ""),
                        "payload": data.get("payload"),
                    }
                )
                await self._schedule_callback(
                    websocket,
                    self._control_callback,
                    "Approval decision",
                    f"approval_decision:{payload_json}",
                )

        elif msg_type == "get_knowledge_graph":
            if self._control_callback:
                await self._schedule_callback(
                    websocket,
                    self._control_callback,
                    "Get knowledge graph",
                    "get_knowledge_graph",
                )

        elif msg_type == "toggle_stealth":
            if self._control_callback:
                await self._schedule_callback(
                    websocket,
                    self._control_callback,
                    "Toggle stealth",
                    f"toggle_stealth:{bool(data.get('enabled', True))}",
                )

        elif msg_type == "stealth_result":
            if self._control_callback:
                payload_json = json.dumps(
                    {
                        "supported": bool(data.get("supported", False)),
                        "enabled": bool(data.get("enabled", False)),
                        "reason": data.get("reason"),
                    }
                )
                await self._schedule_callback(
                    websocket,
                    self._control_callback,
                    "Stealth result",
                    f"stealth_result:{payload_json}",
                )

        elif msg_type in ("set_private_mode", "toggle_private_mode"):
            if self._control_callback:
                if msg_type == "toggle_private_mode":
                    action = "toggle_private_mode"
                else:
                    action = f"set_private_mode:{bool(data.get('enabled', True))}"
                await self._schedule_callback(
                    websocket, self._control_callback, "Private mode", action
                )

        elif msg_type in ("screen_vision", "eye_vision"):
            if self._control_callback:
                mode = str(data.get("mode", "single") or "single")
                await self._schedule_callback(
                    websocket,
                    self._control_callback,
                    "Screen vision",
                    f"screen_vision:{mode}",
                )

        elif msg_type in ("toggle_hands_free", "hands_free_status", "enroll_voiceprint"):
            if self._control_callback:
                if msg_type == "toggle_hands_free":
                    action = f"toggle_hands_free:{bool(data.get('enabled', True))}"
                else:
                    action = msg_type
                await self._schedule_callback(
                    websocket, self._control_callback, "Hands-free voice", action
                )

        elif msg_type == "live_toggle":
            if self._control_callback:
                await self._schedule_callback(
                    websocket, self._control_callback, "Live toggle", "toggle_live"
                )

        elif msg_type == "get_config":
            # Client requesting config - already sent on connect via injection
            pass

        elif msg_type in ("get_routines", "get_clocks"):
            if self._control_callback:
                await self._schedule_callback(
                    websocket,
                    self._control_callback,
                    msg_type,
                    msg_type,
                )

        elif msg_type == "run_routine":
            name = str(data.get("name") or "")
            params = data.get("params") or {}
            if self._control_callback:
                await self._schedule_callback(
                    websocket,
                    self._control_callback,
                    "Run routine",
                    f"run_routine:{json.dumps({'name': name, 'params': params})}",
                )

        elif msg_type == "control":
            action = str(data.get("action") or "")
            if action and self._control_callback:
                await self._schedule_callback(
                    websocket,
                    self._control_callback,
                    "Control",
                    action,
                )

        elif msg_type == "get_layers":
            try:
                from nexus_brain.task_kernel import get_task_kernel
                kernel = get_task_kernel()
                self.send_layers_snapshot(kernel.list_layers(include_finished=True))
                from nexus_brain.llm_router import get_llm_router
                self.send_hydra_status(get_llm_router().get_pool_status())
            except Exception as exc:
                logger.debug("get_layers failed: %s", exc)

        elif msg_type == "layer_control":
            try:
                from nexus_brain.task_kernel import get_task_kernel
                kernel = get_task_kernel()
                task_id = str(data.get("task_id") or "")
                action = str(data.get("action") or "").strip().lower()
                if action == "pause":
                    kernel.pause_layer(task_id)
                elif action == "resume":
                    kernel.resume_layer(task_id)
                elif action == "cancel":
                    kernel.cancel_layer(task_id)
            except Exception as exc:
                logger.debug("layer_control failed: %s", exc)

        elif msg_type == "ping":
            # Heartbeat - respond with pong
            self._enqueue(json.dumps({"type": "pong", "ts": data.get("ts")}))

        else:
            logger.debug("Overlay unknown message type: %s", msg_type)

    async def _send_to_client(self, websocket, message: dict) -> None:
        """Send a message to a specific client."""
        try:
            await websocket.send(json.dumps(message))
        except Exception as e:
            logger.debug("Failed to send to client: %s", e)

    def set_input_callback(self, callback: Callable[[str], Awaitable[str]]) -> None:
        """Set async callback for text input from overlay. Returns response."""
        self._input_callback = callback

    def set_mic_callback(self, callback: Callable[[str], Awaitable[None]]) -> None:
        """Set async callback for mic toggle/start/stop actions from overlay."""
        self._mic_callback = callback

    def set_voice_input_callback(self, callback: Callable[[str, str], Awaitable[str]]) -> None:
        """Set async callback for base64 voice audio from overlay."""
        self._voice_input_callback = callback

    def set_control_callback(self, callback: Callable[[str], Awaitable[None]]) -> None:
        """Set async callback for overlay control actions (e.g. stop_speaking)."""
        self._control_callback = callback

    async def _drain_queue(self) -> None:
        """Background task: pull enqueued frames and broadcast to all clients."""
        while self._running and not self._stopped:
            try:
                message = await asyncio.wait_for(self._send_queue.get(), timeout=1.0)
            except asyncio.TimeoutError:
                continue
            if message is None:
                break
            await self._broadcast(message)

    async def _broadcast(self, message: str) -> None:
        """Send a frame to every connected overlay; reap dead connections."""
        if not self._clients:
            # No overlay connected - frame is just dropped here (already buffered/
            # dropped on queue overflow). Core never blocks on this.
            return
        dead = []
        for ws in list(self._clients):
            try:
                await ws.send(message)
            except (ConnectionClosed, Exception):
                dead.append(ws)
        if dead:
            with self._clients_lock:
                for ws in dead:
                    self._clients.discard(ws)


@lru_cache(maxsize=1)
def get_ws_server() -> OverlayWebSocketServer:
    """Get the singleton OverlayWebSocketServer instance."""
    return OverlayWebSocketServer()

```

## FILE: nexus_ui/webview_app.py
```py
"""
NEXUS AI v4.0 - Web UI (pywebview) entry
Serves the Vite-built frontend or connects to dev server.
"""

import argparse
import ctypes
import hashlib
import logging
import shutil
import sys
from pathlib import Path
from typing import Optional, Tuple

try:
    import webview  # type: ignore
except Exception:
    webview = None  # type: ignore

logger = logging.getLogger("nexus.ui.webview")

WDA_NONE = 0x00000000
WDA_EXCLUDEFROMCAPTURE = 0x00000011

DEFAULT_WS_URL = "ws://127.0.0.1:8765/nexus/overlay"
DEFAULT_BG_COLOR = "#050a14"

_ACTIVE_WINDOW = None
_STEALTH_ENABLED = False


def summon_overlay(hwnd: Optional[int] = None) -> dict:
    """Promote the overlay window to HWND_TOPMOST without stealing keyboard focus."""
    if sys.platform != "win32":
        return {"supported": False, "summoned": False, "reason": "win32_only"}
    target_hwnd = hwnd if hwnd is not None else _resolve_window_hwnd(_ACTIVE_WINDOW)
    if not target_hwnd:
        return {"supported": True, "summoned": False, "reason": "hwnd_not_found"}
    try:
        import ctypes

        user32 = ctypes.windll.user32
        SW_SHOWNOACTIVATE = 4
        HWND_TOPMOST = -1
        SWP_NOSIZE = 0x0001
        SWP_NOMOVE = 0x0002
        SWP_NOACTIVATE = 0x0010
        SWP_SHOWWINDOW = 0x0040

        if user32.IsIconic(int(target_hwnd)) or not user32.IsWindowVisible(int(target_hwnd)):
            user32.ShowWindow(int(target_hwnd), SW_SHOWNOACTIVATE)
        ok = bool(
            user32.SetWindowPos(
                int(target_hwnd),
                HWND_TOPMOST,
                0,
                0,
                0,
                0,
                SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_SHOWWINDOW,
            )
        )
        return {"supported": True, "summoned": ok, "hwnd": int(target_hwnd)}
    except Exception as exc:
        return {"supported": False, "summoned": False, "reason": str(exc)}


def demote_overlay(hwnd: Optional[int] = None, always_on_top: Optional[bool] = None) -> dict:
    """Drop the overlay window behind active apps unless always_on_top is locked True."""
    if always_on_top is None:
        cfg = _load_overlay_config()
        always_on_top = bool(getattr(cfg, "always_on_top", False))
    if always_on_top:
        return {"supported": True, "demoted": False, "reason": "always_on_top_locked"}
    if sys.platform != "win32":
        return {"supported": False, "demoted": False, "reason": "win32_only"}
    target_hwnd = hwnd if hwnd is not None else _resolve_window_hwnd(_ACTIVE_WINDOW)
    if not target_hwnd:
        return {"supported": True, "demoted": False, "reason": "hwnd_not_found"}
    try:
        import ctypes

        user32 = ctypes.windll.user32
        HWND_NOTOPMOST = -2
        HWND_BOTTOM = 1
        SWP_NOSIZE = 0x0001
        SWP_NOMOVE = 0x0002
        SWP_NOACTIVATE = 0x0010

        user32.SetWindowPos(
            int(target_hwnd),
            HWND_NOTOPMOST,
            0,
            0,
            0,
            0,
            SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE,
        )
        ok = bool(
            user32.SetWindowPos(
                int(target_hwnd),
                HWND_BOTTOM,
                0,
                0,
                0,
                0,
                SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE,
            )
        )
        return {"supported": True, "demoted": ok, "hwnd": int(target_hwnd)}
    except Exception as exc:
        return {"supported": False, "demoted": False, "reason": str(exc)}


def set_stealth_mode(enabled: bool) -> bool:
    """
    Apply or clear Windows screen-share concealment (`SetWindowDisplayAffinity`)
    on the active HUD window. Gracefully returns False (no-op) on non-Windows.
    """
    global _STEALTH_ENABLED
    hwnd = _resolve_window_hwnd(_ACTIVE_WINDOW)
    res = set_window_stealth(hwnd, bool(enabled))
    _STEALTH_ENABLED = bool(res.get("enabled", False))
    return bool(res.get("supported") and res.get("enabled") == bool(enabled))


def set_window_stealth(hwnd: Optional[int], enabled: bool) -> dict:
    """
    Toggle Windows screen-share concealment (`WDA_EXCLUDEFROMCAPTURE = 0x00000011`).
    Gracefully returns a non-supported no-op dict on non-Windows platforms.
    """
    if sys.platform != "win32":
        return {
            "supported": False,
            "enabled": False,
            "platform": sys.platform,
            "reason": "SetWindowDisplayAffinity is Windows-only",
        }
    if not hwnd:
        return {
            "supported": True,
            "enabled": False,
            "platform": "win32",
            "reason": "Window handle unavailable",
        }
    try:
        affinity = WDA_EXCLUDEFROMCAPTURE if enabled else WDA_NONE
        ok = bool(ctypes.windll.user32.SetWindowDisplayAffinity(int(hwnd), affinity))
        return {
            "supported": True,
            "enabled": bool(enabled and ok),
            "platform": "win32",
            "hwnd": int(hwnd),
        }
    except Exception as exc:
        logger.debug("SetWindowDisplayAffinity failed: %s", exc)
        return {
            "supported": False,
            "enabled": False,
            "platform": "win32",
            "reason": str(exc),
        }


def _resolve_window_hwnd(window) -> Optional[int]:
    """Best-effort native HWND resolution for WinForms/WebView2 windows."""
    if sys.platform != "win32" or window is None:
        return None
    try:
        native = getattr(window, "native", None)
        handle = getattr(native, "Handle", None)
        if handle is not None:
            to_int = getattr(handle, "ToInt64", None)
            return int(to_int()) if callable(to_int) else int(handle)
    except Exception:
        pass
    try:
        title = str(getattr(window, "title", "NEXUS") or "NEXUS")
        hwnd = ctypes.windll.user32.FindWindowW(None, title)
        return int(hwnd) if hwnd else None
    except Exception:
        return None


def _get_frontend_dist() -> Path:
    """Locate the built frontend/dist directory across dev and PyInstaller builds."""
    candidates = []
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        candidates.append(Path(meipass) / "frontend" / "dist")
    if getattr(sys, "frozen", False):
        exe_dir = Path(sys.executable).resolve().parent
        candidates.append(exe_dir / "frontend" / "dist")
        candidates.append(exe_dir / "_internal" / "frontend" / "dist")
    candidates.append(Path(__file__).resolve().parent.parent / "frontend" / "dist")

    for candidate in candidates:
        if (candidate / "index.html").exists():
            return candidate
    return candidates[-1]


def _load_overlay_config():
    """Load OverlayConfig safely, returning None on import/config error."""
    try:
        from nexus_overlay.config import get_overlay_config

        return get_overlay_config()
    except Exception as e:
        logger.debug("Using default window settings (config unavailable): %s", e)
        return None


def _get_screen_bounds() -> Tuple[int, int]:
    """Return primary screen (width, height) with fallback."""
    try:
        import screeninfo

        monitors = screeninfo.get_monitors()
        if monitors:
            primary = next((m for m in monitors if getattr(m, "is_primary", False)), monitors[0])
            return int(primary.width), int(primary.height)
    except Exception:
        pass

    if sys.platform == "win32":
        try:
            user32 = ctypes.windll.user32
            return int(user32.GetSystemMetrics(0)), int(user32.GetSystemMetrics(1))
        except Exception:
            pass
    return 1280, 720


def _calculate_window_position(
    width: int, height: int, cfg_x: Optional[int], cfg_y: Optional[int]
) -> Tuple[int, int]:
    """Resolve initial window position (saved config clamped on-screen, else bottom-right)."""
    screen_w, screen_h = _get_screen_bounds()
    if cfg_x is not None and cfg_y is not None:
        clamped_x = max(0, min(int(cfg_x), max(0, screen_w - width)))
        clamped_y = max(0, min(int(cfg_y), max(0, screen_h - height)))
        return clamped_x, clamped_y

    x = max(0, screen_w - width - 24)
    y = max(0, screen_h - height - 64)
    return x, y


class _WindowApi:
    """JS-callable window controls exposed via window.pywebview.api."""

    def __init__(self, initial_stealth: bool = False) -> None:
        self._window = None
        self._stealth_enabled = initial_stealth

    def bind(self, window) -> None:
        self._window = window

    def minimize(self) -> None:
        if self._window is not None:
            self._window.minimize()

    def close(self) -> None:
        if self._window is not None:
            self._window.destroy()

    def toggle_stealth(self, enabled: Optional[bool] = None) -> dict:
        """Toggle or explicitly set Windows screen-share concealment."""
        target = (not self._stealth_enabled) if enabled is None else bool(enabled)
        hwnd = _resolve_window_hwnd(self._window)
        res = set_window_stealth(hwnd, target)
        if res.get("supported"):
            self._stealth_enabled = bool(res.get("enabled"))
        else:
            self._stealth_enabled = False
        return res

    def get_stealth_status(self) -> dict:
        return {
            "supported": sys.platform == "win32",
            "enabled": self._stealth_enabled,
            "platform": sys.platform,
        }

    def summon_overlay(self) -> dict:
        hwnd = _resolve_window_hwnd(self._window)
        return summon_overlay(hwnd=hwnd)

    def demote_overlay(self) -> dict:
        hwnd = _resolve_window_hwnd(self._window)
        return demote_overlay(hwnd=hwnd)


def _compute_dist_stamp(dist: Path) -> str:
    """Compute a compact signature of built frontend assets to detect UI updates."""
    h = hashlib.sha256()
    if dist.exists():
        files = sorted(p for p in dist.rglob("*") if p.is_file())
        for p in files[:64]:
            try:
                st = p.stat()
                rel = str(p.relative_to(dist)).replace("\\", "/")
                h.update(f"{rel}:{st.st_size}:{st.st_mtime_ns};".encode("utf-8"))
            except OSError:
                continue
    return h.hexdigest()[:16]


def _bust_stale_webview_cache(dist: Path, storage_dir: Path) -> bool:
    """Clear stale WebView2 cache automatically whenever frontend/dist changes."""
    stamp_file = storage_dir / ".dist_stamp"
    current = _compute_dist_stamp(dist)
    prev = ""
    try:
        if stamp_file.exists():
            prev = stamp_file.read_text(encoding="utf-8", errors="ignore").strip()
    except OSError:
        prev = ""
    if prev == current:
        return False

    cache_subdirs = (
        storage_dir / "EBWebView" / "Default" / "Cache",
        storage_dir / "EBWebView" / "Default" / "Code Cache",
        storage_dir / "EBWebView" / "Default" / "Service Worker",
        storage_dir / "EBWebView" / "Default" / "GPUCache",
    )
    for sub in cache_subdirs:
        if sub.exists():
            shutil.rmtree(sub, ignore_errors=True)
    # Also remove top-level stale cache entries while keeping Preferences/Cookies intact if valid
    for entry in storage_dir.iterdir():
        if entry.name == ".dist_stamp":
            continue
        if entry.is_dir() and "cache" in entry.name.lower():
            shutil.rmtree(entry, ignore_errors=True)
    try:
        stamp_file.write_text(current, encoding="utf-8")
    except OSError:
        pass
    logger.info("Cleared stale WebView2 cache for updated frontend/dist (%s)", current)
    return True


def run_webui(dev: bool = False, debug: bool = False, stealth: Optional[bool] = None) -> int:
    if webview is None:
        raise RuntimeError("pywebview is required")

    cfg = _load_overlay_config()
    if stealth is None:
        try:
            from nexus_config.runtime_spec import load_runtime_spec

            stealth = bool(load_runtime_spec().tools_and_memory.ui.stealth_mode)
        except Exception:
            stealth = False
    width = int(getattr(cfg, "window_width", 380) or 380)
    height = int(getattr(cfg, "window_height", 560) or 560)
    frameless = bool(getattr(cfg, "frameless", True))
    on_top = bool(getattr(cfg, "always_on_top", False))
    win_x, win_y = _calculate_window_position(
        width,
        height,
        getattr(cfg, "window_x", None),
        getattr(cfg, "window_y", None),
    )

    api = _WindowApi(initial_stealth=bool(stealth))
    dist = _get_frontend_dist()

    if dev:
        url = "http://localhost:5173"
        use_http_server = False
    else:
        index = dist / "index.html"
        if not index.exists():
            raise FileNotFoundError(
                f"Frontend build not found at {index}. Run 'npm run build' in frontend/"
            )
        # Pass filesystem path (not file:///) so pywebview's local BottleServer
        # serves the Vite ES-module bundle over HTTP without CORS/file-origin blocks.
        url = str(index)
        use_http_server = True

    # Note: Keep transparent=False and easy_drag=False on Windows WinForms/WebView2.
    # WinForms transparent=True uses TransparencyKey color-keying, which makes
    # transparent/translucent regions click-through at the OS hit-test level,
    # and easy_drag=True intercepts mousedown across the whole window.
    window = webview.create_window(
        "NEXUS",
        url,
        js_api=api,
        width=width,
        height=height,
        x=win_x,
        y=win_y,
        frameless=frameless,
        easy_drag=False,
        transparent=False,
        background_color=DEFAULT_BG_COLOR,
        on_top=on_top,
        resizable=True,
        min_size=(320, 440),
        text_select=True,
        focus=True,
    )
    api.bind(window)
    global _ACTIVE_WINDOW
    _ACTIVE_WINDOW = window

    if stealth:
        def _apply_initial_stealth() -> None:
            api.toggle_stealth(True)

        try:
            window.events.shown += _apply_initial_stealth
        except Exception:
            pass

    if cfg is not None:
        def _on_moved(x: int, y: int) -> None:
            try:
                cfg.window_x = int(x)
                cfg.window_y = int(y)
                cfg.save()
            except Exception:
                pass

        try:
            window.events.moved += _on_moved
        except Exception:
            pass

    storage_dir = Path.home() / ".nexus_ai" / "overlay_storage"
    storage_dir.mkdir(parents=True, exist_ok=True)
    _bust_stale_webview_cache(dist, storage_dir)

    def _on_closing():
        try:
            from nexus_memory.memory_store import get_memory_store
            import concurrent.futures
            import asyncio
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                future = pool.submit(asyncio.run, get_memory_store().distill_and_delete_session())
                future.result(timeout=4.0)
        except Exception:
            pass

    try:
        window.events.closing += _on_closing
    except Exception:
        pass

    webview.start(
        debug=debug,
        http_server=use_http_server,
        private_mode=False,
        storage_path=str(storage_dir),
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="NEXUS Web UI (pywebview)")
    parser.add_argument(
        "--dev",
        action="store_true",
        help="Run in dev mode (connect to Vite dev server)",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable pywebview devtools/debug mode",
    )
    parser.add_argument(
        "--stealth",
        action="store_true",
        help="Enable screen-share concealment (Windows WDA_EXCLUDEFROMCAPTURE)",
    )
    args = parser.parse_args()
    try:
        return run_webui(dev=args.dev, debug=args.debug, stealth=True if args.stealth else None)
    except Exception as e:
        print(f"Failed to start web UI: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

```

## FILE: nexus_tools/registry.py
```py
"""
NEXUS AI v4.0 — Tool registry + plugin loader + watchdog.

Central tool registry managing the 12 canonical built-in tools and dynamically
loaded plugins. Supports hot-reload via watchdog file monitoring.

Key responsibilities:
  1. Register the 12 canonical tools at boot
  2. Load and register plugins from APP_ROOT/plugins/
  3. Watch for file changes and hot-reload plugins
  4. Provide tool listing for the LLM system prompt
  5. Route tool calls to the correct implementation
  6. Enforce tool-level security checks
  7. Risk classification + UndoJournal + ApprovalStore integration (Upgrade #4)
"""

import asyncio
import contextvars
import importlib
import importlib.util
import inspect
import json
import logging
import sys
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional, Dict, Any, List, Callable, Awaitable, Set, Tuple, Union, get_args, get_origin, get_type_hints
from functools import lru_cache

from nexus_config.settings import get_settings, APP_ROOT
from nexus_config.audit_logger import get_audit_logger
from nexus_brain.service_lifecycle import ServiceBase
from nexus_brain.action_policy import ActionRiskClassifier
from nexus_brain.approval_store import (
    get_approval_store,
    TIER_HIGH,
    DECISION_ALWAYS_APPROVE,
    DECISION_ALWAYS_DENY,
)

logger = logging.getLogger("nexus.registry")

_UI_OPERATION_TOOLS: Set[str] = {"desktop_automation", "screen_probe", "window_manager"}
_CONFIRM_KEYWORDS: Tuple[str, ...] = ("delete", "remove", "send", "email")
CANONICAL_LLM_TOOLS: Tuple[str, ...] = (
    "open_application",
    "desktop_automation",
    "screen_probe",
    "file_manager",
    "run_system_command",
    "python_interpreter",
    "web_tools",
    "device_control",
    "knowledge_memory",
    "personal_ops",
    "mcp_bridge",
    "task_runner",
)
_VALID_TOOL_ACTIONS: Dict[str, Tuple[str, ...]] = {
    "task_runner": (
        "spawn", "watch", "status", "pause", "resume", "cancel", "recall",
        "list_routines", "compile_routine", "run_routine", "delete_routine",
        "sandbox_start", "sandbox_stop",
    ),
    "file_manager": (
        "read", "write", "copy", "move", "delete", "list", "search",
        "mkdir", "exists", "info", "apply_patch", "undo", "undo_history",
    ),
    "web_tools": ("search", "fetch", "http_request", "weather", "browser_ghost", "cdp_status", "launch_debug_browser"),
    "personal_ops": ("remind", "reminder", "minutes", "schedule", "chief_of_staff", "focus_guard", "email", "calendar", "approval", "undo", "undo_history"),
    "device_control": (
        "media", "brightness", "lock_pc", "app_usage", "startup_apps",
        "set_startup_app", "clean_temp_files", "find_user_files", "system_monitor",
    ),
    "knowledge_memory": (
        "add_entity", "add_relation", "neighbors", "query", "search", "delete",
        "remember", "recall", "forget", "profile_read", "profile_add",
        "profile_update", "profile_remove", "vector_recall", "clipboard_read",
        "clipboard_write", "session_recall", "permanent_recall", "task_recall",
    ),
    "mcp_bridge": ("connect", "disconnect", "list", "call", "health"),
}

# Internal legacy callers resolve to a canonical tool without registering a
# duplicate top-level name or inflating list_tools().
_LEGACY_TOOL_ALIASES: Dict[str, Tuple[str, Dict[str, Any]]] = {
    "system_monitor": ("device_control", {"action": "system_monitor"}),
    "window_manager": ("desktop_automation", {}),
}


def _json_schema_for_type(annotation: Any) -> Dict[str, Any]:
    """Translate common Python annotations into a compact JSON Schema node."""
    origin = get_origin(annotation)
    args = get_args(annotation)
    if origin is Union:
        non_none = [arg for arg in args if arg is not type(None)]
        return _json_schema_for_type(non_none[0]) if non_none else {"type": "string"}
    if origin in (list, List):
        item_type = args[0] if args else str
        return {"type": "array", "items": _json_schema_for_type(item_type)}
    if origin in (dict, Dict):
        return {"type": "object"}
    if annotation in (str,):
        return {"type": "string"}
    if annotation in (int,):
        return {"type": "integer"}
    if annotation in (float,):
        return {"type": "number"}
    if annotation in (bool,):
        return {"type": "boolean"}
    if annotation in (list, List):
        return {"type": "array", "items": {"type": "string"}}
    if annotation in (dict, Dict):
        return {"type": "object"}
    return {"type": "string"}


_ASYNC_UI_LOCK_DEPTH: contextvars.ContextVar[int] = contextvars.ContextVar(
    "nexus_ui_lock_depth", default=0
)


class SharedUILock:
    """
    Cross-thread + cross-event-loop UI serialization lock.
    Serializes concurrent UI operations across TaskPlanner, ToolRegistry, and
    WebSocket server threads without `bound to a different event loop` errors,
    while allowing safe re-entry within the same async task or OS thread.
    """

    def __init__(self) -> None:
        self._raw = threading.Lock()
        self._meta_lock = threading.Lock()
        self._sync_owner: Optional[int] = None
        self._sync_depth: int = 0

    def acquire(self, blocking: bool = True, timeout: float = -1) -> bool:
        tid = threading.get_ident()
        with self._meta_lock:
            if self._sync_owner == tid:
                self._sync_depth += 1
                return True
        ok = self._raw.acquire(blocking, timeout) if timeout >= 0 else self._raw.acquire(blocking)
        if ok:
            with self._meta_lock:
                self._sync_owner = tid
                self._sync_depth = 1
        return ok

    def release(self) -> None:
        with self._meta_lock:
            if self._sync_depth > 1 and self._sync_owner == threading.get_ident():
                self._sync_depth -= 1
                return
            self._sync_owner = None
            self._sync_depth = 0
        self._raw.release()

    def locked(self) -> bool:
        return self._raw.locked()

    def __enter__(self):
        self.acquire()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.release()

    async def __aenter__(self):
        depth = _ASYNC_UI_LOCK_DEPTH.get()
        if depth > 0:
            _ASYNC_UI_LOCK_DEPTH.set(depth + 1)
            return self
        await asyncio.to_thread(self._raw.acquire)
        _ASYNC_UI_LOCK_DEPTH.set(1)
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        depth = _ASYNC_UI_LOCK_DEPTH.get()
        if depth > 1:
            _ASYNC_UI_LOCK_DEPTH.set(depth - 1)
            return
        _ASYNC_UI_LOCK_DEPTH.set(0)
        self._raw.release()


SHARED_UI_LOCK: SharedUILock = SharedUILock()


def extract_tool_description(tool_func: Any) -> str:
    """
    Extract a non-empty single-line description from a plain callable
    (checking `.description`, `.func.__doc__`, then `.__doc__`).
    """
    raw = ""
    desc_attr = getattr(tool_func, "description", None)
    if isinstance(desc_attr, str) and desc_attr.strip():
        raw = desc_attr
        if " - " in raw:
            raw = raw.split(" - ", 1)[1]
    if not raw.strip():
        inner = getattr(tool_func, "func", None)
        if inner is not None and isinstance(getattr(inner, "__doc__", None), str):
            raw = inner.__doc__ or ""
    if not raw.strip() and isinstance(getattr(tool_func, "__doc__", None), str):
        raw = tool_func.__doc__ or ""
    for line in raw.strip().splitlines():
        s = line.strip()
        if s:
            return s[:200]
    return ""


def is_tool_output_success(output: Any) -> Tuple[bool, Optional[str]]:
    """
    Determine whether any tool output (JSON string, dict, or plain text) represents
    success or failure, handling tools with or without an explicit `"success"` key.
    """
    if output is None:
        return False, "Tool returned None"

    parsed: Any = None
    if isinstance(output, dict):
        parsed = output
    elif isinstance(output, str):
        stripped = output.strip()
        if not stripped:
            return False, "Tool returned empty output"
        if stripped.startswith("{") or stripped.startswith("["):
            try:
                parsed = json.loads(stripped)
            except (json.JSONDecodeError, TypeError):
                parsed = None
    if isinstance(parsed, dict):
        if parsed.get("success") is False or parsed.get("ok") is False:
            return False, str(parsed.get("error") or parsed.get("result") or "Tool reported failure")
        status_val = str(parsed.get("status", "")).strip().lower()
        if status_val in ("error", "failed", "failure", "blocked"):
            return False, str(parsed.get("error") or f"Tool status={status_val}")
        err_val = parsed.get("error")
        if err_val and parsed.get("success") is not True:
            return False, str(err_val)
        rc = parsed.get("returncode")
        if rc not in (0, None) and parsed.get("success") is not True:
            return False, str(err_val or f"returncode={rc}")
        return True, None

    text = str(output).strip()
    low = text.lower()
    if low.startswith(("error:", "failed:", "exception:", "traceback (most recent call last)", "blocked:")):
        return False, text[:200]
    return True, None


# ─── Tool Execution Context ────────────────────────────────────────────────────

@dataclass
class ToolExecutionContext:
    """
    Context for a tool execution with progress tracking.
    
    Allows tools to report progress during long-running operations.
    """
    execution_id: str
    tool_name: str
    input_data: Dict[str, Any]
    start_time: float
    progress_callback: Optional[Callable[[float, str], Awaitable[None]]] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    async def report_progress(self, progress: float, message: str = "") -> None:
        """Report progress (0.0 to 1.0)."""
        if self.progress_callback:
            await self.progress_callback(min(1.0, max(0.0, progress)), message)


@dataclass
class ToolExecutionResult:
    """Result of a tool execution."""
    success: bool
    result: Any = None
    error: Optional[str] = None
    duration_ms: float = 0.0
    execution_id: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)


# ─── Plugin Metadata ──────────────────────────────────────────────────────────

@dataclass
class PluginMetadata:
    """
    Metadata for a registered plugin or tool.
    
    Fields:
        name: Tool function name (snake_case).
        description: One-sentence description for LLM selection.
        source: "builtin" | "plugin" | "synthesized".
        version: Semantic version string.
        author: Plugin author name.
        tags: List of category keywords.
        module_path: Python module path.
        is_ui_operation: True if this tool uses PyAutoGUI (needs serialization).
        requires_confirmation: True if destructive (delete, send email, etc.).
        needs_network: True if this tool makes network requests.
        added_at: ISO timestamp of registration.
    """
    name: str
    description: str
    source: str  # "builtin" | "plugin" | "synthesized"
    version: str = "1.0.0"
    author: str = "NEXUS AI"
    tags: List[str] = field(default_factory=list)
    module_path: str = ""
    is_ui_operation: bool = False
    requires_confirmation: bool = False
    needs_network: bool = False
    added_at: str = ""


# ─── Tool Registry ────────────────────────────────────────────────────────────

class ToolRegistry(ServiceBase):
    """
    Central tool registry for NEXUS AI.
    
    Built-in helpers, plugins, and synthesized tools register here. Only the
    canonical core surface and typed MCP tools are exposed to LLM consumers.
    The registry provides:
      - Tool lookup by name
      - Tool execution with error handling and progress tracking
      - Tool listing formatted for LLM system prompt
      - Plugin hot-reload via watchdog
    
    Usage:
        registry = get_tool_registry()
        async with registry.lifespan():
            registry.register(my_tool_func, source="plugin")
            result = await registry.execute("file_manager", {"path": "/tmp"})
            tools_list = registry.format_for_prompt()
    """
    CANONICAL_TOOL_NAMES = CANONICAL_LLM_TOOLS
    
    def __init__(self):
        super().__init__("tool_registry")
        self._settings = get_settings()
        self._audit_logger = get_audit_logger()
        
        # Tool storage
        self._tools: Dict[str, Callable] = {}
        self._metadata: Dict[str, PluginMetadata] = {}
        self._lock = threading.RLock()
        self._builtin_load_lock = threading.Lock()
        self._builtins_loaded = False
        self._tool_schemas: Dict[str, Dict[str, Any]] = {}
        
        # Watchdog for plugin hot-reload
        self._watchdog_running = False
        self._watchdog_thread: Optional[threading.Thread] = None
        self._last_reload_times: Dict[str, float] = {}
        
        # Unified UI automation lock shared with TaskPlanner & WebSocket threads
        self._ui_lock = SHARED_UI_LOCK
        
        # Track tool sources for audit
        self._tool_sources: Dict[str, str] = {}
        
        # Lazy import state for tools/tool modules
        self._tool_modules: Dict[str, Any] = {}
        
        # Execution tracking
        self._active_executions: Dict[str, ToolExecutionContext] = {}
        self._execution_history: List[ToolExecutionResult] = []
        self._max_history = 100
        self._retriever = None
    
    # ── Tool Registration ─────────────────────────────────────────────────
    
    def register(
        self,
        tool_func: Callable,
        source: str = "builtin",
        metadata: Optional[PluginMetadata] = None,
    ) -> None:
        """
        Register a tool function in the registry.
        
        Args:
            tool_func: A plain Python callable with a docstring and type hints.
            source: "builtin" | "plugin" | "synthesized".
            metadata: Optional PluginMetadata. Generated if not provided.
        
        Raises:
            ValueError: If tool_func has no name or a tool with that name is
                       already registered from a different source.
        """
        import datetime
        
        # If metadata is provided with a name, use that (most authoritative)
        if metadata and metadata.name:
            name = metadata.name
        else:
            name = getattr(tool_func, "name", None) or getattr(tool_func, "__name__", None)
        
        if not name:
            raise ValueError("Tool function must have a __name__ attribute or metadata with a name.")
        
        description = (
            metadata.description.strip()[:200]
            if (metadata and metadata.description and metadata.description.strip())
            else extract_tool_description(tool_func)
        )
        if not description or description == "No description available":
            raise ValueError(
                f"Tool '{name}' has an empty description/docstring; refusing silent blank registration."
            )

        with self._lock:
            # Check conflicts
            existing = self._metadata.get(name)
            if existing and existing.source != source and source != "synthesized":
                logger.warning(
                    "Tool '%s' already registered from source '%s'. Overwriting from '%s'.",
                    name, existing.source, source,
                )

            self._tools[name] = tool_func
            self._tool_sources[name] = source
            self._retriever = None

            is_ui_default = (
                name in _UI_OPERATION_TOOLS
                or any(k in description.lower() for k in ("click", "type", "screenshot", "mouse"))
            )
            needs_confirm_default = any(k in name.lower() for k in _CONFIRM_KEYWORDS)

            if metadata:
                if not metadata.is_ui_operation and is_ui_default:
                    metadata.is_ui_operation = True
                if not metadata.requires_confirmation and needs_confirm_default:
                    metadata.requires_confirmation = True
                if not metadata.module_path:
                    metadata.module_path = getattr(getattr(tool_func, "func", tool_func), "__module__", "unknown")
                if not metadata.added_at:
                    metadata.added_at = datetime.datetime.now().isoformat()
                self._metadata[name] = metadata
            else:
                self._metadata[name] = PluginMetadata(
                    name=name,
                    description=description[:200],
                    source=source,
                    module_path=getattr(getattr(tool_func, "func", tool_func), "__module__", "unknown"),
                    is_ui_operation=is_ui_default,
                    requires_confirmation=needs_confirm_default,
                    added_at=datetime.datetime.now().isoformat(),
                )

            logger.info("Registered tool '%s' (source=%s)", name, source)
    
    def unregister(self, name: str) -> bool:
        """
        Remove a tool from the registry.
        
        Args:
            name: Tool name to unregister.
        
        Returns:
            True if tool was found and removed.
        """
        with self._lock:
            if name in self._tools:
                del self._tools[name]
                self._metadata.pop(name, None)
                self._tool_sources.pop(name, None)
                self._tool_schemas.pop(name, None)
                logger.info("Unregistered tool '%s'", name)
                return True
            return False
    
    @staticmethod
    def _resolve_legacy_alias(
        tool_name: str, tool_input: Dict[str, Any]
    ) -> Tuple[str, Dict[str, Any]]:
        """Resolve an internal legacy call without exposing another tool."""
        alias = _LEGACY_TOOL_ALIASES.get(tool_name)
        if alias is None:
            return tool_name, tool_input
        canonical, defaults = alias
        merged = dict(defaults)
        merged.update(tool_input)
        return canonical, merged

    def get_tool(self, name: str) -> Optional[Callable]:
        """Get a registered canonical or dynamic tool function by name."""
        with self._lock:
            return self._tools.get(name)
    
    def get_metadata(self, name: str) -> Optional[PluginMetadata]:
        """Get metadata for a tool by name."""
        with self._lock:
            return self._metadata.get(name)

    def set_tool_schema(self, name: str, schema: Dict[str, Any]) -> None:
        """Attach a complete JSON Schema to a dynamically registered tool."""
        if not isinstance(schema, dict) or schema.get("type") != "object":
            raise ValueError(f"Tool schema for '{name}' must be an object schema.")
        with self._lock:
            if name not in self._tools:
                raise KeyError(f"Cannot attach a schema to unregistered tool '{name}'.")
            self._tool_schemas[name] = dict(schema)
            self._retriever = None

    def get_tool_schema(self, name: str) -> Dict[str, Any]:
        """Return the full JSON Schema for a registered tool when available."""
        with self._lock:
            custom = self._tool_schemas.get(name)
            if custom is not None:
                return dict(custom)
            tool = self._tools.get(name)
        if tool is None:
            return {}

        schema = getattr(tool, "args_schema", None)
        if schema is not None:
            try:
                raw = schema.schema() if hasattr(schema, "schema") else schema.model_json_schema()
                if isinstance(raw, dict):
                    return raw
            except Exception:
                logger.debug("Could not extract schema for tool %s", name, exc_info=True)
        args = getattr(tool, "args", None)
        if isinstance(args, dict):
            return {"type": "object", "properties": dict(args)}

        fn = getattr(tool, "func", tool)
        try:
            signature = inspect.signature(fn)
        except (TypeError, ValueError):
            return {}
        properties: Dict[str, Dict[str, Any]] = {}
        required: List[str] = []
        try:
            resolved_hints = get_type_hints(fn)
        except Exception:
            resolved_hints = {}
        for param_name, param in signature.parameters.items():
            if param_name in ("self", "args", "kwargs"):
                continue
            annotation = resolved_hints.get(param_name, param.annotation)
            entry = _json_schema_for_type(annotation)
            if param.default is inspect.Parameter.empty:
                required.append(param_name)
            elif param.default is not None and isinstance(
                param.default, (str, int, float, bool)
            ):
                entry["default"] = param.default
            properties[param_name] = entry
        result: Dict[str, Any] = {"type": "object", "properties": properties}
        if required:
            result["required"] = required
        return result

    def list_llm_tool_names(self) -> List[str]:
        """Return the canonical 12 tools plus schema-backed dynamic MCP tools."""
        with self._lock:
            core = [name for name in CANONICAL_LLM_TOOLS if name in self._tools]
            dynamic = [
                name
                for name, metadata in self._metadata.items()
                if metadata.source == "plugin"
                and name in self._tool_schemas
                and name not in CANONICAL_LLM_TOOLS
            ]
        return core + sorted(dynamic)
    
    def list_tools(self, source: Optional[str] = None) -> List[str]:
        """
        List registered tool names.
        
        Args:
            source: Filter by source ("builtin", "plugin", "synthesized").
                   None returns all tools.
        
        Returns:
            Sorted list of tool names.
        """
        if not self._builtins_loaded:
            self.load_builtin_tools()
        with self._lock:
            if source:
                return sorted([
                    name for name, src in self._tool_sources.items()
                    if src == source
                ])
            return sorted(self._tools.keys())
    
    def tool_count(self) -> int:
        """Return the total number of registered tools."""
        with self._lock:
            return len(self._tools)
    
    # ── Tool Execution ────────────────────────────────────────────────────
    
    async def execute(
        self,
        tool_name: str,
        tool_input: Dict[str, Any],
        is_ui: bool = False,
    ) -> str:
        """
        Execute a tool by name with the given input.
        
        Handles:
          1. Tool lookup
          2. Risk classification + approval gating
          3. UndoJournal snapshots for reversible writes
          4. UI serialization (lock for UI operations)
          5. Execution with timeout
          6. Error handling and audit logging
        
        Args:
            tool_name: Name of the tool to execute.
            tool_input: Dict of arguments for the tool.
            is_ui: If True, acquires the UI automation lock.
        
        Returns:
            JSON string with "success", "result", "error" keys (and "requires_approval", "action_id", "risk" if pending approval).
        
        Raises:
            KeyError: If tool_name is not found.
            TimeoutError: If execution exceeds SANDBOX_TIMEOUT_SECONDS.
        """
        # Special internal commands
        if tool_name == "__list_tools__":
            return self.format_for_prompt()

        if not isinstance(tool_input, dict):
            return json.dumps({
                "success": False,
                "result": None,
                "error": "Tool input must be a JSON object.",
                "expected_parameters": [],
                "missing_required": [],
            })
        tool_name, tool_input = self._resolve_legacy_alias(tool_name, tool_input)
        tool_func = self.get_tool(tool_name)
        if tool_func is None:
            return json.dumps({
                "success": False,
                "result": None,
                "error": f"Tool '{tool_name}' not found in registry. "
                         f"Available: {', '.join(self.list_tools()[:10])}...",
            })

        # Normalize common LLM argument aliases to match the tool's actual schema
        if isinstance(tool_input, dict):
            tool_input = self._normalize_tool_input(tool_func, tool_input)
        else:
            return json.dumps({
                "success": False,
                "result": None,
                "error": "Tool input must be a JSON object.",
                "expected_parameters": [],
                "missing_required": [],
            })

        validation_error = self._validate_tool_input(tool_name, tool_func, tool_input)
        if validation_error is not None:
            return json.dumps(validation_error)
        
        metadata = self.get_metadata(tool_name)
        requires_confirm = metadata and metadata.requires_confirmation
        is_ui_op = metadata and metadata.is_ui_operation
        
        # ─── Risk Classification & Approval Gating ─────────────────────────────
        action = tool_input.get("action") or tool_input.get("operation") or (
            "run" if tool_name == "run_system_command" else ""
        )
        risk = ActionRiskClassifier.classify(tool_name, action)
        
        # Get approval mode from settings
        approval_mode = "delete_only"
        try:
            from nexus_config.runtime_spec import load_runtime_spec
            spec = load_runtime_spec()
            approval_mode = spec.agents.approval_mode
        except Exception:
            pass
        
        needs_approval = ActionRiskClassifier.requires_approval(
            tool_name, action, approval_mode, tool_input=tool_input
        )
        
        # Check if approval needed
        if needs_approval:
            approval_store = get_approval_store()
            permission_key = f"{tool_name}:{action}"
            tier = TIER_HIGH
            permission = approval_store.get_permission(permission_key)
            if permission is not None:
                if permission.decision == DECISION_ALWAYS_APPROVE:
                    needs_approval = False
                elif permission.decision == DECISION_ALWAYS_DENY:
                    return json.dumps({
                        "success": False,
                        "result": None,
                        "error": "Permission denied by approval memory",
                        "permission_denied": True,
                        "permission_key": permission_key,
                    })
        if needs_approval:
            pending = approval_store.queue_action(
                action_type=f"{tool_name}:{action}",
                description=f"{tool_name}.{action}",
                payload=tool_input,
                permission_key=permission_key,
                tier=tier,
            )
            
            # Emit HUD Approval Diff Card via EventBus/WebSocket
            try:
                from nexus_overlay.core_integration import get_overlay_integration
                integration = get_overlay_integration()
                if hasattr(integration, "_ws_server") and integration._ws_server:
                    integration._ws_server.send_approval_request({
                        "id": pending.id,
                        "action_type": pending.action_type,
                        "description": pending.description,
                        "payload": pending.payload,
                        "permission_key": pending.permission_key,
                        "tier": pending.tier,
                        "created_at": pending.created_at,
                        "expires_at": pending.expires_at,
                    })
            except Exception:
                pass
            
            return json.dumps({
                "success": False,
                "result": None,
                "error": "Awaiting user approval in HUD",
                "requires_approval": True,
                "action_id": pending.id,
                "risk": risk,
                "risk_level": risk,
            })
        
        audit_data = {
            "tool": tool_name,
            "input_keys": list(tool_input.keys()),
            "requires_confirmation": requires_confirm,
            "risk": risk,
        }
        
        start = time.perf_counter()
        
        try:
            # UI serialization
            if is_ui or is_ui_op:
                async with self._ui_lock:
                    result = await self._call_tool(tool_func, tool_input)
            else:
                result = await self._call_tool(tool_func, tool_input)
            
            duration_ms = (time.perf_counter() - start) * 1000

            # Redact leaked API keys / tokens / OTPs / cards from tool output before returning
            if isinstance(result, str):
                from nexus_tools.security_guard import log_action, redact_secrets

                result = redact_secrets(result)
                try:
                    log_action("registry", tool_name, tool_input, result)
                except Exception as log_exc:
                    logger.error(
                        "Security guard log_action failed for '%s': %s",
                        tool_name,
                        log_exc,
                        exc_info=True,
                    )

            ok_out, out_err = is_tool_output_success(result)
            parsed_verified = False
            try:
                parsed = json.loads(result) if isinstance(result, str) else result
                if isinstance(parsed, dict):
                    parsed_verified = bool(parsed.get("verified", False))
            except Exception:
                parsed_verified = False
            try:
                from nexus_brain.six_clocks import ActionClockRecord, get_six_clocks
                act = str(tool_input.get("action") or tool_input.get("operation") or "")
                get_six_clocks().record(
                    ActionClockRecord(
                        tool=tool_name,
                        action=act,
                        tier=2 if (is_ui or is_ui_op) else 0,
                        provider_slot="registry",
                        dispatch_ms=round(duration_ms, 3),
                        verified=parsed_verified,
                        success=ok_out,
                        zero_llm=False,
                    )
                )
            except Exception:
                pass
            self._audit_logger.log(
                event_type="TOOL_SUCCESS" if ok_out else "TOOL_FAILURE",
                data=audit_data,
                module="nexus_tools.registry",
                function_name=tool_name,
                duration_ms=duration_ms,
                success=ok_out,
                error=out_err,
            )

            return result
        
        except Exception as e:
            duration_ms = (time.perf_counter() - start) * 1000
            try:
                from nexus_brain.six_clocks import ActionClockRecord, get_six_clocks
                act = str(tool_input.get("action") or tool_input.get("operation") or "")
                get_six_clocks().record(
                    ActionClockRecord(
                        tool=tool_name,
                        action=act,
                        tier=2 if (is_ui or is_ui_op) else 0,
                        provider_slot="registry",
                        dispatch_ms=round(duration_ms, 3),
                        verified=False,
                        success=False,
                        zero_llm=False,
                    )
                )
            except Exception:
                pass
            error_msg = f"{type(e).__name__}: {e}"
            
            # Audit failure
            self._audit_logger.log(
                event_type="TOOL_FAILURE",
                data=audit_data,
                module="nexus_tools.registry",
                function_name=tool_name,
                duration_ms=duration_ms,
                success=False,
                error=error_msg,
            )
            
            return json.dumps({
                "success": False,
                "result": None,
                "error": error_msg,
            })
    
    async def _call_tool(
        self,
        tool_func: Callable,
        tool_input: Dict[str, Any],
    ) -> str:
        """
        Call a tool function with the given input.
        
        Handles both synchronous and asynchronous plain Python callables.
        
        Args:
            tool_func: The tool callable.
            tool_input: Dict of arguments.
        
        Returns:
            Tool output as a string.
        """
        # Plain async function
        if asyncio.iscoroutinefunction(tool_func):
            return await tool_func(**tool_input)
        
        # Plain sync function — run in executor
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None, lambda: tool_func(**tool_input)
        )
    
    def execute_sync(
        self,
        tool_name: str,
        tool_input: Dict[str, Any],
    ) -> str:
        """
        Synchronous tool execution (for use in thread pool).
        
        Args:
            tool_name: Name of the tool.
            tool_input: Dict of arguments.
        
        Returns:
            JSON string result.
        """
        if not isinstance(tool_input, dict):
            return json.dumps({"success": False, "error": "Tool input must be a JSON object."})
        tool_name, tool_input = self._resolve_legacy_alias(tool_name, tool_input)
        tool_func = self.get_tool(tool_name)
        if tool_func is None:
            return json.dumps({
                "success": False,
                "error": f"Tool '{tool_name}' not found.",
            })
        
        try:
            if asyncio.iscoroutinefunction(tool_func):
                return asyncio.run(tool_func(**tool_input))
            return tool_func(**tool_input)
        except Exception as e:
            return json.dumps({"success": False, "error": str(e)})
    
    @staticmethod
    def _normalize_tool_input(tool_func: Callable, tool_input: Dict[str, Any]) -> Dict[str, Any]:
        """Map common LLM parameter name variants (e.g. action->operation, filepath->path) to expected params."""
        expected: Set[str] = set()
        schema = getattr(tool_func, "args_schema", None)
        if schema is not None:
            v1 = getattr(schema, "__fields__", None)
            v2 = getattr(schema, "model_fields", None)
            if v1:
                expected = set(v1.keys())
            elif v2:
                expected = set(v2.keys())
        if not expected:
            try:
                expected = set(inspect.signature(getattr(tool_func, "func", tool_func)).parameters.keys())
            except (ValueError, TypeError):
                return tool_input

        normalized = dict(tool_input)
        aliases = (
            ("action", "operation"),
            ("operation", "action"),
            ("app_name", "name"),
            ("filepath", "path"),
            ("file_path", "path"),
            ("dir", "path"),
            ("directory", "path"),
            ("cmd", "command"),
            ("seconds", "duration"),
        )
        for src, dst in aliases:
            if src in normalized and src not in expected and dst in expected and dst not in normalized:
                normalized[dst] = normalized.pop(src)
        return normalized

    def _validate_tool_input(
        self,
        tool_name: str,
        tool_func: Callable,
        tool_input: Dict[str, Any],
    ) -> Optional[Dict[str, Any]]:
        """Return a structured self-correction response for invalid tool arguments."""
        with self._lock:
            has_custom_schema = tool_name in self._tool_schemas
        schema = self.get_tool_schema(tool_name)
        properties = schema.get("properties") if isinstance(schema, dict) else None
        expected = set(properties) if isinstance(properties, dict) else set()
        required = set(schema.get("required", [])) if isinstance(schema, dict) else set()
        fn = getattr(tool_func, "func", tool_func)
        try:
            signature = inspect.signature(fn)
        except (TypeError, ValueError):
            signature = None

        accepts_kwargs = False
        if signature is not None:
            for param_name, param in signature.parameters.items():
                if param.kind == inspect.Parameter.VAR_KEYWORD:
                    accepts_kwargs = True
                    continue
                if param.kind in (
                    inspect.Parameter.VAR_POSITIONAL,
                    inspect.Parameter.POSITIONAL_ONLY,
                ) or param_name in ("self", "args"):
                    continue
                expected.add(param_name)
                if param.default is inspect.Parameter.empty:
                    required.add(param_name)

        if not has_custom_schema and accepts_kwargs:
            unexpected: set[str] = set()
        else:
            unexpected = set(tool_input) - expected
        missing = sorted(name for name in required if name not in tool_input)
        if tool_name == "file_manager" and "path" not in tool_input:
            action_value = tool_input.get("operation", tool_input.get("action"))
            if str(action_value).lower() not in ("undo", "undo_history"):
                missing.append("path")
        valid_actions = _VALID_TOOL_ACTIONS.get(tool_name, ())
        action_value = tool_input.get("action", tool_input.get("operation"))
        invalid_action = bool(
            valid_actions
            and action_value is not None
            and str(action_value).strip().lower() not in valid_actions
        )
        if not unexpected and not missing and not invalid_action:
            return None

        errors = []
        if missing:
            errors.append(f"Missing required parameter(s): {', '.join(missing)}.")
        if unexpected:
            errors.append(f"Unexpected parameter(s): {', '.join(sorted(unexpected))}.")
        if invalid_action:
            errors.append(
                f"Unknown action '{action_value}'. Valid actions: {', '.join(valid_actions)}."
            )
        result: Dict[str, Any] = {
            "success": False,
            "result": None,
            "error": " ".join(errors),
            "expected_parameters": sorted(expected),
            "missing_required": missing,
        }
        if valid_actions:
            result["valid_actions"] = list(valid_actions)
        if unexpected:
            result["unexpected_parameters"] = sorted(unexpected)
        return result

    # ── Prompt Formatting & Top-K Retrieval ─────────────────────────────

    def get_retriever(self):
        """Return lazy hybrid BM25+semantic ToolRetriever bound to this registry."""
        if self._retriever is None:
            from nexus_tools.tool_retriever import ToolRetriever

            self._retriever = ToolRetriever(self)
        return self._retriever

    def retrieve_tools(
        self,
        query: str,
        *,
        top_k: int = 6,
        include_core: bool = True,
        max_tokens: int = 1600,
    ):
        """Retrieve only the top-K relevant tool schemas for *query* within token budget."""
        return self.get_retriever().retrieve(
            query,
            top_k=top_k,
            include_core=include_core,
            max_tokens=max_tokens,
        )

    def format_for_prompt(
        self,
        query: Optional[str] = None,
        *,
        top_k: int = 6,
        max_tokens: int = 1600,
    ) -> str:
        """
        Format registered tools for the LLM system prompt.
        When *query* is given, performs dynamic Top-K hybrid retrieval instead
        of injecting every canonical and MCP schema into every LLM call.
        """
        if query:
            return self.retrieve_tools(query, top_k=top_k, max_tokens=max_tokens).prompt_text

        with self._lock:
            lines = []
            for name in self.list_llm_tool_names():
                meta = self._metadata.get(name)
                func = self._tools[name]
                if meta and meta.description.strip():
                    desc = meta.description.strip()
                else:
                    desc = extract_tool_description(func) or "No description"
                param_sig = ""
                try:
                    sig = inspect.signature(getattr(func, "func", func))
                    parts = []
                    for pname, param in sig.parameters.items():
                        if pname in ("kwargs", "args", "self"):
                            continue
                        parts.append(pname if param.default is inspect.Parameter.empty else f"{pname}?")
                    if parts:
                        param_sig = f"({', '.join(parts[:6])})"
                except (ValueError, TypeError):
                    pass
                lines.append(f"  • {name}{param_sig}: {desc}")
            
            return "\n".join(lines)
    
    def format_for_llm_json(self) -> str:
        """
        Format tools as JSON for LLM tool use.
        
        Returns:
            JSON array of tool descriptors.
        """
        
        with self._lock:
            tools = []
            for name in self.list_llm_tool_names():
                meta = self._metadata.get(name)
                func = self._tools[name]
                
                # Get parameter info from signature or schema
                params: Dict[str, str] = {}
                try:
                    sig = inspect.signature(func)
                    for pname, param in sig.parameters.items():
                        if pname in ("kwargs", "args"):
                            continue
                        annotation = str(param.annotation) if param.annotation != inspect.Parameter.empty else "any"
                        default = f"={param.default}" if param.default != inspect.Parameter.empty else ""
                        params[pname] = f"{annotation}{default}"
                except (ValueError, TypeError):
                    params = {}
                
                tools.append({
                    "name": name,
                    "description": (meta.description.strip() if (meta and meta.description.strip()) else extract_tool_description(func)),
                    "parameters": params,
                    "parameters_json_schema": self.get_tool_schema(name),
                    "source": self._tool_sources.get(name, "unknown"),
                    "is_ui": meta.is_ui_operation if meta else False,
                    "requires_confirmation": meta.requires_confirmation if meta else False,
                })
            
            return json.dumps(tools, indent=2)
    
    # ── Plugin Loading ───────────────────────────────────────────────────
    
    def load_plugins_from_directory(self, plugins_dir: Optional[Path] = None) -> int:
        """
        Load all plugin modules from a directory.
        
        Each plugin module should define a `register(registry)` function.
        
        Args:
            plugins_dir: Directory containing plugin .py files.
                        Defaults to APP_ROOT/plugins/.
        
        Returns:
            Number of plugins successfully loaded.
        """
        if plugins_dir is None:
            plugins_dir = APP_ROOT / "plugins"
        
        if not plugins_dir.exists():
            plugins_dir.mkdir(parents=True, exist_ok=True)
            logger.info("Created plugins directory: %s", plugins_dir)
            return 0
        
        count = 0
        for file_path in sorted(plugins_dir.glob("*.py")):
            if file_path.stem.startswith("_"):
                continue
            
            try:
                self._load_plugin_file(file_path)
                count += 1
            except Exception as e:
                logger.warning("Failed to load plugin '%s': %s", file_path.stem, e)
        
        logger.info("Loaded %d plugins from %s", count, plugins_dir)
        return count
    
    def _load_plugin_file(self, file_path: Path) -> None:
        """
        Load a single plugin file.
        
        The plugin file must define a `register(registry)` function that
        returns a list of PluginMetadata.
        
        Args:
            file_path: Path to the plugin .py file.
        """
        module_name = f"nexus_plugins.{file_path.stem}"
        spec = importlib.util.spec_from_file_location(module_name, file_path)
        if spec is None or spec.loader is None:
            raise ImportError(f"Could not load spec for {file_path}")
        
        module = importlib.util.module_from_spec(spec)
        
        # Remove from cache if previously loaded
        if module_name in sys.modules:
            del sys.modules[module_name]
        
        spec.loader.exec_module(module)
        sys.modules[module_name] = module
        
        # Call register function
        if hasattr(module, "register"):
            register_func = module.register
            if callable(register_func):
                metadatas = register_func(self)
                if isinstance(metadatas, list):
                    for meta in metadatas:
                        if isinstance(meta, PluginMetadata):
                            self.register(
                                self.get_tool(meta.name),
                                source="plugin",
                                metadata=meta,
                            )
                            logger.info("Plugin tool registered: %s", meta.name)
    
    # ── Plugin Watchdog ──────────────────────────────────────────────────
    
    def start_watchdog(self, plugins_dir: Optional[Path] = None) -> None:
        """
        Start a background thread that watches for plugin file changes.
        
        When a plugin file changes, it is automatically reloaded.
        Uses file modification time polling (no inotify dependency).
        
        Args:
            plugins_dir: Directory to watch. Defaults to APP_ROOT/plugins/.
        """
        if self._watchdog_running:
            return
        
        if plugins_dir is None:
            plugins_dir = APP_ROOT / "plugins"
        
        plugins_dir.mkdir(parents=True, exist_ok=True)
        
        self._watchdog_running = True
        self._watchdog_thread = threading.Thread(
            target=self._watchdog_loop,
            args=(plugins_dir,),
            daemon=True,
            name="nexus-plugin-watchdog",
        )
        self._watchdog_thread.start()
        logger.info("Plugin watchdog started for %s", plugins_dir)
    
    def stop_watchdog(self) -> None:
        """Stop the plugin watchdog thread."""
        self._watchdog_running = False
        logger.info("Plugin watchdog stopped.")
    
    def _watchdog_loop(self, plugins_dir: Path) -> None:
        """
        Polling loop for plugin file changes.
        
        Checks file modification times every PLUGIN_RELOAD_DEBOUNCE_SECONDS.
        When a change is detected, reloads the plugin.
        """
        debounce = self._settings.PLUGIN_RELOAD_DEBOUNCE_SECONDS
        
        while self._watchdog_running:
            time.sleep(debounce)
            
            try:
                if not plugins_dir.exists():
                    continue
                
                for file_path in plugins_dir.glob("*.py"):
                    if file_path.stem.startswith("_"):
                        continue
                    
                    mtime = file_path.stat().st_mtime
                    last_time = self._last_reload_times.get(file_path.stem, 0)
                    
                    if mtime > last_time:
                        logger.info("Plugin file changed: %s", file_path.stem)
                        try:
                            self._load_plugin_file(file_path)
                            self._last_reload_times[file_path.stem] = mtime
                        except Exception as e:
                            logger.error("Plugin reload failed for '%s': %s", file_path.stem, e)
            
            except Exception as e:
                logger.debug("Watchdog loop error: %s", e)
    
    # ─── Built-in Tool Loading ────────────────────────────────────────────
    
    def load_builtin_tools(self) -> int:
        """Load built-ins once, serializing concurrent startup attempts."""
        with self._builtin_load_lock:
            if self._builtins_loaded:
                return len(self.list_tools("builtin"))
            loaded = self._load_builtin_tools()
            self._builtins_loaded = True
            return loaded

    def _load_builtin_tools(self) -> int:
        """Register exactly the 12 canonical built-in tools, never helpers."""
        builtin_specs = (
            ("open_application", "nexus_tools.tools.t23_open_application", "open_application"),
            ("desktop_automation", "nexus_tools.tools.t06_desktop_automation", "desktop_automation"),
            ("screen_probe", "nexus_tools.tools.t32_screen_probe", "screen_probe"),
            ("file_manager", "nexus_tools.tools.t02_file_manager", "file_manager"),
            ("run_system_command", "nexus_tools.tools.t01_system_command", "run_system_command"),
            ("python_interpreter", "nexus_tools.tools.t07_python_interpreter", "python_interpreter"),
            ("web_tools", "nexus_tools.tools.t41_core_spine", "web_tools"),
            ("device_control", "nexus_tools.tools.t39_device_control", "device_control"),
            ("knowledge_memory", "nexus_tools.tools.t38_knowledge_graph", "knowledge_memory"),
            ("personal_ops", "nexus_tools.tools.t41_core_spine", "personal_ops"),
            ("mcp_bridge", "nexus_tools.tools.t27_mcp_bridge", "mcp_bridge"),
            ("task_runner", "nexus_tools.tools.t42_task_runner", "task_runner"),
        )
        count = 0
        validation_errors: List[str] = []
        for name, module_name, attr_name in builtin_specs:
            try:
                module = importlib.import_module(module_name)
                func = getattr(module, attr_name)
                if not callable(func):
                    raise TypeError(f"{attr_name} is not callable")
                desc = extract_tool_description(func)
                if not desc:
                    validation_errors.append(f"{name}: empty description")
                    continue
                self.register(
                    func,
                    source="builtin",
                    metadata=PluginMetadata(
                        name=name,
                        description=desc,
                        source="builtin",
                    ),
                )
                count += 1
            except Exception as exc:
                logger.error("Failed to load canonical tool '%s': %s", name, exc, exc_info=True)
                validation_errors.append(f"{name}: module load error ({type(exc).__name__}: {exc})")

        self._validate_tool_schemas(validation_errors)
        logger.info("Loaded %d canonical built-in tools", count)
        return count
    
    def _validate_tool_schemas(self, validation_errors: List[str]) -> None:
        """Validate tool schemas and descriptions at startup."""
        for name in sorted(self._tools.keys()):
            func = self._tools[name]
            meta = self._metadata.get(name)
            
            # Check description
            if meta and meta.description.strip():
                desc = meta.description.strip()
            else:
                desc = extract_tool_description(func)
            
            if not desc or desc == "No description available":
                validation_errors.append(f"{name}: empty description")
            
            if len(desc) > 200:
                validation_errors.append(f"{name}: description too long ({len(desc)} chars)")
            
            # Check for validate_tool_schema function in module
            origin_obj = getattr(func, "func", func)
            module_name = getattr(origin_obj, "__module__", "")
            if module_name:
                try:
                    module = sys.modules.get(module_name)
                    if module and hasattr(module, "validate_tool_schema"):
                        ok, msg = module.validate_tool_schema()
                        if not ok:
                            validation_errors.append(msg)
                except Exception as val_exc:
                    logger.error("validate_tool_schema failed for '%s': %s", name, val_exc, exc_info=True)
                    validation_errors.append(f"{name}: schema validator crashed ({val_exc})")
        
        if validation_errors:
            error_msg = "Tool validation failed:\n" + "\n".join(f"  - {e}" for e in validation_errors)
            logger.error(error_msg)
            raise RuntimeError(error_msg)
        else:
            logger.info("All tool schemas validated successfully")
    
    # ── Service Lifecycle ───────────────────────────────────────────────────
    
    async def _start(self) -> None:
        """Start tool registry - load built-in tools and start watchdog."""
        logger.info("Starting tool registry...")
        self.load_builtin_tools()
        
        if self._settings.PLUGIN_HOT_RELOAD:
            self.start_watchdog()
        
        logger.info("Tool registry ready with %d tools", self.tool_count())
    
    async def _stop(self) -> None:
        """Stop tool registry - stop watchdog."""
        logger.info("Stopping tool registry...")
        self.stop_watchdog()
        logger.info("Tool registry stopped")
    
    async def _health_check(self) -> tuple[bool, str, Dict[str, Any]]:
        """Check registry health."""
        tool_count = self.tool_count()
        if tool_count == 0:
            return False, "No tools registered", {"tool_count": 0}
        
        return True, "Registry healthy", {
            "tool_count": tool_count,
            "builtin_count": len(self.list_tools("builtin")),
            "plugin_count": len(self.list_tools("plugin")),
            "synthesized_count": len(self.list_tools("synthesized")),
            "watchdog_running": self._watchdog_running,
            "active_executions": len(self._active_executions),
        }


@lru_cache(maxsize=1)
def get_tool_registry() -> ToolRegistry:
    """
    Return the singleton ToolRegistry instance.
    
    Returns:
        ToolRegistry: The singleton registry instance.
    """
    return ToolRegistry()

```

## FILE: nexus_tools/screen_probe.py
```py
"""
NEXUS AI v4.0 — Windows UI Automation Screen Probe & Sensitive-Field Guard
Inspired by potlakai/nus-desktop (companion/src/win/probe.ps1 & guide/sensitive.js).

Inspects the active foreground window and its interactive UI controls without
screenshots, while locally refusing password/PIN/CVV/OTP/card fields.

Upgrade #4: Persistent COM STA UIA worker, Set-of-Mark, grounding lock, cursor-free automation.
"""

from __future__ import annotations

import json
import logging
import re
import subprocess
import sys
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from nexus_tools.uia_worker import (
    uia_get_foreground_window,
    uia_list_controls,
    uia_find_control,
    uia_invoke_control,
    uia_set_value,
)

__all__ = [
    "uia_find_control",
    "uia_invoke_control",
    "uia_set_value",
]

_SENSITIVE_RE = re.compile(
    r"\b(password|passcode|passwd|pwd|pin|cvv|cvc|ssn|passport|otp)\b"
    r"|\b(?:card|credit|debit|account|routing|social security|national id|government id|tax id)\s*(?:number|no|num)?\b"
    r"|\b(?:security|verification|one time)\s*code\b",
    re.I,
)

# ─── Set-of-Mark caches (thread-safe) ────────────────────────────────────────

@dataclass
class MarkCache:
    """Thread-safe cache for Set-of-Mark data."""
    mark_map: Dict[int, Dict[str, Any]] = field(default_factory=dict)
    timestamp: float = 0.0
    foreground_hwnd: int = 0
    uia_controls: List[Dict[str, Any]] = field(default_factory=list)
    ocr_boxes: List[Dict[str, Any]] = field(default_factory=list)
    _lock: threading.RLock = field(default_factory=threading.RLock)

_MARK_CACHE = MarkCache()

# Active GeminiLiveSession reference for video push
_ACTIVE_LIVE_SESSION = None


def apply_privacy_masks(image, *, excluded_apps=None, target_hwnd=None, target_app_masking=True):
    """Black out excluded applications and, optionally, pixels outside the target app."""
    if image is None:
        return image
    try:
        from PIL import Image, ImageDraw
        import numpy as np

        pil_image = image if isinstance(image, Image.Image) else Image.fromarray(np.asarray(image))
        result = pil_image.copy().convert("RGB")
        draw = ImageDraw.Draw(result)
        if excluded_apps is None:
            try:
                from nexus_config.runtime_spec import load_runtime_spec
                spec = load_runtime_spec()
                excluded_apps = spec.privacy.excluded_apps
                target_app_masking = spec.privacy.target_app_masking
            except Exception:
                excluded_apps = ["1password", "bitwarden", "keepass", "keepassxc", "authy"]
        excluded = {str(name).strip().lower() for name in (excluded_apps or [
            "1password", "bitwarden", "keepass", "keepassxc", "authy"
        ])}

        if sys.platform == "win32":
            try:
                import ctypes
                import psutil
                user32 = ctypes.windll.user32

                def enum_handler(hwnd, _):
                    try:
                        if not user32.IsWindowVisible(hwnd):
                            return True
                        pid = ctypes.c_ulong()
                        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                        proc = psutil.Process(pid.value)
                        name = (proc.name() or "").lower()
                        rect = ctypes.wintypes.RECT()
                        if user32.GetWindowRect(hwnd, ctypes.byref(rect)):
                            left, top, right, bottom = rect.left, rect.top, rect.right, rect.bottom
                            if any(token in name for token in excluded):
                                draw.rectangle((left, top, right, bottom), fill="black")
                    except Exception:
                        pass
                    return True

                enum_proc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)(enum_handler)
                user32.EnumWindows(enum_proc, None)
            except Exception:
                pass

        if target_hwnd is not None and target_app_masking:
            try:
                import ctypes
                rect = ctypes.wintypes.RECT()
                if ctypes.windll.user32.GetWindowRect(int(target_hwnd), ctypes.byref(rect)):
                    draw.rectangle((0, 0, result.width, result.height), fill="black")
                    draw.rectangle((rect.left, rect.top, rect.right, rect.bottom), fill=None, outline=None)
                    # Reconstruct the outside crop by filling the original inside target region.
                    original = pil_image.copy().convert("RGB")
                    x0, y0 = max(0, rect.left), max(0, rect.top)
                    x1, y1 = min(result.width, rect.right), min(result.height, rect.bottom)
                    result.paste(original.crop((x0, y0, x1, y1)), (x0, y0))
            except Exception:
                pass

        return result if isinstance(image, Image.Image) else np.asarray(result)
    except Exception:
        return image


def set_active_live_session(session) -> None:
    """Register active GeminiLiveSession for annotated frame push."""
    global _ACTIVE_LIVE_SESSION
    _ACTIVE_LIVE_SESSION = session


def is_sensitive_element(element: Dict[str, Any]) -> bool:
    """Locally refuse password/sensitive fields before any model sees them."""
    if not element:
        return False
    if element.get("isPassword") is True or element.get("sensitive") is True:
        return True
    ctype = str(element.get("type", "")).lower()
    if ctype and ctype not in ("edit", "combobox", "textbox", "password"):
        return False
    raw = " ".join(
        str(element.get(k, "") or "") for k in ("name", "label", "automationId")
    )
    normalized = re.sub(r"([a-z])([A-Z])", r"\1 \2", raw).replace("_", " ").replace("-", " ")
    return bool(_SENSITIVE_RE.search(normalized))


_PS_FOREGROUND = r"""
$ErrorActionPreference = 'Stop'
Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
using System.Text;
public static class NxWin {
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetWindowTextW(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  public static string Title(IntPtr h) { var sb = new StringBuilder(512); GetWindowTextW(h, sb, 512); return sb.ToString(); }
  public static uint Pid(IntPtr h) { uint p; GetWindowThreadProcessId(h, out p); return p; }
}
"@
$h = [NxWin]::GetForegroundWindow()
$pidVal = [NxWin]::Pid($h)
$proc = (Get-Process -Id $pidVal -ErrorAction SilentlyContinue).ProcessName
@{ hwnd = $h.ToInt64(); pid = $pidVal; process = $proc; title = [NxWin]::Title($h) } | ConvertTo-Json -Compress
"""


def get_foreground_window() -> Dict[str, Any]:
    """Get foreground window via UIA worker (with PowerShell fallback)."""
    if sys.platform != "win32":
        return {"error": "UI Automation probe is Windows-only"}
    try:
        return uia_get_foreground_window()
    except Exception as e:
        logger = logging.getLogger("nexus.screen_probe")
        logger.warning(f"UIAWorker get_foreground_window failed, falling back to PowerShell: {e}")
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        res = subprocess.run(
            ["powershell", "-NoProfile", "-Command", _PS_FOREGROUND],
            capture_output=True,
            text=True,
            timeout=5,
            creationflags=creationflags,
        )
        if res.returncode != 0 or not res.stdout.strip():
            return {"error": res.stderr.strip() or "Failed to query foreground window"}
        return json.loads(res.stdout.strip())


def list_foreground_controls(max_items: int = 60, include_text: bool = False) -> Dict[str, Any]:
    """List interactive UIA controls via UIA worker (with PowerShell fallback)."""
    if sys.platform != "win32":
        return {"error": "UI Automation probe is Windows-only", "controls": []}
    max_items = max(1, min(int(max_items), 150))
    try:
        return uia_list_controls(hwnd=None, max_items=max_items, include_text=include_text)
    except Exception as e:
        logger = logging.getLogger("nexus.screen_probe")
        logger.warning(f"UIAWorker list_controls failed, falling back to PowerShell: {e}")
        include_text_flag = 1 if include_text else 0
        ps = rf"""
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
$AE = [System.Windows.Automation.AutomationElement]
$VP = [System.Windows.Automation.ValuePattern]::Pattern
$walker = [System.Windows.Automation.TreeWalker]::ControlViewWalker
$root = $AE::FocusedElement
if ($null -eq $root) {{ $root = $AE::RootElement }}
$fg = $root
while ($fg -ne $null -and $fg -ne $AE::RootElement) {{
  $parent = $walker.GetParent($fg)
  if ($parent -eq $AE::RootElement) {{ break }}
  $fg = $parent
}}
$q = New-Object System.Collections.Queue
$q.Enqueue($fg)
$out = @()
$interactive = @{{'Button'=1;'MenuItem'=1;'TabItem'=1;'Hyperlink'=1;'Edit'=1;'ComboBox'=1;'CheckBox'=1;'RadioButton'=1;'ListItem'=1;'Document'=1}}
if ({include_text_flag} -eq 1) {{ $interactive['Text'] = 1 }}
while ($q.Count -gt 0 -and $out.Count -lt {max_items}) {{
  $el = $q.Dequeue()
  try {{
    $ct = $el.Current.ControlType.ProgrammaticName -replace '^ControlType\.', ''
    $nm = $el.Current.Name
    $aid = $el.Current.AutomationId
    $pwd = $el.Current.IsPassword
    $rect = $el.Current.BoundingRectangle
    if ($interactive.ContainsKey($ct) -and ($nm -or $aid)) {{
      $item = @{{ type = $ct; name = $nm; automationId = $aid; isPassword = $pwd }}
      if (-not [double]::IsInfinity($rect.Width) -and $rect.Width -gt 0 -and $rect.Height -gt 0) {{
        $item['x'] = [int][Math]::Round($rect.X)
        $item['y'] = [int][Math]::Round($rect.Y)
        $item['width'] = [int][Math]::Round($rect.Width)
        $item['height'] = [int][Math]::Round($rect.Height)
        $item['cx'] = [int][Math]::Round($rect.X + $rect.Width / 2.0)
        $item['cy'] = [int][Math]::Round($rect.Y + $rect.Height / 2.0)
      }}
      if (-not $pwd -and ($ct -eq 'Edit' -or $ct -eq 'ComboBox')) {{
        $patObj = $null
        if ($el.TryGetCurrentPattern($VP, [ref]$patObj)) {{
          $val = [string]$patObj.Current.Value
          if ($val) {{
            if ($val.Length -gt 160) {{ $val = $val.Substring(0, 160) }}
            $item['value'] = $val
          }}
        }}
      }}
      $out += $item
    }}
    $child = $walker.GetFirstChild($el)
    while ($child -ne $null) {{
      $q.Enqueue($child)
      $child = $walker.GetNextSibling($child)
    }}
  }} catch {{}}
}}
$out | ConvertTo-Json -Compress
"""
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        res = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps],
            capture_output=True,
            text=True,
            timeout=8,
            creationflags=creationflags,
        )
        if res.returncode != 0:
            return {"error": res.stderr.strip() or "UIA query failed", "controls": []}
        raw = res.stdout.strip()
        items: List[Dict[str, Any]] = []
        if raw:
            parsed = json.loads(raw)
            if isinstance(parsed, dict):
                parsed = [parsed]
            for el in parsed:
                if is_sensitive_element(el):
                    redacted = {"type": el.get("type"), "name": "[REDACTED:sensitive]", "sensitive": True}
                    if "cx" in el and "cy" in el:
                        redacted["cx"] = el["cx"]
                        redacted["cy"] = el["cy"]
                    items.append(redacted)
                else:
                    items.append(el)
        return {"controls": items, "count": len(items)}


_PS_OCR = r"""
param([string]$ImgPath, [int]$WithWords = 0)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime]
$null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType = WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics, ContentType = WindowsRuntime]
$asTask = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
  $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
})[0]
function AwaitOp($op, [Type]$type) {
  $task = $asTask.MakeGenericMethod($type).Invoke($null, @($op))
  $task.Wait(-1) | Out-Null
  $task.Result
}
$file = AwaitOp ([Windows.Storage.StorageFile]::GetFileFromPathAsync($ImgPath)) ([Windows.Storage.StorageFile])
$stream = AwaitOp ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
$decoder = AwaitOp ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
$bitmap = AwaitOp ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
$engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
if ($null -eq $engine) { Write-Error 'No Windows OCR language pack installed'; exit 2 }
$ocr = AwaitOp ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
$words = @()
if ($WithWords -eq 1) {
  foreach ($line in $ocr.Lines) {
    foreach ($w in $line.Words) {
      $r = $w.BoundingRect
      $words += @{ text = [string]$w.Text; x = [int][Math]::Round($r.X); y = [int][Math]::Round($r.Y); w = [int][Math]::Round($r.Width); h = [int][Math]::Round($r.Height) }
    }
  }
}
$stream.Dispose()
@{ width = [int]$bitmap.PixelWidth; height = [int]$bitmap.PixelHeight; text = [string]$ocr.Text; words = $words } | ConvertTo-Json -Compress -Depth 4
"""


def ocr_screen_image(image_path: str = "", with_words: bool = False) -> Dict[str, Any]:
    """Run local zero-cost Windows.Media.Ocr on an image or fresh desktop capture."""
    if sys.platform != "win32":
        return {"error": "Windows OCR is Windows-only"}
    import os
    import tempfile
    from nexus_tools.security_guard import redact_secrets, wrap_untrusted

    temp_file = ""
    target = (image_path or "").strip()
    try:
        if not target:
            from PIL import ImageGrab

            fd, temp_file = tempfile.mkstemp(prefix="nexus_ocr_", suffix=".png")
            os.close(fd)
            img = ImageGrab.grab()
            img.save(temp_file)
            target = temp_file

        if not os.path.exists(target):
            return {"error": f"Image not found: {target}"}

        fd_ps, ps_file = tempfile.mkstemp(prefix="nexus_ocr_", suffix=".ps1")
        os.close(fd_ps)
        try:
            with open(ps_file, "w", encoding="utf-8") as f:
                f.write(_PS_OCR)
            creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            res = subprocess.run(
                [
                    "powershell",
                    "-NoProfile",
                    "-ExecutionPolicy",
                    "Bypass",
                    "-File",
                    ps_file,
                    "-ImgPath",
                    os.path.abspath(target),
                    "-WithWords",
                    "1" if with_words else "0",
                ],
                capture_output=True,
                text=True,
                timeout=12,
                creationflags=creationflags,
            )
        finally:
            if os.path.exists(ps_file):
                os.remove(ps_file)

        if res.returncode != 0 or not res.stdout.strip():
            return {"error": res.stderr.strip() or "Windows OCR failed"}
        data = json.loads(res.stdout.strip())
        safe_text = redact_secrets(data.get("text", ""))
        data["raw_text_untrusted"] = wrap_untrusted("screen ocr", safe_text)
        data["text"] = safe_text
        return data
    finally:
        if temp_file and os.path.exists(temp_file):
            os.remove(temp_file)


def find_text_on_screen(query: str, image_path: str = "") -> Dict[str, Any]:
    """Locate visible text on screen via Windows OCR and return clickable (cx, cy) coordinates."""
    q = (query or "").strip()
    if not q:
        return {"error": "query is required", "matches": []}
    ocr = ocr_screen_image(image_path=image_path, with_words=True)
    if "error" in ocr:
        return {"error": ocr["error"], "matches": []}

    words = ocr.get("words") or []
    q_tokens = [t.lower() for t in q.split() if t.strip()]
    matches: List[Dict[str, Any]] = []
    if not q_tokens:
        return {"matches": [], "count": 0}

    n = len(q_tokens)
    for i in range(len(words)):
        w0 = str(words[i].get("text", "")).lower()
        # Single-token substring match when query is one word
        if n == 1 and q_tokens[0] in w0:
            w = words[i]
            matches.append({
                "text": w.get("text", ""),
                "x": w["x"],
                "y": w["y"],
                "w": w["w"],
                "h": w["h"],
                "cx": w["x"] + w["w"] // 2,
                "cy": w["y"] + w["h"] // 2,
            })
        elif n > 1 and i + n <= len(words):
            window = words[i : i + n]
            if all(q_tokens[k] in str(window[k].get("text", "")).lower() for k in range(n)):
                x1 = min(item["x"] for item in window)
                y1 = min(item["y"] for item in window)
                x2 = max(item["x"] + item["w"] for item in window)
                y2 = max(item["y"] + item["h"] for item in window)
                matches.append({
                    "text": " ".join(str(item.get("text", "")) for item in window),
                    "x": x1,
                    "y": y1,
                    "w": x2 - x1,
                    "h": y2 - y1,
                    "cx": (x1 + x2) // 2,
                    "cy": (y1 + y2) // 2,
                })

    return {
        "query": q,
        "matches": matches[:20],
        "count": len(matches),
        "screen_width": ocr.get("width"),
        "screen_height": ocr.get("height"),
    }


def check_vision_egress(
    target_provider: str = "ollama",
    target_url: str = "",
    policy: Optional[str] = None,
    has_image_payload: bool = True,
) -> Dict[str, Any]:
    """Enforce the Vision Privacy Gate before any screenshot leaves localhost."""
    from nexus_tools.security_guard import evaluate_vision_privacy

    decision = evaluate_vision_privacy(
        has_image_payload,
        target_provider=target_provider,
        target_url=target_url,
        policy=policy,
    )
    return {
        "allowed": decision.allowed,
        "action": decision.action,
        "is_local_target": decision.is_local_target,
        "target_provider": decision.target_provider,
        "local_vision_model": decision.local_vision_model,
        "warning": decision.warning,
        "reason": decision.reason,
    }


def see_screen(
    max_items: int = 50,
    include_ocr: bool = True,
    with_words: bool = False,
    include_text: bool = True,
    target_provider: str = "ollama",
    target_url: str = "",
    privacy_policy: Optional[str] = None,
) -> Dict[str, Any]:
    """Capture a structured screen snapshot after enforcing the Vision Privacy Gate."""
    from nexus_tools.security_guard import redact_secrets

    gate = check_vision_egress(
        target_provider=target_provider,
        target_url=target_url,
        policy=privacy_policy,
        has_image_payload=True,
    )
    if not gate["allowed"]:
        return {
            "blocked": True,
            "error": gate["reason"],
            "vision_privacy": gate,
        }

    fg = get_foreground_window()
    if isinstance(fg, dict) and fg.get("title"):
        fg["title"] = redact_secrets(str(fg["title"]))
    ctrls = list_foreground_controls(max_items=max_items, include_text=include_text)
    snapshot: Dict[str, Any] = {
        "foreground": fg,
        "controls": ctrls.get("controls", []),
        "controls_count": ctrls.get("count", 0),
        "vision_privacy": gate,
    }
    if gate.get("warning"):
        snapshot["vision_privacy_warning"] = gate["warning"]
    if ctrls.get("error"):
        snapshot["controls_error"] = ctrls["error"]

    if include_ocr:
        ocr = ocr_screen_image(with_words=with_words)
        if "error" in ocr:
            snapshot["ocr_error"] = ocr["error"]
        else:
            snapshot["screen_size"] = {"width": ocr.get("width"), "height": ocr.get("height")}
            snapshot["ocr_text"] = (ocr.get("text") or "")[:4000]
            if with_words:
                snapshot["words"] = (ocr.get("words") or [])[:120]

    return snapshot


# ─── Win32 Focus, App Window Lookup & Real Input (from OpenUltron desktop_control) ─

_HWND_CACHE: Dict[str, int] = {}
_APP_EXE_ALIASES: Dict[str, str] = {
    "edge": "msedge",
    "microsoft edge": "msedge",
    "chrome": "chrome",
    "google chrome": "chrome",
    "file explorer": "explorer",
    "explorer": "explorer",
    "files": "explorer",
    "settings": "systemsettings",
    "vs code": "code",
    "vscode": "code",
    "visual studio code": "code",
    "calculator": "calculatorapp",
    "calc": "calculatorapp",
    "notepad": "notepad",
    "terminal": "windowsterminal",
}


def focus_window_handle(hwnd: int) -> bool:
    """
    Reliably bring a window to foreground on Windows using AttachThreadInput
    (bypasses Windows foreground-lock restriction cleanly), with Alt-tap fallback.
    """
    if sys.platform != "win32" or not hwnd:
        return False
    import ctypes
    import time

    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32
    if user32.IsIconic(hwnd):
        user32.ShowWindow(hwnd, 9)  # SW_RESTORE
    fg = user32.GetForegroundWindow()
    if fg == hwnd:
        return True

    me = kernel32.GetCurrentThreadId()
    fg_thread = user32.GetWindowThreadProcessId(fg, None) if fg else 0
    target_thread = user32.GetWindowThreadProcessId(hwnd, None)
    attached = [t for t in {fg_thread, target_thread} if t and t != me]
    for t in attached:
        user32.AttachThreadInput(me, t, True)
    try:
        user32.BringWindowToTop(hwnd)
        user32.SetForegroundWindow(hwnd)
        user32.SetFocus(hwnd)
    finally:
        for t in attached:
            user32.AttachThreadInput(me, t, False)

    time.sleep(0.12)
    if user32.GetForegroundWindow() != hwnd:
        user32.keybd_event(0x12, 0, 0, 0)
        user32.keybd_event(0x12, 0, 2, 0)
        user32.SetForegroundWindow(hwnd)
        time.sleep(0.12)
    return user32.GetForegroundWindow() == hwnd


def find_window_by_app(app: str) -> Optional[int]:
    """Find top-level visible HWND matching app process name or window title."""
    if sys.platform != "win32":
        return None
    want = (app or "").lower().strip().removesuffix(".exe")
    if not want or want in {"active", "current", "this"}:
        import ctypes
        return ctypes.windll.user32.GetForegroundWindow() or None

    import ctypes
    import ctypes.wintypes as w
    import psutil

    user32 = ctypes.windll.user32
    cached = _HWND_CACHE.get(want)
    if cached and user32.IsWindow(cached) and user32.IsWindowVisible(cached):
        return cached

    alias = _APP_EXE_ALIASES.get(want, want)
    fg = user32.GetForegroundWindow()
    exes: Dict[int, str] = {}
    best: List[int] = []

    @ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
    def _each(hwnd: int, _lp: int) -> bool:
        n = user32.GetWindowTextLengthW(hwnd)
        if not n or not user32.IsWindowVisible(hwnd):
            return True
        buf = ctypes.create_unicode_buffer(n + 1)
        user32.GetWindowTextW(hwnd, buf, n + 1)
        pid = w.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value not in exes:
            try:
                exes[pid.value] = psutil.Process(pid.value).name().lower().removesuffix(".exe")
            except psutil.Error:
                exes[pid.value] = ""
        exe = exes[pid.value]
        if exe == alias or (alias and alias in exe) or want in buf.value.lower():
            if not best or hwnd == fg:
                best[:] = [hwnd]
        return True

    user32.EnumWindows(_each, 0)
    if best:
        _HWND_CACHE[want] = best[0]
        return best[0]
    return None


def find_control_by_name(name: str, app: str = "", max_items: int = 120) -> Optional[Dict[str, Any]]:
    """Focus optional *app* window and find the best matching UIA control by visible name."""
    target = (name or "").strip().lower()
    if not target:
        return None
    if app:
        hwnd = find_window_by_app(app)
        if hwnd:
            focus_window_handle(hwnd)
    ctrls = list_foreground_controls(max_items=max_items, include_text=True).get("controls", [])
    exact = None
    partial = None
    for el in ctrls:
        label = str(el.get("name") or "").strip().lower()
        if not label:
            continue
        if label == target:
            exact = el
            break
        if partial is None and target in label:
            partial = el
    return exact or partial


class UIPIBlockedError(RuntimeError):
    """Raised when Windows UIPI drops synthetic SendInput events."""


def win32_type_unicode(text: str) -> None:
    """Type Unicode text using Win32 SendInput KEYEVENTF_UNICODE (never touches clipboard)."""
    if sys.platform != "win32":
        raise RuntimeError("win32_type_unicode is Windows-only")
    import ctypes
    import ctypes.wintypes as w
    import time

    class KEYBDINPUT(ctypes.Structure):
        _fields_ = [
            ("wVk", w.WORD),
            ("wScan", w.WORD),
            ("dwFlags", w.DWORD),
            ("time", w.DWORD),
            ("dwExtraInfo", ctypes.POINTER(w.ULONG)),
        ]

    class _U(ctypes.Union):
        _fields_ = [("ki", KEYBDINPUT), ("pad", ctypes.c_byte * 32)]

    class INPUT(ctypes.Structure):
        _fields_ = [("type", w.DWORD), ("u", _U)]

    user32 = ctypes.windll.user32
    for ch in text:
        if ch == "\n":
            user32.keybd_event(0x0D, 0, 0, 0)
            user32.keybd_event(0x0D, 0, 2, 0)
            time.sleep(0.025)
            continue
        pair = (INPUT * 2)(
            INPUT(type=1, u=_U(ki=KEYBDINPUT(0, ord(ch), 0x0004, 0, None))),
            INPUT(type=1, u=_U(ki=KEYBDINPUT(0, ord(ch), 0x0004 | 0x0002, 0, None))),
        )
        sent = user32.SendInput(2, pair, ctypes.sizeof(INPUT))
        if sent < 2:
            raise UIPIBlockedError(
                "uipi_blocked: SendInput dropped synthetic input (target window may be elevated or UIPI-protected)"
            )
        time.sleep(0.025)


def win32_drag(
    start_x: int,
    start_y: int,
    end_x: int,
    end_y: int,
    button: str = "left",
    duration_ms: int = 300,
) -> None:
    """Smooth interpolated Win32 SendInput mouse drag across virtual screen coordinates."""
    if sys.platform != "win32":
        raise RuntimeError("win32_drag is Windows-only")
    import ctypes
    import ctypes.wintypes as w
    import time

    class MOUSEINPUT(ctypes.Structure):
        _fields_ = [
            ("dx", w.LONG),
            ("dy", w.LONG),
            ("mouseData", w.DWORD),
            ("dwFlags", w.DWORD),
            ("time", w.DWORD),
            ("dwExtraInfo", ctypes.POINTER(w.ULONG)),
        ]

    class _U(ctypes.Union):
        _fields_ = [("mi", MOUSEINPUT), ("pad", ctypes.c_byte * 32)]

    class INPUT(ctypes.Structure):
        _fields_ = [("type", w.DWORD), ("u", _U)]

    user32 = ctypes.windll.user32
    vx = user32.GetSystemMetrics(76)  # SM_XVIRTUALSCREEN
    vy = user32.GetSystemMetrics(77)  # SM_YVIRTUALSCREEN
    vw = max(1, user32.GetSystemMetrics(78))  # SM_CXVIRTUALSCREEN
    vh = max(1, user32.GetSystemMetrics(79))  # SM_CYVIRTUALSCREEN

    def _norm(px: int, py: int) -> tuple[int, int]:
        nx = int(((px - vx) * 65535) / vw)
        ny = int(((py - vy) * 65535) / vh)
        return max(0, min(65535, nx)), max(0, min(65535, ny))

    MOUSEEVENTF_MOVE = 0x0001
    MOUSEEVENTF_LEFTDOWN = 0x0002
    MOUSEEVENTF_LEFTUP = 0x0004
    MOUSEEVENTF_RIGHTDOWN = 0x0008
    MOUSEEVENTF_RIGHTUP = 0x0010
    MOUSEEVENTF_VIRTUALDESK = 0x4000
    MOUSEEVENTF_ABSOLUTE = 0x8000

    down_flag = MOUSEEVENTF_RIGHTDOWN if button == "right" else MOUSEEVENTF_LEFTDOWN
    up_flag = MOUSEEVENTF_RIGHTUP if button == "right" else MOUSEEVENTF_LEFTUP
    abs_flags = MOUSEEVENTF_ABSOLUTE | MOUSEEVENTF_VIRTUALDESK

    sx, sy = _norm(int(start_x), int(start_y))
    ex, ey = _norm(int(end_x), int(end_y))

    def _send(dx: int, dy: int, flags: int) -> None:
        inp = INPUT(type=0, u=_U(mi=MOUSEINPUT(dx, dy, 0, flags | abs_flags, 0, None)))
        sent = user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))
        if sent < 1:
            raise UIPIBlockedError("uipi_blocked: SendInput dropped mouse drag input")

    _send(sx, sy, MOUSEEVENTF_MOVE)
    time.sleep(0.02)
    _send(sx, sy, down_flag)
    steps = 20
    step_sleep = max(0.005, (max(50, int(duration_ms)) / 1000.0) / steps)
    for i in range(1, steps + 1):
        ix = int(sx + (ex - sx) * (i / steps))
        iy = int(sy + (ey - sy) * (i / steps))
        _send(ix, iy, MOUSEEVENTF_MOVE)
        time.sleep(step_sleep)
    _send(ex, ey, up_flag)


# ─── win32_click_at with cursor restore ────────────────────────────────────

def win32_click_at(x: int, y: int, *, double: bool = False, right: bool = False, restore_cursor: bool = True) -> None:
    """
    Move cursor to (x, y), synthesize click(s), and optionally restore original cursor position.
    
    Args:
        x, y: Target coordinates
        double: Perform double-click
        right: Right-click instead of left
        restore_cursor: If True, capture original cursor pos and restore after click (default True)
    """
    if sys.platform != "win32":
        raise RuntimeError("win32_click_at is Windows-only")
    import ctypes
    import ctypes.wintypes as w
    import time
    
    user32 = ctypes.windll.user32
    
    # Capture original cursor position if restore requested
    orig_pos = None
    if restore_cursor:
        pt = w.POINT()
        if user32.GetCursorPos(ctypes.byref(pt)):
            orig_pos = (pt.x, pt.y)
    
    down, up = (0x0008, 0x0010) if right else (0x0002, 0x0004)
    user32.SetCursorPos(int(x), int(y))
    time.sleep(0.01)  # Minimal settle time
    for _ in range(2 if double else 1):
        user32.mouse_event(down, 0, 0, 0, 0)
        user32.mouse_event(up, 0, 0, 0, 0)
        time.sleep(0.01)
    
    # Restore cursor immediately
    if restore_cursor and orig_pos:
        user32.SetCursorPos(orig_pos[0], orig_pos[1])


# ─── Set-of-Mark (SoM) ──────────────────────────────────────────────────────

def _compute_iou(box1: Tuple[int, int, int, int], box2: Tuple[int, int, int, int]) -> float:
    """Compute Intersection over Union for two rectangles (x, y, w, h)."""
    x1, y1, w1, h1 = box1
    x2, y2, w2, h2 = box2
    
    xi1 = max(x1, x2)
    yi1 = max(y1, y2)
    xi2 = min(x1 + w1, x2 + w2)
    yi2 = min(y1 + h1, y2 + h2)
    
    if xi2 <= xi1 or yi2 <= yi1:
        return 0.0
    
    inter = (xi2 - xi1) * (yi2 - yi1)
    area1 = w1 * h1
    area2 = w2 * h2
    union = area1 + area2 - inter
    return inter / union if union > 0 else 0.0


def build_set_of_mark(max_elements: int = 40) -> Dict[str, Any]:
    """
    Build a Set-of-Mark (SoM) for the current foreground window.
    
    Combines UIA interactive controls (primary) with Windows OCR word boxes (supplementary).
    Drops OCR boxes with >10% IoU overlap with existing UIA boxes.
    Returns numbered elements [1..N] with metadata for grounding.
    
    Returns:
        Dict with keys: elements (List[Dict]), count, timestamp, foreground_hwnd
    """
    global _MARK_CACHE
    
    if sys.platform != "win32":
        return {"error": "Set-of-Mark is Windows-only", "elements": [], "count": 0}
    
    max_elements = max(1, min(int(max_elements), 60))
    
    with _MARK_CACHE._lock:
        # Get UIA controls
        uia_result = uia_list_controls(hwnd=None, max_items=max_elements, include_text=False)
        uia_controls = uia_result.get("controls", [])
        
        # Filter to interactive controls with valid rects
        interactive_controls = []
        for ctrl in uia_controls:
            if all(k in ctrl for k in ("cx", "cy", "width", "height")):
                if ctrl.get("width", 0) > 0 and ctrl.get("height", 0) > 0:
                    # Check if interactive type
                    ctype = str(ctrl.get("type", "")).lower()
                    if ctype in ("button", "menuitem", "tabitem", "hyperlink", "edit", "combobox", 
                                "checkbox", "radiobutton", "listitem", "document", "text"):
                        interactive_controls.append(ctrl)
        
        # Get foreground window info
        fg = uia_get_foreground_window()
        hwnd = fg.get("hwnd", 0)
        
        # If fewer than 5 interactive controls, supplement with OCR word boxes
        ocr_boxes = []
        if len(interactive_controls) < 5:
            try:
                ocr = ocr_screen_image(with_words=True)
                if "error" not in ocr:
                    words = ocr.get("words", [])
                    # Convert words to box format
                    for w in words[:max_elements * 2]:  # Get extra for filtering
                        if all(k in w for k in ("x", "y", "w", "h")):
                            ocr_boxes.append({
                                "x": w["x"], "y": w["y"], "w": w["w"], "h": w["h"],
                                "cx": w["x"] + w["w"] // 2,
                                "cy": w["y"] + w["h"] // 2,
                                "text": w.get("text", ""),
                                "source": "ocr"
                            })
            except Exception:
                pass
        
        # Filter OCR boxes: drop if >10% overlap with any UIA box
        uia_boxes = [(c["x"], c["y"], c["width"], c["height"]) for c in interactive_controls 
                     if all(k in c for k in ("x", "y", "width", "height"))]
        
        filtered_ocr = []
        for ocr_box in ocr_boxes:
            box = (ocr_box["x"], ocr_box["y"], ocr_box["w"], ocr_box["h"])
            max_iou = max((_compute_iou(box, uia_box) for uia_box in uia_boxes), default=0.0)
            if max_iou <= 0.10:  # Keep only if <=10% overlap
                filtered_ocr.append(ocr_box)
        
        # Build combined element list with IDs [1..N]
        elements = []
        mark_id = 1
        
        # Add UIA controls first
        for ctrl in interactive_controls[:max_elements]:
            elem = {
                "id": mark_id,
                "name": ctrl.get("name", ""),
                "control_type": ctrl.get("type", ""),
                "automation_id": ctrl.get("automationId", ""),
                "cx": ctrl.get("cx"),
                "cy": ctrl.get("cy"),
                "rect": {
                    "x": ctrl.get("x"),
                    "y": ctrl.get("y"),
                    "width": ctrl.get("width"),
                    "height": ctrl.get("height"),
                },
                "source": "uia",
            }
            elements.append(elem)
            mark_id += 1
        
        # Add OCR boxes
        for ocr_box in filtered_ocr:
            if mark_id > max_elements:
                break
            elem = {
                "id": mark_id,
                "name": ocr_box.get("text", "")[:80],
                "control_type": "text",
                "automation_id": "",
                "cx": ocr_box.get("cx"),
                "cy": ocr_box.get("cy"),
                "rect": {
                    "x": ocr_box.get("x"),
                    "y": ocr_box.get("y"),
                    "width": ocr_box.get("w"),
                    "height": ocr_box.get("h"),
                },
                "source": "ocr",
            }
            elements.append(elem)
            mark_id += 1
        
        # Update cache
        _MARK_CACHE.mark_map = {e["id"]: e for e in elements}
        _MARK_CACHE.timestamp = time.time()
        _MARK_CACHE.foreground_hwnd = hwnd
        _MARK_CACHE.uia_controls = interactive_controls
        _MARK_CACHE.ocr_boxes = filtered_ocr
        
        return {
            "elements": elements,
            "count": len(elements),
            "timestamp": _MARK_CACHE.timestamp,
            "foreground_hwnd": hwnd,
        }


def get_mark_cache() -> Dict[str, Any]:
    """Get the latest Set-of-Mark cache (thread-safe)."""
    with _MARK_CACHE._lock:
        return {
            "mark_map": dict(_MARK_CACHE.mark_map),
            "timestamp": _MARK_CACHE.timestamp,
            "foreground_hwnd": _MARK_CACHE.foreground_hwnd,
            "uia_controls": list(_MARK_CACHE.uia_controls),
            "ocr_boxes": list(_MARK_CACHE.ocr_boxes),
        }


def find_mark_by_id(mark_id: int) -> Optional[Dict[str, Any]]:
    """Find a Set-of-Mark element by ID."""
    with _MARK_CACHE._lock:
        return _MARK_CACHE.mark_map.get(mark_id)


def is_mark_fresh(max_age_seconds: float = 30.0) -> bool:
    """Check if the cached mark map is fresh (foreground window unchanged, within max_age)."""
    with _MARK_CACHE._lock:
        if not _MARK_CACHE.mark_map:
            return False
        if time.time() - _MARK_CACHE.timestamp > max_age_seconds:
            return False
        # Verify foreground window hasn't changed
        fg = uia_get_foreground_window()
        if fg.get("hwnd") != _MARK_CACHE.foreground_hwnd:
            return False
        return True


# ─── Annotated JPEG for Live video push ─────────────────────────────────────

def draw_set_of_mark_badges(elements: List[Dict[str, Any]], max_width: int = 1280) -> Optional[bytes]:
    """
    Draw high-contrast numbered badges on a screenshot for Set-of-Mark visualization.
    
    Returns JPEG bytes (max 1280px width) or None on failure.
    """
    try:
        from PIL import ImageGrab, ImageDraw, ImageFont, Image
        
        # Capture screen
        img = ImageGrab.grab()
        img = apply_privacy_masks(img)
        
        # Resize if needed
        if img.width > max_width:
            ratio = max_width / img.width
            new_height = int(img.height * ratio)
            img = img.resize((max_width, new_height), Image.Resampling.LANCZOS)
            scale_x = ratio
            scale_y = ratio
        else:
            scale_x = scale_y = 1.0
        
        draw = ImageDraw.Draw(img)
        
        # Try to load a font, fall back to default
        try:
            font = ImageFont.truetype("arial.ttf", 16)
        except Exception:
            font = ImageFont.load_default()
        
        # Draw badges for each element
        for elem in elements:
            cx = elem.get("cx")
            cy = elem.get("cy")
            if cx is None or cy is None:
                continue
            
            # Scale coordinates
            sx = int(cx * scale_x)
            sy = int(cy * scale_y)
            
            # Badge properties
            mark_id = elem.get("id", 0)
            badge_text = str(mark_id)
            
            # High-contrast: white text on dark background with outline
            text_bbox = draw.textbbox((0, 0), badge_text, font=font)
            text_w = text_bbox[2] - text_bbox[0]
            text_h = text_bbox[3] - text_bbox[1]
            
            # Badge background (dark circle)
            radius = max(text_w, text_h) // 2 + 6
            cx_badge = sx
            cy_badge = sy - 30  # Above the element
            
            # Draw dark circle with white outline
            draw.ellipse(
                [cx_badge - radius, cy_badge - radius, cx_badge + radius, cy_badge + radius],
                fill=(0, 0, 0, 200),
                outline=(255, 255, 255),
                width=2
            )
            
            # Draw number
            text_x = cx_badge - text_w // 2
            text_y = cy_badge - text_h // 2
            draw.text((text_x, text_y), badge_text, fill=(255, 255, 255), font=font)
        
        # Convert to JPEG bytes
        import io
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=72)
        return buf.getvalue()
        
    except Exception as e:
        logger = logging.getLogger("nexus.screen_probe")
        logger.error(f"Failed to draw Set-of-Mark badges: {e}")
        return None


def push_som_to_live_session(elements: List[Dict[str, Any]]) -> bool:
    """
    Push annotated Set-of-Mark JPEG to active GeminiLiveSession if available.
    
    Called by screen_probe action "set_of_mark" when live session is active and not in private mode.
    """
    global _ACTIVE_LIVE_SESSION
    
    if _ACTIVE_LIVE_SESSION is None:
        return False
    
    # Check if session is active and vision enabled
    try:
        if not _ACTIVE_LIVE_SESSION._vision_watch_enabled:
            return False
        if getattr(_ACTIVE_LIVE_SESSION, "_private_mode", False):
            return False
        if not _ACTIVE_LIVE_SESSION._session:
            return False
    except Exception:
        return False
    
    # Draw badges
    jpeg_data = draw_set_of_mark_badges(elements)
    if not jpeg_data:
        return False
    
    # Send via Live API
    try:
        push_helper = getattr(_ACTIVE_LIVE_SESSION, "push_video_frame_threadsafe", None)
        if callable(push_helper):
            push_helper(jpeg_data)
            return True
        loop = getattr(_ACTIVE_LIVE_SESSION, "_loop", None)
        if loop is not None:
            import asyncio
            from google.genai import types
            asyncio.run_coroutine_threadsafe(
                _ACTIVE_LIVE_SESSION._session.send_realtime_input(
                    video=types.Blob(data=jpeg_data, mime_type="image/jpeg")
                ),
                loop,
            )
            return True
        return False
    except Exception as e:
        logger = logging.getLogger("nexus.screen_probe")
        logger.error(f"Failed to push SoM to Live session: {e}")
        return False


# ─── Grounding helpers ──────────────────────────────────────────────────────

def find_grounded_target(x: int, y: int, max_distance: int = 32, max_age_seconds: float = 30.0) -> Optional[Dict[str, Any]]:
    """
    Find a grounded target near (x, y) from recent UIA/OCR caches.
    
    Searches:
    1. Current Set-of-Mark cache (if fresh)
    2. UIA controls cache
    3. OCR word boxes cache
    
    Returns the matched element dict or None if no grounded target within max_distance.
    """
    if not is_mark_fresh(max_age_seconds):
        return None
    
    cache = get_mark_cache()
    
    # Check mark map
    for elem in cache["mark_map"].values():
        cx = elem.get("cx")
        cy = elem.get("cy")
        if cx is not None and cy is not None:
            dx = cx - x
            dy = cy - y
            if dx * dx + dy * dy <= max_distance * max_distance:
                return elem
    
    # Check UIA controls
    for ctrl in cache["uia_controls"]:
        cx = ctrl.get("cx")
        cy = ctrl.get("cy")
        if cx is not None and cy is not None:
            dx = cx - x
            dy = cy - y
            if dx * dx + dy * dy <= max_distance * max_distance:
                return {
                    "id": 0,
                    "name": ctrl.get("name", ""),
                    "control_type": ctrl.get("type", ""),
                    "automation_id": ctrl.get("automationId", ""),
                    "cx": cx,
                    "cy": cy,
                    "source": "uia_cached",
                }
    
    # Check OCR boxes
    for ocr in cache["ocr_boxes"]:
        cx = ocr.get("cx")
        cy = ocr.get("cy")
        if cx is not None and cy is not None:
            dx = cx - x
            dy = cy - y
            if dx * dx + dy * dy <= max_distance * max_distance:
                return {
                    "id": 0,
                    "name": ocr.get("text", "")[:80],
                    "control_type": "text",
                    "automation_id": "",
                    "cx": cx,
                    "cy": cy,
                    "source": "ocr_cached",
                }
    
    return None

```

## FILE: nexus_tools/uia_worker.py
```py
"""
NEXUS AI v4.0 — Persistent COM STA UIA Worker Thread
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Single-threaded COM STA worker for UI Automation (UIA) queries.
Maintains a persistent CUIAutomation instance and services requests
via a thread-safe queue. Target latency: 15–40ms per query after warm-up.
"""

from __future__ import annotations

import ctypes
import logging
import os
import queue
import sys
import tempfile
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger("nexus.uia_worker")


def _resolve_comtypes_gen_dir() -> Path:
    """Resolve and create a user-writable comtypes_gen cache directory (safe in frozen .exe)."""
    base = os.environ.get("LOCALAPPDATA") or tempfile.gettempdir()
    gen_dir = Path(base) / "NexusAI" / "comtypes_gen"
    os.makedirs(gen_dir, exist_ok=True)
    os.environ["COMTYPES_GEN_DIR"] = str(gen_dir)
    return gen_dir


# Global constants
COMTYPES_GEN_DIR = _resolve_comtypes_gen_dir()

# Request/Response types
@dataclass
class UIARequest:
    """Request sent to the UIA worker thread."""
    req_id: int
    method: str
    args: tuple
    kwargs: dict
    result_queue: "queue.Queue[UIAResponse]"

@dataclass
class UIAResponse:
    """Response from the UIA worker thread."""
    req_id: int
    success: bool
    result: Any = None
    error: Optional[str] = None


class UIAWorker:
    """
    Persistent COM STA thread hosting a single CUIAutomation instance.
    
    Usage:
        worker = UIAWorker()
        worker.start()
        hwnd_info = worker.get_foreground_window()
        controls = worker.list_controls(hwnd=12345, max_items=60)
        worker.stop()
    """
    
    _instance: Optional["UIAWorker"] = None
    _lock = threading.Lock()
    
    def __new__(cls) -> "UIAWorker":
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._initialized = False
            return cls._instance
    
    def __init__(self) -> None:
        if getattr(self, "_initialized", False):
            return
        self._initialized = True
        
        self._thread: Optional[threading.Thread] = None
        self._request_queue: "queue.Queue[UIARequest]" = queue.Queue()
        self._running = False
        self._ready_event = threading.Event()
        self._coinitialized = False
        self._iu = None  # IUIAutomation instance
        self._mod = None  # comtypes module for UIAutomationCore
        self._req_counter = 0
        self._counter_lock = threading.Lock()
        self._last_foreground_hwnd = 0
        self._last_foreground_title = ""
        self._last_foreground_pid = 0
        self._init_ok = False
        
    def start(self) -> bool:
        """Start the COM STA worker thread."""
        if self._running and self._thread and self._thread.is_alive():
            return bool(self._init_ok)

        self._init_ok = False
        self._running = True
        self._ready_event.clear()
        self._thread = threading.Thread(target=self._run, name="nexus-uia-worker", daemon=True)
        self._thread.start()
        
        # Wait for COM initialization and CUIAutomation creation
        if not self._ready_event.wait(timeout=10.0):
            logger.error("UIAWorker failed to start within 10 seconds")
            self._running = False
            return False

        if not self._init_ok:
            self._running = False
            return False
        logger.info("UIAWorker started successfully")
        return True
    
    def stop(self) -> None:
        """Stop the worker thread."""
        self._running = False
        # Send a sentinel to unblock the queue
        try:
            self._request_queue.put(None, timeout=1.0)
        except queue.Full:
            pass
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=3.0)
        self._iu = None
        self._mod = None
        self._coinitialized = False
        self._init_ok = False
        logger.info("UIAWorker stopped")
    
    def _run(self) -> None:
        """Main worker thread loop - runs in COM STA."""
        gen_dir = _resolve_comtypes_gen_dir()
        import comtypes
        import comtypes.client

        try:
            # Initialize COM in STA mode
            comtypes.CoInitialize()
            self._coinitialized = True

            # Set gen_dir BEFORE loading UIAutomationCore
            comtypes.client.gen_dir = str(gen_dir)

            # Load UIAutomationCore type library (self-heal stale comtypes cache)
            try:
                self._mod = comtypes.client.GetModule("UIAutomationCore.dll")
            except ImportError as imp_err:
                if "typelib different than module" in str(imp_err).lower():
                    for mod_name in [
                        k for k in list(sys.modules)
                        if k.startswith("comtypes.gen")
                    ]:
                        sys.modules.pop(mod_name, None)
                    for stale in gen_dir.glob("*"):
                        if stale.is_file():
                            try:
                                stale.unlink(missing_ok=True)
                            except (PermissionError, OSError):
                                pass
                    self._mod = comtypes.client.GetModule("UIAutomationCore.dll")
                else:
                    raise
            
            # Create CUIAutomation via CoCreateInstance (direct mod.CUIAutomation() lacks interface methods)
            self._iu = comtypes.CoCreateInstance(
                self._mod.CUIAutomation._reg_clsid_,
                self._mod.IUIAutomation,
                1  # CLSCTX_INPROC_SERVER
            )
            self._init_ok = True
            logger.debug("UIAWorker: CUIAutomation created successfully")
            self._ready_event.set()
            
        except Exception as e:
            logger.error(f"UIAWorker COM initialization failed: {e}", exc_info=True)
            self._ready_event.set()
            return
        
        # Main request processing loop
        while self._running:
            try:
                req = self._request_queue.get(timeout=0.5)
                if req is None:  # Sentinel
                    break
                self._process_request(req)
            except queue.Empty:
                continue
            except Exception as e:
                logger.error(f"UIAWorker loop error: {e}", exc_info=True)
        
        # Cleanup COM
        try:
            if self._coinitialized:
                import comtypes
                comtypes.CoUninitialize()
                self._coinitialized = False
        except Exception:
            pass
    
    def _process_request(self, req: UIARequest) -> None:
        """Process a single request on the worker thread."""
        try:
            method = getattr(self, f"_do_{req.method}", None)
            if method is None:
                raise AttributeError(f"Unknown method: {req.method}")
            result = method(*req.args, **req.kwargs)
            req.result_queue.put(UIAResponse(req.req_id, True, result=result))
        except Exception as e:
            logger.error(f"UIAWorker request {req.method} failed: {e}", exc_info=True)
            req.result_queue.put(UIAResponse(req.req_id, False, error=f"{type(e).__name__}: {e}"))
    
    def _submit(self, method: str, *args, **kwargs) -> Any:
        """Submit a request to the worker thread and wait for result."""
        if not self._running or not self._thread or not self._thread.is_alive():
            if not self.start():
                raise RuntimeError("UIAWorker not running")
        
        with self._counter_lock:
            self._req_counter += 1
            req_id = self._req_counter
        
        result_queue: "queue.Queue[UIAResponse]" = queue.Queue(maxsize=1)
        req = UIARequest(req_id, method, args, kwargs, result_queue)
        self._request_queue.put(req)
        
        # Wait for response with timeout
        try:
            resp = result_queue.get(timeout=8.0)
        except queue.Empty as e:
            raise TimeoutError(f"UIAWorker request {method} timed out") from e
        
        if not resp.success:
            raise RuntimeError(resp.error or "UIAWorker request failed")
        return resp.result
    
    # ─── Public API (thread-safe, called from any thread) ─────────────────────
    
    def get_foreground_window(self) -> Dict[str, Any]:
        """Get foreground window HWND, title, process name, and rect."""
        return self._submit("get_foreground_window")
    
    def list_controls(self, hwnd: Optional[int] = None, max_items: int = 60, include_text: bool = False) -> Dict[str, Any]:
        """List interactive UIA controls for a window (or foreground if None)."""
        return self._submit("list_controls", hwnd, max_items, include_text)
    
    def invoke_control(self, target: str, app: str = "", control_type: str = "") -> Dict[str, Any]:
        """Invoke a control by name (supports InvokePattern/SelectionItemPattern)."""
        return self._submit("invoke_control", target, app, control_type)
    
    def set_value(self, target: str, value: str, app: str = "") -> Dict[str, Any]:
        """Set value on a control via ValuePattern."""
        return self._submit("set_value", target, value, app)
    
    def find_control(self, name: str, app: str = "", max_items: int = 120) -> Optional[Dict[str, Any]]:
        """Find a control by name in the specified app window."""
        return self._submit("find_control", name, app, max_items)
    
    # ─── Worker-thread implementations (run on COM STA) ───────────────────────
    
    def _do_get_foreground_window(self) -> Dict[str, Any]:
        """Get foreground window info via UIA."""
        import ctypes.wintypes as w
        import psutil
        
        user32 = ctypes.windll.user32
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return {"error": "No foreground window"}
        
        # Get window title
        n = user32.GetWindowTextLengthW(hwnd)
        title = ""
        if n:
            buf = ctypes.create_unicode_buffer(n + 1)
            user32.GetWindowTextW(hwnd, buf, n + 1)
            title = buf.value
        
        # Get process ID and name
        pid = w.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        proc_name = ""
        try:
            proc_name = psutil.Process(pid.value).name()
        except psutil.Error:
            pass
        
        # Get window rect
        rect = w.RECT()
        user32.GetWindowRect(hwnd, ctypes.byref(rect))
        
        self._last_foreground_hwnd = hwnd
        self._last_foreground_title = title
        self._last_foreground_pid = pid.value
        
        return {
            "hwnd": hwnd,
            "title": title,
            "process": proc_name,
            "pid": pid.value,
            "rect": {"left": rect.left, "top": rect.top, "right": rect.right, "bottom": rect.bottom},
        }
    
    def _do_list_controls(self, hwnd: Optional[int], max_items: int, include_text: bool) -> Dict[str, Any]:
        """List interactive controls via UIA."""
        max_items = max(1, min(int(max_items), 150))
        
        # Get root element
        if hwnd is None:
            hwnd = ctypes.windll.user32.GetForegroundWindow()
        if hwnd:
            root = self._iu.ElementFromHandle(hwnd)
        elif hwnd == 0:
            root = self._iu.GetFocusedElement()
            if not root:
                root = self._iu.GetRootElement()
        else:
            root = None
        
        if not root:
            return {"error": "Could not get UIA root element", "controls": []}
        
        # Create property condition for interactive control types
        # UIA_ControlTypePropertyId = 30003
        interactive_types = [
            self._mod.UIA_ButtonControlTypeId,
            self._mod.UIA_MenuItemControlTypeId,
            self._mod.UIA_TabItemControlTypeId,
            self._mod.UIA_HyperlinkControlTypeId,
            self._mod.UIA_EditControlTypeId,
            self._mod.UIA_ComboBoxControlTypeId,
            self._mod.UIA_CheckBoxControlTypeId,
            self._mod.UIA_RadioButtonControlTypeId,
            self._mod.UIA_ListItemControlTypeId,
            self._mod.UIA_DocumentControlTypeId,
        ]
        if include_text:
            interactive_types.append(self._mod.UIA_TextControlTypeId)
        
        conditions = []
        for ct_id in interactive_types:
            cond = self._iu.CreatePropertyCondition(self._mod.UIA_ControlTypePropertyId, ct_id)
            conditions.append(cond)
        
        # Combine with OR condition
        final_cond = conditions[0]
        for cond in conditions[1:]:
            final_cond = self._iu.CreateOrCondition(final_cond, cond)
        
        # Find all descendants
        elements = root.FindAll(self._mod.TreeScope_Descendants, final_cond)
        
        # UIA_ElementArrayLength
        length = elements.Length
        count = min(length, max_items)
        
        controls = []
        for i in range(count):
            el = elements.GetElement(i)
            if not el:
                continue
            
            try:
                # Read current properties (avoid CacheRequest - known to fail)
                ctype_id = el.CurrentControlType
                name = el.CurrentName or ""
                auto_id = el.CurrentAutomationId or ""
                is_pwd = el.CurrentIsPassword
                is_offscreen = el.CurrentIsOffscreen
                proc_id = el.CurrentProcessId
                
                # Bounding rectangle
                rect = el.CurrentBoundingRectangle
                x = y = w = h = cx = cy = 0
                has_rect = False
                if rect:
                    x = int(round(rect.left))
                    y = int(round(rect.top))
                    w = int(round(rect.right - rect.left))
                    h = int(round(rect.bottom - rect.top))
                    cx = x + w // 2
                    cy = y + h // 2
                    has_rect = w > 0 and h > 0
                
                # Control type name
                ctype_name = self._control_type_name(ctype_id)
                
                # Filter: must have name or automationId, not offscreen, has rect
                if not (name or auto_id) or is_offscreen or not has_rect:
                    continue
                
                # Skip password fields
                if is_pwd:
                    continue
                
                item = {
                    "type": ctype_name,
                    "name": name,
                    "automationId": auto_id,
                    "isPassword": is_pwd,
                    "x": x, "y": y, "width": w, "height": h,
                    "cx": cx, "cy": cy,
                    "processId": proc_id,
                }
                try:
                    from nexus_tools.screen_probe import is_sensitive_element
                    if is_sensitive_element(item):
                        continue
                except Exception:
                    pass
                
                # Try to get value for Edit/ComboBox
                if ctype_id in (self._mod.UIA_EditControlTypeId, self._mod.UIA_ComboBoxControlTypeId):
                    try:
                        pattern_obj = el.GetCurrentPattern(self._mod.UIA_ValuePatternId)
                        if pattern_obj:
                            vp = pattern_obj.QueryInterface(self._mod.IUIAutomationValuePattern)
                            val = vp.CurrentValue
                            if val:
                                item["value"] = val[:160] if len(val) > 160 else val
                    except Exception:
                        pass
                
                controls.append(item)
                
            except Exception:
                continue
        
        return {"controls": controls, "count": len(controls)}
    
    def _do_invoke_control(self, target: str, app: str, control_type: str) -> Dict[str, Any]:
        """Invoke a control by name."""
        ctrl = self._do_find_control(target, app, 120)
        if not ctrl:
            return {"success": False, "error": f"Control '{target}' not found"}
        
        # Get element from handle/process
        hwnd = self._find_window_for_control(ctrl)
        if not hwnd:
            return {"success": False, "error": "Could not locate window for control"}
        
        root = self._iu.ElementFromHandle(hwnd)
        if not root:
            return {"success": False, "error": "Could not get UIA root"}
        
        # Find the element by automationId or name
        el = self._find_element_by_identity(root, ctrl)
        if not el:
            return {"success": False, "error": "Could not locate element for invocation"}
        
        # Try InvokePattern first
        try:
            pattern_obj = el.GetCurrentPattern(self._mod.UIA_InvokePatternId)
            if pattern_obj:
                ip = pattern_obj.QueryInterface(self._mod.IUIAutomationInvokePattern)
                ip.Invoke()
                return {"success": True, "result": f"Invoked '{ctrl.get('name', target)}' via InvokePattern"}
        except Exception:
            pass
        
        # Try SelectionItemPattern
        try:
            pattern_obj = el.GetCurrentPattern(self._mod.UIA_SelectionItemPatternId)
            if pattern_obj:
                sip = pattern_obj.QueryInterface(self._mod.IUIAutomationSelectionItemPattern)
                sip.Select()
                return {"success": True, "result": f"Selected '{ctrl.get('name', target)}' via SelectionItemPattern"}
        except Exception:
            pass
        
        return {"success": False, "error": "Control does not support InvokePattern or SelectionItemPattern"}
    
    def _do_set_value(self, target: str, value: str, app: str) -> Dict[str, Any]:
        """Set value on a control via ValuePattern."""
        ctrl = self._do_find_control(target, app, 120)
        if not ctrl:
            return {"success": False, "error": f"Control '{target}' not found"}
        
        hwnd = self._find_window_for_control(ctrl)
        if not hwnd:
            return {"success": False, "error": "Could not locate window for control"}
        
        root = self._iu.ElementFromHandle(hwnd)
        if not root:
            return {"success": False, "error": "Could not get UIA root"}
        
        el = self._find_element_by_identity(root, ctrl)
        if not el:
            return {"success": False, "error": "Could not locate element for value setting"}
        
        try:
            pattern_obj = el.GetCurrentPattern(self._mod.UIA_ValuePatternId)
            if not pattern_obj:
                return {"success": False, "error": "Control does not support ValuePattern"}
            
            vp = pattern_obj.QueryInterface(self._mod.IUIAutomationValuePattern)
            if vp.CurrentIsReadOnly:
                return {"success": False, "error": "Control is read-only"}
            
            vp.SetValue(value)
            return {"success": True, "result": f"Set value on '{ctrl.get('name', target)}'"}
        except Exception as e:
            return {"success": False, "error": f"SetValue failed: {e}"}
    
    def _do_find_control(self, name: str, app: str, max_items: int) -> Optional[Dict[str, Any]]:
        """Find a control by name."""
        if app:
            hwnd = self._find_window_by_app(app)
            if hwnd:
                self._focus_window(hwnd)
        else:
            hwnd = 0
        
        res = self._do_list_controls(hwnd if hwnd else None, max_items, True)
        controls = res.get("controls", [])
        target = name.strip().lower()
        
        exact = None
        partial = None
        for el in controls:
            label = str(el.get("name") or "").strip().lower()
            if not label:
                continue
            if label == target:
                exact = el
                break
            if partial is None and target in label:
                partial = el
        
        return exact or partial
    
    # ─── Helpers (run on worker thread) ──────────────────────────────────────
    
    def _control_type_name(self, ctype_id: int) -> str:
        """Map UIA control type ID to name."""
        # Common control type IDs
        type_map = {
            50000: "Button",
            50001: "Calendar",
            50002: "CheckBox",
            50003: "ComboBox",
            50004: "Edit",
            50005: "Hyperlink",
            50006: "Image",
            50007: "ListItem",
            50008: "List",
            50009: "Menu",
            50010: "MenuBar",
            50011: "MenuItem",
            50012: "ProgressBar",
            50013: "RadioButton",
            50014: "ScrollBar",
            50015: "Slider",
            50016: "Spinner",
            50017: "StatusBar",
            50018: "Tab",
            50019: "TabItem",
            50020: "Text",
            50021: "ToolBar",
            50022: "ToolTip",
            50023: "Tree",
            50024: "TreeItem",
            50025: "Custom",
            50026: "Group",
            50027: "Thumb",
            50028: "DataGrid",
            50029: "DataItem",
            50030: "Document",
            50031: "SplitButton",
            50032: "Window",
            50033: "Pane",
            50034: "Header",
            50035: "HeaderItem",
            50036: "Table",
            50037: "TitleBar",
            50038: "Separator",
        }
        return type_map.get(ctype_id, f"Unknown({ctype_id})")
    
    def _find_window_by_app(self, app: str) -> Optional[int]:
        """Find window HWND by app name."""
        import ctypes.wintypes as w
        import psutil
        
        want = (app or "").lower().strip().removesuffix(".exe")
        if not want or want in {"active", "current", "this"}:
            return ctypes.windll.user32.GetForegroundWindow() or None
        
        from nexus_tools.screen_probe import _APP_EXE_ALIASES
        alias = _APP_EXE_ALIASES.get(want, want)
        
        user32 = ctypes.windll.user32
        fg = user32.GetForegroundWindow()
        exes: Dict[int, str] = {}
        best: List[int] = []
        
        @ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
        def _each(hwnd: int, _lp: int) -> bool:
            n = user32.GetWindowTextLengthW(hwnd)
            if not n or not user32.IsWindowVisible(hwnd):
                return True
            buf = ctypes.create_unicode_buffer(n + 1)
            user32.GetWindowTextW(hwnd, buf, n + 1)
            pid = w.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if pid.value not in exes:
                try:
                    exes[pid.value] = psutil.Process(pid.value).name().lower().removesuffix(".exe")
                except psutil.Error:
                    exes[pid.value] = ""
            exe = exes[pid.value]
            if exe == alias or (alias and alias in exe) or want in buf.value.lower():
                if not best or hwnd == fg:
                    best[:] = [hwnd]
            return True
        
        user32.EnumWindows(_each, 0)
        return best[0] if best else None
    
    def _focus_window(self, hwnd: int) -> bool:
        """Focus a window using AttachThreadInput."""
        
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
        
        if user32.IsIconic(hwnd):
            user32.ShowWindow(hwnd, 9)  # SW_RESTORE
        
        fg = user32.GetForegroundWindow()
        if fg == hwnd:
            return True
        
        me = kernel32.GetCurrentThreadId()
        fg_thread = user32.GetWindowThreadProcessId(fg, None) if fg else 0
        target_thread = user32.GetWindowThreadProcessId(hwnd, None)
        attached = [t for t in {fg_thread, target_thread} if t and t != me]
        
        for t in attached:
            user32.AttachThreadInput(me, t, True)
        try:
            user32.BringWindowToTop(hwnd)
            user32.SetForegroundWindow(hwnd)
            user32.SetFocus(hwnd)
        finally:
            for t in attached:
                user32.AttachThreadInput(me, t, False)
        
        time.sleep(0.12)
        if user32.GetForegroundWindow() != hwnd:
            user32.keybd_event(0x12, 0, 0, 0)
            user32.keybd_event(0x12, 0, 2, 0)
            user32.SetForegroundWindow(hwnd)
            time.sleep(0.12)
        return user32.GetForegroundWindow() == hwnd
    
    def _find_window_for_control(self, ctrl: Dict[str, Any]) -> Optional[int]:
        """Find the HWND for a control (by process ID)."""
        import ctypes.wintypes as w
        
        proc_id = ctrl.get("processId")
        if not proc_id:
            return self._last_foreground_hwnd or None
        
        user32 = ctypes.windll.user32
        best: List[int] = []
        
        @ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
        def _each(hwnd: int, _lp: int) -> bool:
            pid = w.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if pid.value == proc_id and user32.IsWindowVisible(hwnd):
                best.append(hwnd)
            return True
        
        user32.EnumWindows(_each, 0)
        return best[0] if best else None
    
    def _find_element_by_identity(self, root, ctrl: Dict[str, Any]):
        """Find UIA element by automationId or name within root."""
        auto_id = ctrl.get("automationId")
        name = ctrl.get("name")
        
        if auto_id:
            cond = self._iu.CreatePropertyCondition(self._mod.UIA_AutomationIdPropertyId, auto_id)
            elements = root.FindAll(self._mod.TreeScope_Descendants, cond)
            if elements.Length > 0:
                return elements.GetElement(0)
        
        if name:
            cond = self._iu.CreatePropertyCondition(self._mod.UIA_NamePropertyId, name)
            elements = root.FindAll(self._mod.TreeScope_Descendants, cond)
            if elements.Length > 0:
                return elements.GetElement(0)
        
        return None


# Global singleton accessor
def get_uia_worker() -> UIAWorker:
    """Get the global UIAWorker singleton."""
    return UIAWorker()


# Convenience functions for backward compatibility / easy imports
def uia_get_foreground_window() -> Dict[str, Any]:
    """Get foreground window via UIA worker (with PowerShell fallback)."""
    try:
        return get_uia_worker().get_foreground_window()
    except Exception as e:
        logger.warning(f"UIAWorker get_foreground_window failed, falling back: {e}")
        from nexus_tools.screen_probe import get_foreground_window as ps_get_foreground
        return ps_get_foreground()


def uia_list_controls(hwnd: Optional[int] = None, max_items: int = 60, include_text: bool = False) -> Dict[str, Any]:
    """List controls via UIA worker (with PowerShell fallback)."""
    try:
        return get_uia_worker().list_controls(hwnd, max_items, include_text)
    except Exception as e:
        logger.warning(f"UIAWorker list_controls failed, falling back: {e}")
        from nexus_tools.screen_probe import list_foreground_controls as ps_list_controls
        return ps_list_controls(max_items, include_text)


def uia_invoke_control(target: str, app: str = "", control_type: str = "") -> Dict[str, Any]:
    """Invoke control via UIA worker (with PowerShell fallback)."""
    try:
        return get_uia_worker().invoke_control(target, app, control_type)
    except Exception as e:
        logger.warning(f"UIAWorker invoke_control failed: {e}")
        return {"success": False, "error": f"UIA invoke failed: {e}"}


def uia_set_value(target: str, value: str, app: str = "") -> Dict[str, Any]:
    """Set value via UIA worker."""
    try:
        return get_uia_worker().set_value(target, value, app)
    except Exception as e:
        logger.warning(f"UIAWorker set_value failed: {e}")
        return {"success": False, "error": f"UIA set_value failed: {e}"}


def uia_find_control(name: str, app: str = "", max_items: int = 120) -> Optional[Dict[str, Any]]:
    """Find control via UIA worker."""
    try:
        return get_uia_worker().find_control(name, app, max_items)
    except Exception as e:
        logger.warning(f"UIAWorker find_control failed: {e}")
        return None
```

## FILE: nexus_tools/tools/t01_system_command.py
```py
"""
NEXUS AI v4.0 — Tool 01: Whitelisted system command execution.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Executes whitelisted CLI commands via subprocess with strict security:
  - Only ALLOWED_COMMANDS list (no arbitrary command exec)
  - Path traversal prevention
  - Timeout enforcement
  - Stderr capture
  - Non-interactive execution enforced
"""

import json
import logging
import re
import shlex
import subprocess
import sys
import time
from typing import Optional, List, Dict, Any

logger = logging.getLogger("nexus.tool.system_command")


# ─── Whitelisted Commands ────────────────────────────────────────────────────
# Only these commands can be executed. All others are rejected.
# Each entry: (command_name, [allowed_flag_prefixes], description)
ALLOWED_COMMANDS: Dict[str, Dict[str, Any]] = {
    "ls":     {"flags": ["-l", "-a", "-la", "-al", "-lh", "-lah", "-1", "-R", "-h"], "desc": "List directory contents"},
    "pwd":    {"flags": [], "desc": "Print working directory"},
    "whoami": {"flags": [], "desc": "Print current user"},
    "uname":  {"flags": ["-a", "-r", "-s", "-m"], "desc": "System information"},
    "date":   {"flags": [], "desc": "Current date and time"},
    "echo":   {"flags": [], "desc": "Print text (no env vars)"},
    "cat":    {"flags": [], "desc": "Display file contents"},
    "head":   {"flags": ["-n", "-c"], "desc": "First lines of file"},
    "tail":   {"flags": ["-n", "-c", "-f"], "desc": "Last lines of file"},
    "wc":     {"flags": ["-l", "-w", "-c", "-m"], "desc": "Word/line/char count"},
    "df":     {"flags": ["-h", "-H"], "desc": "Disk space usage"},
    "du":     {"flags": ["-h", "-s", "-sh", "-h --max-depth=1"], "desc": "Disk usage per path"},
    "ps":     {"flags": ["aux", "ef", "ax"], "desc": "Process list"},
    "find":   {"flags": ["-name", "-type", "-iname"], "desc": "Find files"},
    "grep":   {"flags": ["-r", "-i", "-n", "-l", "-c", "-v"], "desc": "Search text"},
    "which":  {"flags": [], "desc": "Locate a command"},
    "uptime": {"flags": [], "desc": "System uptime"},
    # Windows app launchers
    "notepad": {"flags": [], "desc": "Open Notepad"},
    "calc":   {"flags": [], "desc": "Open Calculator"},
    "mspaint": {"flags": [], "desc": "Open Paint"},
    "explorer": {"flags": [], "desc": "Open File Explorer"},
    "cmd":    {"flags": ["/c"], "desc": "Command prompt"},
    "powershell": {"flags": ["-Command", "-c"], "desc": "PowerShell"},
    "start":  {"flags": [], "desc": "Start application (Windows)"},
    "open":   {"flags": [], "desc": "Open file/app (macOS)"},
}

# Shell-wrapper bodies are deliberately narrow: a model may ask for a simple
# PowerShell/cmd one-liner, but not for destructive or chainable shell payloads.
_SHELL_INJECTION_CHARS = (";", "&", "|", ">", "<", "`", "\n", "\r")
_DANGEROUS_SHELL_RE = re.compile(
    r"(?<!-)\b(?:remove-item|ri|rm|del|erase|rd|rmdir|stop-process|taskkill|format|"
    r"invoke-expression|iex|set-executionpolicy|shutdown|"
    r"restart-computer)\b",
    re.IGNORECASE,
)

_BLOCKED_START_TARGETS = {
    "cmd", "cmd.exe", "powershell", "powershell.exe", "pwsh", "pwsh.exe",
    "mshta", "mshta.exe", "wscript", "wscript.exe", "cscript", "cscript.exe",
    "rundll32", "rundll32.exe", "regsvr32", "regsvr32.exe", "certutil", "certutil.exe",
}
_BLOCKED_PS_FLAGS_RE = re.compile(
    r"(?:^|\s)(?:-encodedcommand|-enc|-ec)\b|\b(?:invoke-expression|iex)\b",
    re.IGNORECASE,
)


def _validate_start_process(body: str) -> Optional[str]:
    """Validate Start-Process / saps / start arguments against nested shells, LOLBins, and obfuscation."""
    import os
    if _BLOCKED_PS_FLAGS_RE.search(body):
        return f"Disallowed execution/obfuscation flag in Start-Process: {body}"
    low = body.lower()
    if "-windowstyle" in low and "hidden" in low:
        return f"Disallowed hidden-window Start-Process invocation: {body}"
    try:
        tokens = [_unquote_token(t) for t in shlex.split(body, posix=False)]
    except ValueError:
        tokens = body.split()
    for tok in tokens:
        base = os.path.basename(tok.strip().lower().strip("'\""))
        if base in _BLOCKED_START_TARGETS:
            return f"Disallowed nested shell or LOLBin target '{base}' in Start-Process"
    return None


def _unquote_token(token: str) -> str:
    """Remove the outer quotes kept by shlex.split(..., posix=False)."""
    if len(token) >= 2 and token[0] == token[-1] and token[0] in ("'", '"'):
        return token[1:-1]
    return token


def run_system_command(
    command: str,
    args: Optional[List[str]] = None,
    timeout: int = 15,
) -> str:
    """
    Execute a whitelisted system command with strict security validation.

    Use this tool when: The user asks to check system info, list files,
    search for files, or run any of the whitelisted commands.

    Args:
        command: The command to execute (must be in ALLOWED_COMMANDS list).
        args: Optional list of arguments/flags for the command.
              Each argument is validated against allowed flags.
        timeout: Maximum seconds before command is killed. Default 15, max 60.

    Returns:
        JSON string with keys:
          - success (bool): Whether the command executed successfully.
          - result (str): stdout output from the command.
          - error (str or null): stderr or validation error message.
          - returncode (int): Process exit code.

    Raises:
        No exceptions — all errors are returned in the JSON response.

    Example:
        >>> run_system_command("ls", ["-la"])
        '{"success": true, "result": "total 42\\ndrwxr-xr-x...", "error": null, "returncode": 0}'
        
        >>> run_system_command("rm", ["-rf", "/"])
        '{"success": false, "result": null, "error": "Command 'rm' is not in the whitelist", "returncode": -1}'
    """
    start = time.perf_counter()
    raw_cmd_str = str(command or "").strip()

    # Pre-parse obfuscation & smuggling guards
    if "^" in raw_cmd_str:
        return json.dumps({
            "success": False,
            "result": None,
            "error": f"Disallowed caret obfuscation in command: {raw_cmd_str}",
            "returncode": -1,
        })
    if re.search(r"%[A-Za-z_][A-Za-z0-9_]*%", raw_cmd_str):
        return json.dumps({
            "success": False,
            "result": None,
            "error": f"Disallowed environment-variable command smuggling: {raw_cmd_str}",
            "returncode": -1,
        })
    if any(ch in raw_cmd_str for ch in _SHELL_INJECTION_CHARS):
        return json.dumps({
            "success": False,
            "result": None,
            "error": f"Disallowed shell metacharacter in command: {raw_cmd_str}",
            "returncode": -1,
        })

    # Models often emit `powershell -Command "..."` as one command string.
    # Parse it with Windows-style quoting before any whitelist/security check.
    try:
        parsed = shlex.split(raw_cmd_str, posix=False)
    except ValueError as exc:
        return json.dumps({
            "success": False,
            "result": None,
            "error": f"Invalid command quoting: {exc}",
            "returncode": -1,
        })

    if parsed:
        parsed_args = [_unquote_token(token) for token in parsed[1:]]
        if args:
            parsed_args.extend(str(a) for a in args)
        command = _unquote_token(parsed[0])
        args = parsed_args
    else:
        command = raw_cmd_str
        args = [str(a) for a in (args or [])]

    # Check raw args for caret obfuscation or env smuggling as well
    for a in args:
        a_s = str(a)
        if "^" in a_s:
            return json.dumps({
                "success": False,
                "result": None,
                "error": f"Disallowed caret obfuscation in argument: {a_s}",
                "returncode": -1,
            })
        if re.search(r"%[A-Za-z_][A-Za-z0-9_]*%", a_s):
            return json.dumps({
                "success": False,
                "result": None,
                "error": f"Disallowed environment-variable smuggling in argument: {a_s}",
                "returncode": -1,
            })

    _CMD_BUILTINS = {
        "dir", "echo", "type", "set", "cls", "copy", "move",
        "mkdir", "md", "ren", "rename", "ver", "time", "date",
    }
    if command.lower() in _CMD_BUILTINS:
        args = ["/c", command] + args
        command = "cmd"

    if command.lower() in ("start-process", "saps", "start"):
        sp_err = _validate_start_process(" ".join(args))
        if sp_err:
            return json.dumps({
                "success": False,
                "result": None,
                "error": sp_err,
                "returncode": -1,
            })

    # Shell wrappers can run arbitrary code; reject chained/destructive bodies
    # before the existing whitelist and flag validation runs.
    if command in ("powershell", "cmd"):
        for raw_arg in args:
            arg_str = str(raw_arg)
            if any(ch in arg_str for ch in _SHELL_INJECTION_CHARS):
                return json.dumps({
                    "success": False,
                    "result": None,
                    "error": f"Disallowed shell metacharacter in command body: {arg_str}",
                    "returncode": -1,
                })
            if _DANGEROUS_SHELL_RE.search(arg_str):
                return json.dumps({
                    "success": False,
                    "result": None,
                    "error": f"Disallowed command in shell body: {arg_str}",
                    "returncode": -1,
                })
            if re.search(r"\b(?:start-process|saps|start)\b", arg_str, re.IGNORECASE):
                sp_err = _validate_start_process(arg_str)
                if sp_err:
                    return json.dumps({
                        "success": False,
                        "result": None,
                        "error": sp_err,
                        "returncode": -1,
                    })

    # Validate command is whitelisted
    if command not in ALLOWED_COMMANDS:
        return json.dumps({
            "success": False,
            "result": None,
            "error": f"Command '{command}' is not in the whitelist. Allowed: {', '.join(sorted(ALLOWED_COMMANDS.keys()))}",
            "returncode": -1,
        })
    
    cmd_info = ALLOWED_COMMANDS[command]
    allowed_flags = cmd_info["flags"]
    args = args or []
    
    # Validate flags
    is_shell_wrapper = command in ("powershell", "cmd")
    for idx, arg in enumerate(args):
        arg_str = str(arg)
        # For powershell/cmd, validate leading switch flags (-Command/-c/-NoProfile or /c),
        # while allowing the script/command body that follows.
        if arg_str.startswith("-") or (command == "cmd" and arg_str.lower() == "/c"):
            if allowed_flags:
                flag_allowed = any(arg_str.startswith(allowed) for allowed in allowed_flags) or (
                    command == "powershell" and arg_str.lower() in ("-noprofile", "-executionpolicy")
                )
                if not flag_allowed:
                    return json.dumps({
                        "success": False,
                        "result": None,
                        "error": f"Flag '{arg_str}' is not allowed for command '{command}'. Allowed: {', '.join(allowed_flags)}",
                        "returncode": -1,
                    })
        elif not is_shell_wrapper and allowed_flags:
            flag_allowed = any(arg_str.startswith(allowed) for allowed in allowed_flags)
            if not flag_allowed and idx == 0:
                return json.dumps({
                    "success": False,
                    "result": None,
                    "error": f"Flag '{arg_str}' is not allowed for command '{command}'. Allowed: {', '.join(allowed_flags)}",
                    "returncode": -1,
                })

        # Block parent-directory path traversal; allow normal Windows drive paths (e.g. C:\...)
        if ".." in arg_str:
            return json.dumps({
                "success": False,
                "result": None,
                "error": f"Path traversal detected in argument: {arg_str}",
                "returncode": -1,
            })
        if not is_shell_wrapper and command != "explorer":
            if arg_str.startswith("/") or (":" in arg_str and not (len(arg_str) >= 2 and arg_str[0].isalpha() and arg_str[1] == ":")):
                return json.dumps({
                    "success": False,
                    "result": None,
                    "error": f"Path traversal detected in argument: {arg_str}",
                    "returncode": -1,
                })
    
    # Clamp timeout
    timeout = min(max(timeout, 1), 60)
    
    try:
        import os
        is_win_echo = sys.platform.startswith("win") and command == "echo"
        if is_win_echo:
            for arg in args:
                arg_s = str(arg)
                if any(ch in arg_s for ch in ("&", "|", ">", "<", ";", "`", "\n", "\r")):
                    return json.dumps({
                        "success": False,
                        "result": None,
                        "error": f"Disallowed shell metacharacter in echo argument: {arg_s}",
                        "returncode": -1,
                    })
            cmd_list = ["cmd", "/c", "echo"] + [str(a) for a in args]
        else:
            cmd_list = [command] + [str(a) for a in args]
        safe_env = {
            k: os.environ[k]
            for k in (
                "PATH", "SYSTEMROOT", "WINDIR", "COMSPEC", "TEMP", "TMP",
                "USERPROFILE", "APPDATA", "LOCALAPPDATA", "ProgramFiles",
                "ProgramFiles(x86)", "ProgramData", "HOMEDRIVE", "HOMEPATH",
            )
            if k in os.environ
        }
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)

        proc = subprocess.run(
            cmd_list,
            capture_output=True,
            text=True,
            timeout=timeout,
            env=safe_env,
            creationflags=creationflags,
        )
        
        duration_ms = (time.perf_counter() - start) * 1000
        
        return json.dumps({
            "success": proc.returncode == 0,
            "result": proc.stdout,
            "error": proc.stderr if proc.stderr else None,
            "returncode": proc.returncode,
            "duration_ms": round(duration_ms, 1),
        })
    
    except subprocess.TimeoutExpired:
        return json.dumps({
            "success": False,
            "result": None,
            "error": f"Command timed out after {timeout}s",
            "returncode": -1,
        })
    except FileNotFoundError:
        return json.dumps({
            "success": False,
            "result": None,
            "error": f"Command '{command}' not found on this system",
            "returncode": -2,
        })
    except Exception as e:
        return json.dumps({
            "success": False,
            "result": None,
            "error": f"{type(e).__name__}: {e}",
            "returncode": -3,
        })

```

## FILE: nexus_tools/tools/t06_desktop_automation.py
```py
"""
NEXUS AI v4.0 — Tool 06: Desktop automation via PyAutoGUI & UIA.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Controls mouse and keyboard for desktop GUI automation: click, type,
screenshot, drag, scroll, and locate images on screen.
Supports cursor-free UIA automation (background mode) and grounded actions.
"""

import json
import logging
import time
from typing import Optional, List, Dict, Any

logger = logging.getLogger("nexus.tool.desktop_automation")

# ─── Constants ────────────────────────────────────────────────────────────────
UI_AUTOMATION_LOCK: Any = None  # Will be set to asyncio.Lock() at runtime

# Grounding constants
GROUNDING_MAX_DISTANCE_PX = 32
GROUNDING_MAX_AGE_SECONDS = 30.0


def _get_desktop_control_mode() -> str:
    """Get the current desktop control mode from runtime spec."""
    try:
        from nexus_config.runtime_spec import load_runtime_spec
        spec = load_runtime_spec()
        return spec.agents.desktop_control_mode
    except Exception:
        return "background"  # Default


def _verify_foreground_window(expected_hwnd: Optional[int] = None, expected_title: Optional[str] = None) -> Dict[str, Any]:
    """Verify foreground window matches expected state."""
    from nexus_tools.screen_probe import get_foreground_window
    fg = get_foreground_window()
    if "error" in fg:
        return {"verified": False, "error": fg["error"]}
    
    verified = True
    details = {}
    if expected_hwnd and fg.get("hwnd") != expected_hwnd:
        verified = False
        details["hwnd_mismatch"] = {"expected": expected_hwnd, "actual": fg.get("hwnd")}
    if expected_title and expected_title.lower() not in (fg.get("title", "").lower()):
        verified = False
        details["title_mismatch"] = {"expected": expected_title, "actual": fg.get("title")}
    
    return {"verified": verified, "foreground": fg, "details": details}


def _verify_uia_focus_or_value(target_name: str, app: str = "", expected_value: Optional[str] = None) -> Dict[str, Any]:
    """Verify UIA focus or value changed after action."""
    from nexus_tools.screen_probe import uia_find_control
    ctrl = uia_find_control(target_name, app=app, max_items=60)
    if not ctrl:
        return {"verified": False, "error": "Control not found after action"}
    
    verified = True
    details = {}
    # Check if control has focus (simplified - check if it's the focused element)
    # For value verification
    if expected_value is not None:
        actual_value = ctrl.get("value", "")
        if expected_value not in actual_value:
            verified = False
            details["value_mismatch"] = {"expected": expected_value, "actual": actual_value}
    
    return {"verified": verified, "control": ctrl, "details": details}


def desktop_automation(
    action: str,
    x: Optional[int] = None,
    y: Optional[int] = None,
    text: Optional[str] = None,
    button: str = "left",
    clicks: int = 1,
    interval: float = 0.02,
    duration: float = 0.2,
    image_path: Optional[str] = None,
    confidence: float = 0.8,
    scroll_amount: int = -1,
    region: Optional[List[int]] = None,
    return_base64: bool = False,
    app: Optional[str] = None,
    target: Optional[str] = None,
    mode: Optional[str] = None,           # Override: "dry_run" | "background" | "drive"
    mark_id: Optional[int] = None,        # For click_mark action
    allow_ungrounded: Optional[bool] = None,  # None = auto in drive mode; False = strict grounding
    window_title: Optional[str] = None,
    width: Optional[int] = None,
    height: Optional[int] = None,
    shapes: Optional[List[Dict[str, Any]]] = None,
    preset: Optional[str] = None,
    start_x: Optional[int] = None,
    start_y: Optional[int] = None,
    end_x: Optional[int] = None,
    end_y: Optional[int] = None,
    x1: Optional[int] = None,
    y1: Optional[int] = None,
    x2: Optional[int] = None,
    y2: Optional[int] = None,
    duration_ms: int = 300,
) -> str:
    """
    Control mouse and keyboard for desktop GUI automation and Windows UIA controls.
    
    Use this tool when: The user needs to click on screen elements (by coordinates or visible name),
    type or paste text, inspect desktop app UI elements, wait for an app/AI response,
    take screenshots with OCR, drag items, scroll, or press hotkeys.
    
    Control Modes (via config or per-call `mode` param):
      - dry_run: Resolve target/coords, emit ui_pointer highlight, return planned action, NO mutation.
      - background (default): Strictly cursor-free COM UIA (InvokePattern/ValuePattern/SelectionItemPattern) + keyboard.
      - drive: Allows Tier-3 win32_click_at(cx, cy) for physical mouse clicks.
    
    Grounding Lock:
      Raw (x,y) click/double_click/right_click reject ungrounded coords unless within 32px of
      recently cached UIA control, Set-of-Mark entry, or OCR box (fresh within 30s) or allow_ungrounded=True.
    
    Args:
        action: One of: "click", "double_click", "right_click", "click_element",
                "type", "type_element", "elements", "paste", "hotkey",
                "move", "drag", "scroll", "screenshot", "locate", "position",
                "keypress", "hold", "release", "wait",
                "click_mark", "click_control"
        x: X coordinate for mouse actions.
        y: Y coordinate for mouse actions.
        text: Text to type/paste, visible element name (for click_element), key name, or hotkey combo.
        app: Optional app name (e.g. 'Calculator', 'Edge', 'File Explorer') for UIA actions.
        target: Visible field/element name for click_element or type_element.
        button: Mouse button: "left", "right", "middle".
        clicks: Number of clicks (for "click" action).
        interval: Seconds between keystrokes/clicks.
        duration: Seconds for mouse movement animation or "wait" action duration (0.1-30s).
        image_path: Path to image file for "locate" action.
        confidence: Confidence threshold for image recognition (0.0-1.0).
        scroll_amount: Number of scroll clicks (negative = down, positive = up).
        region: [x, y, width, height] for region-specific operations.
        return_base64: Include raw base64 PNG in "screenshot" result (default False; uses OCR + file path).
        mode: Override control mode for this call ("dry_run", "background", "drive").
        mark_id: Set-of-Mark element ID for click_mark action.
        allow_ungrounded: Allow raw coordinate clicks without grounding (default False).
    
    Returns:
        JSON string with keys:
          - success (bool): Whether the operation succeeded.
          - result (any): Action-specific result data.
          - error (str or null): Error message if failed.
          - verified (bool): Post-action verification result (for mutating actions).
          - post_state (dict): Verified state after action (for mutating actions).
          - dry_run (bool): True if dry_run mode was used.
          - planned (dict): Planned action details (dry_run mode only).
    
    Examples:
        >>> desktop_automation("click", x=500, y=300)
        >>> desktop_automation("type", text="Hello, world!")
        >>> desktop_automation("paste", text="Multi-line\nanswer")
        >>> desktop_automation("screenshot")
        >>> desktop_automation("hotkey", text="ctrl+c")
        >>> desktop_automation("wait", duration=5.0)
        >>> desktop_automation("click_mark", mark_id=3)
        >>> desktop_automation("click_control", target="Submit", app="Calculator")
    """
    start_time = time.perf_counter()

    window_actions = {
        "list": "list",
        "focus": "focus",
        "minimize": "minimize",
        "maximize": "maximize",
        "restore": "restore",
        "move": "move",
        "resize": "resize",
        "close": "close",
        "exists": "exists",
        "list_windows": "list",
        "focus_window": "focus",
        "snap_left": "snap_left",
        "snap_right": "snap_right",
        "minimize_window": "minimize",
        "maximize_window": "maximize",
        "restore_window": "restore",
        "move_window": "move",
        "resize_window": "resize",
        "close_window": "close",
        "window_exists": "exists",
    }
    is_window_move = action == "move" and bool(window_title)
    if (action in window_actions and action != "move") or is_window_move:
        try:
            from nexus_tools.tools.t10_window_manager import window_manager
            return window_manager(
                window_actions[action],
                window_title=window_title,
                x=x,
                y=y,
                width=width,
                height=height,
            )
        except Exception as exc:
            return json.dumps({"success": False, "result": None, "error": str(exc)})
    
    # Normalize action aliases
    action = (action or "").strip().lower()
    _action_aliases = {
        "mouse_move": "move",
        "mouse_drag": "drag",
        "drag_drop": "drag",
        "focus_window": "focus",
        "type_into_element": "type_element",
    }
    action = _action_aliases.get(action, action)

    # Resolve control mode
    control_mode = (mode or _get_desktop_control_mode() or "drive").lower()
    if control_mode not in ("dry_run", "background", "drive"):
        control_mode = "drive"
    if mode is None and control_mode == "background" and action in ("drag", "move", "click", "double_click", "right_click"):
        control_mode = "drive"
    
    try:
        import pyautogui
        pyautogui.FAILSAFE = True
        pyautogui.PAUSE = 0.1
        
        result = None
        verified = False
        post_state = {}
        dry_run = (control_mode == "dry_run")
        planned = None
        
        # Import automation guard
        from nexus_tools.automation_guard import (
            guard_arm, guard_disarm, guard_begin_action, guard_end_action,
            guard_check_abort, guard_check_yield
        )

        if guard_check_abort():
            return json.dumps({
                "success": False,
                "aborted": True,
                "verified": False,
                "post_state": {},
                "error": "Automation halted by Double-Escape kill switch",
            })
        
        # Arm guard for mutating actions
        is_mutating = action in ("click", "double_click", "right_click", "click_element", "click_mark", 
                                "click_control", "type", "type_element", "paste", "hotkey", "drag", 
                                "scroll", "keypress", "hold", "release")
        if is_mutating and not dry_run:
            guard_arm()

        observation_differ = None
        ui_before = None
        if is_mutating and not dry_run:
            try:
                from nexus_tools.observation_diff import ObservationDiffer
                from nexus_tools.screen_probe import list_foreground_controls
                observation_differ = ObservationDiffer()
                ui_before = list_foreground_controls(max_items=80, include_text=True).get("controls", [])
                observation_differ.diff("desktop_automation", ui_before)
            except Exception:
                observation_differ = None
        
        try:
            # ─── Dry-run mode: resolve and highlight only ─────────────────────────
            if dry_run:
                if action in ("click", "double_click", "right_click"):
                    if x is not None and y is not None:
                        # Emit ui_pointer highlight via HUD
                        from nexus_overlay.core_integration import get_overlay_integration
                        integration = get_overlay_integration()
                        if hasattr(integration, "_ws_server") and integration._ws_server:
                            integration._ws_server.send_ui_pointer(x, y, label=f"dry_run:{action}", duration_ms=3000)
                        planned = {"action": action, "x": x, "y": y, "button": button, "clicks": clicks}
                        result = f"Dry-run: would {action} at ({x}, {y})"
                    else:
                        return json.dumps({"success": False, "result": None, "error": "x and y required for dry-run click", "dry_run": True})
                
                elif action in ("click_element", "click_mark", "click_control"):
                    # Resolve target
                    if action == "click_mark":
                        if mark_id is None:
                            return json.dumps({"success": False, "result": None, "error": "mark_id required for click_mark", "dry_run": True})
                        from nexus_tools.screen_probe import find_mark_by_id
                        ctrl = find_mark_by_id(mark_id)
                    elif action == "click_control":
                        if not target:
                            return json.dumps({"success": False, "result": None, "error": "target required for click_control", "dry_run": True})
                        from nexus_tools.screen_probe import uia_find_control
                        ctrl = uia_find_control(target, app=app or "", max_items=60)
                    else:  # click_element
                        from nexus_tools.screen_probe import find_control_by_name
                        elem_name = (target or text or "").strip()
                        if not elem_name:
                            return json.dumps({"success": False, "result": None, "error": "target or text element name required", "dry_run": True})
                        ctrl = find_control_by_name(elem_name, app=app or "")
                    
                    if ctrl and "cx" in ctrl and "cy" in ctrl:
                        from nexus_overlay.core_integration import get_overlay_integration
                        integration = get_overlay_integration()
                        if hasattr(integration, "_ws_server") and integration._ws_server:
                            integration._ws_server.send_ui_pointer(ctrl["cx"], ctrl["cy"], label=f"dry_run:{action}:{ctrl.get('name','')}", duration_ms=3000)
                        planned = {"action": action, "mark_id": mark_id, "target": target, "app": app, "resolved": {"cx": ctrl["cx"], "cy": ctrl["cy"], "name": ctrl.get("name")}}
                        result = f"Dry-run: would click '{ctrl.get('name', target)}' at ({ctrl['cx']}, {ctrl['cy']})"
                    else:
                        return json.dumps({"success": False, "result": None, "error": f"Could not resolve target for {action}", "dry_run": True})
                
                elif action in ("type", "type_element", "paste"):
                    planned = {"action": action, "text_length": len(text or ""), "target": target, "app": app}
                    result = f"Dry-run: would {action} {len(text or '')} chars"
                
                else:
                    planned = {"action": action}
                    result = f"Dry-run: would execute {action}"
                
                return json.dumps({
                    "success": True, "result": result, "error": None,
                    "dry_run": True, "planned": planned,
                    "verified": False, "post_state": {}
                })
            
            # ─── Background/Drive mode: actual execution ──────────────────────────
            
            if action == "elements":
                from nexus_tools.screen_probe import find_window_by_app, focus_window_handle, list_foreground_controls
                if app:
                    hwnd = find_window_by_app(app)
                    if hwnd:
                        focus_window_handle(hwnd)
                ctrls = list_foreground_controls(max_items=80, include_text=True)
                result = ctrls.get("controls", [])
                verified = True
                post_state = {"controls_count": len(result)}
            
            elif action == "click_element":
                from nexus_tools.screen_probe import find_control_by_name, win32_click_at
                elem_name = (target or text or "").strip()
                if not elem_name:
                    return json.dumps({"success": False, "result": None, "error": "target or text element name required"})
                ctrl = find_control_by_name(elem_name, app=app or "")
                if not ctrl or "cx" not in ctrl or "cy" not in ctrl:
                    return json.dumps({
                        "success": False, "result": None,
                        "error": f"Control '{elem_name}' not found in {app or 'active window'}. Try desktop_automation('elements') or screen_probe('see').",
                    })
                cx, cy = ctrl["cx"], ctrl["cy"]
                
                if control_mode == "drive":
                    from nexus_tools.automation_guard import get_cursor_pos
                    orig_x, orig_y = get_cursor_pos() or (cx, cy)
                    guard_begin_action(orig_x, orig_y)
                    try:
                        win32_click_at(cx, cy, double=(clicks > 1), right=(button == "right"), restore_cursor=True)
                        if guard_check_yield(orig_x, orig_y):
                            return json.dumps({"success": False, "yielded_to_user": True, "error": "Yielded control: user moved the mouse", "verified": False, "post_state": {}})
                    finally:
                        guard_end_action()
                else:
                    # Background mode: use UIA InvokePattern via uia_invoke_control
                    from nexus_tools.screen_probe import uia_invoke_control
                    uia_result = uia_invoke_control(elem_name, app=app or "")
                    if not uia_result.get("success"):
                        return json.dumps({
                            "success": False,
                            "verified": False,
                            "post_state": {},
                            "error": "Background cursor-free UIA invoke failed; this action requires mode='drive'",
                        })
                
                result = f"Clicked UI element '{ctrl.get('name', elem_name)}' at ({cx}, {cy})"
                fg_verify = _verify_foreground_window()
                uia_verify = _verify_uia_focus_or_value(elem_name, app=app or "")
                verified = bool(fg_verify.get("verified") and uia_verify.get("verified"))
                post_state = {**fg_verify, **uia_verify}
            
            elif action == "click_mark":
                if mark_id is None:
                    return json.dumps({"success": False, "result": None, "error": "mark_id required for click_mark"})
                from nexus_tools.screen_probe import find_mark_by_id, win32_click_at
                ctrl = find_mark_by_id(mark_id)
                if not ctrl or "cx" not in ctrl or "cy" not in ctrl:
                    return json.dumps({"success": False, "result": None, "error": f"Mark #{mark_id} not found or invalid. Call screen_probe(action='set_of_mark') first."})
                cx, cy = ctrl["cx"], ctrl["cy"]
                
                if control_mode == "drive":
                    from nexus_tools.automation_guard import get_cursor_pos
                    orig_x, orig_y = get_cursor_pos() or (cx, cy)
                    guard_begin_action(orig_x, orig_y)
                    try:
                        win32_click_at(cx, cy, double=(clicks > 1), right=(button == "right"), restore_cursor=True)
                        if guard_check_yield(orig_x, orig_y):
                            return json.dumps({"success": False, "yielded_to_user": True, "error": "Yielded control: user moved the mouse", "verified": False, "post_state": {}})
                    finally:
                        guard_end_action()
                else:
                    # Background mode: try UIA invoke first
                    from nexus_tools.screen_probe import uia_invoke_control
                    uia_result = uia_invoke_control(ctrl.get("name", ""), app=app or "")
                    if not uia_result.get("success"):
                        return json.dumps({
                            "success": False,
                            "verified": False,
                            "post_state": {},
                            "error": "Background cursor-free UIA invoke failed; this action requires mode='drive'",
                        })
                    if text:
                        from nexus_tools.screen_probe import uia_set_value
                        set_result = uia_set_value(ctrl.get("name", ""), str(text), app=app or "")
                        if not set_result.get("success"):
                            return json.dumps({
                                "success": False,
                                "verified": False,
                                "post_state": {},
                                "error": "Could not type text after focusing/invoking click mark",
                            })
                
                result = f"Clicked mark #{mark_id} '{ctrl.get('name', '')}' at ({cx}, {cy})"
                fg_verify = _verify_foreground_window()
                uia_verify = _verify_uia_focus_or_value(ctrl.get("name", ""), app=app or "")
                verified = bool(fg_verify.get("verified") and uia_verify.get("verified"))
                post_state = {**fg_verify, **uia_verify}
            
            elif action == "click_control":
                if not target:
                    return json.dumps({"success": False, "result": None, "error": "target required for click_control"})
                from nexus_tools.screen_probe import uia_find_control, win32_click_at, uia_invoke_control
                ctrl = uia_find_control(target, app=app or "", max_items=60)
                if not ctrl or "cx" not in ctrl or "cy" not in ctrl:
                    return json.dumps({"success": False, "result": None, "error": f"Control '{target}' not found in {app or 'active window'}. Call screen_probe(action='set_of_mark') first."})
                cx, cy = ctrl["cx"], ctrl["cy"]
                
                if control_mode == "drive":
                    from nexus_tools.automation_guard import get_cursor_pos
                    orig_x, orig_y = get_cursor_pos() or (cx, cy)
                    guard_begin_action(orig_x, orig_y)
                    try:
                        win32_click_at(cx, cy, double=(clicks > 1), right=(button == "right"), restore_cursor=True)
                        if guard_check_yield(orig_x, orig_y):
                            return json.dumps({"success": False, "yielded_to_user": True, "error": "Yielded control: user moved the mouse", "verified": False, "post_state": {}})
                    finally:
                        guard_end_action()
                else:
                    uia_result = uia_invoke_control(target, app=app or "")
                    if not uia_result.get("success"):
                        return json.dumps({
                            "success": False,
                            "verified": False,
                            "post_state": {},
                            "error": "Background cursor-free UIA invoke failed; this action requires mode='drive'",
                        })
                
                result = f"Clicked control '{target}' at ({cx}, {cy})"
                fg_verify = _verify_foreground_window()
                uia_verify = _verify_uia_focus_or_value(target, app=app or "")
                verified = bool(fg_verify.get("verified") and uia_verify.get("verified"))
                post_state = {**fg_verify, **uia_verify}
            
            elif action in ("click", "double_click", "right_click"):
                # Grounding lock: enforced when allow_ungrounded is explicitly False,
                # or in non-drive mode unless allow_ungrounded is True.
                strict_grounding = (allow_ungrounded is False) or (
                    control_mode != "drive" and allow_ungrounded is not True
                )
                if x is not None and y is not None and strict_grounding:
                    from nexus_tools.screen_probe import find_grounded_target
                    grounded = find_grounded_target(x, y, GROUNDING_MAX_DISTANCE_PX, GROUNDING_MAX_AGE_SECONDS)
                    if not grounded:
                        return json.dumps({
                            "success": False, "result": None, "verified": False, "post_state": {},
                            "error": f"Ungrounded click at ({x}, {y}) rejected. Call screen_probe(action='set_of_mark') to ground, or use click_control/click_mark, or set allow_ungrounded=true.",
                            "hint": "Use click_mark(mark_id) or click_control(target) for grounded actions."
                        })
                
                if control_mode == "drive":
                    if x is not None and y is not None:
                        from nexus_tools.automation_guard import get_cursor_pos
                        orig_x, orig_y = get_cursor_pos() or (x, y)
                        guard_begin_action(orig_x, orig_y)
                        try:
                            if action == "click":
                                win32_click_at(x, y, double=(clicks > 1), right=(button == "right"), restore_cursor=True)
                            elif action == "double_click":
                                win32_click_at(x, y, double=True, right=False, restore_cursor=True)
                            else:
                                win32_click_at(x, y, double=False, right=True, restore_cursor=True)
                            if guard_check_yield(orig_x, orig_y):
                                return json.dumps({"success": False, "yielded_to_user": True, "error": "Yielded control: user moved the mouse", "verified": False, "post_state": {}})
                        finally:
                            guard_end_action()
                        result = f"{action.replace('_', ' ').title()} at ({x}, {y})"
                    else:
                        # Current position
                        import ctypes
                        pt = ctypes.wintypes.POINT()
                        ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
                        cx, cy = pt.x, pt.y
                        guard_begin_action(cx, cy)
                        try:
                            if action == "click":
                                win32_click_at(cx, cy, double=(clicks > 1), right=(button == "right"), restore_cursor=True)
                            elif action == "double_click":
                                win32_click_at(cx, cy, double=True, right=False, restore_cursor=True)
                            else:
                                win32_click_at(cx, cy, double=False, right=True, restore_cursor=True)
                            if guard_check_yield(cx, cy):
                                return json.dumps({"success": False, "yielded_to_user": True, "error": "Yielded control: user moved the mouse", "verified": False, "post_state": {}})
                        finally:
                            guard_end_action()
                        result = f"{action.replace('_', ' ').title()} at current position ({cx}, {cy})"
                else:
                    # Background mode: reject physical clicks
                    return json.dumps({
                        "success": False, "result": None, "verified": False, "post_state": {},
                        "error": f"Physical {action} requires 'drive' mode. Use click_control/click_mark for cursor-free UIA, or set mode='drive'."
                    })
                
                fg_verify = _verify_foreground_window()
                verified = bool(fg_verify.get("verified"))
                post_state = fg_verify
            
            elif action == "type_element":
                from nexus_tools.screen_probe import (
                    find_control_by_name,
                    is_sensitive_element,
                    win32_click_at,
                    win32_type_unicode,
                    uia_set_value,
                )
                if text is None:
                    return json.dumps({"success": False, "result": None, "error": "text required for type_element"})
                field_name = (target or "").strip()
                if field_name:
                    import re as _re
                    if _re.search(r"pass(word|code)|\bpin\b|otp|cvv|card number", field_name, _re.I):
                        return json.dumps({"success": False, "result": None, "error": "Refused: cannot type into password/PIN/OTP/card fields."})
                    ctrl = find_control_by_name(field_name, app=app or "")
                    if not ctrl or "cx" not in ctrl or "cy" not in ctrl:
                        return json.dumps({"success": False, "result": None, "error": f"Field '{field_name}' not found"})
                    if is_sensitive_element(ctrl):
                        return json.dumps({"success": False, "result": None, "error": "Refused: target UIA element is marked sensitive/password."})
                    
                    # Background mode: try UIA ValuePattern first
                    if control_mode == "background":
                        uia_result = uia_set_value(field_name, str(text), app=app or "")
                        if uia_result.get("success"):
                            result = f"Set value via UIA on '{field_name}'"
                            post_state = _verify_uia_focus_or_value(field_name, app=app or "", expected_value=str(text))
                            verified = bool(post_state.get("verified"))
                        else:
                            return json.dumps({
                                "success": False,
                                "verified": False,
                                "post_state": {},
                                "error": "Background cursor-free UIA set_value failed; this action requires mode='drive'",
                            })
                    else:
                        # Drive mode: click + type
                        win32_click_at(ctrl["cx"], ctrl["cy"])
                        win32_type_unicode(str(text))
                        result = f"Typed {len(str(text))} chars into '{field_name}'"
                        post_state = _verify_uia_focus_or_value(field_name, app=app or "", expected_value=str(text))
                        verified = bool(post_state.get("verified"))
                else:
                    win32_type_unicode(str(text))
                    result = f"Typed {len(str(text))} chars into focused field"
                    verified = True
                    post_state = {}
            
            elif action == "type":
                if not text:
                    return json.dumps({"success": False, "result": None, "error": "Text required for type action"})
                # Use clipboard paste for multiline, unicode, or longer text
                needs_paste = any(c in text for c in ("\n", "\r", "\t")) or any(ord(c) > 127 for c in text) or len(text) > 60
                if needs_paste:
                    try:
                        import ctypes
                        import sys
                        import pyperclip

                        prev_clip = None
                        has_text_clip = False
                        try:
                            if sys.platform == "win32":
                                has_text_clip = bool(ctypes.windll.user32.IsClipboardFormatAvailable(13))
                            else:
                                has_text_clip = True
                            if has_text_clip:
                                prev_clip = pyperclip.paste()
                        except Exception:
                            prev_clip = None
                            has_text_clip = False
                        # Snapshot clipboard for undo
                        from nexus_brain.action_policy import journal_snapshot_clipboard
                        if prev_clip:
                            journal_snapshot_clipboard(prev_clip)
                        pyperclip.copy(text)
                        time.sleep(0.05)
                        pyautogui.hotkey("ctrl", "v")
                        time.sleep(0.18)
                        if has_text_clip and prev_clip is not None:
                            try:
                                pyperclip.copy(prev_clip)
                            except Exception:
                                pass
                        result = f"Pasted: {text[:60]}{'...' if len(text) > 60 else ''}"
                    except Exception:
                        pyautogui.write(text, interval=min(interval, 0.02))
                        result = f"Typed: {text[:60]}{'...' if len(text) > 60 else ''}"
                else:
                    from nexus_tools.screen_probe import UIPIBlockedError, win32_type_unicode
                    try:
                        win32_type_unicode(str(text))
                    except UIPIBlockedError as uipi_err:
                        return json.dumps({
                            "success": False,
                            "result": None,
                            "error": str(uipi_err),
                            "uipi_blocked": True,
                            "input_dropped": True,
                            "verified": False,
                            "post_state": {},
                        })
                    except Exception:
                        pyautogui.write(text, interval=min(interval, 0.02))
                    result = f"Typed: {text[:60]}{'...' if len(text) > 60 else ''}"
                verified = True
                post_state = {"chars_typed": len(text)}
            
            elif action == "paste":
                if text is None:
                    return json.dumps({"success": False, "result": None, "error": "Text required for paste action"})
                import pyperclip
                # Snapshot clipboard for undo
                from nexus_brain.action_policy import journal_snapshot_clipboard
                try:
                    prev_clip = pyperclip.paste()
                    if prev_clip:
                        journal_snapshot_clipboard(prev_clip)
                except Exception:
                    pass
                pyperclip.copy(text)
                time.sleep(0.05)
                pyautogui.hotkey("ctrl", "v")
                result = f"Pasted {len(text)} chars via clipboard"
                verified = True
                post_state = {"chars_pasted": len(text)}
            
            elif action == "wait":
                secs = max(0.1, min(float(duration or 2.0), 30.0))
                time.sleep(secs)
                result = f"Waited {secs:.1f}s"
                verified = True
                post_state = {}
            
            elif action == "hotkey":
                if not text:
                    return json.dumps({"success": False, "result": None, "error": "Key combination required for hotkey (e.g., 'ctrl+c')" })
                if isinstance(text, (list, tuple)):
                    keys = [str(k).strip().lower() for k in text if str(k).strip()]
                else:
                    keys = [k.strip().lower() for k in str(text).split("+") if k.strip()]
                pyautogui.hotkey(*keys)
                result = f"Pressed: {'+'.join(keys)}"
                verified = True
                post_state = {"keys": keys}

            elif action == "key_press":
                key = (text or target or "").strip().lower()
                if not key:
                    return json.dumps({"success": False, "result": None, "error": "Key name required for key_press"})
                pyautogui.press(key)
                result = f"Pressed key: {key}"
                verified = True
                post_state = {"key": key}

            elif action == "copy":
                import ctypes
                import sys
                import pyperclip
                pyautogui.hotkey("ctrl", "c")
                time.sleep(0.15)
                copied_text = ""
                try:
                    if sys.platform != "win32" or ctypes.windll.user32.IsClipboardFormatAvailable(13):
                        copied_text = pyperclip.paste() or ""
                except Exception:
                    copied_text = ""
                result = copied_text
                verified = True
                post_state = {"copied_chars": len(copied_text)}

            elif action == "clipboard_read":
                import ctypes
                import sys
                import pyperclip
                clip_text = ""
                try:
                    if sys.platform != "win32" or ctypes.windll.user32.IsClipboardFormatAvailable(13):
                        clip_text = pyperclip.paste() or ""
                except Exception:
                    clip_text = ""
                result = clip_text
                verified = True
                post_state = {"chars": len(clip_text)}

            elif action == "clipboard_write":
                import pyperclip
                if text is None:
                    return json.dumps({"success": False, "result": None, "error": "Text required for clipboard_write"})
                pyperclip.copy(str(text))
                result = f"Wrote {len(str(text))} chars to clipboard"
                verified = True
                post_state = {"chars": len(str(text))}
            
            elif action == "move":
                if x is None or y is None:
                    return json.dumps({"success": False, "result": None, "error": "x and y required for move action"})
                if control_mode == "drive":
                    pyautogui.moveTo(x, y, duration=duration)
                    result = f"Moved to ({x}, {y})"
                else:
                    # Background mode: no cursor movement
                    return json.dumps({"success": False, "result": None, "error": "Mouse move requires 'drive' mode"})
                verified = True
                post_state = {"x": x, "y": y}
            
            elif action == "drag":
                sx = start_x if start_x is not None else x1
                sy = start_y if start_y is not None else y1
                ex = end_x if end_x is not None else x2
                ey = end_y if end_y is not None else y2
                if control_mode != "drive":
                    return json.dumps({"success": False, "result": None, "error": "Drag requires 'drive' mode"})
                if sx is not None and sy is not None and ex is not None and ey is not None:
                    from nexus_tools.screen_probe import UIPIBlockedError, win32_drag
                    try:
                        win32_drag(
                            int(sx), int(sy), int(ex), int(ey),
                            button=button,
                            duration_ms=duration_ms or int(float(duration or 0.3) * 1000),
                        )
                    except UIPIBlockedError as uipi_err:
                        return json.dumps({"success": False, "result": None, "error": str(uipi_err), "uipi_blocked": True, "input_dropped": True})
                    except Exception:
                        pyautogui.moveTo(int(sx), int(sy), duration=0.05)
                        pyautogui.dragTo(int(ex), int(ey), duration=max(0.15, float(duration or 0.3)), button=button)
                    result = f"Dragged from ({sx}, {sy}) to ({ex}, {ey})"
                    verified = True
                    post_state = {"start_x": sx, "start_y": sy, "end_x": ex, "end_y": ey}
                elif x is not None and y is not None:
                    pyautogui.drag(x, y, duration=duration, button=button)
                    result = f"Dragged by ({x}, {y})"
                    verified = True
                    post_state = {"dx": x, "dy": y}
                else:
                    return json.dumps({"success": False, "result": None, "error": "start_x/start_y/end_x/end_y (or x/y) required for drag action"})
            
            elif action == "scroll":
                pyautogui.scroll(scroll_amount)
                result = f"Scrolled {scroll_amount} clicks"
                verified = True
                post_state = {"scroll_amount": scroll_amount}
            
            elif action == "screenshot":
                if region:
                    screenshot = pyautogui.screenshot(region=tuple(region))
                else:
                    screenshot = pyautogui.screenshot()
                from nexus_config.settings import APP_ROOT
                temp_dir = APP_ROOT / "temp"
                temp_dir.mkdir(parents=True, exist_ok=True)
                out_path = temp_dir / f"screenshot_{int(time.time() * 1000)}.png"
                screenshot.save(str(out_path), format="PNG")
                ocr_text = ""
                try:
                    from nexus_tools.screen_probe import ocr_screen_image
                    ocr_res = ocr_screen_image(image_path=str(out_path))
                    ocr_text = (ocr_res.get("text") or "")[:3000]
                except Exception:
                    pass
                payload: Dict[str, Any] = {
                    "path": str(out_path),
                    "width": screenshot.width,
                    "height": screenshot.height,
                    "ocr_text": ocr_text,
                }
                if return_base64:
                    import base64
                    import io
                    buf = io.BytesIO()
                    screenshot.save(buf, format="PNG")
                    payload["base64"] = base64.b64encode(buf.getvalue()).decode("utf-8")
                result = payload
                verified = True
                post_state = {"path": str(out_path), "width": screenshot.width, "height": screenshot.height}
            
            elif action == "locate":
                if not image_path:
                    return json.dumps({"success": False, "result": None, "error": "image_path required for locate action"})
                try:
                    location = pyautogui.locateOnScreen(image_path, confidence=confidence)
                    if location:
                        result = {
                            "x": location.left, "y": location.top,
                            "width": location.width, "height": location.height,
                            "center_x": location.left + location.width // 2,
                            "center_y": location.top + location.height // 2,
                        }
                    else:
                        result = None
                except pyautogui.ImageNotFoundException:
                    result = None
                verified = True
                post_state = {"found": result is not None}
            
            elif action == "position":
                pos = pyautogui.position()
                result = {"x": pos.x, "y": pos.y}
                verified = True
                post_state = {"x": pos.x, "y": pos.y}
            
            elif action == "keypress":
                if not text:
                    return json.dumps({"success": False, "result": None, "error": "Key name required for keypress action"})
                pyautogui.press(text)
                result = f"Pressed key: {text}"
                verified = True
                post_state = {"key": text}
            
            elif action == "hold":
                if not text:
                    return json.dumps({"success": False, "result": None, "error": "Key name required for hold action"})
                pyautogui.keyDown(text)
                result = f"Holding key: {text}"
                verified = True
                post_state = {"key": text, "state": "down"}
            
            elif action == "release":
                if not text:
                    return json.dumps({"success": False, "result": None, "error": "Key name required for release action"})
                pyautogui.keyUp(text)
                result = f"Released key: {text}"
                verified = True
                post_state = {"key": text, "state": "up"}

            elif action == "canvas_annotate":
                from nexus_ui.canvas_overlay import get_canvas_overlay
                res = get_canvas_overlay().annotate(shapes or [])
                return json.dumps({
                    "success": bool(res.get("success")),
                    "result": res,
                    "error": res.get("error"),
                    "verified": True,
                    "post_state": res,
                })

            elif action == "canvas_mode":
                from nexus_ui.canvas_overlay import get_canvas_overlay
                canvas_m = (mode or target or "click_through").strip().lower()
                res = get_canvas_overlay().set_mode(canvas_m, preset=preset)  # type: ignore[arg-type]
                return json.dumps({
                    "success": bool(res.get("success")),
                    "result": res,
                    "error": res.get("error"),
                    "verified": bool(res.get("success")),
                    "post_state": res,
                })

            elif action == "canvas_clear":
                from nexus_ui.canvas_overlay import get_canvas_overlay
                res = get_canvas_overlay().clear()
                return json.dumps({
                    "success": bool(res.get("success")),
                    "result": res,
                    "error": res.get("error"),
                    "verified": True,
                    "post_state": res,
                })

            else:
                return json.dumps({
                    "success": False, "result": None, "verified": False, "post_state": {},
                    "error": f"Unknown action: '{action}'. Valid: click, double_click, right_click, click_element, click_mark, click_control, type, type_element, elements, paste, hotkey, move, drag, scroll, screenshot, locate, position, keypress, hold, release, wait"
                })
            
            # Check for abort after action
            if is_mutating and guard_check_abort():
                guard_disarm()
                return json.dumps({
                    "success": False, "result": result, "error": "Halted by user double-Escape kill switch",
                    "aborted": True, "verified": verified, "post_state": post_state
                })
            
            duration_ms = int((time.perf_counter() - start_time) * 1000)

            if observation_differ is not None:
                try:
                    from nexus_tools.screen_probe import list_foreground_controls
                    ui_after = list_foreground_controls(max_items=80, include_text=True).get("controls", [])
                    post_state["ui_diff"] = observation_differ.diff("desktop_automation", ui_after)
                except Exception:
                    pass
            
            return json.dumps({
                "success": True, "result": result, "error": None,
                "verified": verified, "post_state": post_state,
                "duration_ms": duration_ms,
                "control_mode": control_mode
            })
        
        finally:
            if is_mutating and not dry_run:
                guard_disarm()
    
    except ImportError:
        return json.dumps({
            "success": False, "result": None, "verified": False, "post_state": {},
            "error": "PyAutoGUI not installed. Install with: pip install pyautogui"
        })
    except Exception as e:
        logger.error(f"desktop_automation error: {e}", exc_info=True)
        return json.dumps({
            "success": False, "result": None, "verified": False, "post_state": {},
            "error": f"{type(e).__name__}: {e}"
        })
```

## FILE: nexus_tools/tools/t10_window_manager.py
```py
"""
NEXUS AI v4.0 — Tool 10: Cross-platform window management.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Lists, focuses, resizes, minimizes, and manages application windows
across Windows, macOS, and Linux.
"""

import json
import logging
import time
import sys
from typing import Optional, List, Dict, Any

logger = logging.getLogger("nexus.tool.window_manager")


def window_manager(
    action: str,
    window_title: Optional[str] = None,
    x: Optional[int] = None,
    y: Optional[int] = None,
    width: Optional[int] = None,
    height: Optional[int] = None,
) -> str:
    """
    Manage desktop application windows: list, focus, resize, minimize, close, snap.
    
    Use this tool when: The user needs to find a window, switch to an application,
    resize or move a window, minimize, snap left/right, or restore windows.
    
    Args:
        action: One of: "list", "focus", "move", "resize", "minimize",
                "restore", "maximize", "snap_left", "snap_right", "close", "exists"
        window_title: Title (or substring) of the target window.
        x: X position for window (for "move" action).
        y: Y position for window (for "move" action).
        width: Window width (for "resize" action).
        height: Window height (for "resize" action).
    
    Returns:
        JSON string with keys:
          - success (bool): Whether the operation succeeded.
          - result (any): Action-specific result (list of windows for "list").
          - error (str or null): Error message if failed.
          - verified (bool): Post-action verification (mutating ops).
          - post_state (dict): Verified state after action (mutating ops).
    
    Examples:
        >>> window_manager("list")
        >>> window_manager("focus", window_title="Notepad")
        >>> window_manager("resize", window_title="Chrome", width=1280, height=720)
    """
    time.perf_counter()
    
    try:
        if sys.platform == "win32":
            return _windows_window_manager(action, window_title, x, y, width, height)
        elif sys.platform == "darwin":
            return _macos_window_manager(action, window_title, x, y, width, height)
        else:
            return _linux_window_manager(action, window_title, x, y, width, height)
    
    except Exception as e:
        logger.error(f"window_manager error: {e}", exc_info=True)
        return json.dumps({
            "success": False, "result": None,
            "error": f"{type(e).__name__}: {e}",
            "verified": False, "post_state": {}
        })


def _get_windows() -> List[Dict[str, Any]]:
    """Get list of all open windows using pygetwindow."""
    try:
        import pygetwindow as gw
        
        windows = []
        for w in gw.getWindowsWithTitle(""):
            try:
                if w.title.strip():
                    windows.append({
                        "title": w.title,
                        "x": w.left,
                        "y": w.top,
                        "width": w.width,
                        "height": w.height,
                        "is_minimized": w.isMinimized,
                        "is_maximized": w.isMaximized,
                        "is_active": w.isActive,
                    })
            except Exception:
                continue
        
        return windows
    except ImportError:
        return []


def _find_window(window_title: str):
    """Find a window by title substring."""
    import pygetwindow as gw
    try:
        windows = gw.getWindowsWithTitle(window_title)
        if windows:
            return windows[0]
        
        # Try case-insensitive search
        for w in gw.getWindowsWithTitle(""):
            try:
                if window_title.lower() in w.title.lower():
                    return w
            except Exception:
                continue
        
        return None
    except Exception:
        return None


def _verify_window_state(window_title: str, expected_action: str) -> Dict[str, Any]:
    """Verify window state after action by re-querying."""
    try:
        import pygetwindow as gw
        time.sleep(0.1)  # Wait ~100ms for state to settle
        
        windows = gw.getWindowsWithTitle(window_title)
        if not windows:
            # Try case-insensitive search
            for w in gw.getWindowsWithTitle(""):
                try:
                    if window_title.lower() in w.title.lower():
                        windows = [w]
                        break
                except Exception:
                    continue
        
        if windows:
            w = windows[0]
            return {
                "verified": True,
                "post_state": {
                    "title": w.title,
                    "x": w.left,
                    "y": w.top,
                    "width": w.width,
                    "height": w.height,
                    "is_minimized": w.isMinimized,
                    "is_maximized": w.isMaximized,
                    "is_active": w.isActive,
                }
            }
        else:
            if expected_action == "close":
                return {"verified": True, "post_state": {"closed": True}}
            return {"verified": False, "post_state": {}, "error": "Window not found after action"}
    except Exception as e:
        return {"verified": False, "post_state": {}, "error": str(e)}


def _windows_window_manager(action, window_title, x, y, width, height):
    """Window management on Windows."""
    try:
        import importlib.util

        if importlib.util.find_spec("pygetwindow") is None:
            raise ImportError("pygetwindow")
        
        if action == "list":
            windows = _get_windows()
            return json.dumps({
                "success": True,
                "result": windows[:100],
                "error": None,
                "verified": True,
                "post_state": {"count": len(windows)},
                "metadata": {"count": len(windows), "platform": "Windows"}
            })
        
        elif action in ("focus", "move", "resize", "minimize", "restore", "maximize", "snap_left", "snap_right", "close", "exists"):
            if action in ("snap_left", "snap_right") and not window_title:
                import ctypes
                vk_dir = 0x25 if action == "snap_left" else 0x27
                fg_hwnd = ctypes.windll.user32.GetForegroundWindow()
                if not fg_hwnd:
                    return json.dumps({"success": False, "verified": False, "result": None, "error": "No active foreground window to snap", "post_state": {}})
                ctypes.windll.user32.keybd_event(0x5B, 0, 0, 0)
                ctypes.windll.user32.keybd_event(vk_dir, 0, 0, 0)
                ctypes.windll.user32.keybd_event(vk_dir, 0, 2, 0)
                ctypes.windll.user32.keybd_event(0x5B, 0, 2, 0)
                return json.dumps({"success": True, "verified": True, "result": f"Snapped active window ({action})", "error": None, "post_state": {"action": action}})
            if not window_title:
                return json.dumps({"success": False, "result": None, "error": "window_title required for this action", "verified": False, "post_state": {}})
            
            win = _find_window(window_title)
            hwnd_direct = None
            if not win:
                try:
                    from nexus_tools.screen_probe import find_window_by_app
                    hwnd_direct = find_window_by_app(window_title)
                except Exception:
                    hwnd_direct = None
            if not win and not hwnd_direct:
                return json.dumps({"success": False, "result": None, "error": f"No window found matching: '{window_title}'", "verified": False, "post_state": {}})
            
            if action == "exists":
                return json.dumps({"success": True, "result": True, "error": None, "verified": True, "post_state": {"exists": True}})
            
            elif action == "focus":
                hwnd = getattr(win, "_hWnd", None) or hwnd_direct
                focused = False
                if hwnd:
                    try:
                        from nexus_tools.screen_probe import focus_window_handle
                        focused = focus_window_handle(int(hwnd))
                    except Exception:
                        focused = False
                if not focused and win is not None:
                    win.activate()
                title = getattr(win, "title", None) or window_title
                verified_state = _verify_window_state(title, "focus")
                return json.dumps({
                    "success": True, 
                    "result": f"Focused: {title}", 
                    "error": None,
                    "verified": verified_state["verified"],
                    "post_state": verified_state["post_state"],
                })
            
            elif action in ("snap_left", "snap_right"):
                hwnd = getattr(win, "_hWnd", None) or hwnd_direct
                if hwnd:
                    try:
                        from nexus_tools.screen_probe import focus_window_handle
                        focus_window_handle(int(hwnd))
                    except Exception:
                        pass
                import ctypes
                user32 = ctypes.windll.user32
                vk_dir = 0x25 if action == "snap_left" else 0x27
                user32.keybd_event(0x5B, 0, 0, 0)
                user32.keybd_event(vk_dir, 0, 0, 0)
                user32.keybd_event(vk_dir, 0, 2, 0)
                user32.keybd_event(0x5B, 0, 2, 0)
                title = getattr(win, "title", None) or window_title
                verified_state = _verify_window_state(title, action)
                return json.dumps({
                    "success": True, 
                    "verified": verified_state["verified"], 
                    "result": f"Snapped {title} ({action})", 
                    "error": None,
                    "post_state": verified_state["post_state"],
                })
            
            elif action == "move":
                if x is None or y is None:
                    return json.dumps({"success": False, "result": None, "error": "x and y required for move action", "verified": False, "post_state": {}})
                win.moveTo(x, y)
                title = getattr(win, "title", None) or window_title
                verified_state = _verify_window_state(title, "move")
                return json.dumps({
                    "success": True, 
                    "result": f"Moved to ({x}, {y})", 
                    "error": None,
                    "verified": verified_state["verified"],
                    "post_state": verified_state["post_state"],
                })
            
            elif action == "resize":
                if width is None or height is None:
                    return json.dumps({"success": False, "result": None, "error": "width and height required for resize action", "verified": False, "post_state": {}})
                win.resizeTo(width, height)
                title = getattr(win, "title", None) or window_title
                verified_state = _verify_window_state(title, "resize")
                return json.dumps({
                    "success": True, 
                    "result": f"Resized to {width}x{height}", 
                    "error": None,
                    "verified": verified_state["verified"],
                    "post_state": verified_state["post_state"],
                })
            
            elif action == "minimize":
                win.minimize()
                title = getattr(win, "title", None) or window_title
                verified_state = _verify_window_state(title, "minimize")
                return json.dumps({
                    "success": True, 
                    "verified": verified_state["verified"], 
                    "result": "Window minimized", 
                    "error": None,
                    "post_state": verified_state["post_state"],
                })
            
            elif action == "restore":
                win.restore()
                title = getattr(win, "title", None) or window_title
                verified_state = _verify_window_state(title, "restore")
                return json.dumps({
                    "success": True, 
                    "result": "Window restored", 
                    "error": None,
                    "verified": verified_state["verified"],
                    "post_state": verified_state["post_state"],
                })
            
            elif action == "maximize":
                win.maximize()
                title = getattr(win, "title", None) or window_title
                verified_state = _verify_window_state(title, "maximize")
                return json.dumps({
                    "success": True, 
                    "verified": verified_state["verified"], 
                    "result": "Window maximized", 
                    "error": None,
                    "post_state": verified_state["post_state"],
                })
            
            elif action == "close":
                win.close()
                # Verify closure
                verified_state = _verify_window_state(window_title, "close")
                return json.dumps({
                    "success": True, 
                    "result": "Window closed", 
                    "error": None,
                    "verified": verified_state["verified"],
                    "post_state": verified_state["post_state"],
                })
        
        else:
            return json.dumps({
                "success": False, "result": None,
                "error": f"Unknown action: '{action}'",
                "verified": False, "post_state": {}
            })
    
    except ImportError:
        return json.dumps({
            "success": False, "result": None,
            "error": "pygetwindow not installed. Install with: pip install pygetwindow pyrect",
            "verified": False, "post_state": {}
        })


def _macos_window_manager(action, window_title, x, y, width, height):
    """Window management on macOS using applescript."""
    import subprocess
    
    if action == "list":
        script = '''
        tell application "System Events"
            set windowList to {}
            repeat with proc in every process whose visible is true
                set procName to name of proc
                try
                    repeat with win in windows of proc
                        set winTitle to title of win
                        if winTitle is not "" then
                            set end of windowList to {name:procName, title:winTitle}
                        end if
                    end repeat
                end try
            end repeat
            return windowList
        end tell
        '''
        result = subprocess.run(
            ["osascript", "-e", script],
            capture_output=True,
            text=True,
            timeout=10,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        windows = []
        for line in result.stdout.strip().split(","):
            if line.strip():
                windows.append({"title": line.strip()})
        return json.dumps({"success": True, "result": windows, "error": None, "metadata": {"platform": "macOS"}})
    
    else:
        if not window_title:
            return json.dumps({"success": False, "result": None, "error": "window_title required"})
        
        if action == "focus":
            script = f'''
            tell application "{window_title}"
                activate
            end tell
            '''
        elif action == "close":
            script = f'''
            tell application "{window_title}"
                close window 1
            end tell
            '''
        elif action == "minimize":
            script = f'''
            tell application "System Events"
                tell process "{window_title}"
                    set miniaturized of window 1 to true
                end tell
            end tell
            '''
        elif action == "restore":
            script = f'''
            tell application "System Events"
                tell process "{window_title}"
                    set miniaturized of window 1 to false
                end tell
            end tell
            '''
        else:
            return json.dumps({"success": False, "result": None, "error": f"Action '{action}' not supported on macOS"})
        
        try:
            subprocess.run(
                ["osascript", "-e", script],
                capture_output=True,
                text=True,
                timeout=5,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            return json.dumps({"success": True, "result": f"{action} performed on {window_title}", "error": None})
        except Exception as e:
            return json.dumps({"success": False, "result": None, "error": str(e)})


def _linux_window_manager(action, window_title, x, y, width, height):
    """Window management on Linux using wmctrl."""
    import subprocess
    
    try:
        if action == "list":
            result = subprocess.run(
                ["wmctrl", "-l"],
                capture_output=True,
                text=True,
                timeout=5,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            windows = []
            for line in result.stdout.strip().split("\n"):
                if line:
                    parts = line.split(None, 3)
                    if len(parts) >= 4:
                        windows.append({
                            "id": parts[0],
                            "desktop": parts[1],
                            "pid": parts[2],
                            "title": parts[3],
                        })
                    elif len(parts) >= 1:
                        windows.append({"id": parts[0], "title": line})
            return json.dumps({"success": True, "result": windows, "error": None, "metadata": {"platform": "Linux"}})
        
        elif action == "focus":
            if not window_title:
                return json.dumps({"success": False, "result": None, "error": "window_title required"})
            subprocess.run(
                ["wmctrl", "-a", window_title],
                capture_output=True,
                text=True,
                timeout=5,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            return json.dumps({"success": True, "result": f"Focused: {window_title}", "error": None})
        
        elif action == "close":
            if not window_title:
                return json.dumps({"success": False, "result": None, "error": "window_title required"})
            subprocess.run(
                ["wmctrl", "-c", window_title],
                capture_output=True,
                text=True,
                timeout=5,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            return json.dumps({"success": True, "result": f"Closed: {window_title}", "error": None})
        
        else:
            return json.dumps({"success": False, "result": None, "error": f"Action '{action}' not supported on Linux"})
    
    except FileNotFoundError:
        return json.dumps({
            "success": False, "result": None,
            "error": "wmctrl not installed. Install with: sudo apt-get install wmctrl (or equivalent)"
        })
```

## FILE: nexus_tools/tools/t23_open_application.py
```py
"""
NEXUS AI v4.0 — Tool 23: Robust application launcher for Windows.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Launches GUI applications detached, verifies window/process appearance.
Never blocks on the launched process. Returns structured result with verification.
"""

import json
import logging
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Optional, Dict, Any, List, Tuple

logger = logging.getLogger("nexus.tool.open_application")

# ─── Windows-specific imports ──────────────────────────────────────────────────
if sys.platform.startswith("win"):
    try:
        import ctypes
        from ctypes import wintypes
        _CTYPES_AVAILABLE = True
    except ImportError:
        _CTYPES_AVAILABLE = False
else:
    _CTYPES_AVAILABLE = False

try:
    import psutil
    _PSUTIL_AVAILABLE = True
except ImportError:
    _PSUTIL_AVAILABLE = False


# ─── Application Alias Table (config-driven, extensible) ───────────────────────

APP_ALIASES: Dict[str, Dict[str, Any]] = {
    "notepad": {
        "executables": ["notepad.exe"],
        "uris": [],
        "start_menu_names": ["Notepad"],
        "verify_window_titles": ["Untitled - Notepad", "Notepad"],
        "verify_process_names": ["notepad.exe"],
    },
    "calculator": {
        "executables": ["calc.exe"],
        "uris": ["ms-calculator:"],
        "start_menu_names": ["Calculator"],
        "verify_window_titles": ["Calculator"],
        "verify_process_names": ["Calculator.exe", "calc.exe"],
    },
    "calc": {
        "executables": ["calc.exe"],
        "uris": ["ms-calculator:"],
        "start_menu_names": ["Calculator"],
        "verify_window_titles": ["Calculator"],
        "verify_process_names": ["Calculator.exe", "calc.exe"],
    },
    "paint": {
        "executables": ["mspaint.exe"],
        "uris": [],
        "start_menu_names": ["Paint"],
        "verify_window_titles": ["Untitled - Paint", "Paint"],
        "verify_process_names": ["mspaint.exe"],
    },
    "mspaint": {
        "executables": ["mspaint.exe"],
        "uris": [],
        "start_menu_names": ["Paint"],
        "verify_window_titles": ["Untitled - Paint", "Paint"],
        "verify_process_names": ["mspaint.exe"],
    },
    "explorer": {
        "executables": ["explorer.exe"],
        "uris": [],
        "start_menu_names": ["File Explorer", "This PC"],
        "verify_window_titles": ["File Explorer", "Home", "This PC", "Quick access", "Documents"],
        "verify_window_classes": ["CabinetWClass"],
        "verify_process_names": ["explorer.exe"],
    },
    "file explorer": {
        "executables": ["explorer.exe"],
        "uris": [],
        "start_menu_names": ["File Explorer"],
        "verify_window_titles": ["File Explorer", "Home", "This PC", "Quick access", "Documents"],
        "verify_window_classes": ["CabinetWClass"],
        "verify_process_names": ["explorer.exe"],
    },
    "cmd": {
        "executables": ["cmd.exe"],
        "uris": [],
        "start_menu_names": ["Command Prompt"],
        "verify_window_titles": ["Command Prompt", "cmd.exe"],
        "verify_process_names": ["cmd.exe"],
    },
    "command prompt": {
        "executables": ["cmd.exe"],
        "uris": [],
        "start_menu_names": ["Command Prompt"],
        "verify_window_titles": ["Command Prompt"],
        "verify_process_names": ["cmd.exe"],
    },
    "powershell": {
        "executables": ["powershell.exe", "pwsh.exe"],
        "uris": [],
        "start_menu_names": ["Windows PowerShell", "PowerShell 7"],
        "verify_window_titles": ["Windows PowerShell", "PowerShell"],
        "verify_process_names": ["powershell.exe", "pwsh.exe"],
    },
    "settings": {
        "executables": [],
        "uris": ["ms-settings:"],
        "start_menu_names": ["Settings"],
        "verify_window_titles": ["Settings"],
        "verify_process_names": ["SystemSettings.exe"],
    },
    "control panel": {
        "executables": ["control.exe"],
        "uris": [],
        "start_menu_names": ["Control Panel"],
        "verify_window_titles": ["Control Panel"],
        "verify_process_names": ["control.exe"],
    },
    "chrome": {
        "executables": ["chrome.exe"],
        "uris": [],
        "start_menu_names": ["Google Chrome"],
        "verify_window_titles": ["Google Chrome", "New Tab - Google Chrome"],
        "verify_process_names": ["chrome.exe"],
    },
    "edge": {
        "executables": ["msedge.exe"],
        "uris": [],
        "start_menu_names": ["Microsoft Edge"],
        "verify_window_titles": ["Microsoft Edge", "New Tab - Microsoft Edge"],
        "verify_process_names": ["msedge.exe"],
    },
    "vscode": {
        "executables": ["code.exe"],
        "uris": [],
        "start_menu_names": ["Visual Studio Code"],
        "verify_window_titles": ["Visual Studio Code", "Code - "],
        "verify_process_names": ["code.exe"],
    },
    "vs code": {
        "executables": ["code.exe"],
        "uris": [],
        "start_menu_names": ["Visual Studio Code"],
        "verify_window_titles": ["Visual Studio Code"],
        "verify_process_names": ["code.exe"],
    },
    "task manager": {
        "executables": ["taskmgr.exe"],
        "uris": [],
        "start_menu_names": ["Task Manager"],
        "verify_window_titles": ["Task Manager"],
        "verify_process_names": ["Taskmgr.exe"],
    },
    "terminal": {
        "executables": ["wt.exe", "cmd.exe"],
        "uris": [],
        "start_menu_names": ["Windows Terminal"],
        "verify_window_titles": ["Windows Terminal", "Command Prompt"],
        "verify_process_names": ["WindowsTerminal.exe", "cmd.exe"],
    },
    "word": {
        "executables": ["winword.exe"],
        "uris": [],
        "start_menu_names": ["Word"],
        "verify_window_titles": ["Microsoft Word", "Document - Word"],
        "verify_process_names": ["WINWORD.EXE"],
    },
    "excel": {
        "executables": ["excel.exe"],
        "uris": [],
        "start_menu_names": ["Excel"],
        "verify_window_titles": ["Microsoft Excel", "Workbook - Excel"],
        "verify_process_names": ["EXCEL.EXE"],
    },
    "outlook": {
        "executables": ["outlook.exe"],
        "uris": [],
        "start_menu_names": ["Outlook"],
        "verify_window_titles": ["Microsoft Outlook", "Inbox - Outlook"],
        "verify_process_names": ["OUTLOOK.EXE"],
    },
}

# Known paths for common apps (Windows)
KNOWN_PATHS: Dict[str, List[str]] = {
    "notepad.exe": ["C:\\Windows\\System32\\notepad.exe", "C:\\Windows\\notepad.exe"],
    "calc.exe": ["C:\\Windows\\System32\\calc.exe"],
    "mspaint.exe": ["C:\\Windows\\System32\\mspaint.exe"],
    "explorer.exe": ["C:\\Windows\\explorer.exe"],
    "cmd.exe": ["C:\\Windows\\System32\\cmd.exe"],
    "powershell.exe": ["C:\\Windows\\System32\\WindowsPowerShell\\v1.0\\powershell.exe"],
    "control.exe": ["C:\\Windows\\System32\\control.exe"],
    "taskmgr.exe": ["C:\\Windows\\System32\\taskmgr.exe"],
    "code.exe": [
        os.path.expanduser("~\\AppData\\Local\\Programs\\Microsoft VS Code\\bin\\code.exe"),
        "C:\\Program Files\\Microsoft VS Code\\bin\\code.exe",
        "C:\\Program Files (x86)\\Microsoft VS Code\\bin\\code.exe",
    ],
    "chrome.exe": [
        os.path.expanduser("~\\AppData\\Local\\Google\\Chrome\\Application\\chrome.exe"),
        "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
        "C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe",
    ],
    "msedge.exe": [
        "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
        "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe",
    ],
    "wt.exe": [
        os.path.expanduser("~\\AppData\\Local\\Microsoft\\WindowsApps\\wt.exe"),
        "C:\\Program Files\\WindowsApps\\Microsoft.WindowsTerminal_*\\wt.exe",
    ],
}


# ─── Window Enumeration (ctypes) ──────────────────────────────────────────────

def _enum_windows() -> List[Dict[str, Any]]:
    """Enumerate visible top-level windows using ctypes."""
    if not _CTYPES_AVAILABLE:
        return []
    
    windows = []
    
    EnumWindows = ctypes.windll.user32.EnumWindows
    GetWindowTextW = ctypes.windll.user32.GetWindowTextW
    GetWindowTextLengthW = ctypes.windll.user32.GetWindowTextLengthW
    GetClassNameW = ctypes.windll.user32.GetClassNameW
    IsWindowVisible = ctypes.windll.user32.IsWindowVisible
    GetWindowThreadProcessId = ctypes.windll.user32.GetWindowThreadProcessId
    
    @ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
    def enum_callback(hwnd, lparam):
        if IsWindowVisible(hwnd):
            length = GetWindowTextLengthW(hwnd)
            if length > 0:
                buffer = ctypes.create_unicode_buffer(length + 1)
                GetWindowTextW(hwnd, buffer, length + 1)
                title = buffer.value
                cls_buf = ctypes.create_unicode_buffer(256)
                GetClassNameW(hwnd, cls_buf, 256)
                pid = wintypes.DWORD()
                GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                windows.append({"hwnd": hwnd, "title": title, "class_name": cls_buf.value, "pid": pid.value})
        return True
    
    EnumWindows(enum_callback, 0)
    return windows


def _find_window_by_title(
    patterns: List[str],
    class_names: Optional[List[str]] = None,
    exclude_hwnds: Optional[set] = None,
) -> Optional[Dict[str, Any]]:
    """Find a visible window whose title or Win32 class matches any pattern."""
    windows = _enum_windows()
    cls_set = {c.lower() for c in (class_names or [])}
    excluded = exclude_hwnds or set()
    for w in windows:
        if w.get("hwnd") in excluded:
            continue
        if cls_set and w.get("class_name", "").lower() in cls_set:
            return w
        for pattern in patterns:
            if pattern and pattern.lower() in w["title"].lower():
                return w
    return None


def _find_process_by_name(names: List[str], after_time: float) -> Optional[Dict[str, Any]]:
    """Find a process by name that started after the given timestamp."""
    if not _PSUTIL_AVAILABLE:
        return None
    
    try:
        for proc in psutil.process_iter(["pid", "name", "create_time", "exe"]):
            try:
                pname = proc.info["name"]
                if pname and any(n.lower() in pname.lower() for n in names):
                    if proc.info["create_time"] >= after_time - 1.0:  # 1s tolerance
                        return {
                            "pid": proc.info["pid"],
                            "name": pname,
                            "exe": proc.info["exe"],
                            "create_time": proc.info["create_time"],
                        }
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
    except Exception as e:
        logger.debug(f"Process search failed: {e}")
    return None


def _is_pid_alive(pid: int) -> bool:
    """Check if a process with the given PID is still alive."""
    if not _PSUTIL_AVAILABLE:
        return False
    try:
        return psutil.Process(pid).is_running()
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        return False
    except Exception:
        return False


# ─── Launch Strategies ────────────────────────────────────────────────────────

def _launch_via_os_startfile(path_or_uri: str) -> bool:
    """Launch using os.startfile (best for registered apps/URIs)."""
    try:
        os.startfile(path_or_uri)
        return True
    except Exception as e:
        logger.debug(f"os.startfile failed for {path_or_uri}: {e}")
        return False


def _launch_via_popen_detached(cmd: List[str]) -> Optional[int]:
    """Launch detached process via Popen (Windows)."""
    if not sys.platform.startswith("win"):
        try:
            proc = subprocess.Popen(cmd, start_new_session=True)
            return proc.pid
        except Exception:
            return None
    
    DETACHED_PROCESS = 0x00000008
    CREATE_NEW_PROCESS_GROUP = 0x00000200
    
    flags = (
        getattr(subprocess, "CREATE_NO_WINDOW", 0)
        | DETACHED_PROCESS
        | CREATE_NEW_PROCESS_GROUP
    )
    
    try:
        proc = subprocess.Popen(
            cmd,
            creationflags=flags,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return proc.pid
    except Exception as e:
        logger.debug(f"Popen detached failed for {cmd}: {e}")
        return None


def _launch_via_shell_start(app_name: str) -> bool:
    """Launch via 'start' command (Windows shell)."""
    if not sys.platform.startswith("win"):
        return False
    try:
        subprocess.Popen(
            ["cmd", "/c", "start", "", app_name],
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return True
    except Exception as e:
        logger.debug(f"Shell start failed for {app_name}: {e}")
        return False


# ─── Main Tool ────────────────────────────────────────────────────────────────

def open_application(name: str) -> str:
    """
    Launch a desktop application by name and verify it opened.
    
    Use this tool when: The user asks to open/launch/start an application
    like Notepad, Calculator, Chrome, VS Code, Settings, etc.
    
    Args:
        name: Application name (e.g., "notepad", "calculator", "chrome", 
              "vscode", "settings", "explorer", "cmd", "powershell", "paint").
              Case-insensitive. Supports aliases from the built-in table.
    
    Returns:
        JSON string with keys:
          - success (bool): Whether launch was attempted
          - result (str): Human-readable status
          - error (str or null): Error details if failed
          - verified (bool): Whether window/process was confirmed
          - verification_detail (str): Details of verification
          - launch_method (str): How it was launched
          - pid (int or null): Process ID if captured
    
    Examples:
        >>> open_application("notepad")
        >>> open_application("calculator")
        >>> open_application("chrome")
        >>> open_application("settings")
    """
    start_time = time.perf_counter()
    raw_name = (name or "").strip()
    # Direct URL open in user's real default browser (zero Playwright, preserves logins)
    from urllib.parse import urlparse

    is_prefixed_url = raw_name.lower().startswith("__url__")
    candidate_url = raw_name[len("__url__"):].strip() if is_prefixed_url else raw_name
    parsed_url = urlparse(candidate_url) if (is_prefixed_url or (":" in candidate_url and not (len(candidate_url) >= 2 and candidate_url[1] == ":"))) else None
    if parsed_url is not None and parsed_url.scheme:
        scheme_low = parsed_url.scheme.lower()
        if scheme_low in ("http", "https") and bool(parsed_url.netloc):
            url = candidate_url
            try:
                import webbrowser
                opened = webbrowser.open(url, new=2)
                duration_ms = (time.perf_counter() - start_time) * 1000
                if opened:
                    return json.dumps({
                        "success": True,
                        "result": f"Opened {url} in default browser",
                        "error": None,
                        "verified": True,
                        "verification_detail": "webbrowser.open returned True",
                        "launch_method": "webbrowser",
                        "launch_mode": "url_fast_return",
                        "window_focus_verified": False,
                        "pid": None,
                        "duration_ms": round(duration_ms, 1),
                    })
                if sys.platform.startswith("win"):
                    os.startfile(url)
                    duration_ms = (time.perf_counter() - start_time) * 1000
                    return json.dumps({
                        "success": True,
                        "result": f"Opened {url} in default browser",
                        "error": None,
                        "verified": True,
                        "verification_detail": "os.startfile invoked",
                        "launch_method": "startfile:url",
                        "launch_mode": "url_fast_return",
                        "window_focus_verified": False,
                        "pid": None,
                        "duration_ms": round(duration_ms, 1),
                    })
                return json.dumps({"success": False, "result": None, "error": "webbrowser.open returned False", "verified": False, "verification_detail": "", "launch_method": "webbrowser", "pid": None, "duration_ms": round(duration_ms, 1)})
            except Exception as e:
                duration_ms = (time.perf_counter() - start_time) * 1000
                return json.dumps({"success": False, "result": None, "error": f"{type(e).__name__}: {e}", "verified": False, "verification_detail": "", "launch_method": "webbrowser", "pid": None, "duration_ms": round(duration_ms, 1)})
        if is_prefixed_url or scheme_low in ("file", "javascript", "data", "ms-msdt", "search-ms", "vbscript"):
            duration_ms = (time.perf_counter() - start_time) * 1000
            return json.dumps({
                "success": False,
                "result": None,
                "error": f"Rejected unsafe or unsupported URL scheme: '{scheme_low}'",
                "verified": False,
                "verification_detail": "URL scheme rejected by security policy",
                "launch_method": "none",
                "pid": None,
                "duration_ms": round(duration_ms, 1),
            })

    name_lower = raw_name.lower()
    if not name_lower:
        return json.dumps({
            "success": False,
            "result": None,
            "error": "Application name is empty.",
            "verified": False,
            "verification_detail": "",
            "launch_method": "none",
            "pid": None,
            "duration_ms": 0.0,
        })

    before_hwnds = {w["hwnd"] for w in _enum_windows()}
    
    # Look up alias
    alias = APP_ALIASES.get(name_lower)
    if not alias:
        # Try fuzzy match
        for key in APP_ALIASES:
            if key in name_lower or name_lower in key:
                alias = APP_ALIASES[key]
                name_lower = key
                break
    
    tried_methods = []
    launched_pid = None
    launch_method = "none"
    launch_success = False
    
    if alias:
        # Strategy 1: URI scheme (fastest for Store apps like Settings)
        for uri in alias.get("uris", []):
            tried_methods.append(f"uri:{uri}")
            if _launch_via_os_startfile(uri):
                launch_success = True
                launch_method = f"uri:{uri}"
                break
        
        # Strategy 2: Known absolute paths
        if not launch_success:
            for exe in alias.get("executables", []):
                for path in KNOWN_PATHS.get(exe, []):
                    if Path(path).exists():
                        tried_methods.append(f"path:{path}")
                        pid = _launch_via_popen_detached([path])
                        if pid:
                            launched_pid = pid
                            launch_success = True
                            launch_method = f"popen:{path}"
                            break
                if launch_success:
                    break
        
        # Strategy 3: PATH lookup via shutil.which
        if not launch_success:
            for exe in alias.get("executables", []):
                tried_methods.append(f"which:{exe}")
                path = shutil.which(exe)
                if path:
                    pid = _launch_via_popen_detached([path])
                    if pid:
                        launched_pid = pid
                        launch_success = True
                        launch_method = f"popen:{path}"
                        break
        
        # Strategy 4: os.startfile on executable name (uses file associations)
        if not launch_success:
            for exe in alias.get("executables", []):
                tried_methods.append(f"startfile:{exe}")
                if _launch_via_os_startfile(exe):
                    launch_success = True
                    launch_method = f"startfile:{exe}"
                    break
        
        # Strategy 5: Shell 'start' command (only for known aliases)
        if not launch_success:
            for exe in alias.get("executables", []):
                tried_methods.append(f"shell:start {exe}")
                if _launch_via_shell_start(exe):
                    launch_success = True
                    launch_method = f"shell:start {exe}"
                    break
    
    else:
        # No alias — never blindly fire `cmd /c start` on unverified strings (hangs modal error dialog)
        tried_methods.append(f"which:{name_lower}")
        path = shutil.which(name_lower) or (name_lower if Path(name_lower).exists() else None)
        if path:
            pid = _launch_via_popen_detached([path])
            if pid:
                launched_pid = pid
                launch_success = True
                launch_method = f"popen:{path}"
        elif _launch_via_os_startfile(name_lower):
            launch_success = True
            launch_method = f"startfile:{name_lower}"
    
    # Verification phase (poll up to 5 seconds)
    verified = False
    verification_detail = ""
    verify_window_titles = alias.get("verify_window_titles", []) if alias else [name_lower]
    verify_window_classes = alias.get("verify_window_classes", []) if alias else []
    verify_process_names = alias.get("verify_process_names", [name_lower + ".exe"]) if alias else [name_lower + ".exe"]
    
    if launch_success:
        # Poll for NEW window, matching process started after launch, or alive child PID
        for _i in range(50):  # 50 * 100ms = 5s
            time.sleep(0.1)
            
            window = _find_window_by_title(
                verify_window_titles,
                class_names=verify_window_classes,
                exclude_hwnds=before_hwnds,
            )
            if window:
                verified = True
                verification_detail = f"Window found: '{window['title']}' (PID {window['pid']})"
                if launched_pid is None:
                    launched_pid = window["pid"]
                break
            
            proc = _find_process_by_name(verify_process_names, start_time - 1.0)
            if proc:
                verified = True
                verification_detail = f"Process found: {proc['name']} (PID {proc['pid']})"
                if launched_pid is None:
                    launched_pid = proc["pid"]
                break
            
            if launched_pid and _is_pid_alive(launched_pid):
                verified = True
                verification_detail = f"Launched process alive (PID {launched_pid})"
                break

        # Known alias fallback: app may have opened a tab inside an already-running single-instance window
        if not verified and alias:
            existing_win = _find_window_by_title(verify_window_titles, class_names=verify_window_classes)
            if existing_win:
                verified = True
                verification_detail = f"Existing window active: '{existing_win['title']}' (PID {existing_win['pid']})"
                launched_pid = launched_pid or existing_win["pid"]
    
    duration_ms = (time.perf_counter() - start_time) * 1000
    
    if not launch_success or not verified:
        err_detail = (
            f"Failed to launch '{name}'. Tried: {', '.join(tried_methods)}"
            if not launch_success
            else f"Launch attempted via {launch_method} for '{name}', but no matching window or process appeared."
        )
        return json.dumps({
            "success": False,
            "result": None,
            "error": err_detail,
            "verified": False,
            "verification_detail": verification_detail,
            "launch_method": launch_method,
            "pid": launched_pid,
            "duration_ms": round(duration_ms, 1),
            "post_state": {"verified": False, "pid": launched_pid, "launch_method": launch_method},
        })
    
    return json.dumps({
        "success": True,
        "result": f"Launched {name_lower} (verified: {verification_detail})",
        "error": None,
        "verified": True,
        "verification_detail": verification_detail,
        "launch_method": launch_method,
        "pid": launched_pid,
        "duration_ms": round(duration_ms, 1),
        "post_state": {
            "pid": launched_pid,
            "window_title": verification_detail,
            "launch_method": launch_method,
        },
    })


# ─── Startup Assertion Helper ────────────────────────────────────────────────

def validate_tool_schema() -> Tuple[bool, str]:
    """Validate this tool has proper schema and description."""
    target = getattr(open_application, "func", open_application)
    doc = getattr(target, "__doc__", None) or getattr(open_application, "description", "") or ""
    if not doc.strip():
        return False, "open_application: missing docstring"
    
    if "Use this tool when" not in doc:
        return False, "open_application: missing 'Use this tool when' in docstring"
    
    # Check description length (first line)
    first_line = doc.strip().split("\n")[0]
    if len(first_line) > 200:
        return False, f"open_application: description too long ({len(first_line)} chars)"
    
    return True, "open_application: OK"
```

## FILE: nexus_tools/tools/t32_screen_probe.py
```py
"""
NEXUS AI v4.0 — Tool 32: Screen Probe (Windows UI Automation)
Inspects the active window and interactive controls without screenshots.
Upgrade #4: Set-of-Mark, grounding, Live video push.
"""

import json


def screen_probe(
    action: str = "foreground",
    max_items: int = 60,
    image_path: str = "",
    with_words: bool = False,
    query: str = "",
    include_text: bool = False,
    target_provider: str = "ollama",
    max_elements: int = 40,
) -> str:
    """
    See the screen: inspect active window, UI controls with click coordinates, or Windows OCR text.

    Args:
        action: "see" / "snapshot" (full screen view: active window + UI controls w/ coords + OCR text),
                "foreground" (active window title/process),
                "controls" (interactive UIA elements with cx/cy coordinates),
                "ocr" (local Windows OCR text + optional word boxes),
                "find_text" (locate visible text on screen and return cx/cy click coordinates),
                "privacy_check" (evaluate Vision Privacy Gate before cloud image egress),
                "set_of_mark" (build Set-of-Mark: numbered interactive elements for grounding).
        max_items: Maximum number of UI controls to return (default 60).
        image_path: Optional image path for "ocr" / "find_text" (captures desktop screen if omitted).
        with_words: Include per-word bounding boxes for "ocr" / "see".
        query: Text to search on screen for "find_text" action.
        include_text: Include readable UIA Text elements in "controls" action.
        target_provider: Destination inference engine ("ollama" local by default; enforces Vision Privacy Gate for cloud).
        max_elements: Maximum elements for "set_of_mark" (default 40).

    Returns:
        JSON string with keys: success, result, error.
    """
    try:
        from nexus_tools.screen_probe import (
            check_vision_egress,
            find_text_on_screen,
            get_foreground_window,
            list_foreground_controls,
            ocr_screen_image,
            see_screen,
            build_set_of_mark,
            push_som_to_live_session,
        )

        act = (action or "foreground").strip().lower()
        if act == "privacy_check":
            gate = check_vision_egress(target_provider=target_provider, has_image_payload=True)
            return json.dumps({"success": gate["allowed"], "result": gate, "error": gate.get("reason")})
        if act in ("see", "snapshot", "screen"):
            res = see_screen(
                max_items=max_items,
                include_ocr=True,
                with_words=with_words,
                include_text=True,
                target_provider=target_provider,
            )
            ok = not res.get("blocked")
            return json.dumps({"success": ok, "result": res, "error": res.get("error")})
        if act == "foreground":
            res = get_foreground_window()
            ok = "error" not in res
            return json.dumps({"success": ok, "result": res if ok else None, "error": res.get("error")})
        if act == "controls":
            res = list_foreground_controls(max_items=max_items, include_text=include_text)
            ok = "error" not in res
            return json.dumps({"success": ok, "result": res if ok else None, "error": res.get("error")})
        if act == "ocr":
            res = ocr_screen_image(image_path=image_path, with_words=with_words)
            ok = "error" not in res
            return json.dumps({"success": ok, "result": res if ok else None, "error": res.get("error")})
        if act == "find_text":
            res = find_text_on_screen(query=query, image_path=image_path)
            ok = "error" not in res
            return json.dumps({"success": ok, "result": res if ok else None, "error": res.get("error")})
        if act == "set_of_mark":
            res = build_set_of_mark(max_elements=max_elements)
            if "error" in res:
                return json.dumps({"success": False, "result": None, "error": res["error"]})
            
            # Push annotated JPEG to active Live session if available
            elements = res.get("elements", [])
            push_som_to_live_session(elements)
            
            return json.dumps({
                "success": True, 
                "result": {
                    "elements": elements,
                    "count": res.get("count", 0),
                    "timestamp": res.get("timestamp"),
                    "foreground_hwnd": res.get("foreground_hwnd"),
                }, 
                "error": None
            })
        return json.dumps({"success": False, "result": None, "error": f"Unknown action '{action}'"})
    except Exception as e:
        return json.dumps({"success": False, "result": None, "error": str(e)})

```

## FILE: nexus_tools/tools/t40_approval_guard.py
```py
"""
NEXUS AI v4.0 — Tool 40: Approval Guard, Permission Memory & Live Morning Brief
Merged from OpenUltron (`tools/proactive_tools.py`, `tools/approval_store.py`,
`server/assistant_tools.py` morning_brief).
"""

import json
import os
from datetime import datetime
from typing import Any, Dict, Optional


def approval_guard(
    action: str,
    action_type: str = "",
    description: str = "",
    permission_key: str = "",
    tier: str = "medium",
    action_id: str = "",
    approved: bool = False,
    remember: bool = False,
    response_text: str = "",
    city: str = "",
    payload: Optional[Dict[str, Any]] = None,
) -> str:
    """
    Manage action approvals, permission memory, and full live morning brief.

    Args:
        action: "check_permission", "queue", "list_pending", "decide", "parse_reply", "morning_brief"
        city: Home city for morning_brief weather (optional).
    """
    try:
        from nexus_brain.approval_store import get_approval_store

        store = get_approval_store()
        act = (action or "").strip().lower()

        if act == "check_permission":
            rule = store.get_permission(permission_key)
            return json.dumps({
                "success": True,
                "result": {
                    "permission_key": permission_key,
                    "decision": rule.decision if rule else "unknown",
                },
                "error": None,
            })

        if act == "queue":
            if not action_type or not permission_key:
                return json.dumps({"success": False, "result": None, "error": "action_type and permission_key required"})
            item = store.queue_action(
                action_type=action_type,
                description=description or action_type,
                payload=payload or {},
                permission_key=permission_key,
                tier=tier,
            )
            return json.dumps({
                "success": True,
                "result": {"id": item.id, "status": item.status, "tier": item.tier},
                "error": None,
            })

        if act == "list_pending":
            store.expire_stale()
            items = store.list_pending()
            return json.dumps({
                "success": True,
                "result": [
                    {
                        "id": i.id,
                        "action_type": i.action_type,
                        "description": i.description,
                        "tier": i.tier,
                        "permission_key": i.permission_key,
                    }
                    for i in items
                ],
                "error": None,
            })

        if act == "decide":
            if not action_id:
                return json.dumps({"success": False, "result": None, "error": "action_id required"})
            res = store.record_decision(action_id, approved=approved, remember=remember)
            if not res:
                return json.dumps({"success": False, "result": None, "error": f"Action '{action_id}' not found"})
            return json.dumps({"success": True, "result": {"id": res.id, "status": res.status}, "error": None})

        if act == "parse_reply":
            outcomes = store.parse_response(response_text)
            return json.dumps({
                "success": True,
                "result": [{"action_id": aid, "status": st} for aid, st in outcomes],
                "error": None,
            })

        if act == "morning_brief":
            brief: Dict[str, Any] = {"date": f"{datetime.now():%A %d %B %Y}"}
            home_city = (city or os.environ.get("NEXUS_HOME_CITY") or os.environ.get("ULTRON_HOME_CITY") or "").strip()
            if home_city:
                try:
                    from nexus_tools.tools.t03_web_search import get_weather
                    brief["weather"] = get_weather(home_city)
                except Exception as exc:
                    brief["weather"] = f"unavailable ({exc})"
            try:
                from nexus_tools.tools.t15_email_client import email_client
                mail_res = json.loads(email_client(action="read", max_emails=3, unread_only=True))
                brief["unread_mail"] = mail_res.get("result") if mail_res.get("success") else mail_res.get("error")
            except Exception as exc:
                brief["unread_mail"] = f"unavailable ({exc})"
            try:
                from nexus_tools.tools.t21_calendar_manager import calendar_manager
                if os.environ.get("GOOGLE_CALENDAR_ICS", "").strip():
                    cal_res = json.loads(calendar_manager(action="google_ics", days_ahead=1))
                    brief["calendar"] = cal_res.get("result") if cal_res.get("success") else cal_res.get("error")
            except Exception as exc:
                brief["calendar"] = f"unavailable ({exc})"
            try:
                from nexus_brain.chief_of_staff import get_chief_of_staff
                brief["chief_of_staff"] = get_chief_of_staff().morning_brief()
            except Exception as exc:
                brief["chief_of_staff"] = f"unavailable ({exc})"
            try:
                from nexus_brain.app_tracker import usage
                brief["app_usage"] = usage("today", top=5)
            except Exception:
                pass
            return json.dumps({"success": True, "result": brief, "error": None})

        return json.dumps({"success": False, "result": None, "error": f"Unknown action '{action}'"})
    except Exception as e:
        return json.dumps({"success": False, "result": None, "error": str(e)})

```

## FILE: frontend/src/App.tsx
```tsx
import { useEffect, useRef, useState } from 'react'
import { RingHUD } from './components/RingHUD'
import { MissionControl, type MissionLayer, type CompiledRoutine, type SixClocksData } from './components/MissionControl'
import type { AudioDataStore } from './components/RingHUD'
import { WsClient } from './bridge/ws'
import { DEFAULT_STATES } from './config/hud.config'
import type {
  AuditActionEntry,
  ConstellationSource,
  DueItem,
  KnowledgeEntity,
  KnowledgeRelation,
  ModelInfo,
  PendingApproval,
  State,
  ToolActivity,
  UiPointerTarget,
} from './types'

declare global {
  interface Window {
    pywebview?: {
      api?: {
        minimize?: () => void
        close?: () => void
        toggle_stealth?: (enabled?: boolean) => Promise<{ supported?: boolean; enabled?: boolean; reason?: string }>
        get_stealth_status?: () => Promise<{ supported?: boolean; enabled?: boolean; reason?: string }>
        summon_overlay?: () => Promise<{ supported?: boolean; summoned?: boolean; reason?: string }>
        demote_overlay?: () => Promise<{ supported?: boolean; demoted?: boolean; reason?: string }>
      }
    }
  }
}

export default function App() {
  const [state, setState] = useState<State>('idle')
  const [connected, setConnected] = useState(false)
  const [subtitle, setSubtitle] = useState('')
  const [heard, setHeard] = useState('')
  const [statusNote, setStatusNote] = useState('')
  const [toolEvents, setToolEvents] = useState<ToolActivity[]>([])
  const [paletteOpen, setPaletteOpen] = useState(false)
  const [paletteTab, setPaletteTab] = useState<'models' | 'actions' | 'usage'>('models')
  const [models, setModels] = useState<ModelInfo[]>([])
  const [currentModel, setCurrentModel] = useState('')
  const [actionsLog, setActionsLog] = useState<AuditActionEntry[]>([])
  const [appUsage, setAppUsage] = useState<Array<{ app?: string; seconds?: number }>>([])
  const [stealthEnabled, setStealthEnabled] = useState(false)
  const [liveAvailable, setLiveAvailable] = useState(false)
  const [liveConnected, setLiveConnected] = useState(false)
  const [privateMode, setPrivateMode] = useState(false)
  const [visionWatch, setVisionWatch] = useState(true)
  const [handsFreeEnabled, setHandsFreeEnabled] = useState(false)
  const [constellationSources, setConstellationSources] = useState<ConstellationSource[]>([])
  const [pendingApprovals, setPendingApprovals] = useState<PendingApproval[]>([])
  const [editingApprovalId, setEditingApprovalId] = useState<string | null>(null)
  const [editedPayloadText, setEditedPayloadText] = useState('')
  const [kgDrawerOpen, setKgDrawerOpen] = useState(false)
  const [kgFilter, setKgFilter] = useState('')
  const [kgEntities, setKgEntities] = useState<KnowledgeEntity[]>([])
  const [kgRelations, setKgRelations] = useState<KnowledgeRelation[]>([])
  const [dueItems, setDueItems] = useState<DueItem[]>([])
  const [uiPointer, setUiPointer] = useState<UiPointerTarget | null>(null)
  const [missionLayers, setMissionLayers] = useState<MissionLayer[]>([])
  const [routines, setRoutines] = useState<CompiledRoutine[]>([])
  const [clocksData, setClocksData] = useState<SixClocksData | null>(null)
  const [readyProviders, setReadyProviders] = useState(0)

  const wsRef = useRef<WsClient | null>(null)
  const audioDataRef = useRef<AudioDataStore>({
    current: { level: 0.2, bins: Array(40).fill(0.1) },
    listeners: new Set(),
  })
  const pointerTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const mediaRecorderRef = useRef<MediaRecorder | null>(null)
  const mediaStreamRef = useRef<MediaStream | null>(null)
  const audioChunksRef = useRef<Blob[]>([])

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault()
        setPaletteOpen((open) => {
          const next = !open
          if (next) {
            wsRef.current?.sendGetModels()
            wsRef.current?.sendGetActions()
            wsRef.current?.sendGetAppUsage()
          }
          return next
        })
      } else if (e.key === 'Escape') {
        setPaletteOpen(false)
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [])

  useEffect(() => {
    const client = new WsClient({
      onOpen: () => {
        setConnected(true)
        client.sendGetModels()
        client.sendGetApprovals()
        client.sendGetLiveStatus()
        client.sendGetLayers()
      },
      onClose: () => {
        setConnected(false)
        setLiveConnected(false)
        setVisionWatch(false)
        setState('idle')
      },
      onMessage: (data) => {
        if (data.type === 'state' && data.value) {
          const nextState = data.value as State
          setState(nextState)
          if (nextState === 'idle') {
            setConstellationSources([])
            setStatusNote((prev) =>
              prev === 'Listening…' || prev === 'Transcribing…' ? '' : prev
            )
          } else if (nextState === 'speaking') {
            setStatusNote('')
          }
        } else if (data.type === 'mic_fallback') {
          setStatusNote(
            data.reason
              ? `Using browser mic (${String(data.reason).slice(0, 60)})`
              : 'Using browser microphone…'
          )
          void startBrowserRecordingFallback()
        } else if (data.type === 'audio') {
          const audioData = audioDataRef.current
          if (typeof data.level === 'number') audioData.current.level = data.level
          if (Array.isArray(data.bins)) {
            audioData.current.bins = data.bins
            audioData.listeners.forEach((listener) => listener(audioData.current.bins))
          }
        } else if (data.type === 'context_constellation') {
          if (Array.isArray(data.sources)) {
            setConstellationSources(data.sources.slice(0, 8))
          }
        } else if (data.type === 'approval_request' && data.action) {
          const incoming = data.action as PendingApproval
          setPendingApprovals((prev) => {
            const exists = prev.some((a) => a.id === incoming.id)
            return exists ? prev.map((a) => (a.id === incoming.id ? incoming : a)) : [...prev, incoming]
          })
        } else if (data.type === 'approval_requests' && Array.isArray(data.actions)) {
          setPendingApprovals(data.actions)
        } else if (data.type === 'approval_updated') {
          if (Array.isArray(data.pending)) {
            setPendingApprovals(data.pending)
          } else if (data.action_id) {
            setPendingApprovals((prev) => prev.filter((a) => a.id !== data.action_id))
          }
          setEditingApprovalId(null)
        } else if (data.type === 'knowledge_graph') {
          if (Array.isArray(data.entities)) setKgEntities(data.entities)
          if (Array.isArray(data.relations)) setKgRelations(data.relations)
          if (Array.isArray(data.due_items)) setDueItems(data.due_items)
        } else if (data.type === 'ui_pointer' && typeof data.x === 'number' && typeof data.y === 'number') {
          setUiPointer({
            x: data.x,
            y: data.y,
            label: data.label,
            width: data.width,
            height: data.height,
            duration_ms: data.duration_ms,
          })
          if (pointerTimerRef.current !== null) clearTimeout(pointerTimerRef.current)
          pointerTimerRef.current = setTimeout(() => setUiPointer(null), data.duration_ms ?? 5000)
        } else if (data.type === 'tool_event' && data.tool) {
          setToolEvents((prev) => {
            const idx = prev.findIndex((t) => t.tool === data.tool && t.status === 'running')
            const entry: ToolActivity = {
              tool: data.tool,
              status: data.status ?? 'running',
              duration_ms: data.duration_ms,
            }
            if (idx >= 0) {
              const copy = [...prev]
              copy[idx] = entry
              return copy.slice(-4)
            }
            return [...prev.slice(-3), entry]
          })
        } else if (data.type === 'summon_overlay') {
          const api = window.pywebview?.api
          if (api?.summon_overlay) {
            void api.summon_overlay().catch(() => {})
          }
        } else if (data.type === 'demote_overlay') {
          const api = window.pywebview?.api
          if (api?.demote_overlay) {
            void api.demote_overlay().catch(() => {})
          }
        } else if (data.type === 'set_stealth') {
          const target = Boolean(data.enabled)
          const api = window.pywebview?.api
          if (api?.toggle_stealth) {
            void api
              .toggle_stealth(target)
              .then((res) => {
                const applied = Boolean(res?.enabled)
                setStealthEnabled(applied)
                client.sendStealthResult({
                  supported: Boolean(res?.supported),
                  enabled: applied,
                  reason: res?.reason,
                })
              })
              .catch((err) => {
                client.sendStealthResult({
                  supported: false,
                  enabled: false,
                  reason: String(err ?? 'toggle_stealth error'),
                })
              })
          } else {
            client.sendStealthResult({
              supported: false,
              enabled: false,
              reason: 'pywebview native API unavailable',
            })
          }
        } else if (data.type === 'stealth_status') {
          if (typeof data.enabled === 'boolean' && data.applied !== false) {
            setStealthEnabled(Boolean(data.enabled))
          }
        } else if (data.type === 'status_alert') {
          setStatusNote(String(data.message || ''))
        } else if (data.type === 'approval_diff_card') {
          setPendingApprovals((prev) => [
            ...prev.filter((item) => item.id !== data.action_id),
            {
              id: String(data.action_id || ''),
              action_type: String(data.description || data.action_type || 'Pending approval'),
              description: String(data.description || 'Pending approval'),
              payload: data.payload || {},
              permission_key: String(data.permission_key || ''),
              tier: String(data.tier || data.risk || 'high'),
              status: 'pending',
              created_at: String(data.timestamp || ''),
              expires_at: '',
            },
          ])
        } else if (data.type === 'live_status') {
          setLiveAvailable(Boolean(data.enabled))
          setLiveConnected(Boolean(data.connected))
          setPrivateMode(Boolean(data.private_mode))
          setHandsFreeEnabled(Boolean(data.hands_free))
          if (typeof data.vision_watch === 'boolean') setVisionWatch(data.vision_watch)
          if (data.private_mode) setVisionWatch(false)
        } else if (data.type === 'layer_update' && data.layer) {
          const incoming = data.layer as MissionLayer
          setMissionLayers((prev) => {
            const exists = prev.some((layer) => layer.task_id === incoming.task_id)
            return exists ? prev.map((layer) => (layer.task_id === incoming.task_id ? incoming : layer)) : [incoming, ...prev].slice(0, 30)
          })
        } else if (data.type === 'layers_snapshot' && Array.isArray(data.layers)) {
          setMissionLayers(data.layers as MissionLayer[])
        } else if (data.type === 'routines_snapshot' && Array.isArray(data.routines)) {
          setRoutines(data.routines as CompiledRoutine[])
        } else if (data.type === 'clocks_snapshot') {
          setClocksData({ summary: data.summary, recent: Array.isArray(data.recent) ? data.recent : [] })
        } else if (data.type === 'hydra_status') {
          setReadyProviders(typeof data.ready === 'number' ? data.ready : 0)
        } else if (data.type === 'hands_free_status') {
          setHandsFreeEnabled(Boolean(data.enabled))
        } else if (data.type === 'vision_status') {
          setVisionWatch(Boolean(data.enabled))
        } else if (data.type === 'models') {
          if (Array.isArray(data.models)) setModels(data.models)
          if (typeof data.current === 'string') setCurrentModel(data.current)
        } else if (data.type === 'actions_log') {
          if (Array.isArray(data.actions)) setActionsLog(data.actions)
        } else if (data.type === 'app_usage') {
          if (Array.isArray(data.summary)) setAppUsage(data.summary)
        } else if (data.type === 'model_changed' && data.model) {
          setCurrentModel(data.model)
        } else if (data.type === 'subtitle_delta') {
          const delta = typeof data.text === 'string' ? data.text : ''
          if (data.reset) {
            setSubtitle(delta)
            setStatusNote('')
          } else if (delta) {
            setSubtitle((prev) => prev + delta)
          }
        } else if (data.type === 'message') {
          const text = typeof data.text === 'string' ? data.text.trim() : ''
          if (!text) return
          if (data.role === 'user') {
            setHeard(text)
          } else if (data.role === 'assistant') {
            setSubtitle(text)
            setStatusNote('')
          } else {
            setStatusNote(text)
          }
        } else if (data.type === 'error' && data.message) {
          setStatusNote(String(data.message))
          setState('error')
        }
      },
    })
    wsRef.current = client
    client.connect()
    return () => {
      stopBrowserRecording()
      client.close()
    }
  }, [])

  const stopBrowserRecording = () => {
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
      try {
        mediaRecorderRef.current.stop()
      } catch {
        // ignore
      }
    }
    mediaRecorderRef.current = null
    if (mediaStreamRef.current) {
      mediaStreamRef.current.getTracks().forEach((t) => t.stop())
      mediaStreamRef.current = null
    }
  }

  const startBrowserRecordingFallback = async () => {
    try {
      if (!navigator.mediaDevices?.getUserMedia) {
        setStatusNote('Microphone API not available in this view.')
        return
      }
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      mediaStreamRef.current = stream
      const recorder = new MediaRecorder(stream)
      mediaRecorderRef.current = recorder
      audioChunksRef.current = []

      recorder.ondataavailable = (ev) => {
        if (ev.data.size > 0) audioChunksRef.current.push(ev.data)
      }
      recorder.onstop = () => {
        const blob = new Blob(audioChunksRef.current, { type: 'audio/webm' })
        const reader = new FileReader()
        reader.onloadend = () => {
          const result = typeof reader.result === 'string' ? reader.result : ''
          const base64 = result.split(',')[1]
          if (base64 && wsRef.current) {
            setStatusNote('Transcribing…')
            wsRef.current.sendVoiceInput(base64, 'webm')
          }
        }
        reader.readAsDataURL(blob)
        stream.getTracks().forEach((t) => t.stop())
        mediaStreamRef.current = null
      }
      recorder.start(100)
      setStatusNote('Listening (browser mic)…')
      setState('listening')
    } catch {
      setStatusNote('Microphone access denied or unavailable.')
    }
  }

  const toggleMicOrAction = async () => {
    const client = wsRef.current
    if (!client || !client.isOpen()) {
      setStatusNote('Connecting to NEXUS core... please wait.')
      client?.connect()
      return
    }

    if (state === 'speaking') {
      client.sendStopSpeaking()
      return
    }

    if (mediaRecorderRef.current && mediaRecorderRef.current.state === 'recording') {
      stopBrowserRecording()
      setState('thinking')
      return
    }

    if (state === 'idle' || state === 'error') {
      setStatusNote('Listening…')
    }
    const sent = client.sendMicToggle()
    if (!sent) {
      await startBrowserRecordingFallback()
    }
  }

  const replaySubtitle = () => {
    const text = subtitle.trim()
    if (!text) {
      setStatusNote('Nothing to replay yet.')
      return
    }
    if (!wsRef.current?.sendSpeakText(text)) {
      setStatusNote('Not connected to NEXUS core yet.')
      wsRef.current?.connect()
    }
  }

  const clearSubtitle = () => {
    setSubtitle('')
    setStatusNote('')
  }

  const openPalette = () => {
    wsRef.current?.sendGetModels()
    setPaletteOpen((prev) => !prev)
  }

  const toggleKgDrawer = () => {
    setKgDrawerOpen((prev) => {
      const next = !prev
      if (next) {
        wsRef.current?.sendGetKnowledgeGraph()
        wsRef.current?.sendGetApprovals()
      }
      return next
    })
  }

  const handleTogglePrivateMode = () => {
    wsRef.current?.sendTogglePrivateMode()
  }

  const handleScreenVision = (event: { shiftKey: boolean; ctrlKey: boolean; metaKey: boolean }) => {
    // Click: toggle always-on EYE vision OFF/ON. Shift/Ctrl-click: send one fresh JPEG.
    if (event.shiftKey || event.ctrlKey || event.metaKey) {
      wsRef.current?.sendScreenVision('single')
    } else {
      wsRef.current?.sendScreenVision('toggle')
    }
  }

  const handleToggleStealth = async () => {
    const next = !stealthEnabled
    try {
      const api = window.pywebview?.api
      if (api?.toggle_stealth) {
        const res = await api.toggle_stealth(next)
        const applied = Boolean(res?.enabled)
        setStealthEnabled(applied)
        wsRef.current?.sendStealthResult({
          supported: Boolean(res?.supported),
          enabled: applied,
          reason: res?.reason,
        })
        return
      }
    } catch (err) {
      wsRef.current?.sendStealthResult({
        supported: false,
        enabled: false,
        reason: String(err ?? 'toggle_stealth failed'),
      })
    }
    wsRef.current?.sendToggleStealth(next)
  }

  const handleApprovalDecision = (
    act: PendingApproval,
    decision: 'approve' | 'always_allow' | 'deny'
  ) => {
    let customPayload: Record<string, any> | undefined
    if (editingApprovalId === act.id) {
      try {
        customPayload = JSON.parse(editedPayloadText)
      } catch {
        setStatusNote('Edited payload must be valid JSON before approving.')
        return
      }
    }
    wsRef.current?.sendApprovalDecision(act.id, decision, customPayload)
    setPendingApprovals((prev) => prev.filter((item) => item.id !== act.id))
    setEditingApprovalId(null)
  }

  const handleMinimize = () => {
    window.pywebview?.api?.minimize?.()
  }

  const handleClose = () => {
    if (window.pywebview?.api?.close) {
      window.pywebview.api.close()
    } else {
      window.close()
    }
  }

  const stateColor = (DEFAULT_STATES[state] ?? DEFAULT_STATES.idle).color
  const isListening = state === 'listening'
  const isSpeaking = state === 'speaking'
  const isThinking = state === 'thinking'

  return (
    <div
      style={{
        position: 'fixed',
        inset: 0,
        background: 'radial-gradient(circle at 50% 30%, #09182c 0%, #050a14 75%)',
        border: '1px solid rgba(63, 211, 255, 0.25)',
        display: 'flex',
        flexDirection: 'column',
        color: '#e0f7ff',
        fontFamily: "system-ui, -apple-system, 'Segoe UI', Roboto, Ubuntu, sans-serif",
        overflow: 'hidden',
      }}
    >
      {/* Top Drag & Window Controls Bar */}
      <div
        className="pywebview-drag-region"
        style={{
          height: '34px',
          flexShrink: 0,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          padding: '0 6px',
          background: 'rgba(0, 12, 24, 0.9)',
          borderBottom: '1px solid rgba(63, 211, 255, 0.16)',
          cursor: 'grab',
          userSelect: 'none',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '12px', fontWeight: 600, letterSpacing: '1px' }}>
          <span
            style={{
              width: '8px',
              height: '8px',
              borderRadius: '50%',
              background: connected ? stateColor : '#ff5252',
              boxShadow: `0 0 8px ${connected ? stateColor : '#ff5252'}`,
            }}
          />
          <span style={{ color: '#e0f7ff' }}>NEXUS</span>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '3px', flexShrink: 0 }}>
          <button
            type="button"
            onClick={handleTogglePrivateMode}
            title={
              privateMode
                ? 'LOCAL private mode — Live disconnected'
                : liveConnected
                  ? 'Native Gemini Live full-duplex connected'
                  : liveAvailable
                    ? 'Native Gemini Live full-duplex — connecting…'
                    : 'Gemini Live unavailable (check API key)'
            }
            aria-label={privateMode ? 'Enable local private mode' : 'Enable Gemini Live'}
            style={{
              height: '22px',
              padding: '0 5px',
              whiteSpace: 'nowrap',
              flexShrink: 0,
              borderRadius: '6px',
              border: privateMode
                ? '1px solid rgba(255, 171, 63, 0.65)'
                : liveConnected
                  ? '1px solid rgba(63, 255, 176, 0.65)'
                  : '1px solid rgba(63, 211, 255, 0.25)',
              background: privateMode
                ? 'rgba(90, 52, 10, 0.5)'
                : liveConnected
                  ? 'rgba(63, 255, 176, 0.16)'
                  : 'rgba(10, 24, 42, 0.85)',
              color: privateMode ? '#ffb83f' : liveConnected ? '#3fffb0' : '#8be9ff',
              boxShadow: liveConnected && !privateMode ? '0 0 8px rgba(63,255,176,0.45)' : 'none',
              cursor: 'pointer',
              fontSize: '9.5px',
              fontWeight: 700,
              letterSpacing: '0.3px',
            }}
          >
            {privateMode ? 'LOCAL' : 'LIVE'}
          </button>
          <button
            type="button"
            onClick={handleScreenVision}
            title="EYE: Always-On by default — click to toggle screen vision OFF/ON (Shift-click for single frame)"
            aria-label="Send screen vision frame"
            style={{
              height: '22px',
              padding: '0 5px',
              whiteSpace: 'nowrap',
              flexShrink: 0,
              borderRadius: '6px',
              border: visionWatch
                ? '1px solid rgba(63, 255, 176, 0.8)'
                : '1px solid rgba(63, 211, 255, 0.25)',
              background: visionWatch ? 'rgba(63, 255, 176, 0.22)' : 'rgba(10, 24, 42, 0.85)',
              color: visionWatch ? '#3fffb0' : '#8be9ff',
              boxShadow: visionWatch ? '0 0 12px rgba(63,255,176,0.9)' : 'none',
              cursor: 'pointer',
              fontSize: '9.5px',
              fontWeight: 700,
            }}
          >
            EYE
          </button>
          <button
            type="button"
            onClick={handleToggleStealth}
            title="Toggle Screen-Share Stealth Mode (WDA_EXCLUDEFROMCAPTURE)"
            aria-label="Toggle Stealth Mode"
            style={{
              height: '22px',
              padding: '0 5px',
              whiteSpace: 'nowrap',
              flexShrink: 0,
              borderRadius: '6px',
              border: stealthEnabled
                ? '1px solid rgba(63, 255, 176, 0.55)'
                : '1px solid rgba(63, 211, 255, 0.25)',
              background: stealthEnabled ? 'rgba(63, 255, 176, 0.16)' : 'rgba(10, 24, 42, 0.85)',
              color: stealthEnabled ? '#3fffb0' : '#8be9ff',
              cursor: 'pointer',
              fontSize: '9.5px',
              fontWeight: 600,
            }}
          >
            {stealthEnabled ? 'STEALTH' : 'HIDE'}
          </button>
          <button
            type="button"
            onClick={toggleKgDrawer}
            title="Knowledge Graph Explorer & Deadlines"
            aria-label="Toggle Knowledge Graph Explorer"
            style={{
              height: '22px',
              padding: '0 5px',
              whiteSpace: 'nowrap',
              flexShrink: 0,
              borderRadius: '6px',
              border: kgDrawerOpen
                ? '1px solid #3fd3ff'
                : '1px solid rgba(63, 211, 255, 0.25)',
              background: kgDrawerOpen ? 'rgba(63, 211, 255, 0.2)' : 'rgba(10, 24, 42, 0.85)',
              color: '#8be9ff',
              cursor: 'pointer',
              fontSize: '9.5px',
              fontWeight: 600,
            }}
          >
            KG
          </button>
          <button
            type="button"
            onClick={openPalette}
            title="Command & Model Palette (Ctrl+K)"
            aria-label="Open command palette"
            style={{
              height: '22px',
              padding: '0 5px',
              whiteSpace: 'nowrap',
              flexShrink: 0,
              borderRadius: '6px',
              border: '1px solid rgba(63, 211, 255, 0.25)',
              background: 'rgba(10, 24, 42, 0.85)',
              color: '#8be9ff',
              cursor: 'pointer',
              fontSize: '9.5px',
              fontWeight: 600,
            }}
          >
            ⌘K
          </button>
          <button
            type="button"
            onClick={handleMinimize}
            title="Minimize"
            aria-label="Minimize window"
            style={{
              width: '22px',
              height: '22px',
              borderRadius: '6px',
              border: '1px solid rgba(63, 211, 255, 0.2)',
              background: 'rgba(10, 24, 42, 0.85)',
              color: '#8be9ff',
              cursor: 'pointer',
              lineHeight: 1,
              fontSize: '13px',
              whiteSpace: 'nowrap',
              flexShrink: 0,
            }}
          >
            −
          </button>
          <button
            type="button"
            onClick={handleClose}
            title="Close"
            aria-label="Close window"
            style={{
              width: '22px',
              height: '22px',
              borderRadius: '6px',
              border: '1px solid rgba(255, 82, 82, 0.35)',
              background: 'rgba(40, 12, 18, 0.85)',
              color: '#ffb0b0',
              cursor: 'pointer',
              lineHeight: 1,
              fontSize: '13px',
              whiteSpace: 'nowrap',
              flexShrink: 0,
            }}
          >
            ×
          </button>
        </div>
      </div>

      {/* Interactive Ring HUD */}
      <div style={{ flex: 1, position: 'relative', minHeight: '170px', overflow: 'hidden' }}>
        <MissionControl
          layers={missionLayers}
          readyProviders={readyProviders}
          onControl={(taskId, action) => wsRef.current?.sendLayerControl(taskId, action)}
          routines={routines}
          clocksData={clocksData}
          onRefreshRoutines={() => wsRef.current?.sendGetRoutines()}
          onRunRoutine={(name) => wsRef.current?.sendRunRoutine(name)}
          onRefreshClocks={() => wsRef.current?.sendGetClocks()}
        />
        <RingHUD
          state={state}
          audioDataRef={audioDataRef}
          onRingClick={toggleMicOrAction}
        />

        {/* Visual UI Pointer / Highlight Reticle */}
        {uiPointer && (
          <div
            style={{
              position: 'absolute',
              bottom: '8px',
              left: '10px',
              right: '10px',
              padding: '6px 10px',
              borderRadius: '10px',
              background: 'rgba(6, 20, 38, 0.92)',
              border: '1px solid rgba(63, 255, 176, 0.65)',
              boxShadow: '0 0 12px rgba(63, 255, 176, 0.25)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              fontSize: '11px',
              color: '#c9ffe8',
            }}
          >
            <span>
              ◎ Highlighting <strong>{uiPointer.label || 'Target'}</strong> at ({uiPointer.x}, {uiPointer.y})
            </span>
            <button
              type="button"
              onClick={() => setUiPointer(null)}
              style={{ border: 'none', background: 'transparent', color: '#8be9ff', cursor: 'pointer', fontSize: '12px' }}
            >
              ×
            </button>
          </div>
        )}
      </div>

      {/* Subtitle Stage: what Nexus heard + the latest spoken reply */}
      <div className="subtitle-stage">
        <div className="subtitle-heard">
          {heard ? `You: "${heard}"` : 'Tap the ring or the mic to speak'}
        </div>
        <div className={`subtitle-box${isSpeaking ? ' subtitle-speaking' : ''}`}>
          {subtitle ||
            (isThinking
              ? 'Thinking…'
              : isListening
              ? 'Listening…'
              : 'Ask by voice — Nexus answers out loud here.')}
        </div>
        {statusNote && <div className="subtitle-status">{statusNote}</div>}
      </div>

      {/* Live Context Constellation (shown while consulting tools/memories/KG) */}
      {(isThinking || constellationSources.length > 0) && (
        <div
          style={{
            display: 'flex',
            flexWrap: 'wrap',
            alignItems: 'center',
            gap: '5px',
            padding: '4px 10px',
            background: 'rgba(5, 14, 28, 0.95)',
            borderTop: '1px solid rgba(63, 211, 255, 0.14)',
            fontSize: '10px',
          }}
        >
          <span style={{ color: '#8be9ff', opacity: 0.75 }}>✦ Context:</span>
          {constellationSources.length === 0 ? (
            <span style={{ color: 'rgba(224,247,255,0.6)' }}>Indexing workspace & memory…</span>
          ) : (
            constellationSources.map((src, idx) => (
              <span
                key={`${src.kind}-${src.name}-${idx}`}
                style={{
                  padding: '1px 7px',
                  borderRadius: '10px',
                  background: 'rgba(63, 211, 255, 0.12)',
                  border: '1px solid rgba(63, 211, 255, 0.28)',
                  color: '#c9f6ff',
                }}
              >
                {src.kind}: {src.name}
              </span>
            ))
          )}
        </div>
      )}

      {/* Propose-Before-Write Approval Diff Cards */}
      {pendingApprovals.length > 0 && (
        <div
          className="nexus-scroll"
          style={{
            maxHeight: '165px',
            overflowY: 'auto',
            padding: '6px 10px',
            background: '#050d1a',
            borderTop: '1px solid rgba(255, 171, 63, 0.35)',
            display: 'flex',
            flexDirection: 'column',
            gap: '6px',
          }}
        >
          {pendingApprovals.map((act) => {
            const isEditing = editingApprovalId === act.id
            const canAlwaysAllow = act.tier !== 'high'
            return (
              <div
                key={act.id}
                style={{
                  padding: '8px',
                  borderRadius: '8px',
                  background: '#081629',
                  border: '1px solid rgba(255, 171, 63, 0.45)',
                  fontSize: '11px',
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '4px' }}>
                  <span style={{ color: '#ffd180', fontWeight: 700 }}>
                    {act.action_type} · {act.tier.toUpperCase()}
                  </span>
                  <span style={{ color: 'rgba(224,247,255,0.55)', fontSize: '10px' }}>#{act.id}</span>
                </div>
                <div style={{ color: '#e0f7ff', marginBottom: '5px' }}>{act.description}</div>
                {isEditing ? (
                  <textarea
                    value={editedPayloadText}
                    onChange={(e) => setEditedPayloadText(e.target.value)}
                    rows={3}
                    style={{
                      width: '100%',
                      boxSizing: 'border-box',
                      borderRadius: '6px',
                      border: '1px solid rgba(63, 211, 255, 0.35)',
                      background: '#040a14',
                      color: '#c9f6ff',
                      fontFamily: 'monospace',
                      fontSize: '10px',
                      padding: '4px',
                      marginBottom: '6px',
                    }}
                  />
                ) : (
                  <pre
                    style={{
                      margin: '0 0 6px',
                      padding: '4px 6px',
                      borderRadius: '6px',
                      background: '#040a14',
                      color: '#8be9ff',
                      fontSize: '10px',
                      maxHeight: '58px',
                      overflow: 'auto',
                      whiteSpace: 'pre-wrap',
                    }}
                  >
                    {JSON.stringify(act.payload, null, 2)}
                  </pre>
                )}
                <div style={{ display: 'flex', gap: '4px', flexWrap: 'wrap' }}>
                  <button
                    type="button"
                    onClick={() => handleApprovalDecision(act, 'approve')}
                    style={{
                      padding: '3px 8px',
                      borderRadius: '6px',
                      border: 'none',
                      background: '#3fffb0',
                      color: '#050a14',
                      fontWeight: 700,
                      fontSize: '10px',
                      cursor: 'pointer',
                    }}
                  >
                    Approve
                  </button>
                  {canAlwaysAllow && (
                    <button
                      type="button"
                      onClick={() => handleApprovalDecision(act, 'always_allow')}
                      style={{
                        padding: '3px 8px',
                        borderRadius: '6px',
                        border: '1px solid rgba(63, 211, 255, 0.45)',
                        background: 'rgba(63, 211, 255, 0.14)',
                        color: '#8be9ff',
                        fontSize: '10px',
                        cursor: 'pointer',
                      }}
                    >
                      Always Allow
                    </button>
                  )}
                  <button
                    type="button"
                    onClick={() => {
                      if (isEditing) {
                        setEditingApprovalId(null)
                      } else {
                        setEditingApprovalId(act.id)
                        setEditedPayloadText(JSON.stringify(act.payload ?? {}, null, 2))
                      }
                    }}
                    style={{
                      padding: '3px 8px',
                      borderRadius: '6px',
                      border: '1px solid rgba(255, 255, 255, 0.2)',
                      background: '#0b1c32',
                      color: '#e0f7ff',
                      fontSize: '10px',
                      cursor: 'pointer',
                    }}
                  >
                    {isEditing ? 'Cancel Edit' : 'Edit Payload'}
                  </button>
                  <button
                    type="button"
                    onClick={() => handleApprovalDecision(act, 'deny')}
                    style={{
                      padding: '3px 8px',
                      borderRadius: '6px',
                      border: '1px solid rgba(255, 82, 82, 0.45)',
                      background: 'rgba(255, 82, 82, 0.15)',
                      color: '#ffb0b0',
                      fontSize: '10px',
                      cursor: 'pointer',
                    }}
                  >
                    Deny
                  </button>
                </div>
              </div>
            )
          })}
        </div>
      )}

      {/* Toggleable Knowledge Graph & Deadlines Drawer */}
      {kgDrawerOpen && (
        <div
          style={{
            maxHeight: '175px',
            display: 'flex',
            flexDirection: 'column',
            padding: '8px 10px',
            background: '#061222',
            borderTop: '1px solid rgba(63, 211, 255, 0.3)',
            gap: '6px',
          }}
        >
          <div style={{ display: 'flex', gap: '6px', alignItems: 'center' }}>
            <span style={{ fontSize: '11px', fontWeight: 700, color: '#8be9ff' }}>MEMORY GRAPH</span>
            <input
              value={kgFilter}
              onChange={(e) => setKgFilter(e.target.value)}
              placeholder="Filter entities or deadlines..."
              style={{
                flex: 1,
                height: '24px',
                borderRadius: '6px',
                border: '1px solid rgba(63, 211, 255, 0.25)',
                background: '#040a14',
                color: '#e0f7ff',
                fontSize: '11px',
                padding: '0 8px',
                outline: 'none',
              }}
            />
            <button
              type="button"
              onClick={() => wsRef.current?.sendGetKnowledgeGraph()}
              style={{
                height: '24px',
                padding: '0 7px',
                borderRadius: '6px',
                border: '1px solid rgba(63, 211, 255, 0.25)',
                background: '#0b1d34',
                color: '#8be9ff',
                fontSize: '10px',
                cursor: 'pointer',
              }}
            >
              ↻
            </button>
          </div>
          <div className="nexus-scroll" style={{ overflowY: 'auto', fontSize: '10px', display: 'flex', flexDirection: 'column', gap: '4px' }}>
            {dueItems
              .filter((d) => !kgFilter || `${d.title} ${d.due_date}`.toLowerCase().includes(kgFilter.toLowerCase()))
              .slice(0, 4)
              .map((d, idx) => (
                <div
                  key={`due-${idx}`}
                  style={{
                    padding: '4px 7px',
                    borderRadius: '6px',
                    background: 'rgba(255, 171, 63, 0.12)',
                    border: '1px solid rgba(255, 171, 63, 0.28)',
                    color: '#ffd9a0',
                  }}
                >
                  DUE {d.due_date}: {d.title}
                </div>
              ))}
            {kgEntities
              .filter((en) => !kgFilter || `${en.name} ${en.type}`.toLowerCase().includes(kgFilter.toLowerCase()))
              .slice(0, 10)
              .map((en) => (
                <div
                  key={en.id}
                  style={{
                    padding: '4px 7px',
                    borderRadius: '6px',
                    background: '#08182d',
                    border: '1px solid rgba(63, 211, 255, 0.14)',
                    color: '#d6f4ff',
                  }}
                >
                  <span style={{ color: '#3fffb0', fontWeight: 600 }}>{en.type}</span> · {en.name}
                </div>
              ))}
            {kgRelations
              .filter((rl) => !kgFilter || `${rl.source} ${rl.type} ${rl.target}`.toLowerCase().includes(kgFilter.toLowerCase()))
              .slice(0, 8)
              .map((rl, idx) => (
                <div key={`rel-${idx}`} style={{ color: '#8be9ff', paddingLeft: '4px' }}>
                  {rl.source} —[{rl.type}]→ {rl.target}
                </div>
              ))}
            {dueItems.length === 0 && kgEntities.length === 0 && (
              <div style={{ color: 'rgba(224,247,255,0.5)' }}>No Knowledge Graph entries yet.</div>
            )}
          </div>
        </div>
      )}

      {/* Live Tool Activity Bar */}
      {toolEvents.length > 0 && (
        <div
          style={{
            display: 'flex',
            flexWrap: 'wrap',
            gap: '6px',
            padding: '5px 10px',
            background: '#040912',
            borderTop: '1px solid rgba(63, 211, 255, 0.14)',
          }}
        >
          {toolEvents.map((t, idx) => (
            <span
              key={`${t.tool}-${idx}`}
              style={{
                fontSize: '10px',
                padding: '2px 7px',
                borderRadius: '10px',
                border: `1px solid ${
                  t.status === 'running'
                    ? 'rgba(255,171,63,0.4)'
                    : t.status === 'success'
                    ? 'rgba(63,255,176,0.35)'
                    : 'rgba(255,82,82,0.4)'
                }`,
                color:
                  t.status === 'running' ? '#ffd9a0' : t.status === 'success' ? '#3fffb0' : '#ffb0b0',
                background: 'rgba(10, 22, 38, 0.8)',
              }}
            >
              {t.status === 'running' ? '⟳ ' : t.status === 'success' ? '✓ ' : '✗ '}
              {t.tool}
              {t.duration_ms != null ? ` · ${Math.round(t.duration_ms)}ms` : ''}
            </span>
          ))}
        </div>
      )}

      {/* Centered Voice Dock */}
      <div className="voice-dock">
        <button
            type="button"
            onClick={toggleMicOrAction}
            title={
              isListening
                ? 'Listening (click to stop)'
                : isSpeaking
                ? 'Speaking (click to stop)'
                : 'Voice input (click to speak)'
            }
            aria-label="Toggle microphone"
            style={{
              width: '40px',
              height: '40px',
              flexShrink: 0,
              borderRadius: '50%',
              border: `1px solid ${
                isListening ? '#3fd3ff' : isSpeaking ? '#3fffb0' : isThinking ? '#ffab3f' : 'rgba(63,211,255,0.4)'
              }`,
              background: isListening
                ? 'rgba(63, 211, 255, 0.28)'
                : isSpeaking
                ? 'rgba(63, 255, 176, 0.25)'
                : isThinking
                ? 'rgba(255, 171, 63, 0.22)'
                : 'rgba(10, 26, 46, 0.9)',
              color: isListening ? '#c9f6ff' : isSpeaking ? '#3fffb0' : isThinking ? '#ffab3f' : '#3fd3ff',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              animation: isListening ? 'micPulse 1.2s ease-in-out infinite' : 'none',
            }}
          >
            {isSpeaking ? (
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
                <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5" />
                <line x1="23" y1="9" x2="17" y2="15" />
                <line x1="17" y1="9" x2="23" y2="15" />
              </svg>
            ) : (
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3z" />
                <path d="M19 10v2a7 7 0 0 1-14 0v-2" />
                <line x1="12" y1="19" x2="12" y2="22" />
              </svg>
            )}
          </button>

        <button
          type="button"
          className="voice-btn"
          onClick={() => {
            const next = !handsFreeEnabled
            setHandsFreeEnabled(next)
            wsRef.current?.sendToggleHandsFree(next)
          }}
          title="Toggle Hey Nexus hands-free wake word"
          aria-label="Toggle hands-free mode"
        >
          HANDS-FREE {handsFreeEnabled ? 'ON' : 'OFF'}
        </button>

        <button
          type="button"
          className="voice-btn"
          onClick={replaySubtitle}
          title="Replay the current subtitle"
          aria-label="Replay subtitle"
        >
          🔊 Replay
        </button>
        <button
          type="button"
          className="voice-btn"
          onClick={clearSubtitle}
          title="Clear the subtitle"
          aria-label="Clear subtitle"
        >
          Clear
        </button>
      </div>

      {/* Ctrl+K Quick Command & Model Palette */}
      {paletteOpen && (
        <div
          onClick={() => setPaletteOpen(false)}
          style={{
            position: 'fixed',
            inset: 0,
            background: 'rgba(2, 6, 14, 0.78)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            padding: '16px',
            zIndex: 50,
          }}
        >
          <div
            onClick={(e) => e.stopPropagation()}
            style={{
              width: '100%',
              maxWidth: '320px',
              background: '#081426',
              border: '1px solid rgba(63, 211, 255, 0.35)',
              borderRadius: '12px',
              padding: '12px',
              boxShadow: '0 12px 32px rgba(0, 0, 0, 0.6)',
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px' }}>
              <span style={{ fontSize: '12px', fontWeight: 700, color: '#8be9ff' }}>COMMAND PALETTE</span>
              <button
                type="button"
                onClick={() => setPaletteOpen(false)}
                style={{ border: 'none', background: 'transparent', color: '#8be9ff', cursor: 'pointer', fontSize: '14px' }}
              >
                ×
              </button>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '6px', marginBottom: '10px' }}>
              <button
                type="button"
                onClick={() => {
                  setSubtitle('')
                  setStatusNote('')
                  setToolEvents([])
                  setPaletteOpen(false)
                }}
                style={{
                  textAlign: 'left',
                  padding: '6px 10px',
                  borderRadius: '8px',
                  border: '1px solid rgba(63,211,255,0.2)',
                  background: '#0c1c33',
                  color: '#e0f7ff',
                  cursor: 'pointer',
                  fontSize: '12px',
                }}
              >
                Clear subtitle & tool log
              </button>
              <button
                type="button"
                onClick={() => {
                  wsRef.current?.sendStopSpeaking()
                  setPaletteOpen(false)
                }}
                style={{
                  textAlign: 'left',
                  padding: '6px 10px',
                  borderRadius: '8px',
                  border: '1px solid rgba(63,211,255,0.2)',
                  background: '#0c1c33',
                  color: '#e0f7ff',
                  cursor: 'pointer',
                  fontSize: '12px',
                }}
              >
                Stop voice / TTS playback
              </button>
            </div>

            <div style={{ display: 'flex', gap: '4px', marginBottom: '8px' }}>
              {(['models', 'actions', 'usage'] as const).map((tab) => (
                <button
                  key={tab}
                  type="button"
                  onClick={() => {
                    setPaletteTab(tab)
                    if (tab === 'models') wsRef.current?.sendGetModels()
                    if (tab === 'actions') wsRef.current?.sendGetActions()
                    if (tab === 'usage') wsRef.current?.sendGetAppUsage()
                  }}
                  style={{
                    flex: 1,
                    padding: '4px 6px',
                    borderRadius: '6px',
                    border: paletteTab === tab ? '1px solid #3fd3ff' : '1px solid rgba(63,211,255,0.18)',
                    background: paletteTab === tab ? 'rgba(63,211,255,0.16)' : '#0a182b',
                    color: paletteTab === tab ? '#8be9ff' : 'rgba(224,247,255,0.65)',
                    cursor: 'pointer',
                    fontSize: '10px',
                    textTransform: 'uppercase',
                  }}
                >
                  {tab === 'models' ? 'Models' : tab === 'actions' ? 'Audit Log' : 'App Usage'}
                </button>
              ))}
            </div>

            {paletteTab === 'models' && (
              <div className="nexus-scroll" style={{ maxHeight: '140px', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '4px' }}>
                {models.length === 0 ? (
                  <div style={{ fontSize: '11px', color: 'rgba(224,247,255,0.5)' }}>No models reported.</div>
                ) : (
                  models.map((m) => (
                    <button
                      key={m.id}
                      type="button"
                      onClick={() => {
                        wsRef.current?.sendSetModel(m.id)
                        setPaletteOpen(false)
                      }}
                      style={{
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'center',
                        padding: '6px 8px',
                        borderRadius: '8px',
                        border: m.id === currentModel ? '1px solid #3fffb0' : '1px solid rgba(63,211,255,0.15)',
                        background: m.id === currentModel ? 'rgba(63,255,176,0.12)' : '#0a182b',
                        color: '#e0f7ff',
                        cursor: 'pointer',
                        fontSize: '11px',
                      }}
                    >
                      <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{m.id}</span>
                      <span style={{ fontSize: '9px', color: '#8be9ff', marginLeft: '6px' }}>{m.provider}</span>
                    </button>
                  ))
                )}
              </div>
            )}

            {paletteTab === 'actions' && (
              <div className="nexus-scroll" style={{ maxHeight: '140px', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '4px' }}>
                {actionsLog.length === 0 ? (
                  <div style={{ fontSize: '11px', color: 'rgba(224,247,255,0.5)' }}>No audited tool actions yet.</div>
                ) : (
                  actionsLog.slice(0, 15).map((a, idx) => {
                    const toolName = a.tool || 'unknown'
                    const tsLabel =
                      typeof a.ts === 'number'
                        ? new Date(a.ts * 1000).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })
                        : ''
                    const rawRes = String(a.result ?? '')
                    let isErr = false
                    if (rawRes.trim().startsWith('{')) {
                      try {
                        const parsed = JSON.parse(rawRes)
                        if (parsed && typeof parsed === 'object' && parsed.success === false) isErr = true
                      } catch {
                        // keep non-JSON fallback check
                      }
                    } else if (/^(error|failed|blocked)\b/i.test(rawRes.trim())) {
                      isErr = true
                    }
                    const argsPreview = String(a.args ?? '').trim()
                    return (
                      <div
                        key={`${a.ts ?? idx}-${idx}`}
                        style={{
                          padding: '5px 8px',
                          borderRadius: '8px',
                          background: '#0a182b',
                          border: `1px solid ${isErr ? 'rgba(255,95,95,0.28)' : 'rgba(63,211,255,0.12)'}`,
                          fontSize: '10px',
                          color: '#d6f4ff',
                        }}
                      >
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '6px' }}>
                          <span style={{ color: isErr ? '#ff8b8b' : '#3fffb0', fontWeight: 600 }}>{toolName}</span>
                          <span style={{ fontSize: '9px', color: 'rgba(224,247,255,0.55)' }}>
                            {isErr ? 'FAIL' : 'OK'}{tsLabel ? ` · ${tsLabel}` : ''}
                          </span>
                        </div>
                        {argsPreview && argsPreview !== '{}' && (
                          <div style={{ fontSize: '9px', color: 'rgba(224,247,255,0.68)', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', marginTop: '2px' }}>
                            {argsPreview.slice(0, 56)}
                          </div>
                        )}
                      </div>
                    )
                  })
                )}
              </div>
            )}

            {paletteTab === 'usage' && (
              <div className="nexus-scroll" style={{ maxHeight: '140px', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '4px' }}>
                {appUsage.length === 0 ? (
                  <div style={{ fontSize: '11px', color: 'rgba(224,247,255,0.5)' }}>No foreground app activity recorded today.</div>
                ) : (
                  appUsage.slice(0, 12).map((u, idx) => (
                    <div
                      key={u.app ?? idx}
                      style={{
                        display: 'flex',
                        justifyContent: 'space-between',
                        padding: '5px 8px',
                        borderRadius: '8px',
                        background: '#0a182b',
                        border: '1px solid rgba(63,211,255,0.12)',
                        fontSize: '10px',
                        color: '#d6f4ff',
                      }}
                    >
                      <span>{u.app}</span>
                      <span style={{ color: '#8be9ff' }}>{Math.round((u.seconds ?? 0) / 60)}m</span>
                    </div>
                  ))
                )}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}

```

## FILE: frontend/src/types.ts
```ts
export type State = 'idle' | 'listening' | 'thinking' | 'speaking' | 'error'

export interface StateConfig {
  color: string
  accent: string
  speed: number
}

export interface Config {
  ringCount: number
  ringBaseRadiusRatio: number
  ringMultipliers: number[]
  ringLineWidths: number[]
  ringDashPatterns: [number, number][]
  ringRotationSpeeds: number[]
  ringGlobalAlphas: number[]
  barCount: number
  barBaseRadiusRatio: number
  barMinLength: number
  barMaxLength: number
  barLineWidth: number
  barShadowBlur: number
  coreRadiusRatio: number
  coreShadowBlur: number
  particleBurstCount: number
  particleBaseSpeed: number
  particleSpeedVariance: number
  particleBaseLife: number
  particleDecayMin: number
  particleDecayMax: number
  particleSize: number
  particleShadowBlur: number
  idleBreatheSpeed: number
  idleBreatheAmplitude: number
  activeBreatheFactor: number
  sweepSpeedFactor: number
  sweepArcAngle: number
  errorJitterProbability: number
  errorJitterAlpha: number
  bloomStrength: number
  bloomThreshold: number
  bloomRadius: number
}

export interface ToolActivity {
  tool: string
  status: 'running' | 'success' | 'error'
  duration_ms?: number
}

export interface ModelInfo {
  id: string
  provider: string
}

export interface PendingApproval {
  id: string
  action_type: string
  description: string
  payload: Record<string, any>
  permission_key: string
  tier: string
  status: string
  created_at?: string
  expires_at?: string
}

export interface ConstellationSource {
  kind: string
  name: string
  status?: string
}

export interface KnowledgeEntity {
  id: string
  type: string
  name: string
  properties?: Record<string, any>
}

export interface KnowledgeRelation {
  source: string
  target: string
  type: string
}

export interface DueItem {
  title: string
  due_date: string
  course_or_project?: string
  is_exam?: boolean
}

export interface UiPointerTarget {
  x: number
  y: number
  label?: string
  width?: number
  height?: number
  duration_ms?: number
}

export interface AuditActionEntry {
  ts?: number
  channel?: string
  tool?: string
  args?: string
  result?: string
}

export interface WsMessageCoreToUi {
  type:
    | 'state'
    | 'audio'
    | 'message'
    | 'subtitle_delta'
    | 'config'
    | 'pong'
    | 'response'
    | 'error'
    | 'tool_event'
    | 'models'
    | 'model_changed'
    | 'actions_log'
    | 'app_usage'
    | 'approval_request'
    | 'approval_requests'
    | 'approval_updated'
    | 'context_constellation'
    | 'knowledge_graph'
    | 'ui_pointer'
    | 'set_stealth'
    | 'summon_overlay'
    | 'demote_overlay'
    | 'stealth_status'
    | 'status_alert'
    | 'approval_diff_card'
    | 'vision_status'
    | 'live_status'
    | 'hands_free_status'
    | 'layer_update'
    | 'layers_snapshot'
    | 'hydra_status'
    | 'routines_snapshot'
    | 'clocks_snapshot'
  [key: string]: any
}

export interface WsMessageUiToCore {
  type:
    | 'user_input'
    | 'ping'
    | 'mic_toggle'
    | 'mic_start'
    | 'mic_stop'
    | 'stop_speaking'
    | 'voice_input'
    | 'speak_text'
    | 'get_models'
    | 'set_model'
    | 'get_actions'
    | 'get_app_usage'
    | 'get_approvals'
    | 'approval_decision'
    | 'get_routines'
    | 'run_routine'
    | 'get_clocks'
    | 'get_knowledge_graph'
    | 'toggle_stealth'
    | 'stealth_result'
    | 'toggle_hands_free'
    | 'hands_free_status'
    | 'enroll_voiceprint'
    | 'get_layers'
    | 'layer_control'
  [key: string]: any
}

```

## FILE: frontend/src/bridge/ws.ts
```ts
// No shared runtime imports needed; all types are local.

export type MessageHandler = (data: any) => void

export interface WsClientOptions {
  url?: string
  reconnectInitialDelay?: number
  reconnectMaxDelay?: number
  heartbeatIntervalMs?: number
  onMessage?: MessageHandler
  onOpen?: () => void
  onClose?: () => void
  onError?: (err: any) => void
}

export class WsClient {
  private ws: WebSocket | null = null
  private url: string
  private reconnectInitialDelay: number
  private reconnectMaxDelay: number
  private heartbeatIntervalMs: number
  private onMessage: MessageHandler | undefined
  private onOpen: (() => void) | undefined
  private onClose: (() => void) | undefined
  private onError: ((err: any) => void) | undefined
  private reconnectTimer: ReturnType<typeof setTimeout> | null = null
  private heartbeatTimer: ReturnType<typeof setInterval> | null = null
  private closedByUser = false
  private reconnectAttempts = 0

  constructor(options: WsClientOptions = {}) {
    this.url = options.url ?? 'ws://127.0.0.1:8765/nexus/overlay'
    this.reconnectInitialDelay = options.reconnectInitialDelay ?? 1000
    this.reconnectMaxDelay = options.reconnectMaxDelay ?? 30000
    this.heartbeatIntervalMs = options.heartbeatIntervalMs ?? 10000
    this.onMessage = options.onMessage
    this.onOpen = options.onOpen
    this.onClose = options.onClose
    this.onError = options.onError
  }

  connect(): void {
    if (this.ws && (this.ws.readyState === WebSocket.OPEN || this.ws.readyState === WebSocket.CONNECTING)) {
      return
    }
    this.closedByUser = false
    this.ws = new WebSocket(this.url)
    this.ws.onopen = () => {
      this.reconnectAttempts = 0
      if (this.heartbeatTimer !== null) {
        clearInterval(this.heartbeatTimer)
      }
      this.heartbeatTimer = setInterval(() => {
        if (this.ws && this.ws.readyState === WebSocket.OPEN) {
          this.send({ type: 'ping', ts: Date.now() })
        }
      }, this.heartbeatIntervalMs)
      if (this.onOpen) this.onOpen()
    }
    this.ws.onmessage = (ev) => {
      try {
        const data = JSON.parse(ev.data)
        if (this.onMessage) this.onMessage(data)
      } catch (e) {
        if (this.onError) this.onError(e)
      }
    }
    this.ws.onclose = () => {
      if (this.heartbeatTimer !== null) {
        clearInterval(this.heartbeatTimer)
        this.heartbeatTimer = null
      }
      if (this.closedByUser) {
        if (this.onClose) this.onClose()
        return
      }
      this.scheduleReconnect()
      if (this.onClose) this.onClose()
    }
    this.ws.onerror = (err) => {
      if (this.onError) this.onError(err)
    }
  }

  private scheduleReconnect(): void {
    if (this.reconnectTimer !== null) {
      clearTimeout(this.reconnectTimer)
    }
    this.reconnectAttempts += 1
    const delay = Math.min(
      this.reconnectInitialDelay * Math.pow(2, this.reconnectAttempts - 1),
      this.reconnectMaxDelay
    )
    this.reconnectTimer = setTimeout(() => {
      this.connect()
    }, delay)
  }

  send(data: any): boolean {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(data))
      return true
    }
    return false
  }

  sendUserInput(text: string): boolean {
    return this.send({ type: 'user_input', text })
  }

  sendMicToggle(): boolean {
    return this.send({ type: 'mic_toggle' })
  }

  sendStopSpeaking(): boolean {
    return this.send({ type: 'stop_speaking' })
  }

  sendVoiceInput(audioBase64: string, format = 'webm'): boolean {
    return this.send({ type: 'voice_input', audio: audioBase64, format })
  }

  sendSpeakText(text: string): boolean {
    return this.send({ type: 'speak_text', text })
  }

  sendGetModels(): boolean {
    return this.send({ type: 'get_models' })
  }

  sendSetModel(model: string): boolean {
    return this.send({ type: 'set_model', model })
  }

  sendGetActions(): boolean {
    return this.send({ type: 'get_actions' })
  }

  sendGetAppUsage(): boolean {
    return this.send({ type: 'get_app_usage' })
  }

  sendGetApprovals(): boolean {
    return this.send({ type: 'get_approvals' })
  }

  sendApprovalDecision(
    actionId: string,
    decision: 'approve' | 'always_allow' | 'deny',
    payload?: Record<string, any>
  ): boolean {
    const body: Record<string, any> = {
      type: 'approval_decision',
      action_id: actionId,
      decision,
    }
    if (payload !== undefined) {
      body.payload = payload
    }
    return this.send(body)
  }

  sendGetKnowledgeGraph(): boolean {
    return this.send({ type: 'get_knowledge_graph' })
  }

  sendToggleStealth(enabled?: boolean): boolean {
    return this.send({ type: 'toggle_stealth', enabled })
  }

  sendStealthResult(result: { supported?: boolean; enabled?: boolean; reason?: string }): boolean {
    return this.send({ type: 'stealth_result', ...result })
  }

  sendSetPrivateMode(enabled: boolean): boolean {
    return this.send({ type: 'set_private_mode', enabled })
  }

  sendTogglePrivateMode(): boolean {
    return this.send({ type: 'toggle_private_mode' })
  }

  sendScreenVision(mode: 'single' | 'watch' | 'toggle' = 'single'): boolean {
    return this.send({ type: 'screen_vision', mode })
  }

  sendLiveToggle(): boolean {
    return this.send({ type: 'live_toggle' })
  }

  sendToggleHandsFree(enabled?: boolean): boolean {
    return this.send({ type: 'toggle_hands_free', enabled })
  }

  sendEnrollVoiceprint(): boolean {
    return this.send({ type: 'enroll_voiceprint' })
  }

  sendGetLiveStatus(): boolean {
    return this.send({ type: 'get_live_status' })
  }

  sendGetLayers(): boolean {
    return this.send({ type: 'get_layers' })
  }

  sendLayerControl(taskId: string, action: 'pause' | 'resume' | 'cancel'): boolean {
    return this.send({ type: 'layer_control', task_id: taskId, action })
  }

  sendGetRoutines(): boolean {
    return this.send({ type: 'control', action: 'get_routines' } as any)
  }

  sendRunRoutine(name: string): boolean {
    return this.send({ type: 'control', action: `run_routine:${name}` } as any)
  }

  sendGetClocks(): boolean {
    return this.send({ type: 'control', action: 'get_clocks' } as any)
  }

  close(): void {
    this.closedByUser = true
    if (this.reconnectTimer !== null) {
      clearTimeout(this.reconnectTimer)
      this.reconnectTimer = null
    }
    if (this.heartbeatTimer !== null) {
      clearInterval(this.heartbeatTimer)
      this.heartbeatTimer = null
    }
    if (this.ws) {
      this.ws.close()
      this.ws = null
    }
  }

  isOpen(): boolean {
    return this.ws !== null && this.ws.readyState === WebSocket.OPEN
  }
}

```

## FILE: frontend/src/components/MissionControl.tsx
```tsx
import { useState } from 'react'

export interface MissionLayer {
  task_id: string
  title: string
  resource_type: 'headless' | 'gui' | string
  status: string
  summary?: string
  error?: string
}

export interface CompiledRoutine {
  routine_id: string
  name: string
  version: number
  run_count: number
  heal_count: number
  last_run_ms: number
}

export interface SixClocksData {
  summary: {
    count: number
    zero_llm_ratio: number
    verified_ratio: number
    clocks: Record<string, { avg: number; p50: number; p95: number }>
  }
  recent: Array<{
    tool: string
    action?: string
    tier?: number
    total_ms: number
    dispatch_ms: number
    inference_ms: number
    zero_llm?: boolean
    success?: boolean
  }>
}

export function MissionControl({
  layers,
  readyProviders,
  onControl,
  routines = [],
  clocksData,
  onRefreshRoutines,
  onRunRoutine,
  onRefreshClocks,
}: {
  layers: MissionLayer[]
  readyProviders: number
  onControl: (taskId: string, action: 'pause' | 'resume' | 'cancel') => void
  routines?: CompiledRoutine[]
  clocksData?: SixClocksData | null
  onRefreshRoutines?: () => void
  onRunRoutine?: (name: string) => void
  onRefreshClocks?: () => void
}) {
  const [open, setOpen] = useState(false)
  const [tab, setTab] = useState<'layers' | 'routines' | 'clocks'>('layers')

  const switchTab = (next: 'layers' | 'routines' | 'clocks') => {
    setTab(next)
    if (next === 'routines') onRefreshRoutines?.()
    if (next === 'clocks') onRefreshClocks?.()
  }

  const totalClock = clocksData?.summary?.clocks?.total_ms

  return (
    <div style={{ position: 'absolute', right: 18, top: 48, zIndex: 40, width: open ? 320 : 132 }}>
      <button
        onClick={() => setOpen((value) => !value)}
        style={{ width: '100%', border: '1px solid rgba(63,211,255,.25)', background: 'rgba(5,14,28,.92)', color: '#dff8ff', borderRadius: 10, padding: '7px 9px', fontSize: 11, cursor: 'pointer' }}
      >
        {open ? 'Mission Control v' : `Mission Control · ${readyProviders} ready`}
      </button>
      {open && (
        <div className="nexus-scroll" style={{ maxHeight: 340, overflowY: 'auto', marginTop: 6, padding: 8, border: '1px solid rgba(63,211,255,.18)', borderRadius: 12, background: 'rgba(5,14,28,.96)' }}>
          <div style={{ display: 'flex', gap: 4, marginBottom: 8 }}>
            {(['layers', 'routines', 'clocks'] as const).map((t) => (
              <button
                key={t}
                onClick={() => switchTab(t)}
                style={{
                  flex: 1,
                  fontSize: 10,
                  padding: '4px 6px',
                  borderRadius: 6,
                  cursor: 'pointer',
                  border: '1px solid rgba(63,211,255,.22)',
                  background: tab === t ? 'rgba(63,211,255,.22)' : 'transparent',
                  color: '#dff8ff',
                }}
              >
                {t.charAt(0).toUpperCase() + t.slice(1)}
              </button>
            ))}
          </div>

          {tab === 'layers' && (
            layers.length === 0 ? (
              <div style={{ fontSize: 11, color: 'rgba(224,247,255,.55)' }}>No task layers.</div>
            ) : layers.slice(0, 20).map((layer) => (
              <div key={layer.task_id} style={{ borderBottom: '1px solid rgba(63,211,255,.10)', padding: '7px 2px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', gap: 6, fontSize: 10 }}>
                  <b style={{ maxWidth: 150, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{layer.title}</b>
                  <span>{layer.resource_type?.toUpperCase()} · {layer.status}</span>
                </div>
                {(layer.summary || layer.error) && <div style={{ marginTop: 4, fontSize: 9, color: 'rgba(224,247,255,.68)' }}>{layer.summary || layer.error}</div>}
                <div style={{ display: 'flex', gap: 4, marginTop: 5 }}>
                  <button onClick={() => onControl(layer.task_id, 'pause')} style={{ fontSize: 9 }}>Pause</button>
                  <button onClick={() => onControl(layer.task_id, 'resume')} style={{ fontSize: 9 }}>Resume</button>
                  <button onClick={() => onControl(layer.task_id, 'cancel')} style={{ fontSize: 9 }}>Cancel</button>
                </div>
              </div>
            ))
          )}

          {tab === 'routines' && (
            routines.length === 0 ? (
              <div style={{ fontSize: 11, color: 'rgba(224,247,255,.55)' }}>No compiled routines yet.</div>
            ) : routines.slice(0, 15).map((r) => (
              <div key={r.routine_id} style={{ borderBottom: '1px solid rgba(63,211,255,.10)', padding: '7px 2px', fontSize: 10 }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 6 }}>
                  <b style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{r.name}</b>
                  <span style={{ padding: '1px 5px', borderRadius: 6, background: 'rgba(16,185,129,.22)', color: '#6ee7b7', fontSize: 9 }}>0-LLM</span>
                </div>
                <div style={{ marginTop: 3, fontSize: 9, color: 'rgba(224,247,255,.68)' }}>
                  v{r.version} · runs:{r.run_count} · heals:{r.heal_count} · {Number(r.last_run_ms || 0).toFixed(1)}ms
                </div>
                <button
                  onClick={() => onRunRoutine?.(r.name)}
                  style={{ marginTop: 4, fontSize: 9, padding: '2px 8px', cursor: 'pointer' }}
                >
                  Run
                </button>
              </div>
            ))
          )}

          {tab === 'clocks' && (
            <div style={{ fontSize: 10 }}>
              <div style={{ padding: '4px 2px 8px', borderBottom: '1px solid rgba(63,211,255,.15)', color: '#9be7ff' }}>
                p50: {totalClock?.p50 ?? 0}ms · p95: {totalClock?.p95 ?? 0}ms · 0-LLM: {Math.round((clocksData?.summary?.zero_llm_ratio ?? 0) * 100)}%
              </div>
              {(clocksData?.recent || []).slice(-5).reverse().map((rec, i) => (
                <div key={i} style={{ borderBottom: '1px solid rgba(63,211,255,.10)', padding: '5px 2px', fontSize: 9 }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <b>{rec.tool}{rec.action ? `:${rec.action}` : ''}</b>
                    <span>{Number(rec.total_ms || 0).toFixed(1)}ms</span>
                  </div>
                  <div style={{ color: 'rgba(224,247,255,.62)' }}>
                    inf:{Number(rec.inference_ms || 0).toFixed(1)}ms · disp:{Number(rec.dispatch_ms || 0).toFixed(1)}ms · {rec.zero_llm ? '0-LLM' : 'LLM'}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  )
}

```
