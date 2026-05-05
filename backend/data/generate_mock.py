"""Generate realistic Indian mock transaction data following Setu AA DEPOSIT schema."""
import json, random, os
from datetime import datetime, timedelta

MERCHANTS = {
    "Food & Dining": [("Swiggy", 150, 800), ("Zomato", 200, 900), ("Dominos", 300, 700),
                      ("Starbucks", 250, 600), ("KFC", 200, 500), ("Haldirams", 100, 400),
                      ("Chai Point", 50, 200), ("Barbeque Nation", 800, 2500)],
    "Groceries": [("BigBasket", 400, 3000), ("Blinkit", 100, 1500), ("DMart", 500, 4000),
                  ("Zepto", 80, 800), ("JioMart", 200, 2500)],
    "Shopping": [("Amazon", 300, 8000), ("Flipkart", 500, 10000), ("Myntra", 400, 5000),
                 ("Nykaa", 200, 3000), ("Croma", 2000, 25000)],
    "Transport": [("Uber", 100, 500), ("Ola", 80, 450), ("Rapido", 30, 200),
                  ("Delhi Metro", 20, 60), ("Indian Oil", 500, 3000)],
    "Bills & Utilities": [("Jio", 239, 999), ("Airtel", 199, 799), ("Electricity Board", 800, 3500),
                          ("Tata Power", 600, 2000), ("Mahanagar Gas", 300, 1200)],
    "Entertainment": [("Netflix", 199, 649), ("Hotstar", 149, 299), ("Spotify", 119, 179),
                      ("BookMyShow", 200, 800), ("PVR Cinemas", 250, 600)],
    "Health": [("Apollo Pharmacy", 100, 2000), ("Pharmeasy", 150, 1500), ("1mg", 80, 800),
               ("Cult.fit", 500, 1500), ("Dr Lal PathLabs", 300, 2500)],
    "Education": [("Udemy", 399, 3499), ("Coursera", 2000, 5000), ("Unacademy", 500, 3000)],
}

def generate():
    random.seed(42)
    txns = []
    balance = 200000.00
    start = datetime(2026, 2, 1)
    end = datetime(2026, 4, 30)
    day = start
    txn_id = 1000

    # Add salary credits
    for month in [2, 3, 4]:
        salary_date = datetime(2026, month, 1, 9, 0, 0)
        balance += 65000
        txns.append({
            "txnId": f"TXN{txn_id:08d}", "narration": "NEFT/Salary/TechCorp India",
            "type": "CREDIT", "amount": 65000.00, "currentBalance": round(balance, 2),
            "txnTimestamp": salary_date.isoformat() + "+05:30",
            "category": "Income", "merchant": "TechCorp India"
        })
        txn_id += 1

    # Generate daily transactions
    while day <= end:
        num_txns = random.randint(1, 5)
        for _ in range(num_txns):
            cat = random.choice(list(MERCHANTS.keys()))
            merchant_name, lo, hi = random.choice(MERCHANTS[cat])
            amount = round(random.uniform(lo, hi), 2)
            hour = random.randint(7, 22)
            minute = random.randint(0, 59)
            ts = day.replace(hour=hour, minute=minute)
            balance -= amount
            txns.append({
                "txnId": f"TXN{txn_id:08d}", "narration": f"UPI/{merchant_name}",
                "type": "DEBIT", "amount": amount, "currentBalance": round(balance, 2),
                "txnTimestamp": ts.isoformat() + "+05:30",
                "category": cat, "merchant": merchant_name
            })
            txn_id += 1
        day += timedelta(days=1)

    # Inject 4 anomalous transactions
    anomalies = [
        (datetime(2026, 2, 15, 14, 30), "Croma", "Shopping", 45000),
        (datetime(2026, 3, 8, 23, 45), "Unknown Merchant", "Shopping", 28000),
        (datetime(2026, 3, 22, 3, 15), "International Wire", "Transfer", 52000),
        (datetime(2026, 4, 10, 11, 0), "Barbeque Nation", "Food & Dining", 12500),
    ]
    for ts, merchant, cat, amount in anomalies:
        balance -= amount
        txns.append({
            "txnId": f"TXN{txn_id:08d}", "narration": f"UPI/{merchant}",
            "type": "DEBIT", "amount": float(amount), "currentBalance": round(balance, 2),
            "txnTimestamp": ts.isoformat() + "+05:30",
            "category": cat, "merchant": merchant, "is_anomaly": True
        })
        txn_id += 1

    txns.sort(key=lambda x: x["txnTimestamp"])

    account = {
        "type": "deposit", "maskedAccountNumber": "XXXX XXXX 4523",
        "linkRefNumber": "SETU-AA-MOCK-001",
        "profile": {"holders": [{"name": "Vaibhav Gupta", "dob": "1997-06-15", "mobile": "+91-98XXXXX890"}]},
        "summary": {"type": "SAVINGS", "branch": "Koramangala", "ifscCode": "HDFC0001234",
                     "currency": "INR", "currentBalance": str(round(balance, 2)),
                     "balanceDateTime": "2026-04-30T23:59:59+05:30", "status": "ACTIVE"},
        "transactions": {"startDate": "2026-02-01", "endDate": "2026-04-30", "transaction": txns}
    }

    out = os.path.join(os.path.dirname(__file__), "mock_transactions.json")
    with open(out, "w") as f:
        json.dump(account, f, indent=2)
    print(f"Generated {len(txns)} transactions -> {out}")

if __name__ == "__main__":
    generate()
