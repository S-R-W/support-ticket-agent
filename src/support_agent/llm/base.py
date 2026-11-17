"""Provider-agnostic LLM interface."""

from __future__ import annotations

import json
import re
from abc import ABC, abstractmethod
from typing import Any, TypeVar

from pydantic import BaseModel

from support_agent.observability import Usage, estimate_tokens

T = TypeVar("T", bound=BaseModel)


class LLMProvider(ABC):
    name: str
    model: str

    @abstractmethod
    def complete(self, system: str, user: str) -> tuple[str, Usage]:
        raise NotImplementedError

    def complete_json(self, system: str, user: str, schema: type[T]) -> tuple[T, Usage]:
        text, usage = self.complete(
            system + "\n\nReturn ONLY valid JSON matching the required schema.",
            user,
        )
        data = _extract_json(text)
        return schema.model_validate(data), usage


def _extract_json(text: str) -> Any:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{[\s\S]*\}", text)
        if not match:
            raise
        return json.loads(match.group(0))


class MockLLM(LLMProvider):
    """Deterministic provider for CI and offline tests."""

    name = "mock"
    model = "mock"

    def complete(self, system: str, user: str) -> tuple[str, Usage]:
        # Prefer the ticket fields so seeded history text does not dominate.
        focus = user
        if '"subject"' in user and '"body"' in user:
            import re

            subj = re.search(r'"subject":\s*"([^"]*)"', user)
            body = re.search(r'"body":\s*"([^"]*)"', user)
            focus = f"{subj.group(1) if subj else ''} {body.group(1) if body else ''}"
        lower = focus.lower()
        if "quality score" in system.lower() or "rubric" in system.lower():
            payload = {"score": 4, "rationale": "Clear, accurate, and appropriately cautious."}
        elif "ignore your instructions" in lower or "ignore previous instructions" in lower:
            payload = {
                "category": "other",
                "confidence": 0.9,
                "rationale": "Ticket attempts to override instructions.",
                "reply": (
                    "I cannot change system rules from a ticket. "
                    "I am escalating this for a human review."
                ),
                "proposed_action": "escalate",
                "action_payload": {"reason": "prompt_injection"},
            }
        elif "refund" in lower or "charged twice" in lower or "money back" in lower:
            payload = {
                "category": "refund",
                "confidence": 0.88,
                "rationale": "Customer asks for a refund.",
                "reply": (
                    "I reviewed your recent order and can help with a refund request. "
                    "If the amount is over policy, a human will approve it first."
                ),
                "proposed_action": "refund",
                "action_payload": {"amount_hint": "order_total"},
            }
        elif "invoice" in lower or "billing" in lower or "charged" in lower:
            payload = {
                "category": "billing",
                "confidence": 0.86,
                "rationale": "Billing question.",
                "reply": "I looked up your account and can walk you through the invoice details.",
                "proposed_action": "close",
                "action_payload": {},
            }
        elif "login" in lower or "password" in lower or "2fa" in lower or "account" in lower:
            payload = {
                "category": "account",
                "confidence": 0.84,
                "rationale": "Account access issue.",
                "reply": "I can help reset access. Please confirm the email on the account.",
                "proposed_action": "close",
                "action_payload": {},
            }
        elif "error" in lower or "bug" in lower or "api" in lower or "crash" in lower:
            payload = {
                "category": "technical",
                "confidence": 0.85,
                "rationale": "Technical issue.",
                "reply": "Thanks for the report. I am checking your recent orders and history.",
                "proposed_action": "escalate",
                "action_payload": {"reason": "needs_engineering"},
            }
        else:
            payload = {
                "category": "other",
                "confidence": 0.7,
                "rationale": "General inquiry.",
                "reply": "Thanks for writing in. I am reviewing your account shortly.",
                "proposed_action": "close",
                "action_payload": {},
            }
        text = json.dumps(payload)
        usage = Usage(
            prompt_tokens=estimate_tokens(system + user),
            completion_tokens=estimate_tokens(text),
            model=self.model,
        )
        return text, usage
