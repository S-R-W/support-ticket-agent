"""Structured JSON logging with trace ids and cost accounting."""

from __future__ import annotations

import json
import logging
import sys
import uuid
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import Any

from support_agent.config import get_settings

# Approximate public list prices for reporting (USD per 1M tokens).
PRICING = {
    "gemini-2.5-flash": {"input": 0.15, "output": 0.60},
    "gemini-3.5-flash-lite": {"input": 0.05, "output": 0.20},
    "anthropic.claude-3-5-sonnet-20241022-v2:0": {"input": 3.00, "output": 15.00},
    "mock": {"input": 0.0, "output": 0.0},
}


@dataclass
class Usage:
    prompt_tokens: int = 0
    completion_tokens: int = 0
    model: str = "mock"

    @property
    def cost_usd(self) -> float:
        rates = PRICING.get(self.model, PRICING["gemini-2.5-flash"])
        inp = self.prompt_tokens * rates["input"]
        out = self.completion_tokens * rates["output"]
        return (inp + out) / 1_000_000


def new_trace_id() -> str:
    return uuid.uuid4().hex


def estimate_tokens(text: str) -> int:
    # Cheap heuristic for demos when the provider omits usage.
    return max(1, len(text) // 4)


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "ts": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        for key in ("trace_id", "ticket_id", "event", "tokens", "cost_usd", "extra"):
            if hasattr(record, key):
                payload[key] = getattr(record, key)
        if record.exc_info:
            payload["exc_info"] = self.formatException(record.exc_info)
        return json.dumps(payload, default=str)


def setup_logging() -> logging.Logger:
    settings = get_settings()
    logger = logging.getLogger("support_agent")
    logger.handlers.clear()
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    logger.addHandler(handler)
    logger.setLevel(settings.log_level.upper())
    logger.propagate = False
    return logger


log = setup_logging()


def log_event(
    event: str,
    *,
    trace_id: str,
    ticket_id: str | None = None,
    message: str = "",
    **kwargs: Any,
) -> None:
    # Guardrail: never log raw PII. Callers must redact first.
    extra = {k: v for k, v in kwargs.items() if k not in {"body", "email", "phone", "card"}}
    log.info(
        message or event,
        extra={
            "event": event,
            "trace_id": trace_id,
            "ticket_id": ticket_id,
            "extra": extra,
        },
    )


def usage_to_dict(usage: Usage) -> dict[str, Any]:
    return asdict(usage) | {"cost_usd": usage.cost_usd}
