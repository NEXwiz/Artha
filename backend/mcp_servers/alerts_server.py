"""Alerts MCP Server — budget tracking and alerts via SQLite."""
import json
import os
import sqlite3
from datetime import datetime
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("alerts-server")

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "budgets.db")


def _get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("""CREATE TABLE IF NOT EXISTS budgets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        category TEXT UNIQUE NOT NULL,
        amount REAL NOT NULL,
        period TEXT NOT NULL DEFAULT 'monthly',
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )""")
    conn.commit()
    return conn


def _get_current_spend(category: str) -> float:
    """Get current month spending for a category from transaction data."""
    data_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "mock_transactions.json")
    with open(data_path) as f:
        data = json.load(f)
    now = datetime(2026, 4, 15)  # Mock "current" date within our data range
    month_start = now.replace(day=1)
    total = 0
    for t in data["transactions"]["transaction"]:
        if t["type"] != "DEBIT":
            continue
        ts = datetime.fromisoformat(t["txnTimestamp"][:19])
        if ts >= month_start and ts <= now:
            if t.get("category", "").lower() == category.lower():
                total += t["amount"]
    return round(total, 2)


@mcp.tool()
def set_budget(category: str, amount: float, period: str = "monthly") -> str:
    """Set a budget limit for a spending category.

    Args:
        category: The spending category (e.g., 'Food & Dining', 'Groceries', 'Shopping')
        amount: Budget limit in rupees
        period: Budget period — 'monthly' or 'weekly'
    """
    conn = _get_db()
    now = datetime.now().isoformat()
    try:
        conn.execute(
            "INSERT INTO budgets (category, amount, period, created_at, updated_at) VALUES (?, ?, ?, ?, ?)"
            " ON CONFLICT(category) DO UPDATE SET amount=?, period=?, updated_at=?",
            (category, amount, period, now, now, amount, period, now),
        )
        conn.commit()
        current_spend = _get_current_spend(category)
        pct = round((current_spend / amount) * 100, 1) if amount > 0 else 0
        status = "over_budget" if current_spend > amount else "within_budget"
        return json.dumps({
            "status": "budget_set", "category": category, "limit": amount,
            "period": period, "current_spend": current_spend,
            "percentage_used": pct, "budget_status": status,
        })
    finally:
        conn.close()


@mcp.tool()
def check_budget(category: str) -> str:
    """Check current spending against budget for a category.

    Args:
        category: The spending category to check
    """
    conn = _get_db()
    try:
        row = conn.execute("SELECT * FROM budgets WHERE LOWER(category)=LOWER(?)", (category,)).fetchone()
        if not row:
            return json.dumps({"status": "no_budget", "message": f"No budget set for '{category}'"})
        current_spend = _get_current_spend(category)
        limit = row["amount"]
        remaining = round(limit - current_spend, 2)
        pct = round((current_spend / limit) * 100, 1) if limit > 0 else 0
        status = "over_budget" if current_spend > limit else ("warning" if pct > 80 else "within_budget")
        return json.dumps({
            "category": category, "limit": limit, "period": row["period"],
            "current_spend": current_spend, "remaining": remaining,
            "percentage_used": pct, "status": status,
        })
    finally:
        conn.close()


@mcp.tool()
def get_all_budgets() -> str:
    """Get all active budget alerts with current spending status."""
    conn = _get_db()
    try:
        rows = conn.execute("SELECT * FROM budgets ORDER BY category").fetchall()
        budgets = []
        for row in rows:
            current_spend = _get_current_spend(row["category"])
            limit = row["amount"]
            pct = round((current_spend / limit) * 100, 1) if limit > 0 else 0
            budgets.append({
                "id": row["id"], "category": row["category"],
                "limit": limit, "period": row["period"],
                "current_spend": current_spend,
                "remaining": round(limit - current_spend, 2),
                "percentage_used": pct,
                "status": "over_budget" if current_spend > limit else ("warning" if pct > 80 else "within_budget"),
            })
        return json.dumps({"count": len(budgets), "budgets": budgets})
    finally:
        conn.close()


@mcp.tool()
def delete_budget(category: str) -> str:
    """Delete a budget alert for a category.

    Args:
        category: The category to remove budget for
    """
    conn = _get_db()
    try:
        result = conn.execute("DELETE FROM budgets WHERE LOWER(category)=LOWER(?)", (category,))
        conn.commit()
        if result.rowcount > 0:
            return json.dumps({"status": "deleted", "category": category})
        return json.dumps({"status": "not_found", "message": f"No budget found for '{category}'"})
    finally:
        conn.close()


if __name__ == "__main__":
    mcp.run()
