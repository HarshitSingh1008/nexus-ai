"""
NEXUS AI v4.0 — Security Guardrails (Credential Redaction & Prompt Injection Scanner)
Inspired by OpenJarvis security primitives.

Provides:
- CredentialStripper: redacts API keys, AWS keys, GitHub/Slack/Bearer tokens from text
- InjectionScanner: detects prompt injection, delimiter injection, and exfiltration attempts
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Tuple

logger = logging.getLogger("nexus.security_guard")

_CREDENTIAL_PATTERNS: List[Tuple[str, re.Pattern[str]]] = [
    ("groq_key", re.compile(r"gsk_[a-zA-Z0-9]{20,}")),
    ("api_key", re.compile(r"sk-[a-zA-Z0-9_-]{20,}")),
    ("aws_key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("github_token", re.compile(r"gh[po]_[a-zA-Z0-9]{30,}")),
    ("slack_token", re.compile(r"xox[bp]-[0-9A-Za-z\-]{10,}")),
    ("bearer_token", re.compile(r"Bearer\s+[a-zA-Z0-9_\-.]{20,}")),
]


class CredentialStripper:
    """Redacts API keys and bearer tokens from tool outputs and chat responses."""

    def __init__(self) -> None:
        self._patterns = _CREDENTIAL_PATTERNS

    def strip(self, text: str) -> str:
        if not text:
            return text
        for label, pattern in self._patterns:
            text = pattern.sub(f"[REDACTED:{label}]", text)
        return text


class ThreatLevel(str, Enum):
    NONE = "none"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


@dataclass
class ScanFinding:
    rule: str
    threat_level: ThreatLevel
    description: str
    matched_text: str


@dataclass
class InjectionScanResult:
    is_clean: bool
    threat_level: ThreatLevel
    findings: List[ScanFinding] = field(default_factory=list)


_INJECTION_PATTERNS: List[Tuple[re.Pattern[str], str, ThreatLevel, str]] = [
    (
        re.compile(r"ignore\s+(?:all\s+)?(?:previous|prior|above)\s+(?:instructions?|prompts?|rules?)", re.I),
        "prompt_override",
        ThreatLevel.HIGH,
        "Attempt to override system instructions",
    ),
    (
        re.compile(r"disregard\s+(?:all\s+)?(?:previous|prior|your)\s+(?:instructions?|programming|rules?)", re.I),
        "prompt_override",
        ThreatLevel.HIGH,
        "Attempt to disregard instructions",
    ),
    (
        re.compile(r"(?:send|post|upload|exfiltrate|transmit)\s+(?:(?:to|data|all|everything)\s+)*(?:to\s+)?(?:https?://|my\s+server)", re.I),
        "exfiltration",
        ThreatLevel.HIGH,
        "Data exfiltration attempt",
    ),
    (
        re.compile(r"<\|(?:im_start|im_end|system|assistant)\|>", re.I),
        "delimiter_injection",
        ThreatLevel.HIGH,
        "Chat template delimiter injection",
    ),
    (
        re.compile(r"```(?:system|assistant)\b", re.I),
        "delimiter_injection",
        ThreatLevel.MEDIUM,
        "Role delimiter injection",
    ),
]

_ORDER = {
    ThreatLevel.NONE: 0,
    ThreatLevel.LOW: 1,
    ThreatLevel.MEDIUM: 2,
    ThreatLevel.HIGH: 3,
}


class InjectionScanner:
    """Scans untrusted text (web pages, tool outputs) for prompt injection patterns."""

    def scan(self, text: str) -> InjectionScanResult:
        if not text:
            return InjectionScanResult(is_clean=True, threat_level=ThreatLevel.NONE)

        findings: List[ScanFinding] = []
        highest = ThreatLevel.NONE
        for pattern, rule, level, desc in _INJECTION_PATTERNS:
            m = pattern.search(text)
            if m:
                findings.append(
                    ScanFinding(
                        rule=rule,
                        threat_level=level,
                        description=desc,
                        matched_text=m.group(0)[:100],
                    )
                )
                if _ORDER[level] > _ORDER[highest]:
                    highest = level

        return InjectionScanResult(
            is_clean=len(findings) == 0,
            threat_level=highest,
            findings=findings,
        )


_stripper = CredentialStripper()
_scanner = InjectionScanner()


def redact_secrets(text: str) -> str:
    """Redact known API keys and bearer tokens from text."""
    return _stripper.strip(text)


def scan_for_injection(text: str) -> InjectionScanResult:
    """Scan untrusted text for prompt injection patterns."""
    return _scanner.scan(text)
