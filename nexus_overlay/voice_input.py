"""NEXUS AI v4.0 — Overlay voice input, hold-to-talk hotkey, and fallback STT."""

from __future__ import annotations

import asyncio
import base64
import json
import logging
import os
import tempfile
import threading
import time

logger = logging.getLogger("nexus.overlay.integration")


class OverlayVoiceMixin:
    """Hold-to-talk, click-to-talk, and browser-mic fallback for OverlayIntegration."""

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

    async def _ensure_live_for_voice(self) -> bool:
        """Transparently reconnect a Live socket dropped by the 120s idle timeout."""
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
        live = getattr(self, "_live_session", None)
        if live is not None and live.connected:
            return False
        return bool(self._tts_engine and self._tts_engine.is_speaking())

    def _dispatch_barge_in(self) -> None:
        live = getattr(self, "_live_session", None)
        if live is not None and live.connected:
            return
        self._on_vad_barge_in()

    def _register_barge_in_handler(self) -> None:
        try:
            from nexus_audio.capture import get_audio_capture

            get_audio_capture().set_barge_in_handler(
                on_barge_in=self._dispatch_barge_in,
                is_speaking_fn=self._barge_in_is_speaking,
            )
        except Exception as exc:
            logger.debug("Unified barge-in registration skipped: %s", exc)

    def _hook_live_barge_in(self) -> None:
        self._register_barge_in_handler()

    def _on_tts_failure(self, message: str) -> None:
        text = f"Voice output unavailable: {message}"
        logger.warning("TTS audio failure reported to HUD: %s", message)
        try:
            self._ws_server.send_message("system", text)
        except Exception as e:
            logger.warning("Could not broadcast TTS warning: %s", e)

    def _on_vad_barge_in(self) -> None:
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
        if pcm_data:
            self._audio_tap.push_tts_data(pcm_data)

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

        self._register_barge_in_handler()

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
            "right_alt": (0xA5, None),
            "alt_gr": (0xA5, None),
            "left_alt": (0xA4, None),
            "right_ctrl": (0xA3, None),
            "left_ctrl": (0xA2, None),
            "ctrl+space": (0x20, 0x11),
            "control+space": (0x20, 0x11),
            "right_shift": (0xA1, None),
        }
        return mapping.get(hk, (0xA5, None))

    @staticmethod
    def _is_vk_down(vk: int) -> bool:
        try:
            import ctypes

            return bool(ctypes.windll.user32.GetAsyncKeyState(int(vk)) & 0x8000)
        except Exception:
            return False

    @staticmethod
    def _is_nexus_window_title(title: str) -> bool:
        return str(title or "").strip().upper().startswith("NEXUS")

    @staticmethod
    def _foreground_window_title() -> str:
        try:
            import ctypes

            user32 = ctypes.windll.user32
            hwnd = user32.GetForegroundWindow()
            if hwnd:
                title = ctypes.create_unicode_buffer(512)
                user32.GetWindowTextW(hwnd, title, len(title))
                return title.value
        except Exception as exc:
            logger.debug("Foreground window title lookup failed: %s", exc)
        return ""

    def _hold_to_talk_loop(self, hotkey: str) -> None:
        """Poll voice and cockpit shortcuts without stealing focused cockpit keys."""
        primary_vk, mod_vk = self._hold_hotkey_vk(hotkey)
        was_down = False
        alt_d_was_down = False
        escape_was_down = False
        time.sleep(0.5)
        while self._hold_running:
            try:
                down = self._is_vk_down(primary_vk) and (self._is_vk_down(mod_vk) if mod_vk else True)
                if down and not was_down:
                    self._run_coro_threadsafe(self._handle_hold_to_talk("down"))
                elif (not down) and was_down:
                    self._run_coro_threadsafe(self._handle_hold_to_talk("up"))
                was_down = down

                alt_d_down = self._is_vk_down(0x12) and self._is_vk_down(0x44)  # Alt+D
                if alt_d_down and not alt_d_was_down:
                    if not self._is_nexus_window_title(self._foreground_window_title()):
                        self._ws_server.send_summon_command()
                alt_d_was_down = alt_d_down

                escape_down = self._is_vk_down(0x1B)
                if escape_down and not escape_was_down:
                    if not self._is_nexus_window_title(self._foreground_window_title()):
                        self._ws_server.send_minimize_command()
                escape_was_down = escape_down
            except Exception as e:
                logger.debug("Hold-to-talk loop error: %s", e)
            time.sleep(0.03)

    async def _handle_hold_to_talk(self, phase: str) -> None:
        """Start/stop hold-to-talk capture (global hotkey)."""
        def _pause_wake_word() -> None:
            if self._wake_word_daemon:
                fn = getattr(self._wake_word_daemon, "pause", None)
                if callable(fn):
                    try:
                        fn()
                    except Exception:
                        pass

        def _resume_wake_word() -> None:
            if self._wake_word_daemon:
                fn = getattr(self._wake_word_daemon, "resume", None)
                if callable(fn):
                    try:
                        fn()
                    except Exception:
                        pass

        if phase == "down":
            self.on_user_turn_start()
        try:
            from nexus_audio.capture import get_audio_capture

            capture = get_audio_capture()
        except Exception as e:
            logger.debug("Hold-to-talk capture unavailable: %s", e)
            capture = None

        live = getattr(self, "_live_session", None)

        if phase == "up":
            try:
                if live is not None and not live.private_mode and self._live_enabled() and live.connected:
                    with self._hold_lock:
                        was_active = self._hold_active
                    if was_active:
                        await self._call_on_live_loop(lambda: live.hold_activity("up"))
                elif capture is not None and capture.is_capturing():
                    try:
                        import winsound

                        winsound.Beep(660, 35)
                    except Exception:
                        pass
                    self.set_state("thinking")
                    self._ws_server.send_message("system", "Transcribing...")
                    capture.stop_capture()
            except Exception as e:
                logger.debug("Hold-to-talk release finalize error: %s", e)
            finally:
                with self._hold_lock:
                    self._hold_active = False
                    self._hold_started_at = 0.0
                _resume_wake_word()
            return

        if capture is None:
            return

        live_active = bool(live is not None and getattr(live, "activity_active", False))
        cap_active = bool(capture.is_capturing())
        with self._hold_lock:
            if self._hold_active:
                started_at = getattr(self, "_hold_started_at", 0.0)
                stale_age = (time.monotonic() - started_at) > 35.0 if started_at else False
                if stale_age or (not live_active and not cap_active):
                    self._hold_active = False
                    self._hold_started_at = 0.0

        if live is not None and not live.private_mode and self._live_enabled():
            use_live = live.connected
            if not use_live:
                use_live = await self._call_on_live_loop(self._ensure_live_for_voice)
            if use_live and live.connected:
                with self._hold_lock:
                    if self._hold_active:
                        return
                    self._hold_active = True
                    self._hold_started_at = time.monotonic()
                _pause_wake_word()
                try:
                    await self._call_on_live_loop(lambda: live.hold_activity("down"))
                except Exception:
                    with self._hold_lock:
                        self._hold_active = False
                        self._hold_started_at = 0.0
                    _resume_wake_word()
                    raise
                return

        with self._hold_lock:
            if self._hold_active or capture.is_capturing() or getattr(self, "_mic_toggling", False):
                return
            self._hold_active = True
            self._hold_started_at = time.monotonic()
        if self._tts_engine and self._tts_engine.is_speaking():
            try:
                await self._tts_engine.stop()
            except Exception:
                pass

        _pause_wake_word()
        if not await asyncio.to_thread(capture.ensure_started):
            _resume_wake_word()
            with self._hold_lock:
                self._hold_active = False
                self._hold_started_at = 0.0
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
                    self._hold_started_at = 0.0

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
                self._hold_started_at = 0.0

    async def _call_on_live_loop(self, coro_factory):
        """Run a GeminiLiveSession coroutine on the loop that owns live._session."""
        live = getattr(self, "_live_session", None)
        live_loop = getattr(live, "_running_loop", None) or getattr(self, "_main_loop", None)
        cur_loop = asyncio.get_running_loop()
        if live_loop is not None and live_loop.is_running() and live_loop is not cur_loop:
            fut = asyncio.run_coroutine_threadsafe(coro_factory(), live_loop)
            return await asyncio.wrap_future(fut)
        return await coro_factory()

    async def _handle_mic_toggle_inner(self, action: str) -> None:
        self.on_user_turn_start()
        live = getattr(self, "_live_session", None)
        if live is not None and not live.private_mode and self._live_enabled():
            if not live.connected and action != "mic_stop":
                await self._call_on_live_loop(self._ensure_live_for_voice)
            if live.connected:
                if action == "mic_stop":
                    await self._call_on_live_loop(lambda: live.hold_activity("up"))
                else:
                    await self._call_on_live_loop(live.toggle_activity)
                self.set_state("listening" if live.activity_active else "thinking")
                return

        if self._tts_engine and self._tts_engine.is_speaking():
            await self._handle_control("stop_speaking")
            if action == "mic_stop":
                return

        try:
            from nexus_audio.capture import get_audio_capture

            capture = get_audio_capture()
        except Exception as e:
            logger.warning("AudioCapture unavailable: %s", e)
            self._ws_server.send_message("system", "Microphone subsystem unavailable.")
            self.set_state("idle")
            return

        def _pause_wake_word() -> None:
            if self._wake_word_daemon:
                fn = getattr(self._wake_word_daemon, "pause", None)
                if callable(fn):
                    try:
                        fn()
                    except Exception:
                        pass

        def _resume_wake_word() -> None:
            if self._wake_word_daemon:
                fn = getattr(self._wake_word_daemon, "resume", None)
                if callable(fn):
                    try:
                        fn()
                    except Exception:
                        pass

        if capture.is_capturing() or action == "mic_stop":
            capture.stop_capture()
            _resume_wake_word()
            self.set_state("idle")
            return

        _pause_wake_word()
        if not await asyncio.to_thread(capture.ensure_started):
            _resume_wake_word()
            reason = getattr(capture, "last_error", None) or "Check audio device permissions."
            self._ws_server.send_message("system", f"Could not open microphone ({reason}); switching to browser mic…")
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
                    self._run_coro_threadsafe(self._process_text_input(cleaned, input_type="voice"))
                elif getattr(capture, "last_error", None):
                    err_reason = str(capture.last_error)
                    self.set_state("error")
                    self._ws_server.send_message("system", f"Microphone error: {err_reason}")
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
            text = await asyncio.to_thread(self._transcribe_uploaded_audio, raw_bytes, audio_fmt)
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

            from nexus_audio.wake_word import is_whisper_hallucination, normalize_wake_transcript
            from nexus_config.settings import get_settings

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
