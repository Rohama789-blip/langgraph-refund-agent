"""PostgreSQL-backed order and refund storage for serverless deployment."""
import os
from datetime import date, timedelta

import psycopg
from psycopg.rows import dict_row

DATABASE_URL = os.getenv("DATABASE_URL")


def _connect():
    if not DATABASE_URL:
        raise RuntimeError("DATABASE_URL is required. Configure a PostgreSQL database (for example, Neon).")
    return psycopg.connect(DATABASE_URL, row_factory=dict_row)


def seed_db():
    """Create schema and seed demo orders once; preserve subsequent changes."""
    today = date.today()
    with _connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                order_id TEXT PRIMARY KEY,
                customer_id TEXT NOT NULL,
                product TEXT NOT NULL,
                amount NUMERIC(12,2) NOT NULL,
                status TEXT NOT NULL,
                delivery_date DATE,
                refund_status TEXT NOT NULL DEFAULT 'none'
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS refunds (
                order_id TEXT PRIMARY KEY REFERENCES orders(order_id),
                request_id TEXT NOT NULL,
                amount NUMERIC(12,2) NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)
        count = conn.execute("SELECT COUNT(*) AS n FROM orders").fetchone()["n"]
        if count == 0:
            rows = []
            for i in range(1, 21):
                amount = [75, 120, 350, 40, 95][(i - 1) % 5]
                days = 15 if i == 4 else 1 if i in (2, 3) else 3
                refunded = i == 5
                rows.append((
                    f"ORD-{1000+i}", f"CUST-{100+i}", "Wireless Headphones",
                    amount, "refunded" if refunded else "delivered",
                    today - timedelta(days=days),
                    "refunded" if refunded else "none"
                ))
            with conn.cursor() as cur:
                cur.executemany("""
                    INSERT INTO orders
                    (order_id, customer_id, product, amount, status, delivery_date, refund_status)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (order_id) DO NOTHING
                """, rows)


def get_order(order_id: str):
    with _connect() as conn:
        row = conn.execute("SELECT * FROM orders WHERE order_id = %s", (order_id,)).fetchone()
    if row is None:
        return None
    result = dict(row)
    result["amount"] = float(result["amount"])
    result["delivery_date"] = result["delivery_date"].isoformat() if result["delivery_date"] else None
    return result


def issue_refund(order_id: str, request_id: str):
    """Atomically record one demo refund per order; no real payment is made."""
    with _connect() as conn:
        with conn.transaction():
            order = conn.execute(
                "SELECT * FROM orders WHERE order_id = %s FOR UPDATE", (order_id,)
            ).fetchone()
            if order is None:
                return {"success": False, "reason": "Order not found"}
            existing = conn.execute(
                "SELECT 1 FROM refunds WHERE order_id = %s", (order_id,)
            ).fetchone()
            if order["refund_status"] != "none" or existing:
                return {"success": False, "reason": "Order already refunded"}
            if order["status"] != "delivered":
                return {"success": False, "reason": "Order is not delivered"}
            amount = float(order["amount"])
            conn.execute(
                "INSERT INTO refunds (order_id, request_id, amount) VALUES (%s, %s, %s)",
                (order_id, request_id, amount)
            )
            conn.execute(
                "UPDATE orders SET refund_status = 'refunded', status = 'refunded' WHERE order_id = %s",
                (order_id,)
            )
            return {
                "success": True, "amount": amount, "order_id": order_id,
                "note": "Recorded in PostgreSQL demo ledger; no real payment was sent"
            }
