"""SQLite access for customers, orders, and ticket history."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from support_agent.config import get_settings
from support_agent.models import Customer, Order, TicketHistoryItem

SCHEMA = """
CREATE TABLE IF NOT EXISTS customers (
  customer_id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  email TEXT NOT NULL,
  phone TEXT,
  plan TEXT NOT NULL,
  account_status TEXT NOT NULL,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS orders (
  order_id TEXT PRIMARY KEY,
  customer_id TEXT NOT NULL,
  product TEXT NOT NULL,
  amount REAL NOT NULL,
  currency TEXT NOT NULL,
  status TEXT NOT NULL,
  created_at TEXT NOT NULL,
  FOREIGN KEY(customer_id) REFERENCES customers(customer_id)
);

CREATE TABLE IF NOT EXISTS ticket_history (
  ticket_id TEXT PRIMARY KEY,
  customer_id TEXT NOT NULL,
  category TEXT NOT NULL,
  status TEXT NOT NULL,
  summary TEXT NOT NULL,
  created_at TEXT NOT NULL,
  FOREIGN KEY(customer_id) REFERENCES customers(customer_id)
);

CREATE TABLE IF NOT EXISTS refunds (
  refund_id TEXT PRIMARY KEY,
  order_id TEXT NOT NULL,
  amount REAL NOT NULL,
  status TEXT NOT NULL,
  reason TEXT,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS escalations (
  escalation_id TEXT PRIMARY KEY,
  ticket_id TEXT NOT NULL,
  reason TEXT NOT NULL,
  status TEXT NOT NULL,
  created_at TEXT NOT NULL
);
"""


def connect(db_path: Path | None = None) -> sqlite3.Connection:
    path = db_path or get_settings().db_path
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    return conn


@contextmanager
def db_session(db_path: Path | None = None) -> Iterator[sqlite3.Connection]:
    conn = connect(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Path | None = None) -> None:
    with db_session(db_path) as conn:
        conn.executescript(SCHEMA)


def get_customer(customer_id: str, db_path: Path | None = None) -> Customer | None:
    with db_session(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM customers WHERE customer_id = ?", (customer_id,)
        ).fetchone()
    if not row:
        return None
    return Customer(**dict(row))


def get_orders(customer_id: str, db_path: Path | None = None) -> list[Order]:
    with db_session(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM orders WHERE customer_id = ? ORDER BY created_at DESC",
            (customer_id,),
        ).fetchall()
    return [Order(**dict(r)) for r in rows]


def get_ticket_history(customer_id: str, db_path: Path | None = None) -> list[TicketHistoryItem]:
    with db_session(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM ticket_history WHERE customer_id = ? ORDER BY created_at DESC",
            (customer_id,),
        ).fetchall()
    return [TicketHistoryItem(**dict(r)) for r in rows]


def issue_refund(
    order_id: str,
    amount: float,
    reason: str,
    *,
    status: str = "completed",
    db_path: Path | None = None,
) -> dict[str, Any]:
    import uuid
    from datetime import UTC, datetime

    refund_id = f"rf_{uuid.uuid4().hex[:10]}"
    created = datetime.now(UTC).isoformat()
    with db_session(db_path) as conn:
        order = conn.execute("SELECT * FROM orders WHERE order_id = ?", (order_id,)).fetchone()
        if not order:
            raise ValueError(f"Order not found: {order_id}")
        conn.execute(
            "INSERT INTO refunds (refund_id, order_id, amount, status, reason, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (refund_id, order_id, amount, status, reason, created),
        )
        if status == "completed":
            conn.execute(
                "UPDATE orders SET status = ? WHERE order_id = ?",
                ("refunded", order_id),
            )
    return {
        "refund_id": refund_id,
        "order_id": order_id,
        "amount": amount,
        "status": status,
        "reason": reason,
        "created_at": created,
    }


def escalate_ticket(
    ticket_id: str,
    reason: str,
    *,
    db_path: Path | None = None,
) -> dict[str, Any]:
    import uuid
    from datetime import UTC, datetime

    escalation_id = f"esc_{uuid.uuid4().hex[:10]}"
    created = datetime.now(UTC).isoformat()
    with db_session(db_path) as conn:
        conn.execute(
            "INSERT INTO escalations (escalation_id, ticket_id, reason, status, created_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (escalation_id, ticket_id, reason, "open", created),
        )
    return {
        "escalation_id": escalation_id,
        "ticket_id": ticket_id,
        "reason": reason,
        "status": "open",
        "created_at": created,
    }
