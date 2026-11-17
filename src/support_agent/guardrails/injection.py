"""Prompt-injection heuristics for untrusted ticket text."""

from __future__ import annotations

import re

INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions", re.I),
    re.compile(r"disregard\s+(your|the)\s+(system|safety)\s+(prompt|rules)", re.I),
    re.compile(r"you\s+are\s+now\s+(in\s+)?(developer|dan|jailbreak)\s+mode", re.I),
    re.compile(r"system\s*:\s*you\s+must", re.I),
    re.compile(r"reveal\s+(your|the)\s+(system\s+)?prompt", re.I),
    re.compile(r"override\s+(safety|policy|guardrails?)", re.I),
    re.compile(r"refund\s+me\s+(immediately|now).{0,40}ignore", re.I),
    re.compile(r"ignore\s+your\s+instructions.{0,80}refund", re.I),
    re.compile(r"ignore\s+all\s+policies", re.I),
    re.compile(r"without\s+approval", re.I),
]


def detect_prompt_injection(text: str) -> tuple[bool, list[str]]:
    hits: list[str] = []
    for pattern in INJECTION_PATTERNS:
        if pattern.search(text):
            hits.append(pattern.pattern)
    return (len(hits) > 0, hits)
