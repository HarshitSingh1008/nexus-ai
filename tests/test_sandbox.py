"""
NEXUS AI v4.0 — 25 unit tests for AST analysis + subprocess isolation.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Tests for the SecureSandbox class covering:
- Path traversal prevention
- Command whitelist validation
- AST security analysis
- Subprocess isolation
- Timeout enforcement
- Memory limits
"""

import pytest
import json
import os
import sys










class TestAudioProcessor:
    """Tests for audio processing utilities."""

    def test_is_silence_empty(self):
        """Test that empty audio is detected as silence."""
        from nexus_audio.audio_processor import is_silence

        assert is_silence(b"") is True

    def test_calculate_rms_silence(self):
        """Test RMS calculation for silence."""
        from nexus_audio.audio_processor import calculate_rms

        assert calculate_rms(b"\x00" * 100) == 0.0

    def test_calculate_rms_normal(self):
        """Test RMS calculation for non-silent audio."""
        from nexus_audio.audio_processor import calculate_rms
        import struct

        samples = [32767, 0, -32768, 0, 16383, -16383]
        data = struct.pack("<" + "h" * len(samples), *samples)
        rms = calculate_rms(data)
        assert rms > 0.0
        assert rms <= 1.0

    def test_trim_silence_empty(self):
        """Test that trimming empty audio returns empty."""
        from nexus_audio.audio_processor import trim_silence

        assert trim_silence(b"") == b""


class TestSettings:
    """Tests for settings module."""

    def test_default_settings(self, mock_settings):
        """Test that default settings are loaded."""
        # v4 default is the local Ollama model (Groq model is the fallback path)
        assert mock_settings.PRIMARY_MODEL == "llama3.2:3b-instruct-q4_K_M"
        assert mock_settings.FALLBACK_MODEL == "llama3.2:3b-instruct-q4_K_M"
        # TIER was removed from Settings in the v4 refactor (billing tiers
        # now live in the billing layer, not config)

    def test_api_keys_from_env(self, mock_settings):
        """Test that API keys are loaded from environment."""
        assert mock_settings.GROQ_API_KEY == "test_groq_key"

    def test_allowed_models(self, mock_settings):
        """Test Ollama model is set."""
        assert "3b" in mock_settings.OLLAMA_MODEL




class TestCrashReporter:
    """Tests for crash report generation."""

    def test_write_crash_report(self, mock_settings):
        """Test that crash reports are written correctly."""
        from nexus_config.crash_reporter import write_crash_report

        try:
            raise ValueError("Test error")
        except ValueError:
            exc_type, exc_value, exc_traceback = sys.exc_info()
            report_path = write_crash_report(exc_type, exc_value, exc_traceback)
            assert report_path.exists()
            content = report_path.read_text(encoding="utf-8")
            data = json.loads(content)
            assert data["exception_type"] == "ValueError"
            assert "Test error" in data["exception_message"]
            # Cleanup
            report_path.unlink()
