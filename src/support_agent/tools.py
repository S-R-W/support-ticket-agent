"""Tool implementations shared by the agent runtime and MCP server."""

from __future__ import annotations

from typing import Any

from support_agent import db
from support_agent.guardrails.policy import tools_allowed_for_category
from support_agent.models import TicketCategory


class ToolDenied(PermissionError):
    pass


def run_tool(
    name: str,
    args: dict[str, Any],
    *,
    category: TicketCategory,
    injection_blocked: bool = False,
) -> dict[str, Any]:
    allowed = tools_allowed_for_category(category)
    if name not in allowed:
        raise ToolDenied(f"Tool '{name}' is not allowed for category '{category.value}'")
    if injection_blocked and name in {"issue_refund"}:
        raise ToolDenied("Refund blocked due to prompt injection")

    if name == "get_customer":
        customer = db.get_customer(args["customer_id"])
        if not customer:
            return {"found": False}
        return {"found": True, "customer": customer.model_dump()}

    if name == "get_orders":
        orders = db.get_orders(args["customer_id"])
        return {"orders": [o.model_dump() for o in orders]}

    if name == "get_ticket_history":
        history = db.get_ticket_history(args["customer_id"])
        return {"history": [h.model_dump() for h in history]}

    if name == "issue_refund":
        return db.issue_refund(
            args["order_id"],
            float(args["amount"]),
            str(args.get("reason") or "customer_request"),
            status=str(args.get("status") or "completed"),
        )

    if name == "escalate":
        return db.escalate_ticket(args["ticket_id"], str(args.get("reason") or "manual review"))

    raise ValueError(f"Unknown tool: {name}")
