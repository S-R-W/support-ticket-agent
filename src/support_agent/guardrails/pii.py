"""PII redaction before logging or external persistence."""

from __future__ import annotations

import re

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_RE = re.compile(
    r"""(?x)
    (?:
      \+?\d[\d\-\s().]{8,}\d
      |
      \(?\d{3}\)?[\s\-.]?\d{3}[\s\-.]?\d{4}
    )
    """
)
CARD_RE = re.compile(r"\b(?:\d[ -]*?){13,19}\b")


def redact_pii(text: str) -> str:
    """Replace emails, phones, and card-like numbers with stable tokens."""
    out = EMAIL_RE.sub("[REDACTED_EMAIL]", text)
    # Cards before phones so 16-digit PANs are not partially eaten by phone patterns.
    out = CARD_RE.sub("[REDACTED_CARD]", out)
    out = PHONE_RE.sub("[REDACTED_PHONE]", out)
    return out


def contains_pii(text: str) -> bool:
    return bool(EMAIL_RE.search(text) or PHONE_RE.search(text) or CARD_RE.search(text))
