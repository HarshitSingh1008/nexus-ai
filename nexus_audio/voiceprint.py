"""Lightweight local voiceprint enrollment and verification."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable, Optional

from nexus_config.settings import APP_ROOT


class VoiceprintVerifier:
    def __init__(self, threshold: float = 0.55, path: Optional[Path] = None):
        self.threshold = float(threshold)
        self.path = Path(path or APP_ROOT / "voiceprint.json")
        self._extractor = None
        self.embedding = self._load()

    def _load(self):
        if not self.path.exists():
            return None
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            return data.get("embedding")
        except Exception:
            return None

    def _get_extractor(self):
        if self._extractor is not None:
            return self._extractor
        try:
            import sherpa_onnx
            model = APP_ROOT / "models" / "speaker" / "wespeaker_en_voxceleb_resnet34_LM.onnx"
            if not model.exists():
                return None
            config = sherpa_onnx.SpeakerEmbeddingExtractorConfig(
                model=str(model),
                num_threads=1,
                provider="cpu",
            )
            self._extractor = sherpa_onnx.SpeakerEmbeddingExtractor(config)
            return self._extractor
        except Exception:
            return None

    def _embed(self, samples: Iterable[float]):
        extractor = self._get_extractor()
        if extractor is None:
            return None
        try:
            import numpy as np
            arr = np.asarray(list(samples), dtype=np.float32)
            stream = extractor.create_stream()
            stream.accept_waveform(16000, arr)
            stream.input_finished()
            emb = np.asarray(extractor.compute(stream), dtype=np.float32)
            norm = float(np.linalg.norm(emb))
            return (emb / norm).tolist() if norm else None
        except Exception:
            return None

    def enroll(self, samples: Iterable[Iterable[float]]) -> bool:
        import numpy as np
        embeddings = []
        for pcm in list(samples)[:3]:
            emb = self._embed(pcm)
            if emb is not None:
                embeddings.append(emb)
        if len(embeddings) != 3:
            return False
        mean = np.mean(np.asarray(embeddings, dtype=np.float32), axis=0)
        norm = float(np.linalg.norm(mean))
        if not norm:
            return False
        self.embedding = (mean / norm).tolist()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps({"embedding": self.embedding}), encoding="utf-8")
        return True

    def verify(self, trailing_pcm: Iterable[float]) -> bool:
        if self.embedding is None:
            return True
        candidate = self._embed(trailing_pcm)
        if candidate is None:
            return False
        import numpy as np
        a = np.asarray(self.embedding, dtype=np.float32)
        b = np.asarray(candidate, dtype=np.float32)
        denom = float(np.linalg.norm(a) * np.linalg.norm(b))
        similarity = float(np.dot(a, b) / denom) if denom else 0.0
        return similarity >= self.threshold
