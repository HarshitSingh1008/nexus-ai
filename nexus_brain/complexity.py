"""
NEXUS AI v4.0 — Query Complexity Analyzer & Model Capabilities
Merged from OpenUltron (`learning/routing/complexity.py`, `server/model_capabilities.py`).

Scores user queries across 5 independent signals (length, domain, reasoning,
multi-part subtasks, creative complexity) to pick an appropriate token budget
and identify non-chat embedding models vs thinking models.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, Optional

_CODE_PATTERNS = re.compile(
    r"```|`[^`]+`|\bdef\s|\bclass\s|\bimport\s|\bfunction\s|\bconst\s|\bvar\s|\blet\s|"
    r"\bif\s*\(|->|=>|\{\s*\}|\bfor\s+\w+\s+in\s|#include|System\.out",
    re.I,
)
_MATH_PATTERNS = re.compile(
    r"\bsolve\b|\bintegral\b|\bequation\b|\bproof\b|\bderivative\b|\bmatrix\b|"
    r"\btheorem\b|\bcalculate\b|\bcompute\b|\bsigma\b|\bsum\b|\blimit\b|\bprobability\b",
    re.I,
)
_REASONING_PATTERNS = re.compile(
    r"\bexplain\b|\banalyze\b|\bcompare\b|\bwhy\b|\bstep[- ]by[- ]step\b|\breason\b|"
    r"\bthink\b|\bpros\s+and\s+cons\b|\btrade-?\s*offs?\b|\bevaluate\b",
    re.I,
)
_MULTI_STEP_PATTERNS = re.compile(
    r"\bstep\s*\d|\b(?:and\s+also|additionally|furthermore)\b|\b\d+\.\s",
    re.I | re.S,
)
_CREATIVE_PATTERNS = re.compile(
    r"\bcreate\b|\bdesign\b|\bdraft\b|\bcompose\b|\bbuild\b",
    re.I,
)
_MULTI_STEP_PAIRS = (
    (re.compile(r"\bthen\b", re.I), re.compile(r"\bthen\b", re.I)),
    (re.compile(r"\bfirst\b", re.I), re.compile(r"\bnext\b", re.I)),
)
_CREATIVE_PAIRS = (
    (re.compile(r"\bwrite\b", re.I), re.compile(r"\b(?:essay|story|article|report|poem)\b", re.I)),
    (re.compile(r"\bgenerate\b", re.I), re.compile(r"\b(?:code|script|program)\b", re.I)),
)

_THINKING_MODEL_PATTERNS = re.compile(
    r"qwen3(?:\.\d+)?|qwq|deepseek-r1|o1-|o3-|o4-|gpt-oss",
    re.I,
)

_EMBEDDING_MODEL_PREFIXES = (
    "all-minilm",
    "bge-",
    "bge_",
    "e5-",
    "e5_",
    "gte-",
    "gte_",
    "jina-embeddings",
    "nomic-bert",
    "sentence-transformers",
)

_TOKEN_TIERS: Dict[str, int] = {
    "trivial": 1024,
    "simple": 2048,
    "moderate": 4096,
    "complex": 8192,
    "very_complex": 16384,
}


@dataclass(frozen=True)
class ComplexityResult:
    score: float
    tier: str
    suggested_max_tokens: int
    signals: Dict[str, object]


def _ordered_words(text: str, first: re.Pattern[str], second: re.Pattern[str]) -> bool:
    opening = first.search(text)
    return opening is not None and second.search(text, opening.end()) is not None


def score_complexity(query: str) -> ComplexityResult:
    """Score query complexity 0.0 (trivial) to 1.0 (very_complex) and suggest a token budget."""
    text = query or ""
    signals: Dict[str, object] = {}
    score = 0.0

    length = len(text)
    if length < 20:
        length_score = 0.0
    elif length < 100:
        length_score = 0.3
    elif length < 300:
        length_score = 0.6
    elif length < 800:
        length_score = 0.8
    else:
        length_score = 1.0
    signals["length"] = length_score
    score += 0.20 * length_score

    has_code = bool(_CODE_PATTERNS.search(text))
    has_math = bool(_MATH_PATTERNS.search(text))
    domain_score = 1.0 if (has_code and has_math) else (0.8 if has_math else (0.7 if has_code else 0.0))
    signals.update({"domain": domain_score, "has_code": has_code, "has_math": has_math})
    score += 0.25 * domain_score

    has_reasoning = bool(_REASONING_PATTERNS.search(text))
    has_multi_step = bool(_MULTI_STEP_PATTERNS.search(text)) or any(
        _ordered_words(text, f, s) for f, s in _MULTI_STEP_PAIRS
    )
    reasoning_score = (
        1.0
        if (has_reasoning and has_multi_step)
        else (0.8 if has_multi_step else (0.6 if has_reasoning else 0.0))
    )
    signals.update(
        {"reasoning": reasoning_score, "has_reasoning": has_reasoning, "has_multi_step": has_multi_step}
    )
    score += 0.25 * reasoning_score

    n_questions = text.count("?")
    n_subtasks = len(re.findall(r"^\s*(?:\d+[.)]|[-*])\s", text, re.M))
    multi_part = n_questions + n_subtasks
    multi_score = 0.0 if multi_part <= 1 else (0.5 if multi_part <= 3 else 1.0)
    signals.update({"multi_part": multi_score, "n_questions": n_questions, "n_subtasks": n_subtasks})
    score += 0.15 * multi_score

    has_creative = bool(_CREATIVE_PATTERNS.search(text)) or any(
        _ordered_words(line, f, s) for line in text.split("\n") for f, s in _CREATIVE_PAIRS
    )
    creative_score = 0.7 if has_creative else 0.0
    signals.update({"creative": creative_score, "has_creative": has_creative})
    score += 0.15 * creative_score

    score = max(0.0, min(1.0, score))
    if score < 0.15:
        tier = "trivial"
    elif score < 0.30:
        tier = "simple"
    elif score < 0.55:
        tier = "moderate"
    elif score < 0.80:
        tier = "complex"
    else:
        tier = "very_complex"

    return ComplexityResult(
        score=round(score, 3),
        tier=tier,
        suggested_max_tokens=_TOKEN_TIERS[tier],
        signals=signals,
    )


def is_thinking_model(model_name: str) -> bool:
    """Return True if *model_name* emits hidden reasoning tokens before final content."""
    return bool(_THINKING_MODEL_PATTERNS.search(model_name or ""))


def adjust_tokens_for_model(suggested: int, model_name: Optional[str] = None) -> int:
    """Double token budget for reasoning/thinking models so final content is never truncated."""
    if model_name and is_thinking_model(model_name):
        return suggested * 2
    return suggested


def is_embed_only_model(model_name: str) -> bool:
    """Return True if *model_name* is an embedding-only model unsuitable for chat."""
    name = (model_name or "").strip().lower()
    leaf = name.rsplit("/", 1)[-1].split(":", 1)[0]
    return "embed" in leaf or "minilm" in leaf or leaf.startswith(_EMBEDDING_MODEL_PREFIXES)
