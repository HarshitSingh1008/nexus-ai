import asyncio
import os
import tempfile
import time
from pathlib import Path

import numpy as np
from PIL import Image

from nexus_memory.memory_store import MemoryStore
from nexus_memory.vector_store import VectorStore
from nexus_audio.voiceprint import VoiceprintVerifier
from nexus_audio.wake_word import WakeWordDaemon, WakeWordState
from nexus_tools.screen_probe import apply_privacy_masks


def test_memory_store_and_vector_compatibility():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        memory = MemoryStore(root / "nexus_memory.db", root / "tmp")
        vector = VectorStore()
        vector.store = memory

        doc_id = vector.store_memory("agent_memory", "hello sqlite memory", {"topic": "test"})
        assert vector.count("agent_memory") == 1
        assert vector.get_memory("agent_memory", doc_id).document == "hello sqlite memory"
        vector.update_memory("agent_memory", doc_id, "updated sqlite memory")
        assert "updated" in vector.search("agent_memory", "updated", 5)[0].document
        vector.delete_memory("agent_memory", doc_id)
        assert vector.count("agent_memory") == 0


def test_task_scratchpad_and_pruning():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        memory = MemoryStore(root / "nexus_memory.db", root / "tmp")
        memory.upsert_task("task-1", "Write report", "task", "active", "Important report")
        assert memory.get_active_tasks()[0]["task_id"] == "task-1"
        memory.log_session_event("user", "Please remember the exact phrase")
        assert memory.search_current_session("exact")

        old = root / "tmp" / "old.bin"
        old.write_bytes(b"x")
        os.utime(old, (time.time() - 2 * 86400, time.time() - 2 * 86400))
        assert memory.prune_old_artifacts(48.0) == 1
        assert not old.exists()


def test_distill_and_recover_session(monkeypatch):
    class Router:
        async def generate(self, *args, **kwargs):
            class Response:
                content = '[{"category":"fact","content":"The owner prefers dark mode"}]'
            return Response()

    async def run():
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            memory = MemoryStore(root / "nexus_memory.db", root / "tmp")
            target = root / "tmp" / "sess_orphan.jsonl"
            target.write_text('{"kind":"user","content":"I prefer dark mode"}\n', encoding="utf-8")
            assert await memory.distill_and_delete_session(Router(), target)
            assert not target.exists()
            assert memory.recall_permanent("dark")

            orphan = root / "tmp" / "sess_other.jsonl"
            orphan.write_text('{"kind":"assistant","content":"Recovered"}\n', encoding="utf-8")
            assert await memory.recover_crashed_sessions(Router()) >= 1

    asyncio.run(run())


def test_voiceprint_cosine(monkeypatch):
    verifier = VoiceprintVerifier(threshold=0.55)
    verifier._embed = lambda samples: (
        [1.0, 0.0, 0.0] if list(samples)[0] < 0.5 else [0.0, 1.0, 0.0]
    )
    assert verifier.enroll([[0.1], [0.2], [0.3]])
    assert verifier.verify([0.1])


def test_wake_word_idle_guard():
    daemon = WakeWordDaemon()
    daemon._kws_spotter = object()
    daemon._running = True
    daemon._set_state(WakeWordState.IDLE)
    assert not daemon.process_audio_frame(b"frame")
    daemon.set_nexus_state("speaking")
    assert not daemon.feed_audio_frame(b"frame")


def test_privacy_mask_excluded_and_target(monkeypatch):
    image = np.full((100, 100, 3), 255, dtype=np.uint8)
    result = apply_privacy_masks(Image.fromarray(image), excluded_apps=["1password"], target_hwnd=None)
    assert result.size == (100, 100)
