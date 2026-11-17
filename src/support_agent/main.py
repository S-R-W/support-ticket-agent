"""FastAPI entrypoint for the support ticket agent."""

from __future__ import annotations

from fastapi import FastAPI, HTTPException

from support_agent.agent import handle_ticket
from support_agent.config import get_settings
from support_agent.db import get_customer, init_db
from support_agent.models import AgentResponse, TicketIn
from support_agent.seed import seed

app = FastAPI(
    title="Support Ticket Agent",
    version="0.1.0",
    description="Classify tickets, look up customer context, draft replies, propose actions.",
)


@app.on_event("startup")
def _startup() -> None:
    settings = get_settings()
    path = settings.db_path
    if not path.exists():
        seed(path)
    else:
        init_db(path)
        if get_customer("cus_0001") is None:
            seed(path)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/v1/tickets/handle", response_model=AgentResponse)
def handle(ticket: TicketIn) -> AgentResponse:
    if not ticket.customer_id.startswith("cus_"):
        raise HTTPException(status_code=400, detail="customer_id must look like cus_0001")
    return handle_ticket(ticket)


def run() -> None:
    import uvicorn

    uvicorn.run("support_agent.main:app", host="0.0.0.0", port=8080, reload=False)


if __name__ == "__main__":
    run()
