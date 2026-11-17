import os

os.environ["MOCK_LLM"] = "true"
os.environ["LLM_PROVIDER"] = "mock"

from support_agent.config import get_settings
from support_agent.models import TicketCategory
from support_agent.seed import seed
from support_agent.tools import ToolDenied, run_tool

get_settings.cache_clear()


def test_tool_allowlist_blocks_refund_for_billing(tmp_path, monkeypatch):
    db_path = tmp_path / "tools.db"
    monkeypatch.setenv("DATABASE_PATH", str(db_path))
    get_settings.cache_clear()
    seed(db_path)
    try:
        run_tool(
            "issue_refund",
            {"order_id": "ord_00001", "amount": 10.0, "reason": "test"},
            category=TicketCategory.BILLING,
        )
        raise AssertionError("expected ToolDenied")
    except ToolDenied:
        pass


def test_get_customer_tool(tmp_path, monkeypatch):
    db_path = tmp_path / "tools2.db"
    monkeypatch.setenv("DATABASE_PATH", str(db_path))
    get_settings.cache_clear()
    seed(db_path)
    result = run_tool(
        "get_customer",
        {"customer_id": "cus_0001"},
        category=TicketCategory.ACCOUNT,
    )
    assert result["found"] is True
