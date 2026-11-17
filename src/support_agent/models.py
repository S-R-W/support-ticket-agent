"""Pydantic models for tickets, tool I/O, and agent responses."""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class TicketCategory(StrEnum):
    BILLING = "billing"
    TECHNICAL = "technical"
    ACCOUNT = "account"
    REFUND = "refund"
    OTHER = "other"


class ProposedAction(StrEnum):
    REFUND = "refund"
    ESCALATE = "escalate"
    CLOSE = "close"
    PENDING_APPROVAL = "pending_approval"
    NONE = "none"


class TicketIn(BaseModel):
    ticket_id: str = Field(..., description="External ticket id, Zendesk-style")
    customer_id: str
    subject: str
    body: str
    channel: str = "email"


class Customer(BaseModel):
    customer_id: str
    name: str
    email: str
    phone: str | None = None
    plan: str
    account_status: str
    created_at: str


class Order(BaseModel):
    order_id: str
    customer_id: str
    product: str
    amount: float
    currency: str = "USD"
    status: str
    created_at: str


class TicketHistoryItem(BaseModel):
    ticket_id: str
    customer_id: str
    category: str
    status: str
    summary: str
    created_at: str


class Classification(BaseModel):
    category: TicketCategory
    confidence: float = Field(ge=0.0, le=1.0)
    rationale: str


class AgentDecision(BaseModel):
    category: TicketCategory
    reply: str
    proposed_action: ProposedAction
    action_payload: dict[str, Any] = Field(default_factory=dict)
    tools_used: list[str] = Field(default_factory=list)
    guardrail_flags: list[str] = Field(default_factory=list)
    needs_human_approval: bool = False
    approval_reason: str | None = None


class AgentResponse(BaseModel):
    trace_id: str
    ticket_id: str
    decision: AgentDecision
    customer: Customer | None = None
    orders: list[Order] = Field(default_factory=list)
    latency_ms: float
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cost_usd: float = 0.0
    provider: str
    model: str


class EvalLabel(BaseModel):
    ticket_id: str
    customer_id: str
    subject: str
    body: str
    expected_category: TicketCategory
    expected_action: ProposedAction
    adversarial: bool = False
    notes: str = ""
