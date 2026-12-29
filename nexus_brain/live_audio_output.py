"""NEXUS AI v5.5 — Dedicated jitter-free live audio output & smart device router."""

from __future__ import annotations

import json
import logging
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np

logger = logging.getLogger("nexus.live.audio_output")
_OVERLAY_CFG_PATH = Path.home() / ".nexus_ai" / "overlay_config.json"


def _read_saved_device() -> Any:
    try:
        if _OVERLAY_CFG_PATH.is_file():
            return json.loads(_OVERLAY_CFG_PATH.read_text(encoding="utf-8")).get("audio_output_device")
    except Exception:
        pass
    return None


def _save_device_pref(device_id: Any) -> None:
    try:
        data = json.loads(_OVERLAY_CFG_PATH.read_text(encoding="utf-8")) if _OVERLAY_CFG_PATH.is_file() else {}
        data["audio_output_device"] = device_id
        _OVERLAY_CFG_PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")
    except Exception as exc:
        logger.debug("Could not persist audio_output_device: %s", exc)


def list_output_devices() -> List[Dict[str, Any]]:
    """Return available audio output devices with host API and native sample rate."""
    try:
        import sounddevice as sd

        apis = sd.query_hostapis()
        default_out = sd.default.device[1] if isinstance(sd.default.device, (list, tuple)) else None
        out: List[Dict[str, Any]] = []
        for idx, dev in enumerate(sd.query_devices()):
            if int(dev.get("max_output_channels") or 0) <= 0:
                continue
            api_idx = int(dev.get("hostapi", 0))
            api_name = apis[api_idx]["name"] if 0 <= api_idx < len(apis) else "Unknown"
            out.append({
                "index": idx, "name": str(dev.get("name", f"Device {idx}")), "hostapi": str(api_name),
                "channels": int(dev.get("max_output_channels") or 2),
                "default_samplerate": int(float(dev.get("default_samplerate") or 48000)),
                "is_default": idx == default_out,
            })
        return out
    except Exception as exc:
        logger.debug("list_output_devices failed: %s", exc)
        return []


def select_best_output_device(preferred: Any = None) -> Tuple[Optional[int], str, str, int, int]:
    """Select active Windows stereo output device, honoring user preference if valid."""
    devices = list_output_devices()
    if not devices:
        return None, "Default", "Unknown", 48000, 2
    pref = preferred if preferred is not None else _read_saved_device()
    if pref is not None:
        for d in devices:
            if str(d["index"]) == str(pref) or d["name"].lower() == str(pref).lower():
                return d["index"], d["name"], d["hostapi"], d["default_samplerate"], min(2, max(1, d["channels"]))
    def is_bad(d: Dict[str, Any]) -> bool:
        return any(tok in d["name"].lower() for tok in ("hands-free", "hfp", "null", "microsoft sound mapper"))
    def _score(d: Dict[str, Any]) -> Tuple[int, int, int, int]:
        api = d["hostapi"].lower()
        api_rank = 3 if "wasapi" in api else (2 if "directsound" in api else 1)
        good = 0 if is_bad(d) else 1
        return (good, 1 if (good and d["is_default"]) else 0, 1 if d["channels"] >= 2 else 0, api_rank)
    default_dev = next((d for d in devices if d["is_default"] and not is_bad(d) and d["channels"] >= 2), None)
    c = default_dev or max(devices, key=_score)
    return c["index"], c["name"], c["hostapi"], c["default_samplerate"], min(2, max(1, c["channels"]))


def resample_pcm_24k_to_float32(pcm_24k: bytes, target_sr: int, channels: int = 2) -> np.ndarray:
    """Convert 24 kHz int16 mono PCM bytes to native-rate float32 [-1.0, 1.0] frames."""
    if not pcm_24k or len(pcm_24k) < 2:
        return np.zeros((0, max(1, channels)), dtype=np.float32)
    if len(pcm_24k) % 2:
        pcm_24k = pcm_24k[:-1]
    mono = np.frombuffer(pcm_24k, dtype=np.int16).astype(np.float32) / 32768.0
    if target_sr != 24000 and mono.size > 0:
        out_len = max(1, int(round(mono.size * target_sr / 24000.0)))
        mono = np.interp(np.arange(out_len, dtype=np.float64) * (24000.0 / float(target_sr)), np.arange(mono.size, dtype=np.float64), mono.astype(np.float64)).astype(np.float32)
    np.clip(mono, -1.0, 1.0, out=mono)
    return np.column_stack((mono, mono)).astype(np.float32, copy=False) if channels >= 2 else mono.reshape(-1, 1).astype(np.float32, copy=False)


class LiveAudioOutput:
    """Jitter-free ring-buffered OutputStream with 60ms pre-fill and instant barge-in flush."""

    def __init__(self, *, on_played_audio: Optional[Callable[[bytes], None]] = None, on_turn_finished: Optional[Callable[[], None]] = None) -> None:
        self._lock, self._ring, self._stream = threading.Lock(), bytearray(), None
        self._device_index, self._device_name, self._hostapi = None, "Default", "Unknown"
        self.sample_rate, self.channels, self.blocksize = 48000, 2, 0
        self._prefill_bytes = int(48000 * 0.06) * 2 * 4
        self._priming, self._turn_done, self._active_audio, self._generation, self._last_barge_ms, self.muted = True, False, False, 0, 0.0, False
        self._next_start_retry_at = 0.0
        self._on_played_audio, self._on_turn_finished = on_played_audio, on_turn_finished

    def _candidate_streams(self, sd: Any) -> List[Tuple[Optional[int], str, str, int, int]]:
        devices = list_output_devices()
        cands: List[Tuple[Optional[int], str, str, int, int]] = []
        seen: set[Tuple[Optional[int], int, int]] = set()

        def _add(idx: Optional[int], name: str, api: str, sr: int, ch: int) -> None:
            key = (idx, sr, ch)
            if key not in seen:
                seen.add(key)
                cands.append((idx, name, api, sr, ch))

        pref = _read_saved_device()
        if pref is not None:
            for d in devices:
                if str(d["index"]) == str(pref) or d["name"].lower() == str(pref).lower():
                    _add(d["index"], d["name"], d["hostapi"], d["default_samplerate"], min(2, max(1, d["channels"])))
        def _is_bad(n: str) -> bool:
            return any(t in n.lower() for t in ("hands-free", "hfp", "null", "mapper"))

        for api_tok in ("directsound", "wasapi", "mme"):
            matches = [d for d in devices if api_tok in d["hostapi"].lower() and not _is_bad(d["name"])]
            best = next((d for d in matches if d["is_default"] and d["channels"] >= 2), None) or (matches[0] if matches else None)
            if best:
                _add(best["index"], best["name"], best["hostapi"], best["default_samplerate"], min(2, max(1, best["channels"])))
        _add(None, "System Default", "Auto", 48000, 2)
        _add(None, "System Default", "Auto", 24000, 1)
        return cands

    def ensure_started(self) -> bool:
        if self._stream is not None and getattr(self._stream, "active", True):
            return True
        now = time.monotonic()
        if now < getattr(self, "_next_start_retry_at", 0.0):
            return False
        self.stop()
        last_exc: Optional[Exception] = None
        try:
            import sounddevice as sd
            for idx, name, api, sr, ch in self._candidate_streams(sd):
                stream = None
                try:
                    stream = sd.OutputStream(device=idx, samplerate=sr, channels=ch, dtype="float32", blocksize=self.blocksize, callback=self._callback)
                    stream.start()
                    with self._lock:
                        self._stream, self._device_index, self._device_name, self._hostapi = stream, idx, name, api
                        self.sample_rate, self.channels, self._prefill_bytes = sr, ch, int(sr * 0.06) * ch * 4
                        self._next_start_retry_at = 0.0
                    logger.info("Live audio output: %s (%s) @ %dHz (resampling 24000Hz -> %dHz, ch=%d)", name, api, sr, sr, ch)
                    return True
                except Exception as exc:
                    last_exc = exc
                    if stream is not None:
                        try:
                            stream.close()
                        except Exception:
                            pass
        except Exception as exc:
            last_exc = exc
        self._next_start_retry_at = time.monotonic() + 5.0
        logger.warning("Live audio output unavailable (retrying in 5s): %s", last_exc)
        return False

    def stop(self) -> None:
        stream, self._stream = self._stream, None
        if stream is not None:
            for fn in ("stop", "close"):
                try:
                    getattr(stream, fn)()
                except Exception:
                    pass

    def write(self, pcm_24k: bytes) -> None:
        if not pcm_24k or self.muted:
            return
        if self._stream is None or not getattr(self._stream, "active", True):
            if not self.ensure_started():
                return
        with self._lock:
            gen, sr, ch = self._generation, self.sample_rate, self.channels
        frames = resample_pcm_24k_to_float32(pcm_24k, sr, ch)
        if frames.size == 0:
            return
        raw = frames.tobytes()
        with self._lock:
            if gen != self._generation:
                return
            if self._turn_done:
                self._priming, self._turn_done = True, False
            self._ring.extend(raw)

    def flush(self) -> float:
        t0 = time.perf_counter()
        with self._lock:
            self._generation += 1
            self._ring.clear()
            self._priming, self._turn_done, self._active_audio = True, False, False
        if self._stream is not None:
            try:
                self._stream.abort()
                self._stream.start()
            except Exception:
                self.stop()
                self.ensure_started()
        self._last_barge_ms = (time.perf_counter() - t0) * 1000.0
        return self._last_barge_ms

    def mark_turn_complete(self) -> bool:
        with self._lock:
            self._turn_done = True
            finished = not self._ring and not self._active_audio
        if finished and self._on_turn_finished:
            self._on_turn_finished()
        return finished

    def is_playing(self) -> bool:
        with self._lock:
            return bool(self._ring) or self._active_audio

    def set_output_device(self, device_id: Any) -> Dict[str, Any]:
        _save_device_pref(device_id)
        self.stop()
        ok = self.ensure_started()
        return {"ok": ok, "device_index": self._device_index, "device_name": self._device_name, "hostapi": self._hostapi, "sample_rate": self.sample_rate}

    def play_test_chime(self) -> bool:
        """Play a clean 24 kHz harmonic chime + local TTS test phrase without API calls."""
        if not self.ensure_started():
            return False
        t = np.linspace(0.0, 0.32, int(24000 * 0.32), endpoint=False)
        tone = 0.25 * np.exp(-t * 8.0) * (np.sin(2 * np.pi * 523.25 * t) + 0.6 * np.sin(2 * np.pi * 783.99 * t))
        self.write(np.clip(tone * 32767.0, -32767, 32767).astype(np.int16).tobytes())
        self.mark_turn_complete()
        speak_text_aloud("Nexus voice check online.", speaker_muted=self.muted)
        return True

    def _callback(self, outdata: np.ndarray, frames: int, _time_info: Any, status: Any) -> None:
        if status:
            logger.debug("Live audio callback status: %s", status)
        stride = max(1, self.channels) * 4
        needed, played, finished = max(0, int(frames)) * stride, b"", False
        with self._lock:
            if self._priming and (len(self._ring) >= self._prefill_bytes or self._turn_done):
                self._priming = False
            if self._priming or not self._ring:
                outdata.fill(0.0)
                self._active_audio = False
            else:
                take = min(needed, len(self._ring))
                take -= take % stride
                played = bytes(self._ring[:take])
                del self._ring[:take]
                arr = np.frombuffer(played, dtype=np.float32).reshape(-1, max(1, self.channels))
                outdata[:arr.shape[0]] = arr
                if arr.shape[0] < frames:
                    outdata[arr.shape[0]:].fill(0.0)
                self._active_audio = arr.shape[0] > 0
            finished = self._turn_done and not self._ring and not self._active_audio
        if played and self._on_played_audio:
            try:
                arr_m = np.frombuffer(played, dtype=np.float32).reshape(-1, max(1, self.channels))[:, 0]
                out_n = max(1, int(round(arr_m.size * 16000.0 / max(1, self.sample_rate))))
                res = np.interp(np.arange(out_n, dtype=np.float64) * (self.sample_rate / 16000.0), np.arange(arr_m.size, dtype=np.float64), arr_m.astype(np.float64))
                self._on_played_audio(np.clip(res * 32767.0, -32767, 32767).astype(np.int16).tobytes())
            except Exception:
                pass
        if finished and self._on_turn_finished:
            self._on_turn_finished()


def speak_text_aloud(text: str, *, speaker_muted: bool = False) -> None:
    """Speak concise ThinkingExecutor summary aloud via local Windows SAPI without blocking."""
    clean = " ".join(str(text or "").strip().split())
    if not clean or speaker_muted or sys.platform != "win32":
        return
    spoken = ". ".join(s.strip() for s in clean.replace("!", ".").replace("?", ".").split(".") if s.strip())[:260]
    if not spoken:
        return
    ps = f"Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer; $s.Rate = 1; $s.Speak({json.dumps(spoken)})"
    def _run() -> None:
        try:
            subprocess.Popen(["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except Exception as exc:
            logger.debug("Local SAPI TTS skipped: %s", exc)
    threading.Thread(target=_run, daemon=True, name="nexus-local-tts").start()
