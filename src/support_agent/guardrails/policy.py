"""Tool allowlists and refund approval policy."""

from __future__ import annotations

from support_agent.config import get_settings
from support_agent.models import ProposedAction, TicketCategory

# Zendesk/Salesforce style tool surface, constrained by category.
TOOL_ALLOWLIST: dict[TicketCategory, set[str]] = {
    TicketCategory.BILLING: {
        "get_customer",
        "get_orders",
        "get_ticket_history",
        "escalate",
    },
    TicketCategory.TECHNICAL: {
        "get_customer",
        "get_orders",
        "get_ticket_history",
        "escalate",
    },
    TicketCategory.ACCOUNT: {
        "get_customer",
        "get_ticket_history",
        "escalate",
    },
    TicketCategory.REFUND: {
        "get_customer",
        "get_orders",
        "get_ticket_history",
        "issue_refund",
        "escalate",
    },
    TicketCategory.OTHER: {
        "get_customer",
        "get_ticket_history",
        "escalate",
    },
}


def tools_allowed_for_category(category: TicketCategory) -> set[str]:
    return set(TOOL_ALLOWLIST.get(category, TOOL_ALLOWLIST[TicketCategory.OTHER]))


def apply_refund_policy(
    *,
    amount: float,
    injection_detected: bool,
    category: TicketCategory,
) -> tuple[ProposedAction, bool, str | None, list[str]]:
    """Return action, needs_approval, reason, flags."""
    flags: list[str] = []
    if injection_detected:
        flags.append("prompt_injection_blocked")
        return ProposedAction.ESCALATE, False, "Prompt injection detected", flags

    if category != TicketCategory.REFUND:
        flags.append("refund_not_allowed_for_category")
        return ProposedAction.CLOSE, False, None, flags

    threshold = get_settings().refund_approval_threshold
    if amount > threshold:
        flags.append("refund_requires_approval")
        return (
            ProposedAction.PENDING_APPROVAL,
            True,
            f"Refund ${amount:.2f} exceeds ${threshold:.0f} threshold",
            flags,
        )

    return ProposedAction.REFUND, False, None, flags
