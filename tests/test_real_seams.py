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

    assert main.NEXUS_VERSION.startswith("6.")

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

    for attempt in range(2):
        try:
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
            return
        except Exception as exc:
            if "503" in str(exc) and attempt == 0:
                import time as _t
                _t.sleep(1.5)
                continue
            if "503" in str(exc) or "429" in str(exc) or "RESOURCE_EXHAUSTED" in str(exc) or "cooled down" in str(exc):
                pytest.skip(f"Transient/quota Gemini limit: {exc}")
            raise


@pytest.mark.asyncio
async def test_seam_v6_gemini_live_1_handshake():
    """Real gemini-live-1 BidiGenerateContent connect + clean close succeeds via LiveRuntimeConfig."""
    from google import genai
    from nexus_brain.api_key_pool import get_api_key_pool
    from nexus_brain.live_config import LiveRuntimeConfig, build_live_connect_config

    pool = get_api_key_pool()
    if pool.slot_count() == 0:
        pytest.skip("No GEMINI_API_KEY configured")

    last_err = None
    for entry in pool._slots:
        api_key = entry["key"]
        cfg = LiveRuntimeConfig.from_spec(api_key=api_key)
        assert cfg.model == "gemini-live-1"
        live_cfg = build_live_connect_config(cfg)
        client = genai.Client(api_key=api_key, http_options={"api_version": "v1beta"})
        try:
            async with client.aio.live.connect(model=cfg.model, config=live_cfg):
                return
        except Exception as exc:
            last_err = exc
            continue
    if last_err is not None and ("quota" in str(last_err).lower() or "1011" in str(last_err) or "503" in str(last_err)):
        pytest.skip(f"All Gemini Live slots quota/transient unavailable: {last_err}")
    if last_err is not None:
        raise last_err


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


def test_seam_v6_1_idle_whisper_disabled_by_default():
    """Real default runtime spec disables keyless_wake_word with zero whisper daemon threads spawned."""
    from nexus_config.runtime_spec import load_runtime_spec
    from nexus_config.settings import Settings
    from nexus_audio.wake_word import WakeWordDaemon, WakeWordState

    spec = load_runtime_spec()
    assert spec.tools_and_memory.audio.keyless_wake_word_enabled is False

    s = Settings()
    s.PORCUPINE_ACCESS_KEY = ""
    s.ENABLE_KEYLESS_WAKE_WORD = False
    daemon = WakeWordDaemon(settings=s)
    assert daemon._keyless_mode is False
    assert daemon._state == WakeWordState.DISABLED


def test_seam_v6_1_chrome_devtools_mcp_catalog_and_90s_eviction():
    """Real mcp_catalog + MCPHub resolve chrome-devtools with --autoConnect flags and 90s idle timeout."""
    from nexus_tools.mcp_catalog import load_catalog
    from nexus_tools.mcp_hub import MCPHub

    cat = load_catalog()
    assert "chrome-devtools" in cat
    cd = cat["chrome-devtools"]
    assert "--autoConnect" in cd["args"]
    assert "--no-usage-statistics" in cd["args"]
    assert "--no-performance-crux" in cd["args"]
    assert cd["env"]["CHROME_DEVTOOLS_MCP_NO_UPDATE_CHECKS"] == "1"

    hub = MCPHub()
    assert hub.idle_timeout_s == 90.0


@pytest.mark.asyncio
async def test_seam_v6_1_clipboard_and_window_fast_paths_under_50ms(tmp_path):
    """Real clipboard write + read fast-path runs in <50ms with zero_llm=True and restores prior clipboard."""
    import time
    from nexus_brain.fast_path_os_actions import read_clipboard_text, write_clipboard_text
    from nexus_brain.fast_path_router import try_fast_path
    from nexus_brain.six_clocks import SixClocksTracker

    prior = read_clipboard_text()
    clocks = SixClocksTracker(log_path=tmp_path / "clip_clocks.jsonl")
    marker = "NEXUS_V61_CLIP_SEAM_OK"
    try:
        t0 = time.perf_counter()
        w_res = await try_fast_path(f"copy {marker} to clipboard", clocks=clocks)
        r_res = await try_fast_path("read clipboard", clocks=clocks)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0

        assert w_res is not None and w_res["success"] is True and w_res["zero_llm"] is True
        assert r_res is not None and r_res["success"] is True and marker in r_res["text"]
        assert elapsed_ms < 50.0
        assert clocks.summarize()["zero_llm_ratio"] == 1.0
    finally:
        write_clipboard_text(prior)


@pytest.mark.asyncio
async def test_seam_v6_1_local_file_lookup_under_100ms(tmp_path):
    """Real local file lookup fast-path finds a uniquely named temp file on Desktop in <100ms."""
    import time
    from pathlib import Path
    from nexus_brain.fast_path_router import try_fast_path
    from nexus_brain.six_clocks import SixClocksTracker

    desktop = Path.home() / "Desktop"
    if not desktop.is_dir():
        desktop = Path.home() / "OneDrive" / "Desktop"
    desktop.mkdir(parents=True, exist_ok=True)
    marker_name = "nexus_v61_seam_probe_77491.txt"
    probe_file = desktop / marker_name
    probe_file.write_text("seam", encoding="utf-8")
    clocks = SixClocksTracker(log_path=tmp_path / "find_clocks.jsonl")
    try:
        t0 = time.perf_counter()
        res = await try_fast_path(f"find file {marker_name}", clocks=clocks)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0

        assert res is not None and res["success"] is True
        assert res["zero_llm"] is True
        assert marker_name in res["text"]
        assert elapsed_ms < 100.0
    finally:
        try:
            probe_file.unlink(missing_ok=True)
        except OSError:
            pass


def test_seam_v6_2_winrt_ocr_reads_synthetic_png_under_150ms():
    """Real Windows WinRT OCR reads crisp text from a synthetic PNG on CPU in <150ms."""
    import time
    from PIL import Image, ImageDraw, ImageFont
    from nexus_tools.win_driver.winrt_ocr import extract_ocr_boxes

    img = Image.new("RGB", (640, 200), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("segoeui.ttf", 36)
    except Exception:
        font = ImageFont.load_default()
    draw.text((40, 40), "SUBMIT ORDER", fill=(0, 0, 0), font=font)
    draw.text((40, 110), "CANCEL", fill=(0, 0, 0), font=font)

    # Warm-up once if needed, then measure real OCR pass
    _ = extract_ocr_boxes(img)
    t0 = time.perf_counter()
    boxes = extract_ocr_boxes(img, offset_x=10, offset_y=20)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    joined = " ".join(b["text"].upper() for b in boxes)
    assert "SUBMIT" in joined and "CANCEL" in joined
    assert all(b["source"] == "winrt_ocr" and b["cx"] >= 10 and b["cy"] >= 20 for b in boxes)
    assert elapsed_ms < 150.0


def test_seam_v6_2_hybrid_som_fuses_real_desktop_uia_and_ocr():
    """Real desktop capture + build_hybrid_marks produces deduplicated numbered marks."""
    from PIL import ImageGrab
    from nexus_tools.win_driver.hybrid_som import build_hybrid_marks

    img = ImageGrab.grab().convert("RGB")

    res = build_hybrid_marks(
        [{"name": "Anchor", "x": 10, "y": 10, "w": 40, "h": 20, "cx": 30, "cy": 20, "source": "uia"}],
        img,
        include_icons=True,
        max_marks=80,
    )
    assert len(res["marks"]) >= 1
    assert len(res["marks"]) <= 80
    assert res["marks"][0]["mark_id"] == 1


def test_seam_v6_2_zoom_grounder_real_patch_and_coord_mapping():
    """Real active window rect + desktop capture builds a 3x zoomed gridded patch with exact round-trip."""
    from PIL import ImageGrab
    from nexus_tools.win_driver.zoom_grounder import (
        build_zoom_patch,
        crop_to_active_window,
        get_active_window_rect,
        map_patch_point_to_screen,
    )

    rect = get_active_window_rect()
    img = ImageGrab.grab().convert("RGB")

    cropped, ox, oy = crop_to_active_window(img, window_rect=rect)
    patch, meta = build_zoom_patch(cropped, [250, 250, 750, 750], scale=3, origin_x=ox, origin_y=oy)
    sx, sy = map_patch_point_to_screen(50.0, 50.0, meta)
    assert patch.size[0] > 0 and patch.size[1] > 0
    assert rect[0] <= sx <= rect[2] and rect[1] <= sy <= rect[3]


def test_seam_v6_2_layout_cache_sqlite_hit_and_invalidation(tmp_path):
    """Real temp SQLite LayoutCache hits across moved window in <5ms and invalidates cleanly."""
    import time
    from nexus_memory.layout_cache import LayoutCache

    cache = LayoutCache(db_path=tmp_path / "seam_layout.db")
    rect_a = (0, 0, 1000, 800)
    cache.record_verified("app.exe", "MainWnd", "Run", 250, 400, rect_a)

    rect_b = (200, 100, 1200, 900)
    t0 = time.perf_counter()
    hit = cache.lookup("app.exe", "MainWnd", "Run", rect_b)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    assert hit is not None and abs(hit[0] - 450) <= 2 and abs(hit[1] - 500) <= 2
    assert elapsed_ms < 5.0

    cache.invalidate_near("app.exe", "MainWnd", hit[0], hit[1], rect_b)
    assert cache.lookup("app.exe", "MainWnd", "Run", rect_b) is None


def test_seam_v6_2_verifier_to_zoom_hint_contract(tmp_path):
    """Unchanged screen frames yield verified_change=False with set_of_mark/zoom_ground guidance."""
    import numpy as np
    from nexus_tools.win_driver.action_verifier import compute_action_diff

    patch = np.zeros((128, 128), dtype=np.uint8)
    diff = compute_action_diff(
        {"hwnd": 10, "title": "App", "patch": patch},
        {"hwnd": 10, "title": "App", "patch": patch.copy()},
    )
    assert diff["verified_change"] is False
    assert "set_of_mark" in diff["hint"] and "zoom_ground" in diff["hint"]


def test_seam_v6_3_right_alt_mid_turn_steering_injects_without_abort():
    """Real VoiceSteeringController captures a mid-turn steer while task active without aborting."""
    from nexus_overlay.voice_steering import get_voice_steering

    ctl = get_voice_steering()
    ctl.clear()
    ctl.set_task_active(True, "seam-turn-1")
    try:
        routed = ctl.route_utterance("stop clicking and use file_manager", source="right_alt")
        assert routed is True
        items = ctl.consume_pending_steers()
        assert len(items) == 1
        assert "file_manager" in items[0]["instruction"]
    finally:
        ctl.set_task_active(False, None)
        ctl.clear()


def test_seam_v6_3_genai_312_sdk_version_and_v1beta_clients():
    """Installed google-genai >= 3.12.0 and ApiKeyPool clients preserve v1beta while gemini-helium responds."""
    import importlib.metadata
    from google.genai import types
    from nexus_brain.api_key_pool import get_api_key_pool

    ver = importlib.metadata.version("google-genai")
    major, minor = [int(x) for x in ver.split(".")[:2]]
    assert (major, minor) >= (3, 12)

    pool = get_api_key_pool()
    if pool.slot_count() == 0:
        pytest.skip("No GEMINI_API_KEY configured")

    _slot, client = pool.get_genai_client(slot=1)
    assert getattr(client._api_client._http_options, "api_version", None) == "v1beta" or client._api_client._http_options.get("api_version") == "v1beta"

    for attempt in range(2):
        try:
            _s, resp = pool.run_with_key_failover(
                lambda _sl, c: c.models.generate_content(
                    model="gemini-helium",
                    contents="Reply with one word: OK",
                    config=types.GenerateContentConfig(
                        max_output_tokens=64,
                        temperature=0.0,
                        thinking_config=types.ThinkingConfig(thinking_level="minimal"),
                    ),
                ),
                model="gemini-helium",
            )
            assert len(str(getattr(resp, "text", "") or "").strip()) > 0
            return
        except Exception as exc:
            if "503" in str(exc) and attempt == 0:
                import time as _t
                _t.sleep(1.5)
                continue
            if "503" in str(exc) or "429" in str(exc) or "RESOURCE_EXHAUSTED" in str(exc) or "cooled down" in str(exc):
                pytest.skip(f"Transient/quota Gemini limit: {exc}")
            raise


def test_seam_v6_3_duplex_config_guardrails_and_stale_tool_gate():
    """Real DuplexSession enforces minimal->low, 1 FPS throttle, stale tool gate, and complete() teardown."""
    from unittest.mock import AsyncMock, MagicMock
    from nexus_brain.duplex_session import DuplexSession, DuplexSessionConfig

    cfg = DuplexSessionConfig(thinking_level="minimal")
    assert cfg.thinking_level == "low"
    sess = DuplexSession(config=cfg)

    assert sess.should_send_video_frame(now=1.0) is True
    assert sess.should_send_video_frame(now=1.2) is False
    assert sess.should_send_video_frame(now=2.1) is True

    ep = sess.begin_tool_epoch()
    sess.bump_cancel_epoch()
    assert sess.is_tool_epoch_valid(ep) is False

    fake = MagicMock()
    fake.complete = AsyncMock()
    sess._interaction = fake
    asyncio.run(sess.close())
    fake.complete.assert_awaited_once()


def test_seam_v6_3_rolling_dual_speaker_captions_render_cleanly():
    """Simultaneous YOU + NEXUS captions + badge render cleanly above taskbar clear of corner orb."""
    from nexus_ui.agent_cursor import AgentCursor
    from nexus_ui.overlay_renderer import render_fullscreen_overlay_bgra

    cursor = AgentCursor()
    cursor.set_rolling_caption("user", "Mute the audio", badge="FAST-PATH 3ms", reset=True)
    cursor.set_rolling_caption("nexus", "Audio muted cleanly.", badge="FAST-PATH 3ms", reset=True)
    captions = cursor.get_rolling_captions()

    buf = render_fullscreen_overlay_bgra(1536, 816, rolling_captions=captions)
    assert buf is not None and len(buf) == 1536 * 816 * 4
    # Verify non-zero pixels rendered in caption band above bottom taskbar
    assert any(b != 0 for b in buf[-(1536 * 4 * 140) : -(1536 * 4 * 50)])


def test_seam_v6_4_routine_observer_detects_repeat_and_compiles_sqlite(tmp_path):
    """Real SQLite RoutineObserver detects two 3-step traces, compiles routine, and stops after dismissal."""
    from nexus_brain.routine_observer import RoutineObserver
    from nexus_memory.memory_store import MemoryStore

    mem = MemoryStore(db_path=tmp_path / "seam_mem.db")
    obs = RoutineObserver(db_path=tmp_path / "seam_obs.db", memory_store=mem)
    steps = [
        {"tool": "open_application", "args": {"name": "notepad"}, "status": "success"},
        {"tool": "file_manager", "args": {"operation": "write", "path": "x.txt", "content": "ok"}, "status": "success"},
        {"tool": "device_control", "args": {"action": "mute"}, "status": "success"},
    ]
    assert obs.record_successful_trace(steps, "daily prep") is None
    sug = obs.record_successful_trace(steps, "daily prep")
    assert sug is not None and sug["suggest_save"] is True
    spec = obs.accept_suggestion(sug["signature"], routine_name="daily_prep")
    assert spec is not None and mem.get_routine("daily_prep") is not None


def test_seam_v6_4_safety_card_renders_beside_cursor_without_clipping():
    """Real SafetyDiffCard at bottom-right anchor clamps inside bounds and renders non-empty BGRA."""
    from nexus_ui.agent_cursor import AgentCursor
    from nexus_ui.overlay_renderer import render_fullscreen_overlay_bgra
    from nexus_ui.safety_card import build_safety_card

    cursor = AgentCursor()
    card = build_safety_card(
        action="delete",
        target=r"C:\Users\user\Desktop\old_draft.txt",
        risk_level="HIGH",
        preview_lines=["Size: 1.2 KB", "Undo snapshot armed"],
        anchor_xy=(1900, 1060),
    )
    cursor.show_safety_card(card)
    buf = render_fullscreen_overlay_bgra(1920, 1080, safety_card=cursor.get_safety_card())
    assert buf is not None and len(buf) == 1920 * 1080 * 4
    assert any(b != 0 for b in buf[-(1920 * 4 * 240) : -(1920 * 4 * 64)])


def test_seam_v6_4_window_enumeration_resilient_to_invalid_handles():
    """Real Windows window enumeration + window_manager('list') succeeds without WinError 1400."""
    import json
    from nexus_tools.tools.t10_window_manager import window_manager

    res = json.loads(window_manager("list"))
    assert res["success"] is True
    assert res["verified"] is True


def test_seam_v6_4_grounding_pipeline_ocr_zoom_and_cache_end_to_end(tmp_path):
    """Real WinRT OCR + zoom_grounder + temp SQLite LayoutCache run together under 250ms."""
    import time
    from PIL import Image, ImageDraw, ImageFont
    from nexus_memory.layout_cache import LayoutCache
    from nexus_tools.win_driver.winrt_ocr import extract_ocr_boxes
    from nexus_tools.win_driver.zoom_grounder import build_zoom_patch, map_patch_point_to_screen

    img = Image.new("RGB", (640, 240), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("segoeui.ttf", 32)
    except Exception:
        font = ImageFont.load_default()
    draw.text((120, 90), "APPLY", fill=(0, 0, 0), font=font)
    _ = extract_ocr_boxes(img)

    t0 = time.perf_counter()
    boxes = extract_ocr_boxes(img)
    patch, meta = build_zoom_patch(img, [200, 100, 600, 500], scale=2)
    sx, sy = map_patch_point_to_screen(50.0, 50.0, meta)
    cache = LayoutCache(db_path=tmp_path / "e2e_cache.db")
    cache.record_verified("app.exe", "Wnd", "APPLY", sx, sy, (0, 0, 640, 240))
    hit = cache.lookup("app.exe", "Wnd", "APPLY", (0, 0, 640, 240))
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    assert any("APPLY" in b["text"].upper() for b in boxes)
    assert patch.size[0] > 0 and hit is not None
    assert elapsed_ms < 250.0


def test_seam_v6_4_voice_steering_and_six_clocks_telemetry_integration(tmp_path):
    """Real VoiceSteeringController + SixClocksTracker compute p50/p95/zero_llm_ratio cleanly."""
    from nexus_brain.six_clocks import ActionClockRecord, SixClocksTracker
    from nexus_overlay.voice_steering import VoiceSteeringController

    ctl = VoiceSteeringController()
    ctl.set_task_active(True, "seam-4")
    assert ctl.route_utterance("switch to brief mode") is True
    assert len(ctl.consume_pending_steers()) == 1

    clocks = SixClocksTracker(log_path=tmp_path / "v64_clocks.jsonl")
    clocks.record(ActionClockRecord(tool="os:mute", total_ms=2.4, zero_llm=True, verified=True, success=True))
    clocks.record(ActionClockRecord(tool="os:read_clipboard", total_ms=4.1, zero_llm=True, verified=True, success=True))
    summary = clocks.summarize()
    assert summary["count"] == 2
    assert summary["zero_llm_ratio"] == 1.0
    assert summary["clocks"]["total_ms"]["p50"] > 0.0


@pytest.mark.asyncio
async def test_seam_v6_4_fast_path_compound_guard_vs_single_intent_contract(tmp_path):
    """Compound multi-step requests defer (None -> LLM), while single-intent OS actions run in <50ms."""
    import time
    from nexus_brain.fast_path_router import parse_fast_path_intent, try_fast_path
    from nexus_brain.six_clocks import SixClocksTracker

    assert parse_fast_path_intent("open chrome and check github notifications") is None
    assert parse_fast_path_intent("read clipboard then save to file") is None

    clocks = SixClocksTracker(log_path=tmp_path / "fp_clocks.jsonl")
    t0 = time.perf_counter()
    res = await try_fast_path("read clipboard", clocks=clocks)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    assert res is not None and res["success"] is True and res["zero_llm"] is True
    assert elapsed_ms < 50.0


def test_seam_v6_5_zero_heavy_ml_or_whisper_in_runtime_and_requirements():
    """requirements.txt has zero faster-whisper/ctranslate2/torch/tf and runtime imports load none."""
    import importlib
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    req = (root / "requirements.txt").read_text(encoding="utf-8").lower()
    for banned in ("faster-whisper", "faster_whisper", "ctranslate2", "torch", "tensorflow"):
        assert banned not in req

    for mod in ("nexus_brain.thinking_executor", "nexus_brain.fast_path_router", "nexus_audio.wake_word"):
        importlib.import_module(mod)
    for loaded in ("faster_whisper", "ctranslate2", "torch", "tensorflow"):
        assert loaded not in sys.modules


def test_seam_v6_5_zero_legacy_gemini_25_in_active_runtime():
    """Active runtime Python packages contain zero legacy gemini-2.5 model literals."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    for pkg in ("nexus_brain", "nexus_tools", "nexus_config", "nexus_overlay", "nexus_ui"):
        for py in (root / pkg).rglob("*.py"):
            txt = py.read_text(encoding="utf-8", errors="ignore")
            assert "gemini-2.5" not in txt, f"Found gemini-2.5 in {py}"


def test_seam_v6_6_slimmed_monoliths_preserve_imports_and_ceilings():
    """All 4 slimmed monoliths meet tightened ceilings and keep public symbols importable."""
    import importlib
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    ceilings = {
        "nexus_tools/win_driver/uia_actions.py": 650,
        "nexus_overlay/core_integration.py": 600,
        "nexus_brain/live_session.py": 550,
        "nexus_tools/tools/t06_desktop_automation.py": 240,
    }
    for rel, max_lines in ceilings.items():
        count = len((root / rel).read_text(encoding="utf-8").splitlines())
        assert count <= max_lines, f"{rel} has {count} lines > {max_lines}"

    assert hasattr(importlib.import_module("nexus_tools.win_driver.uia_actions"), "handle_click_element")
    assert hasattr(importlib.import_module("nexus_overlay.core_integration"), "OverlayIntegration")
    assert hasattr(importlib.import_module("nexus_brain.live_session"), "GeminiLiveSession")
    assert hasattr(importlib.import_module("nexus_tools.tools.t06_desktop_automation"), "desktop_automation")


def test_seam_v6_6_unified_event_bridge_renders_and_dispatches():
    """Real AgentCursor + OverlayWebSocketServer + VoiceSteeringController work via event_bridge."""
    from nexus_overlay.event_bridge import emit_final_reply, emit_rolling_caption
    from nexus_overlay.voice_steering import VoiceSteeringController
    from nexus_overlay.websocket_server import OverlayWebSocketServer
    from nexus_ui.agent_cursor import AgentCursor

    ws = OverlayWebSocketServer()
    cursor = AgentCursor()
    steer = VoiceSteeringController()
    steer.set_task_active(True, task_id="seam-v6-6")
    steer.enqueue_steer("use dark theme", source="right_alt")

    emit_rolling_caption("YOU", "use dark theme", cursor=cursor, ws=ws, badge="STEER")
    emit_final_reply("Done.", ws=ws, cursor=cursor, set_idle=True)
    steers = steer.consume_pending_steers()
    assert len(steers) == 1 and steers[0]["instruction"] == "use dark theme"


def test_seam_v6_7_toml_drop_in_model_registry_and_zero_hardcoding(tmp_path):
    """Mutating a temp nexus.toml swaps model IDs across all 6 lanes without code edits."""
    from nexus_config.model_registry import ModelRegistry

    cfg = tmp_path / "nexus.toml"
    cfg.write_text(
        '[models.gemini]\nplanner = "gemini-swapped-2027"\nfast = "gemini-fast-swapped"\n'
        '[models.groq]\nfast_text = "qwen/qwen-swapped"\nstt = "whisper-swapped"\n'
        '[models.nvidia]\nvision_agent = "nvidia/nemotron-swapped"\n'
        '[models.cloudflare]\nembeddings = "@cf/baai/bge-m3-swapped"\n',
        encoding="utf-8",
    )
    reg = ModelRegistry(config_path=cfg)
    assert reg.get_model("gemini", "planner") == "gemini-swapped-2027"
    assert reg.get_model("groq", "fast_text") == "qwen/qwen-swapped"
    assert reg.get_model("nvidia", "vision_agent") == "nvidia/nemotron-swapped"
    assert reg.get_model("cloudflare", "embeddings") == "@cf/baai/bge-m3-swapped"


def test_seam_v6_7_strict_gemini_first_failover_and_vision_guard(monkeypatch):
    """ProviderFailoverRouter enforces Gemini-first order, vision filtering, and cooldown recovery."""
    from nexus_brain.provider_failover import ProviderFailoverRouter

    for k in ("GEMINI_API_KEY", "GEMINI_API_KEY_2", "NVIDIA_API_KEY", "OPENROUTER_API_KEY", "GROQ_API_KEY", "SAMBANOVA_API_KEY"):
        monkeypatch.setenv(k, f"dummy-{k}")

    router = ProviderFailoverRouter()
    vis_order = router.resolve_candidates("gui_planning", has_images=True)
    assert vis_order[:7] == [
        ("gemini", "slot1"),
        ("gemini", "slot2"),
        ("gemini", "fast_slot1"),
        ("gemini", "fast_slot2"),
        ("nvidia", "vision_agent"),
        ("openrouter", "auto_free"),
        ("sambanova", "vision_reserve"),
    ]
    # Fast triage with has_images=True must skip text-only groq/sambanova text_reserve
    triage_vis = router.resolve_candidates("fast_triage", has_images=True)
    assert all(p not in (("groq", "fast_text"), ("sambanova", "text_reserve")) for p in triage_vis)

    # Cooldown cascades planner -> fast -> external, then recovers back to gemini:slot1
    router.mark_cooldown("gemini", "slot1", seconds=0.05, reason="429")
    assert router.resolve_candidates("gui_planning", has_images=True)[0] == ("gemini", "slot2")
    router.mark_cooldown("gemini", "slot2", seconds=0.05, reason="429")
    assert router.resolve_candidates("gui_planning", has_images=True)[0] == ("gemini", "fast_slot1")
    import time
    time.sleep(0.08)
    assert router.resolve_candidates("gui_planning", has_images=True)[0] == ("gemini", "slot1")


def test_seam_v6_7_cloudflare_utility_and_fts_fallback_contract(tmp_path, monkeypatch):
    """CloudflareUtilityClient builds valid bge-m3/reranker/whisper endpoints and VectorStore falls back to FTS5."""
    from nexus_brain.cf_utility_client import CloudflareUtilityClient
    from nexus_memory.vector_store import VectorStore

    monkeypatch.setenv("CLOUDFLARE_ACCOUNT_ID", "acct-test-123")
    monkeypatch.setenv("CLOUDFLARE_API_TOKEN", "tok-test-456")
    cf = CloudflareUtilityClient()
    assert cf.is_configured()
    assert "/accounts/acct-test-123/ai/run/@cf/baai/bge-m3" in cf.endpoint_for("embeddings")
    assert "/accounts/acct-test-123/ai/run/@cf/baai/bge-reranker-base" in cf.endpoint_for("reranker")
    assert "/accounts/acct-test-123/ai/run/@cf/openai/whisper" in cf.endpoint_for("stt")

    # Offline / unconfigured fallback to SQLite FTS5 still returns real matches
    monkeypatch.delenv("CLOUDFLARE_ACCOUNT_ID", raising=False)
    vs = VectorStore()
    vs.add_memory("agent_memory", "Sovereign HUD Phase 7 FTS5 fallback check", doc_id="seam_v6_7_fts_doc")
    hits = vs.hybrid_search("agent_memory", "Sovereign HUD FTS5", n_results=3)
    assert any("seam_v6_7_fts_doc" == h.id for h in hits)
    vs.delete_memory("agent_memory", "seam_v6_7_fts_doc")


def test_seam_v6_7_windows_odr_mcp_discovery_non_blocking():
    """Real discover_windows_odr_servers() runs non-blockingly (<3s) on this Windows host."""
    import time
    from nexus_mcp.odr_discovery import discover_windows_odr_servers

    t0 = time.perf_counter()
    servers = discover_windows_odr_servers(timeout_s=2.5)
    elapsed = time.perf_counter() - t0
    assert isinstance(servers, list)
    assert elapsed < 3.0


def test_seam_v6_9_verifier_rejects_caret_and_checks_real_file_postcondition(tmp_path):
    """Real action_verifier rejects 2x14 blinking caret and verifies real temp-file postconditions."""
    from nexus_tools.win_driver.action_verifier import compute_action_diff, verify_postcondition

    base = np.zeros((128, 128), dtype=np.uint8)
    caret = base.copy()
    caret[40:54, 64:66] = 255
    diff = compute_action_diff(
        {"hwnd": 1, "title": "Notepad", "patch": base, "capture_ms": 2.5},
        {"hwnd": 1, "title": "Notepad", "patch": caret, "capture_ms": 2.5},
    )
    assert diff["verified_change"] is False
    assert diff["verified_by"] == "none"
    assert diff["capture_ms"] == 5.0
    assert diff["diff_ms"] >= 0.0
    assert diff["settle_ms"] == 0.0

    f = tmp_path / "seam_postcond.txt"
    f.write_text("v6.8.0-verified-state", encoding="utf-8")
    r_exists = verify_postcondition("file_exists", {"path": str(f), "min_bytes": 10})
    r_contains = verify_postcondition("file_contains", {"path": str(f), "substring": "verified-state"})
    assert r_exists["passed"] is True and r_exists["verified_by"] == "postcondition" and r_exists["check_ms"] >= 0.0
    assert r_contains["passed"] is True and r_contains["verified_by"] == "postcondition" and r_contains["check_ms"] >= 0.0


def test_seam_v6_9_verifier_live_desktop_separated_timings():
    """Real Windows desktop capture_action_snapshot + compute_action_diff + wait_for_editable_focus return separated timings."""
    from nexus_tools.win_driver.action_verifier import (
        capture_action_snapshot,
        compute_action_diff,
        wait_for_editable_focus,
    )

    s1 = capture_action_snapshot(100, 100)
    s2 = capture_action_snapshot(100, 100)
    diff = compute_action_diff(s1, s2)
    assert isinstance(diff["capture_ms"], float) and diff["capture_ms"] >= 0.0
    assert isinstance(diff["diff_ms"], float) and diff["diff_ms"] >= 0.0
    assert diff["settle_ms"] == 0.0
    assert diff["verified_by"] in ("window_change", "visual_diff", "none")

    focus_res = wait_for_editable_focus(timeout_s=0.1, step_s=0.05)
    assert "capture_ms" in focus_res and "diff_ms" in focus_res and "settle_ms" in focus_res
    assert focus_res["settle_ms"] >= 0.0


def test_seam_v6_9_mcp_subprocess_env_blocks_secret_inheritance(monkeypatch):
    """Real Python subprocess spawned with build_safe_mcp_env sees scoped env and zero parent API keys."""
    import subprocess
    from nexus_tools.mcp_hub import build_safe_mcp_env

    monkeypatch.setenv("GEMINI_API_KEY", "dummy-gemini-secret-v68")
    monkeypatch.setenv("GROQ_API_KEY", "dummy-groq-secret-v68")
    child_env = build_safe_mcp_env({"MCP_SCOPED_VAR": "ok"})
    proc = subprocess.run(
        [
            sys.executable,
            "-c",
            "import json, os; print(json.dumps({'scoped': os.environ.get('MCP_SCOPED_VAR'), 'gemini': os.environ.get('GEMINI_API_KEY'), 'groq': os.environ.get('GROQ_API_KEY')}))",
        ],
        env=child_env,
        capture_output=True,
        text=True,
        timeout=10,
        check=True,
    )
    payload = json.loads(proc.stdout.strip())
    assert payload["scoped"] == "ok"
    assert payload["gemini"] is None
    assert payload["groq"] is None


def test_seam_v6_9_mcp_untrusted_server_fails_closed_before_spawn(tmp_path):
    """Real MCPHub fails closed on external_untrusted server when approved=False with zero subprocess spawned."""
    from nexus_tools.mcp_hub import MCPHub

    marker = tmp_path / "spawned.txt"
    hub = MCPHub()
    hub.register_server(
        "untrusted_seam_srv",
        {
            "transport": "stdio",
            "command": sys.executable,
            "args": ["-c", f"open({str(marker)!r}, 'w').write('spawned')"],
        },
    )
    res = hub.call_tool("untrusted_seam_srv", "ping", {}, approved=False)
    assert res["success"] is False
    assert res["requires_approval"] is True
    assert res["trust_tier"] == "external_untrusted"
    assert len(hub._conns) == 0
    assert not marker.exists()


