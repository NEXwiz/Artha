"""Baseline Agent — direct API calls, no MCP, no memory, no anomaly detection."""
import json
import os
import time
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")

BASELINE_PROMPT = """You are a simple financial assistant. Answer the user's question about their transactions.
Format amounts as ₹X,XXX.XX. Be concise. Current date context: April 2026."""


def _load_transactions():
    with open(os.path.join(DATA_DIR, "mock_transactions.json")) as f:
        return json.load(f)


class BaselineAgent:
    """Simple single-chain agent with no MCP, no memory, no anomaly detection."""

    def __init__(self):
        api_key = os.getenv("GOOGLE_API_KEY", "")
        self.client = genai.Client(api_key=api_key)
        self.model = "gemini-2.5-flash"

    async def chat(self, user_message: str) -> dict:
        start_time = time.time()

        # Load all transaction data and dump it into context
        data = _load_transactions()
        txns = data["transactions"]["transaction"]

        # Summarize transactions for context (last 50 to fit in context)
        recent = txns[-50:]
        txn_text = "\n".join(
            f"- {t['txnTimestamp'][:10]} | {t['type']} | ₹{t['amount']:,.2f} | {t.get('merchant','N/A')} | {t.get('category','N/A')}"
            for t in recent
        )

        balance = data["summary"]["currentBalance"]
        prompt = f"""{BASELINE_PROMPT}

Account Balance: ₹{balance}
Recent Transactions (last 50):
{txn_text}

User Question: {user_message}"""

        response = self.client.models.generate_content(
            model=self.model,
            contents=prompt,
            config=types.GenerateContentConfig(temperature=0.7),
        )

        final_text = response.text or "I couldn't process that request."
        elapsed = round((time.time() - start_time) * 1000)

        return {
            "response": final_text,
            "tool_calls": [],
            "latency_ms": elapsed,
            "model": self.model,
        }
