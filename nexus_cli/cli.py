"""
NEXUS AI v4.0 — Click CLI: nexus run, health, install, config, workflow, memory, logs.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Command-line interface for NEXUS AI management and monitoring.
Provides: run, health, install, workflow, memory, logs, config commands.
"""

import sys
import logging

logger = logging.getLogger("nexus.cli")


def cli() -> None:
    """
    Main CLI entry point. Dispatches to subcommands.
    
    Usage:
        nexus run          Start NEXUS AI agent
        nexus health       Run system health check
        nexus install      Install a plugin
        nexus workflow     Manage workflow macros
        nexus memory       Query agent memory
        nexus logs         View audit logs
        nexus config       View/edit configuration
    """
    import argparse
    
    parser = argparse.ArgumentParser(
        description="NEXUS AI v4.0 — Autonomous Desktop Omni-Agent",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  nexus run              Start the agent (GUI mode)
  nexus doctor           Auto-detect hardware & verify local backends
  nexus init             Generate hardware-tuned nexus.toml
  nexus serve            Start local OpenAI-compatible HTTP server
  nexus health           Check system health
  nexus install plugin   Install a marketplace plugin
  nexus workflow list    List compiled workflows / skills
  nexus memory query     Query agent memory
  nexus logs             Show recent audit log entries
  nexus config show      Display current configuration
        """,
    )
    
    parser.add_argument("command", nargs="?", default="run", help="Subcommand to execute")
    parser.add_argument("args", nargs="*", help="Additional arguments for subcommand")
    parser.add_argument("--headless", action="store_true", help="Run without GUI")
    parser.add_argument("--verbose", "-v", action="store_true", help="Enable verbose output")
    
    args, extra_args = parser.parse_known_args()
    subcommand_args = list(args.args) + list(extra_args)
    
    if args.verbose:
        logging.basicConfig(level=logging.DEBUG)
    else:
        logging.basicConfig(level=logging.INFO)
    
    command_map = {
        "run": _cmd_run,
        "mcp": _cmd_mcp,
        "replay": _cmd_replay,
        "bench": _cmd_bench,
        "doctor": _cmd_doctor,
        "init": _cmd_init,
        "serve": _cmd_serve,
        "health": _cmd_health,
        "install": _cmd_install,
        "workflow": _cmd_workflow,
        "memory": _cmd_memory,
        "logs": _cmd_logs,
        "config": _cmd_config,
        "enroll-voice": _cmd_enroll_voice,
    }
    
    cmd_func = command_map.get(args.command)
    if cmd_func:
        cmd_func(subcommand_args, headless=args.headless)
    else:
        print(f"Unknown command: {args.command}")
        parser.print_help()
        sys.exit(1)


def _cmd_mcp(args: list, headless: bool = False) -> None:
    """Launch the NEXUS stdio MCP server."""
    from nexus.mcp_server import main
    main()


def _cmd_replay(args: list, headless: bool = False) -> None:
    """Print recent actions with Six Clocks telemetry + p50/p95 summary."""
    import argparse as _argparse
    from nexus_brain.six_clocks import get_six_clocks

    p = _argparse.ArgumentParser(prog="nexus replay", add_help=False)
    p.add_argument("--limit", type=int, default=20)
    parsed, _ = p.parse_known_args(args)
    tracker = get_six_clocks()
    rows = tracker.get_recent(limit=parsed.limit)
    summary = tracker.summarize(limit=100)
    print(f"{'TOOL':<20} {'TIER':<4} {'OBS':>7} {'INF':>7} {'DISP':>8} {'TOT':>8} {'0LLM':<5} {'OK'}")
    print("-" * 70)
    for r in rows:
        print(
            f"{str(r.get('tool',''))[:19]:<20} {int(r.get('tier',0)):<4} "
            f"{float(r.get('observation_ms',0)):>7.1f} {float(r.get('inference_ms',0)):>7.1f} "
            f"{float(r.get('dispatch_ms',0)):>8.1f} {float(r.get('total_ms',0)):>8.1f} "
            f"{str(bool(r.get('zero_llm'))):<5} {bool(r.get('success',True))}"
        )
    tot = (summary.get("clocks") or {}).get("total_ms") or {}
    print(
        f"\nSummary (n={summary.get('count',0)}): p50={tot.get('p50',0)}ms p95={tot.get('p95',0)}ms "
        f"zero_llm={summary.get('zero_llm_ratio',0)*100:.1f}% verified={summary.get('verified_ratio',0)*100:.1f}%"
    )


def _cmd_bench(args: list, headless: bool = False) -> None:
    """Run unmocked live Windows benchmark suite."""
    from nexus.bench_runner import run_all_benchmarks, print_bench_report

    live_api = "--live-api" in args
    report = run_all_benchmarks(live_api=live_api)
    print_bench_report(report)


def _cmd_doctor(args: list, headless: bool = False) -> None:
    """Detect hardware, backend reachability, audio devices, and model recommendations."""
    import json as _json
    from nexus_config.hardware import format_doctor_report, run_doctor_report

    as_json = "--json" in args
    probe_engines = "--no-probe" not in args
    report = run_doctor_report(probe_local_engines=probe_engines)
    if as_json:
        print(_json.dumps(report.to_dict(), indent=2))
    else:
        print(format_doctor_report(report))
    if not report.config_valid:
        sys.exit(1)


def _cmd_enroll_voice(args: list, headless: bool = False) -> None:
    """Enroll the owner's voice from three short 16 kHz PCM samples."""
    try:
        import numpy as np
        import sounddevice as sd
        from nexus_audio.voiceprint import VoiceprintVerifier

        verifier = VoiceprintVerifier()
        samples = []
        for index in range(1, 4):
            print(f"Recording voiceprint sample {index}/3 - speak for 2 seconds...")
            recording = sd.rec(int(2.0 * 16000), samplerate=16000, channels=1, dtype="float32")
            sd.wait()
            samples.append(np.asarray(recording).reshape(-1).tolist())
        if verifier.enroll(samples):
            print(f"Voiceprint enrolled at {verifier.path}")
        else:
            print("Voiceprint enrollment failed: speaker model unavailable.")
    except Exception as exc:
        print(f"Voiceprint enrollment failed: {exc}")


def _cmd_init(args: list, headless: bool = False) -> None:
    """Detect hardware and generate a validated nexus.toml config."""
    import argparse as _argparse
    from pathlib import Path as _Path
    from nexus_config.hardware import detect_hardware, recommend_profile, write_initial_config

    p = _argparse.ArgumentParser(prog="nexus init", add_help=False)
    p.add_argument("--output", default=None)
    p.add_argument("--force", action="store_true")
    p.add_argument("--engine", default=None)
    parsed, _ = p.parse_known_args(args)

    out_path = _Path(parsed.output) if parsed.output else None
    try:
        written = write_initial_config(
            out_path,
            force=parsed.force,
            engine_override=parsed.engine,
        )
    except FileExistsError as exc:
        print(f"Error: {exc}")
        sys.exit(1)

    rec = recommend_profile(detect_hardware())
    print(f"Wrote {written} (profile={rec.tier}, engine={parsed.engine or rec.engine}, fast={rec.fast_model})")


def _cmd_serve(args: list, headless: bool = False) -> None:
    """Start local overlay WebSocket server on 127.0.0.1."""
    import argparse as _argparse
    import time as _time
    from nexus_overlay.websocket_server import OverlayWebSocketServer
    from nexus_config.runtime_spec import load_runtime_spec

    spec = load_runtime_spec()
    p = _argparse.ArgumentParser(prog="nexus serve", add_help=False)
    p.add_argument("--host", default=spec.tools_and_memory.ui.serve_host)
    p.add_argument("--port", type=int, default=spec.tools_and_memory.ui.serve_port)
    parsed, _ = p.parse_known_args(args)
    server = OverlayWebSocketServer(host=parsed.host, port=parsed.port)
    if not server.start():
        print(f"Failed to start overlay server on {parsed.host}:{parsed.port}")
        sys.exit(1)
    print(f"NEXUS overlay WebSocket server listening on ws://{parsed.host}:{parsed.port}/nexus/overlay")
    try:
        while server.is_running:
            _time.sleep(0.5)
    except KeyboardInterrupt:
        server.stop()


def _cmd_run(args: list, headless: bool = False) -> None:
    """Start the NEXUS AI agent."""
    from main import main as boot_main
    sys.argv = ["nexus", "--ui-mode", "headless" if headless else "web"] + list(args)
    boot_main()


def _cmd_health(args: list, headless: bool = False) -> None:
    """Run system health check."""
    from nexus_config.health_check import run_health_check, print_health_report
    result = run_health_check()
    print_health_report(result)
    sys.exit(0 if result.ok else 1)


def _cmd_install(args: list, headless: bool = False) -> None:
    """Plugin installer removed (skills/MCP are configured via nexus.toml)."""
    print("Plugin installer has been removed; configure skills and MCP servers in nexus.toml.")
    sys.exit(0)


def _cmd_workflow(args: list, headless: bool = False) -> None:
    """Manage workflow macros."""
    if not args or args[0] == "list":
        from nexus_config.settings import APP_ROOT
        wf_dir = APP_ROOT / "workflows"
        if wf_dir.exists():
            workflows = list(wf_dir.glob("*.nexflow.json"))
            if workflows:
                print(f"Compiled workflows ({len(workflows)}):")
                for wf in workflows:
                    print(f"  - {wf.stem}")
            else:
                print("No compiled workflows found.")
        else:
            print("No workflows directory found.")
    else:
        print("Usage: nexus workflow [list]")


def _cmd_memory(args: list, headless: bool = False) -> None:
    """Query agent memory."""
    query = " ".join(args) if args else "latest tasks"
    try:
        from nexus_memory.vector_store import get_vector_store
        store = get_vector_store()
        results = store.search_memory("memories", query, limit=5)
        if results:
            print(f"Memory results for: {query}")
            for i, r in enumerate(results[:5]):
                print(f"  {i+1}. {str(r)[:100]}...")
        else:
            print("No memory results found.")
    except Exception as e:
        print(f"Memory query failed: {e}")


def _cmd_logs(args: list, headless: bool = False) -> None:
    """View recent audit log entries."""
    n = 10
    if args:
        try:
            n = int(args[0])
        except ValueError:
            pass
    
    try:
        from nexus_config.audit_logger import get_audit_logger
        entries = get_audit_logger().get_recent_entries(n)
        if entries:
            print(f"Recent audit log entries ({len(entries)}):")
            for entry in entries:
                ts = entry.get("timestamp", "")[11:19] if len(entry.get("timestamp", "")) >= 19 else ""
                et = entry.get("event_type", "UNKNOWN")
                fn = entry.get("function_name", "unknown")
                ok = "✓" if entry.get("success", True) else "✗"
                print(f"  [{ts}] {et:20s} {fn:25s} {ok}")
        else:
            print("No audit log entries found.")
    except Exception as e:
        print(f"Failed to read audit log: {e}")


def _cmd_config(args: list, headless: bool = False) -> None:
    """View/edit configuration."""
    sub = args[0] if args else "show"
    
    if sub == "show":
        from nexus_config.settings import get_settings
        settings = get_settings()
        print("NEXUS AI Configuration:")
        print(f"  Version: {settings.app_version}")
        print(f"  Platform: {settings.platform_name}")
        print(f"  Ollama URL: {settings.OLLAMA_BASE_URL}")
        print(f"  Primary Model: {settings.OLLAMA_MODEL}")
        print(f"  Intent Model: {settings.OLLAMA_INTENT_MODEL}")
        print(f"  Theme: {settings.UI_THEME}")
        print(f"  Groq Fallback: {'***set***' if settings.GROQ_API_KEY else 'not set (local only)'}")
    else:
        print("Usage: nexus config [show]")


if __name__ == "__main__":
    cli()