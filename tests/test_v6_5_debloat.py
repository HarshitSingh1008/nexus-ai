"""NEXUS AI v6.5 (Phase 5) — Bloat Deletion & Lean Runtime Guard Tests."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_v6_5_requirements_and_spec_strip_heavy_local_ml():
    """requirements.txt and NexusAI.spec contain zero faster-whisper/ctranslate2/torch/tensorflow."""
    req = (ROOT / "requirements.txt").read_text(encoding="utf-8").lower()
    for banned in ("faster-whisper", "faster_whisper", "ctranslate2", "torch", "tensorflow"):
        assert banned not in req, f"{banned} still in requirements.txt"

    spec = (ROOT / "NexusAI.spec").read_text(encoding="utf-8")
    hidden_section = spec.split("excludes=")[0]
    for hidden_banned in ("'faster_whisper'", "'ctranslate2'", "'huggingface_hub'", "'tokenizers'"):
        assert hidden_banned not in hidden_section, f"{hidden_banned} still in NexusAI.spec hiddenimports"
    for excl in ("faster_whisper", "ctranslate2", "torch", "tensorflow", "scipy", "matplotlib", "pandas"):
        assert excl in spec, f"{excl} missing from NexusAI.spec excludes"


def test_v6_5_wake_word_has_no_faster_whisper_import():
    """nexus_audio/wake_word.py does not import faster_whisper."""
    src = (ROOT / "nexus_audio" / "wake_word.py").read_text(encoding="utf-8")
    assert "faster_whisper" not in src
    assert "WhisperModel" not in src


def test_v6_5_zero_gemini_25_in_active_runtime():
    """Active runtime packages contain zero legacy gemini-2.5 literals."""
    for pkg in ("nexus_brain", "nexus_tools", "nexus_config", "nexus_overlay", "nexus_ui"):
        for py in (ROOT / pkg).rglob("*.py"):
            txt = py.read_text(encoding="utf-8", errors="ignore")
            assert "gemini-2.5" not in txt, f"Legacy gemini-2.5 found in {py}"
    assert "faster_whisper" not in sys.modules
