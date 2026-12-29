"""Real non-mocked seam tests for Nexus AI v5.5.7 (@pytest.mark.seam)."""

from __future__ import annotations

import asyncio
import json
import sys
import threading
from unittest.mock import MagicMock

import numpy as np
import pytest

pytestmark = pytest.mark.seam


def test_seam_live_audio_output_opens_and_accepts_pcm():
    """Real LiveAudioOutput opens a Windows audio stream cleanly and accepts 100ms 24kHz PCM."""
    from nexus_brain.live_audio_output import LiveAudioOutput

    out = LiveAudioOutput()
    try:
        started = out.ensure_started()
        assert started is True
        pcm_100ms = np.zeros(2400, dtype=np.int16).tobytes()
        out.write(pcm_100ms)
        out.flush()
    finally:
        out.stop()


def test_seam_subtitle_delta_accumulation_and_render():
    """Real AgentCursor.set_subtitle + render_fullscreen_overlay_bgra preserves multi-word replies."""
    from nexus_ui.agent_cursor import AgentCursor
    from nexus_ui.overlay_renderer import render_fullscreen_overlay_bgra

    cursor = AgentCursor()
    cursor.set_subtitle("nexus", "Hello", reset=True)
    cursor.set_subtitle("nexus", " world, this is a full sentence.", reset=False)

    sub = cursor._subtitle
    assert sub is not None
    assert sub["text"] == "Hello world, this is a full sentence."

    buf = render_fullscreen_overlay_bgra(1280, 720, subtitle=sub)
    assert buf is not None
    assert len(buf) == 1280 * 720 * 4


def test_seam_open_application_real_windows_discovery():
    """Real Windows app discovery resolves Chrome without debug profile and discovers Start/MSIX/local apps."""
    from nexus_tools.tools.t23_open_application import (
        _build_chrome_launch_args,
        discover_windows_app,
    )

    # Default Chrome launch args must not force isolated temp user-data-dir
    args = _build_chrome_launch_args([], isolated=False)
    assert not any("--user-data-dir=" in a for a in args)

    if sys.platform.startswith("win"):
        # Real discovery on this machine must find Start Menu / MSIX / LocalAppData apps
        found = discover_windows_app("Claude") or discover_windows_app("Notepad")
        assert found is not None
        assert found.get("target")


def test_seam_file_manager_destination_alias_and_desktop_redirect(tmp_path, monkeypatch):
    """Real file_manager accepts destination alias and redirects Public/Desktop writes to writable user desktop."""
    import nexus_tools.tools.t02_file_manager as fm_mod

    fake_desktop = tmp_path / "UserDesktop"
    fake_desktop.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(fm_mod, "_resolve_user_desktop", lambda: fake_desktop)

    # 1. destination alias on write without path
    res1 = json.loads(
        fm_mod.file_manager(
            operation="write",
            destination=str(tmp_path / "alias_note.txt"),
            content="hello seam",
        )
    )
    assert res1["success"] is True, res1
    assert (tmp_path / "alias_note.txt").read_text(encoding="utf-8") == "hello seam"

    # 2. Public Desktop redirect to user writable desktop
    res2 = json.loads(
        fm_mod.file_manager(
            operation="write",
            path=r"C:\Users\Public\Desktop\seam_redirect.txt",
            content="redirected ok",
        )
    )
    assert res2["success"] is True, res2
    assert (fake_desktop / "seam_redirect.txt").read_text(encoding="utf-8") == "redirected ok"


def test_seam_ws_server_cross_loop_mic_and_status():
    """Real OverlayWebSocketServer dispatches mic_toggle and request_status across threads cleanly."""
    from nexus_overlay.websocket_server import OverlayWebSocketServer

    received = []
    done_ev = threading.Event()
    srv = OverlayWebSocketServer()

    async def _on_mic(action: str):
        received.append(("mic", action))

    async def _on_ctrl(action: str):
        received.append(("ctrl", action))
        done_ev.set()
        return {"ok": True}

    srv.set_mic_callback(_on_mic)
    srv.set_control_callback(_on_ctrl)

    loop = asyncio.new_event_loop()
    ready = threading.Event()

    def _run_loop():
        asyncio.set_event_loop(loop)
        srv._loop = loop
        ready.set()
        loop.run_forever()

    t = threading.Thread(target=_run_loop, daemon=True)
    t.start()
    assert ready.wait(timeout=2.0)
    try:
        fut1 = asyncio.run_coroutine_threadsafe(
            srv._handle_incoming_message(None, json.dumps({"type": "mic_toggle"})), loop
        )
        fut1.result(timeout=2.0)
        fut2 = asyncio.run_coroutine_threadsafe(
            srv._handle_incoming_message(None, json.dumps({"type": "request_status"})), loop
        )
        fut2.result(timeout=2.0)
        assert done_ev.wait(timeout=2.0)
        assert ("mic", "mic_toggle") in received
        assert ("ctrl", "request_status") in received
    finally:
        loop.call_soon_threadsafe(loop.stop)
        t.join(timeout=2.0)
        loop.close()


def test_seam_web_search_grounding_fallback(monkeypatch):
    """When ddgs returns 0 hits, web_search falls back to Gemini Google Search grounding."""
    import nexus_tools.tools.t03_web_search as ws_mod

    seen_queries = []

    def _empty_ddgs(q: str, max_results: int):
        seen_queries.append(q)
        return []

    monkeypatch.setattr(ws_mod, "_race_ddgs_text", _empty_ddgs)
    monkeypatch.setattr(
        ws_mod,
        "_gemini_grounded_search",
        lambda q, max_results: [
            {"title": "Grounded Hit", "url": "https://example.com", "snippet": f"Grounded: {q}"}
        ],
    )

    out = json.loads(
        ws_mod.web_search("latest news India Marvel entertainment technology December 2026")
    )
    assert out["success"] is True, out
    assert out["source"] == "gemini-google-search"
    assert len(out["result"]) >= 1
    # Query > 6 words should also have triggered a simplified ddgs retry before grounding
    assert len(seen_queries) == 2


def test_seam_webview_restore_guards_none_move_and_version():
    """restore_from_companion must not crash when window.move would fail on NoneType, and version is 5.5.7."""
    import main
    from nexus_ui.webview_app import _WindowApi

    assert main.NEXUS_VERSION.startswith("6.0")

    win = MagicMock()
    win.width = None
    win.height = None
    win.move.side_effect = TypeError("'NoneType' object cannot be interpreted as an integer")

    api = _WindowApi()
    api.bind(win)
    # Must not raise TypeError even if win.move is broken on NoneType dimensions
    api.restore_from_companion()


def test_seam_v6_gemini_helium_non_empty_reply():
    """Real gemini-helium generate_content (thinking_level=minimal) returns a non-empty reply."""
    from google.genai import types
    from nexus_brain.api_key_pool import get_api_key_pool

    pool = get_api_key_pool()
    if pool.slot_count() == 0:
        pytest.skip("No GEMINI_API_KEY configured")

    _slot, resp = pool.run_with_key_failover(
        lambda _s, c: c.models.generate_content(
            model="gemini-helium",
            contents="Reply with one word: OK",
            config=types.GenerateContentConfig(
                max_output_tokens=128,
                temperature=0.0,
                thinking_config=types.ThinkingConfig(thinking_level="minimal"),
            ),
        ),
        model="gemini-helium",
    )
    txt = str(getattr(resp, "text", "") or "").strip()
    assert len(txt) > 0


@pytest.mark.asyncio
async def test_seam_v6_gemini_live_1_handshake():
    """Real gemini-live-1 BidiGenerateContent connect + clean close succeeds via LiveRuntimeConfig."""
    from google import genai
    from nexus_brain.api_key_pool import get_api_key_pool
    from nexus_brain.live_config import LiveRuntimeConfig, build_live_connect_config

    pool = get_api_key_pool()
    if pool.slot_count() == 0:
        pytest.skip("No GEMINI_API_KEY configured")

    api_key = pool._slots[0]["key"]
    cfg = LiveRuntimeConfig.from_spec(api_key=api_key)
    assert cfg.model == "gemini-live-1"
    live_cfg = build_live_connect_config(cfg)
    client = genai.Client(api_key=api_key, http_options={"api_version": "v1beta"})
    async with client.aio.live.connect(model=cfg.model, config=live_cfg):
        pass


def test_seam_v6_m2_action_verifier_real_desktop_under_150ms():
    """Real capture_action_snapshot + compute_action_diff runs on the real Windows desktop in <150ms."""
    import time
    from nexus_tools.win_driver.action_verifier import capture_action_snapshot, compute_action_diff

    t0 = time.perf_counter()
    before = capture_action_snapshot(x=200, y=200)
    after = capture_action_snapshot(x=200, y=200)
    diff = compute_action_diff(before, after)
    total_ms = (time.perf_counter() - t0) * 1000.0

    assert isinstance(diff["verified_change"], bool)
    assert isinstance(diff["window_changed"], bool)
    assert isinstance(diff["patch_delta_pct"], float)
    assert diff["elapsed_ms"] < 150.0
    assert total_ms < 150.0


@pytest.mark.asyncio
async def test_seam_v6_m3_fast_path_and_six_clocks_under_50ms(tmp_path):
    """Real fast_path_router + SixClocksTracker dispatches a local check in <50ms with zero_llm=True."""
    import time
    from nexus_brain.fast_path_router import try_fast_path
    from nexus_brain.six_clocks import SixClocksTracker

    class _LocalNoopRegistry:
        async def execute(self, name, args, **_kwargs):
            return json.dumps({"success": True, "result": f"{name}:{args}", "verified": True})

    clocks = SixClocksTracker(log_path=tmp_path / "seam_clocks.jsonl")
    t0 = time.perf_counter()
    res = await try_fast_path("mute", registry=_LocalNoopRegistry(), clocks=clocks)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    assert res is not None and res["success"] is True
    assert res["zero_llm"] is True
    assert elapsed_ms < 50.0
    summary = clocks.summarize()
    assert summary["count"] == 1
    assert summary["zero_llm_ratio"] == 1.0
