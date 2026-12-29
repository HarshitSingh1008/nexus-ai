"""NEXUS AI v6.1 (Phase 1) — Idle CPU Cleanup, Chrome DevTools MCP & Expanded OS Fast-Paths."""

from __future__ import annotations

from nexus_brain.fast_path_router import parse_fast_path_intent
from nexus_config.runtime_spec import AudioSpec
from nexus_config.settings import Settings
from nexus_tools.mcp_catalog import DEFAULT_MCP_SERVERS
from nexus_tools.mcp_hub import MCPHub


def test_v6_1_keyless_wake_word_default_off_and_opt_in(monkeypatch):
    """Default AudioSpec and Settings disable keyless_wake_word; env opt-in works."""
    assert AudioSpec().keyless_wake_word_enabled is False
    monkeypatch.delenv("ENABLE_KEYLESS_WAKE_WORD", raising=False)
    monkeypatch.delenv("NEXUS_KEYLESS_WAKE_WORD", raising=False)
    assert Settings().ENABLE_KEYLESS_WAKE_WORD is False

    monkeypatch.setenv("NEXUS_KEYLESS_WAKE_WORD", "1")
    from nexus_audio.wake_word import WakeWordDaemon, WakeWordState

    s = Settings()
    s.PORCUPINE_ACCESS_KEY = ""
    s.ENABLE_KEYLESS_WAKE_WORD = False
    daemon = WakeWordDaemon(settings=s)
    assert daemon._keyless_mode is False
    assert daemon._state == WakeWordState.DISABLED


def test_v6_1_chrome_devtools_mcp_catalog_and_90s_idle_timeout(monkeypatch):
    """mcp_catalog includes chrome-devtools with --autoConnect privacy flags; MCPHub defaults to 90s."""
    spec = DEFAULT_MCP_SERVERS.get("chrome-devtools")
    assert spec is not None
    assert spec["transport"] == "stdio"
    assert "--autoConnect" in spec["args"]
    assert "--no-usage-statistics" in spec["args"]
    assert "--no-performance-crux" in spec["args"]
    assert spec["env"]["CHROME_DEVTOOLS_MCP_NO_UPDATE_CHECKS"] == "1"
    assert "chrome://inspect/#remote-debugging" in spec["description"]

    monkeypatch.delenv("NEXUS_MCP_IDLE_TIMEOUT_S", raising=False)
    hub = MCPHub()
    assert hub.idle_timeout_s == 90.0


def test_v6_1_expanded_fast_path_intents_and_compound_deferral():
    """parse_fast_path_intent routes single-intent window/clipboard/bookmark/file-lookup and defers compounds."""
    assert parse_fast_path_intent("focus notepad")["action"] == "focus_window"
    assert parse_fast_path_intent("switch to chrome")["action"] == "focus_window"
    assert parse_fast_path_intent("snap left")["action"] == "snap_left"
    assert parse_fast_path_intent("snap right")["action"] == "snap_right"
    assert parse_fast_path_intent("maximize window")["action"] == "maximize_window"
    assert parse_fast_path_intent("minimize all")["action"] == "minimize_all"
    assert parse_fast_path_intent("show desktop")["action"] == "minimize_all"

    assert parse_fast_path_intent("read clipboard")["action"] == "read_clipboard"
    assert parse_fast_path_intent("what is on my clipboard")["action"] == "read_clipboard"
    cp = parse_fast_path_intent("copy hello world to clipboard")
    assert cp["action"] == "write_clipboard" and cp["text"] == "hello world"

    gh = parse_fast_path_intent("open github")
    assert gh["action"] == "open_bookmark" and "github.com" in gh["url"]
    assert parse_fast_path_intent("open youtube")["action"] == "open_bookmark"
    assert parse_fast_path_intent("open gmail")["action"] == "open_bookmark"

    ff = parse_fast_path_intent("find file quarterly_report")
    assert ff["action"] == "find_file" and ff["query"] == "quarterly_report"

    # Compound / ambiguous must defer to LLM
    assert parse_fast_path_intent("open github and check my PRs") is None
    assert parse_fast_path_intent("find file report then email it") is None
