"""MCP Client Manager — connects to all MCP servers and aggregates tools."""
import json
import os
import sys

# Ensure backend dir is in path
_backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _backend_dir not in sys.path:
    sys.path.insert(0, _backend_dir)


class InlineMCPClient:
    """Client that calls tool functions directly (for deployed environments)."""

    def __init__(self):
        self._tools_map = {}
        self._all_tools = []

    async def connect(self):
        """Initialize tool mappings."""
        from mcp_servers import setu_server, memory_server, alerts_server

        self._tools_map = {
            "get_transactions": setu_server.get_transactions,
            "get_spending_summary": setu_server.get_spending_summary,
            "get_account_summary": setu_server.get_account_summary,
            "detect_anomalies": setu_server.detect_anomalies,
            "search_transactions": setu_server.search_transactions,
            "remember": memory_server.remember,
            "recall": memory_server.recall,
            "get_all_memories": memory_server.get_all_memories,
            "delete_memory": memory_server.delete_memory,
            "set_budget": alerts_server.set_budget,
            "check_budget": alerts_server.check_budget,
            "get_all_budgets": alerts_server.get_all_budgets,
            "delete_budget": alerts_server.delete_budget,
        }

        tool_descriptions = {
            "get_transactions": "Fetch filtered bank/UPI transactions by date, category, merchant, amount",
            "get_spending_summary": "Get aggregated spending summary grouped by category, merchant, or month",
            "get_account_summary": "Get current account summary including balance and profile",
            "detect_anomalies": "Detect unusual/anomalous transactions based on spending patterns",
            "search_transactions": "Search transactions by keyword in narration or merchant",
            "remember": "Store a memory about the user (budget, preference, flagged merchant)",
            "recall": "Search memories relevant to a query",
            "get_all_memories": "Get all stored memories for a user",
            "delete_memory": "Delete a specific memory by ID",
            "set_budget": "Set a budget limit for a spending category",
            "check_budget": "Check current spending against budget for a category",
            "get_all_budgets": "Get all active budget alerts with current spending status",
            "delete_budget": "Delete a budget alert for a category",
        }

        for name, desc in tool_descriptions.items():
            self._all_tools.append({
                "name": name, "description": desc,
                "input_schema": {}, "server": "inline",
            })
        print(f"[MCP] InlineMCPClient loaded {len(self._tools_map)} tools")

    async def call_tool(self, tool_name: str, arguments: dict = None) -> str:
        if arguments is None:
            arguments = {}
        fn = self._tools_map.get(tool_name)
        if fn is None:
            raise ValueError(f"Tool '{tool_name}' not found")
        result = fn(**arguments)
        return result if isinstance(result, str) else json.dumps(result)

    def get_all_tools(self) -> list[dict]:
        return self._all_tools

    def get_tools_for_llm(self) -> list[dict]:
        return [{
            "type": "function",
            "function": {"name": t["name"], "description": t["description"], "parameters": t.get("input_schema", {})},
        } for t in self._all_tools]

    async def close(self):
        pass
