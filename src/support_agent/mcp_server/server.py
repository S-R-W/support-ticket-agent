"""MCP server for support tools (official Python MCP SDK)."""

from __future__ import annotations

import json

from mcp.server.mcpserver import MCPServer

from support_agent import db
from support_agent.seed import seed

mcp = MCPServer("support-agent-tools")


@mcp.tool()
def get_customer(customer_id: str) -> str:
    """Fetch a Salesforce-style Contact/Account record by customer id."""
    customer = db.get_customer(customer_id)
    if not customer:
        return json.dumps({"found": False, "customer_id": customer_id})
    return json.dumps({"found": True, "object": "Contact", "customer": customer.model_dump()})


@mcp.tool()
def get_orders(customer_id: str) -> str:
    """Fetch commerce orders linked to a contact (Salesforce Order / custom object)."""
    orders = db.get_orders(customer_id)
    return json.dumps({"object": "Order", "orders": [o.model_dump() for o in orders]})


@mcp.tool()
def get_ticket_history(customer_id: str) -> str:
    """Fetch prior Zendesk-style tickets / Salesforce Cases for a contact."""
    history = db.get_ticket_history(customer_id)
    return json.dumps({"object": "Case", "history": [h.model_dump() for h in history]})


@mcp.tool()
def issue_refund(order_id: str, amount: float, reason: str = "customer_request") -> str:
    """Issue a refund against an order. Callers must enforce approval policy."""
    result = db.issue_refund(order_id, amount, reason, status="completed")
    return json.dumps({"object": "Refund", **result})


@mcp.tool()
def escalate(ticket_id: str, reason: str) -> str:
    """Escalate a Zendesk ticket / Salesforce Case to a human queue."""
    result = db.escalate_ticket(ticket_id, reason)
    return json.dumps({"object": "CaseEscalation", **result})


def main() -> None:
    if db.get_customer("cus_0001") is None:
        seed()
    mcp.run()


if __name__ == "__main__":
    main()
