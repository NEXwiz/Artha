"""MCP-powered Artha Agent — uses MCP tools via client manager."""
import json
import os
import time
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()

from agent.prompts import SYSTEM_PROMPT

# Tool declarations for Gemini function calling
TOOL_DECLARATIONS = [
    types.FunctionDeclaration(
        name="get_transactions",
        description="Fetch filtered bank/UPI transactions by date range, category, merchant, amount range, and type.",
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={
                "start_date": types.Schema(type=types.Type.STRING, description="Start date YYYY-MM-DD"),
                "end_date": types.Schema(type=types.Type.STRING, description="End date YYYY-MM-DD"),
                "category": types.Schema(type=types.Type.STRING, description="Category filter"),
                "merchant": types.Schema(type=types.Type.STRING, description="Merchant name filter"),
                "min_amount": types.Schema(type=types.Type.NUMBER, description="Min amount"),
                "max_amount": types.Schema(type=types.Type.NUMBER, description="Max amount"),
                "txn_type": types.Schema(type=types.Type.STRING, description="DEBIT or CREDIT"),
            },
        ),
    ),
    types.FunctionDeclaration(
        name="get_spending_summary",
        description="Get aggregated spending summary grouped by category, merchant, or month.",
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={
                "start_date": types.Schema(type=types.Type.STRING, description="Start date YYYY-MM-DD"),
                "end_date": types.Schema(type=types.Type.STRING, description="End date YYYY-MM-DD"),
                "group_by": types.Schema(type=types.Type.STRING, description="category, merchant, or month"),
            },
        ),
    ),
    types.FunctionDeclaration(
        name="get_account_summary",
        description="Get current account summary including balance and profile info.",
        parameters=types.Schema(type=types.Type.OBJECT, properties={}),
    ),
    types.FunctionDeclaration(
        name="detect_anomalies",
        description="Detect unusual/anomalous transactions based on spending patterns.",
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={
                "start_date": types.Schema(type=types.Type.STRING, description="Start date YYYY-MM-DD"),
                "end_date": types.Schema(type=types.Type.STRING, description="End date YYYY-MM-DD"),
                "threshold_multiplier": types.Schema(type=types.Type.NUMBER, description="Anomaly threshold multiplier"),
            },
        ),
    ),
    types.FunctionDeclaration(
        name="search_transactions",
        description="Search transactions by keyword in narration or merchant name.",
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={"query": types.Schema(type=types.Type.STRING, description="Search keyword")},
            required=["query"],
        ),
    ),
    types.FunctionDeclaration(
        name="remember",
        description="Store a memory about the user such as budget preferences, flagged merchants, or financial goals.",
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={
                "content": types.Schema(type=types.Type.STRING, description="What to remember"),
                "user_id": types.Schema(type=types.Type.STRING, description="User ID"),
            },
            required=["content"],
        ),
    ),
    types.FunctionDeclaration(
        name="recall",
        description="Search past memories relevant to the current query.",
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={
                "query": types.Schema(type=types.Type.STRING, description="Memory search query"),
                "user_id": types.Schema(type=types.Type.STRING, description="User ID"),
            },
            required=["query"],
        ),
    ),
    types.FunctionDeclaration(
        name="set_budget",
        description="Set a budget limit for a spending category.",
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={
                "category": types.Schema(type=types.Type.STRING, description="Spending category"),
                "amount": types.Schema(type=types.Type.NUMBER, description="Budget limit in rupees"),
                "period": types.Schema(type=types.Type.STRING, description="monthly or weekly"),
            },
            required=["category", "amount"],
        ),
    ),
    types.FunctionDeclaration(
        name="check_budget",
        description="Check current spending against budget for a category.",
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={"category": types.Schema(type=types.Type.STRING, description="Category to check")},
            required=["category"],
        ),
    ),
    types.FunctionDeclaration(
        name="get_all_budgets",
        description="Get all active budget alerts with current spending status.",
        parameters=types.Schema(type=types.Type.OBJECT, properties={}),
    ),
    types.FunctionDeclaration(
        name="delete_budget",
        description="Delete a budget alert for a category.",
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={"category": types.Schema(type=types.Type.STRING, description="Category")},
            required=["category"],
        ),
    ),
]


class ArthaAgent:
    """Main Artha agent powered by Gemini + MCP tools."""

    def __init__(self, mcp_client):
        self.mcp_client = mcp_client
        api_key = os.getenv("GOOGLE_API_KEY", "")
        self.client = genai.Client(api_key=api_key)
        self.model = "gemini-2.5-flash"
        self.chat_history = []

    async def chat(self, user_message: str, user_id: str = "artha_user_001") -> dict:
        """Process a user message and return agent response with metrics."""
        start_time = time.time()
        tool_calls_made = []

        # Build conversation with system prompt
        tools = types.Tool(function_declarations=TOOL_DECLARATIONS)
        config = types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            tools=[tools],
            temperature=0.7,
        )

        self.chat_history.append(types.Content(
            role="user", parts=[types.Part.from_text(text=user_message)]
        ))

        # Agentic loop — keep calling until no more tool calls
        max_iterations = 8
        for _ in range(max_iterations):
            response = self.client.models.generate_content(
                model=self.model,
                contents=self.chat_history,
                config=config,
            )

            # Check for function calls
            has_function_call = False
            if response.candidates and response.candidates[0].content:
                parts = response.candidates[0].content.parts or []
                func_call_parts = [p for p in parts if p.function_call]
                if func_call_parts:
                    has_function_call = True
                    # Add assistant response to history
                    self.chat_history.append(response.candidates[0].content)

                    # Execute each function call
                    func_response_parts = []
                    for part in func_call_parts:
                        fc = part.function_call
                        tool_name = fc.name
                        args = dict(fc.args) if fc.args else {}

                        try:
                            result = await self.mcp_client.call_tool(tool_name, args)
                            tool_calls_made.append({"tool": tool_name, "args": args, "success": True})
                        except Exception as e:
                            result = json.dumps({"error": str(e)})
                            tool_calls_made.append({"tool": tool_name, "args": args, "success": False, "error": str(e)})

                        func_response_parts.append(
                            types.Part.from_function_response(
                                name=tool_name,
                                response={"result": result},
                            )
                        )

                    self.chat_history.append(types.Content(
                        role="user", parts=func_response_parts
                    ))
                    continue

            # No function calls — we have the final response
            if not has_function_call:
                break

        # Extract final text
        final_text = ""
        if response.candidates and response.candidates[0].content:
            for part in response.candidates[0].content.parts or []:
                if part.text:
                    final_text += part.text

        self.chat_history.append(types.Content(
            role="model", parts=[types.Part.from_text(text=final_text)]
        ))

        elapsed = round((time.time() - start_time) * 1000)

        return {
            "response": final_text,
            "tool_calls": tool_calls_made,
            "latency_ms": elapsed,
            "model": self.model,
        }

    def reset_history(self):
        self.chat_history = []
