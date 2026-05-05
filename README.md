# 🪙 Artha — Personal Finance Agent

> A privacy-first AI agent for Indian users that connects to bank and UPI transaction data, lets users ask natural language questions about their money, detects spending anomalies, and manages budget alerts.

![Python](https://img.shields.io/badge/Python-3.10-blue) ![FastAPI](https://img.shields.io/badge/FastAPI-0.115-green) ![React](https://img.shields.io/badge/React-19-61dafb) ![MCP](https://img.shields.io/badge/MCP-1.9-purple) ![Gemini](https://img.shields.io/badge/Gemini_2.5_Flash-AI-orange) ![Mem0](https://img.shields.io/badge/Mem0-Memory-teal)

## What It Does

Ask Artha questions like:
- *"How much did I spend on food last month?"*
- *"Any unusual transactions this week?"*
- *"Am I over my grocery budget?"*
- *"Set a budget of ₹5000 for groceries"*

Artha fetches your transaction data, analyzes it, and responds in clean natural language with **₹ amounts and actionable suggestions**. It remembers context across sessions — budgets you set last week are still known today.

## Architecture

```
┌─────────────────────────────────────────────────────┐
│                  React Frontend (Vercel)             │
│  ┌──────────┐  ┌──────────────┐  ┌──────────────┐   │
│  │ 💬 Chat  │  │ 📊 Dashboard │  │ 🧠 Memory    │   │
│  └────┬─────┘  └──────┬───────┘  └──────┬───────┘   │
└───────┼───────────────┼──────────────────┼───────────┘
        │               │                  │
        ▼               ▼                  ▼
┌─────────────────────────────────────────────────────┐
│              FastAPI Backend (Render)                │
│  ┌─────────────────────────────────────────────┐    │
│  │          Gemini 2.5 Flash Agent              │    │
│  │     (Function calling + Agentic loop)        │    │
│  └──────────────────┬──────────────────────────┘    │
│                     │ MCP Protocol                   │
│  ┌──────────┐  ┌────┴──────┐  ┌──────────────┐      │
│  │ 🏦 Setu  │  │ 🧠 Memory │  │ 🔔 Alerts    │      │
│  │MCP Server│  │MCP Server │  │ MCP Server   │      │
│  └────┬─────┘  └─────┬─────┘  └──────┬───────┘      │
└───────┼──────────────┼───────────────┼───────────────┘
        │              │               │
        ▼              ▼               ▼
   Mock Data      Mem0 Cloud       SQLite DB
  (Setu AA)      (Persistent)     (Budgets)
```

## Why MCP Instead of Direct API Calls?

**MCP (Model Context Protocol)** is the architectural backbone of this project. Here's why:

| Aspect | Direct API Calls | MCP Architecture |
|--------|-----------------|------------------|
| **Tool Discovery** | Hard-coded in agent | Auto-discovered via `list_tools()` |
| **Schema Validation** | Manual | Protocol-enforced JSON Schema |
| **Hot-swappable** | Requires code changes | Swap servers without touching agent |
| **Reusability** | Tied to this agent | Any MCP client can use these servers |
| **Testability** | Mock the entire API | Mock at the MCP server level |
| **Separation of Concerns** | Agent knows API details | Agent only knows tool interfaces |

The agent doesn't know *how* transactions are fetched or *where* memories are stored. It only knows tool names and schemas. This means you could swap the Setu mock data for a real Setu AA API connection by changing one server file — the agent code doesn't change at all.

## MCP Servers

### 🏦 Setu Transaction Server (`setu_server.py`)
5 tools: `get_transactions`, `get_spending_summary`, `get_account_summary`, `detect_anomalies`, `search_transactions`

### 🧠 Memory Server (`memory_server.py`)
4 tools: `remember`, `recall`, `get_all_memories`, `delete_memory`

### 🔔 Alerts Server (`alerts_server.py`)
4 tools: `set_budget`, `check_budget`, `get_all_budgets`, `delete_budget`

**Total: 13 MCP tools** exposed across 3 servers.

## Data Source

Uses **pre-generated mock transaction data** following the **Setu Account Aggregator DEPOSIT FI schema**:
- **272 transactions** spanning Feb–Apr 2026
- **60+ Indian merchants** across 10 categories (Swiggy, Zomato, BigBasket, Amazon, Uber, Jio, Netflix, etc.)
- **4 injected anomalies** for anomaly detection testing
- **3 salary credits** (₹65,000/month from TechCorp India)
- Realistic UPI narrations and timestamp patterns

The Setu MCP server is designed to swap between mock data and real Setu AA sandbox with a config flag.

## Tech Stack

| Component | Technology |
|-----------|-----------|
| **LLM** | Google Gemini 2.5 Flash |
| **Agent Framework** | Gemini function calling + custom agentic loop |
| **Tool Protocol** | MCP (Model Context Protocol) Python SDK |
| **Memory** | Mem0 Cloud |
| **Backend** | FastAPI + Uvicorn |
| **Frontend** | React 19 + Vite + Recharts |
| **Budget Storage** | SQLite |
| **Deployment** | Render (backend) + Vercel (frontend) |

## Setup & Run Locally

### Prerequisites
- Python 3.10+
- Node.js 18+
- Google Gemini API key
- Mem0 Cloud API key ([app.mem0.ai](https://app.mem0.ai))

### 1. Clone & Setup

```bash
git clone <your-repo-url>
cd "Personal Finance Agent"

# Create .env from template
cp .env.example .env
# Edit .env and add your API keys:
# GOOGLE_API_KEY=your-gemini-key
# MEM0_API_KEY=your-mem0-key
```

### 2. Backend

```bash
python -m venv .venv
.venv\Scripts\Activate.ps1   # Windows
# source .venv/bin/activate  # Linux/Mac

pip install -r backend/requirements.txt
cd backend
python -m uvicorn main:app --reload --port 8000
```

### 3. Frontend

```bash
cd frontend
npm install
npm run dev
```

Visit `http://localhost:5173` — the app connects to the backend at `localhost:8000`.

## Deployment

### Backend → Render
1. Push to GitHub
2. Create a new **Web Service** on Render
3. Set **Build Command**: `pip install -r backend/requirements.txt`
4. Set **Start Command**: `cd backend && uvicorn main:app --host 0.0.0.0 --port $PORT`
5. Add env vars: `GOOGLE_API_KEY`, `MEM0_API_KEY`, `FRONTEND_URL`, `ENVIRONMENT=production`

### Frontend → Vercel
1. Import GitHub repo on Vercel
2. Set **Root Directory**: `frontend`
3. Add env var: `VITE_API_URL=https://your-render-url.onrender.com`

## Evaluation: MCP Agent vs Baseline

The baseline agent is a simple single-chain LLM that dumps the last 50 transactions into context and answers directly — no MCP, no memory, no structured tool calls.

### How They Compare

| Capability | MCP Agent | Baseline Agent |
|-----------|-----------|---------------|
| **Data Access** | All 272 transactions via filtered tool calls | Last 50 transactions dumped into context |
| **Memory** | ✅ Persistent across sessions (Mem0) | ❌ No memory |
| **Anomaly Detection** | ✅ Structured analysis with thresholds | ❌ Not available |
| **Budget Tracking** | ✅ Persistent budgets with real-time checks | ❌ Not available |
| **Tool Calls** | Uses specific MCP tools per query | Zero — raw LLM inference only |
| **Latency** | Slightly higher (tool call overhead) | Slightly faster (single LLM call) |

> **Key difference**: The baseline agent can only answer basic spending questions using the last 50 transactions it sees in its context window. It can't remember budgets, detect anomalies with thresholds, or access older data. The MCP agent uses structured tool calls to query the full dataset precisely.
>
> Run `POST /api/benchmark` to generate your own live comparison numbers.

### Sample Benchmark Questions
1. "How much did I spend on food last month?" — MCP uses `get_spending_summary` with date filter
2. "Any unusual transactions?" — MCP uses `detect_anomalies` with configurable thresholds
3. "Am I over my grocery budget?" — MCP uses `check_budget` for exact % and remaining amount
4. "What's my average daily spending?" — MCP aggregates all 272 transactions; baseline approximates from 50

## Project Metrics

| Stat | Value |
|------|-------|
| **Total MCP Tools** | 13 |
| **MCP Servers** | 3 |
| **Mock Transactions** | 272 |
| **Indian Merchants** | 60+ |
| **Spending Categories** | 10 |
| **Benchmark Questions** | 20 |
| **Frontend Views** | 3 (Chat, Dashboard, Memory) |
| **API Endpoints** | 12 |
| **LLM Model** | Gemini 2.5 Flash |

## License

MIT
