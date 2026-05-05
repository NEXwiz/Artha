"""Setu Account Aggregator MCP Server — exposes transaction data as MCP tools."""
import json
import os
from datetime import datetime
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("setu-transactions")

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")


def _load_data():
    with open(os.path.join(DATA_DIR, "mock_transactions.json"), "r") as f:
        return json.load(f)


def _load_categories():
    with open(os.path.join(DATA_DIR, "categories.json"), "r") as f:
        return json.load(f)


def _parse_date(date_str: str) -> datetime:
    for fmt in ("%Y-%m-%d", "%Y-%m-%dT%H:%M:%S+05:30", "%Y-%m-%dT%H:%M:%S"):
        try:
            return datetime.strptime(date_str, fmt)
        except ValueError:
            continue
    raise ValueError(f"Cannot parse date: {date_str}")


@mcp.tool()
def get_transactions(
    start_date: str = "2026-02-01",
    end_date: str = "2026-04-30",
    category: str = "",
    merchant: str = "",
    min_amount: float = 0,
    max_amount: float = 999999,
    txn_type: str = "",
) -> str:
    """Fetch filtered bank/UPI transactions.

    Args:
        start_date: Start date in YYYY-MM-DD format
        end_date: End date in YYYY-MM-DD format
        category: Filter by category (e.g., 'Food & Dining', 'Groceries')
        merchant: Filter by merchant name (partial match)
        min_amount: Minimum transaction amount
        max_amount: Maximum transaction amount
        txn_type: Filter by DEBIT or CREDIT
    """
    data = _load_data()
    txns = data["transactions"]["transaction"]
    start = _parse_date(start_date)
    end = _parse_date(end_date)

    results = []
    for t in txns:
        ts = _parse_date(t["txnTimestamp"][:19])
        if ts < start or ts > end:
            continue
        if category and t.get("category", "").lower() != category.lower():
            continue
        if merchant and merchant.lower() not in t.get("merchant", "").lower():
            continue
        if t["amount"] < min_amount or t["amount"] > max_amount:
            continue
        if txn_type and t["type"] != txn_type.upper():
            continue
        results.append(t)

    return json.dumps({
        "count": len(results),
        "transactions": results[:50],
        "total_results": len(results),
    })


@mcp.tool()
def get_spending_summary(
    start_date: str = "2026-02-01",
    end_date: str = "2026-04-30",
    group_by: str = "category",
) -> str:
    """Get aggregated spending summary.

    Args:
        start_date: Start date in YYYY-MM-DD format
        end_date: End date in YYYY-MM-DD format
        group_by: Group results by 'category', 'merchant', or 'month'
    """
    data = _load_data()
    txns = data["transactions"]["transaction"]
    start = _parse_date(start_date)
    end = _parse_date(end_date)

    debits = []
    for t in txns:
        ts = _parse_date(t["txnTimestamp"][:19])
        if ts < start or ts > end and t["type"] == "DEBIT":
            continue
        if t["type"] == "DEBIT":
            debits.append(t)

    summary = {}
    for t in debits:
        if group_by == "category":
            key = t.get("category", "Uncategorized")
        elif group_by == "merchant":
            key = t.get("merchant", "Unknown")
        elif group_by == "month":
            key = t["txnTimestamp"][:7]
        else:
            key = t.get("category", "Uncategorized")

        if key not in summary:
            summary[key] = {"total": 0, "count": 0, "transactions": []}
        summary[key]["total"] = round(summary[key]["total"] + t["amount"], 2)
        summary[key]["count"] += 1

    total_spent = round(sum(v["total"] for v in summary.values()), 2)
    return json.dumps({
        "period": f"{start_date} to {end_date}",
        "total_spent": total_spent,
        "breakdown": {k: {"total": v["total"], "count": v["count"]} for k, v in sorted(summary.items(), key=lambda x: -x[1]["total"])},
    })


@mcp.tool()
def get_account_summary() -> str:
    """Get current account summary including balance and profile info."""
    data = _load_data()
    return json.dumps({
        "account_holder": data["profile"]["holders"][0]["name"],
        "account_type": data["summary"]["type"],
        "bank_branch": data["summary"]["branch"],
        "ifsc": data["summary"]["ifscCode"],
        "current_balance": data["summary"]["currentBalance"],
        "currency": data["summary"]["currency"],
        "status": data["summary"]["status"],
        "masked_account": data["maskedAccountNumber"],
    })


@mcp.tool()
def detect_anomalies(
    start_date: str = "2026-02-01",
    end_date: str = "2026-04-30",
    threshold_multiplier: float = 2.5,
) -> str:
    """Detect unusual/anomalous transactions based on spending patterns.

    Args:
        start_date: Start date in YYYY-MM-DD
        end_date: End date in YYYY-MM-DD
        threshold_multiplier: Flag transactions this many times above category average
    """
    data = _load_data()
    txns = data["transactions"]["transaction"]
    start = _parse_date(start_date)
    end = _parse_date(end_date)

    debits = [t for t in txns if t["type"] == "DEBIT"
              and start <= _parse_date(t["txnTimestamp"][:19]) <= end]

    # Calculate category averages
    cat_amounts = {}
    for t in debits:
        cat = t.get("category", "Other")
        cat_amounts.setdefault(cat, []).append(t["amount"])

    cat_avg = {k: sum(v) / len(v) for k, v in cat_amounts.items()}

    anomalies = []
    for t in debits:
        cat = t.get("category", "Other")
        avg = cat_avg.get(cat, 0)
        if avg > 0 and t["amount"] > avg * threshold_multiplier:
            anomalies.append({
                **t,
                "reason": f"Amount ₹{t['amount']:,.2f} is {t['amount']/avg:.1f}x the average of ₹{avg:,.2f} for {cat}",
            })
        # Late night transactions
        hour = int(t["txnTimestamp"][11:13])
        if hour >= 0 and hour <= 5 and t["amount"] > 1000:
            if t not in anomalies:
                anomalies.append({**t, "reason": f"Late night transaction at {hour}:00 for ₹{t['amount']:,.2f}"})

    anomalies.sort(key=lambda x: -x["amount"])
    return json.dumps({"anomaly_count": len(anomalies), "anomalies": anomalies[:20]})


@mcp.tool()
def search_transactions(query: str) -> str:
    """Search transactions by keyword in narration or merchant name.

    Args:
        query: Search keyword (e.g., 'swiggy', 'salary', 'UPI')
    """
    data = _load_data()
    txns = data["transactions"]["transaction"]
    q = query.lower()
    results = [t for t in txns if q in t.get("narration", "").lower()
               or q in t.get("merchant", "").lower()
               or q in t.get("category", "").lower()]
    return json.dumps({"count": len(results), "transactions": results[:30]})


if __name__ == "__main__":
    mcp.run()
