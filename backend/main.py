"""Artha — Personal Finance Agent API."""
import json
import os
import sys
from contextlib import asynccontextmanager
from datetime import datetime

# Ensure both project root and backend dir are in path
_backend_dir = os.path.dirname(os.path.abspath(__file__))
_project_root = os.path.dirname(_backend_dir)
for p in [_project_root, _backend_dir]:
    if p not in sys.path:
        sys.path.insert(0, p)

from dotenv import load_dotenv
load_dotenv(os.path.join(_project_root, ".env"))
load_dotenv()

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from mcp_client.client import InlineMCPClient
from agent.mcp_agent import ArthaAgent
from agent.baseline_agent import BaselineAgent

# Global state
mcp_client = None
agent = None
baseline_agent = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global mcp_client, agent, baseline_agent
    mcp_client = InlineMCPClient()
    await mcp_client.connect()
    agent = ArthaAgent(mcp_client)
    baseline_agent = BaselineAgent()
    print("[Artha] Agent initialized with InlineMCPClient")
    yield
    await mcp_client.close()


app = FastAPI(
    title="Artha — Personal Finance Agent",
    description="AI-powered personal finance agent for Indian users",
    version="1.0.0",
    lifespan=lifespan,
)

frontend_url = os.getenv("FRONTEND_URL", "http://localhost:5173")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[frontend_url, "http://localhost:5173", "http://localhost:3000", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    message: str
    user_id: str = "artha_user_001"
    use_baseline: bool = False


class ChatResponse(BaseModel):
    response: str
    tool_calls: list = []
    latency_ms: int = 0
    model: str = ""


class BudgetRequest(BaseModel):
    category: str
    amount: float
    period: str = "monthly"


@app.get("/")
def root():
    return {"name": "Artha", "status": "running", "version": "1.0.0"}


@app.get("/api/health")
def health():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}


@app.post("/api/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    try:
        if req.use_baseline:
            result = await baseline_agent.chat(req.message)
        else:
            result = await agent.chat(req.message, req.user_id)
        return ChatResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/transactions")
async def get_transactions(
    start_date: str = "2026-02-01", end_date: str = "2026-04-30",
    category: str = "", merchant: str = "",
):
    try:
        result = await mcp_client.call_tool("get_transactions", {
            "start_date": start_date, "end_date": end_date,
            "category": category, "merchant": merchant,
        })
        return json.loads(result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/spending-summary")
async def spending_summary(
    start_date: str = "2026-02-01", end_date: str = "2026-04-30",
    group_by: str = "category",
):
    try:
        result = await mcp_client.call_tool("get_spending_summary", {
            "start_date": start_date, "end_date": end_date, "group_by": group_by,
        })
        return json.loads(result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/account")
async def account_summary():
    try:
        result = await mcp_client.call_tool("get_account_summary", {})
        return json.loads(result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/anomalies")
async def anomalies(start_date: str = "2026-02-01", end_date: str = "2026-04-30"):
    try:
        result = await mcp_client.call_tool("detect_anomalies", {
            "start_date": start_date, "end_date": end_date,
        })
        return json.loads(result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/memories")
async def get_memories(user_id: str = "artha_user_001"):
    try:
        result = await mcp_client.call_tool("get_all_memories", {"user_id": user_id})
        return json.loads(result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/memories/{memory_id}")
async def delete_memory(memory_id: str):
    try:
        result = await mcp_client.call_tool("delete_memory", {"memory_id": memory_id})
        return json.loads(result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/budgets")
async def get_budgets():
    try:
        result = await mcp_client.call_tool("get_all_budgets", {})
        return json.loads(result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/budgets")
async def set_budget(req: BudgetRequest):
    try:
        result = await mcp_client.call_tool("set_budget", {
            "category": req.category, "amount": req.amount, "period": req.period,
        })
        return json.loads(result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/budgets/{category}")
async def delete_budget(category: str):
    try:
        result = await mcp_client.call_tool("delete_budget", {"category": category})
        return json.loads(result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/benchmark")
async def run_benchmark():
    questions_path = os.path.join(os.path.dirname(__file__), "eval", "questions.json")
    if not os.path.exists(questions_path):
        raise HTTPException(status_code=404, detail="Benchmark questions not found")

    with open(questions_path) as f:
        questions = json.load(f)

    results = []
    for q in questions[:5]:
        mcp_result = await agent.chat(q["question"])
        agent.reset_history()
        baseline_result = await baseline_agent.chat(q["question"])

        results.append({
            "question": q["question"],
            "category": q.get("category", ""),
            "mcp_response": mcp_result["response"][:200],
            "mcp_latency_ms": mcp_result["latency_ms"],
            "mcp_tool_calls": len(mcp_result["tool_calls"]),
            "baseline_response": baseline_result["response"][:200],
            "baseline_latency_ms": baseline_result["latency_ms"],
        })

    return {"results": results, "count": len(results)}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
