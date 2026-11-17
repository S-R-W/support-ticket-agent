"""Seed SQLite with fake but realistic customers, orders, and ticket history."""

from __future__ import annotations

import random
from datetime import UTC, datetime, timedelta
from pathlib import Path

from support_agent.config import get_settings
from support_agent.db import db_session, init_db

FIRST = [
    "Ava", "Noah", "Mia", "Liam", "Zoe", "Ethan", "Iris", "Owen", "Nina", "Kai",
    "Jade", "Leo", "Nora", "Eli", "Ruby", "Max", "Clara", "Hugo", "Vera", "Jude",
]
LAST = [
    "Carter", "Nguyen", "Brooks", "Patel", "Rivera", "Kim", "Walsh", "Singh",
    "Garcia", "Chen", "Morris", "Ali", "Foster", "Lopez", "Reed", "Park",
]
PLANS = ["starter", "growth", "pro", "enterprise"]
PRODUCTS = [
    "CloudSync Pro Annual",
    "Inbox Shield Monthly",
    "Analytics Pack",
    "Team Seats (5)",
    "API Credits Bundle",
    "Priority Support Add-on",
    "Storage Expansion 1TB",
    "SSO Module",
]
STATUSES = ["paid", "paid", "paid", "shipped", "cancelled", "refunded"]
HISTORY_CATS = ["billing", "technical", "account", "refund", "other"]


def _email(first: str, last: str, n: int) -> str:
    return f"{first.lower()}.{last.lower()}{n}@example.com"


def _phone(n: int) -> str:
    return f"+1-555-{1000 + (n % 9000):04d}"


def seed(db_path: Path | None = None, *, customers: int = 200, orders: int = 500) -> Path:
    settings = get_settings()
    path = db_path or settings.db_path
    if path.exists():
        path.unlink()
    init_db(path)
    rng = random.Random(42)
    now = datetime.now(UTC)

    with db_session(path) as conn:
        for i in range(1, customers + 1):
            first = FIRST[i % len(FIRST)]
            last = LAST[i % len(LAST)]
            created = (now - timedelta(days=rng.randint(30, 900))).date().isoformat()
            conn.execute(
                "INSERT INTO customers VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    f"cus_{i:04d}",
                    f"{first} {last}",
                    _email(first, last, i),
                    _phone(i),
                    rng.choice(PLANS),
                    "active" if rng.random() > 0.05 else "paused",
                    created,
                ),
            )

        for i in range(1, orders + 1):
            cust_i = ((i - 1) % customers) + 1
            amount = round(rng.choice([9.99, 29.0, 49.0, 79.0, 120.0, 199.0, 249.0, 399.0]), 2)
            created = (now - timedelta(days=rng.randint(1, 400))).date().isoformat()
            conn.execute(
                "INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    f"ord_{i:05d}",
                    f"cus_{cust_i:04d}",
                    rng.choice(PRODUCTS),
                    amount,
                    "USD",
                    rng.choice(STATUSES),
                    created,
                ),
            )

        for i in range(1, 121):
            cust_i = ((i - 1) % customers) + 1
            created = (now - timedelta(days=rng.randint(10, 500))).date().isoformat()
            cat = HISTORY_CATS[i % len(HISTORY_CATS)]
            conn.execute(
                "INSERT INTO ticket_history VALUES (?, ?, ?, ?, ?, ?)",
                (
                    f"hist_{i:04d}",
                    f"cus_{cust_i:04d}",
                    cat,
                    rng.choice(["closed", "closed", "escalated"]),
                    f"Prior {cat} case resolved for customer {cust_i:04d}",
                    created,
                ),
            )

    return path


def main() -> None:
    path = seed()
    print(f"Seeded database at {path}")


if __name__ == "__main__":
    main()
