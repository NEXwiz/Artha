"""Memory MCP Server — wraps Mem0 cloud for persistent agent memory."""
import json
import os
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("memory-server")

_client = None


def _get_client():
    global _client
    if _client is None:
        from mem0 import MemoryClient
        api_key = os.getenv("MEM0_API_KEY", "")
        if not api_key:
            raise RuntimeError("MEM0_API_KEY not set")
        _client = MemoryClient(api_key=api_key)
    return _client


@mcp.tool()
def remember(content: str, user_id: str = "artha_user_001") -> str:
    """Store a memory about the user (budget, preference, flagged merchant, etc).

    Args:
        content: The information to remember (e.g., 'User set grocery budget to 5000 per month')
        user_id: The user identifier
    """
    try:
        client = _get_client()
        messages = [{"role": "user", "content": content}]
        result = client.add(messages, user_id=user_id)
        return json.dumps({"status": "stored", "result": str(result)})
    except Exception as e:
        return json.dumps({"status": "error", "message": str(e)})


@mcp.tool()
def recall(query: str, user_id: str = "artha_user_001") -> str:
    """Search memories relevant to a query.

    Args:
        query: What to search for (e.g., 'grocery budget', 'flagged merchants')
        user_id: The user identifier
    """
    try:
        client = _get_client()
        results = client.search(query, user_id=user_id)
        memories = []
        if isinstance(results, dict) and "results" in results:
            memories = [{"id": m.get("id"), "memory": m.get("memory"),
                         "created_at": m.get("created_at")} for m in results["results"]]
        elif isinstance(results, list):
            memories = [{"id": m.get("id"), "memory": m.get("memory"),
                         "created_at": m.get("created_at")} for m in results]
        return json.dumps({"count": len(memories), "memories": memories})
    except Exception as e:
        return json.dumps({"count": 0, "memories": [], "error": str(e)})


@mcp.tool()
def get_all_memories(user_id: str = "artha_user_001") -> str:
    """Get all stored memories for a user.

    Args:
        user_id: The user identifier
    """
    try:
        client = _get_client()
        results = client.get_all(user_id=user_id)
        memories = []
        if isinstance(results, dict) and "results" in results:
            memories = [{"id": m.get("id"), "memory": m.get("memory"),
                         "created_at": m.get("created_at")} for m in results["results"]]
        elif isinstance(results, list):
            memories = [{"id": m.get("id"), "memory": m.get("memory"),
                         "created_at": m.get("created_at")} for m in results]
        return json.dumps({"count": len(memories), "memories": memories})
    except Exception as e:
        return json.dumps({"count": 0, "memories": [], "error": str(e)})


@mcp.tool()
def delete_memory(memory_id: str) -> str:
    """Delete a specific memory by ID.

    Args:
        memory_id: The memory ID to delete
    """
    try:
        client = _get_client()
        client.delete(memory_id)
        return json.dumps({"status": "deleted", "id": memory_id})
    except Exception as e:
        return json.dumps({"status": "error", "message": str(e)})


if __name__ == "__main__":
    mcp.run()
