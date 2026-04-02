# Growth Stock Intelligence

> An AI-powered multi-agent research platform that gives investors a complete, data-driven picture of any growth stock — from macro climate to technical entry points — with a conversational AI chatbot to answer any market question, anytime.

<div align="center">

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110-green.svg)](https://fastapi.tiangolo.com)
[![Next.js 14](https://img.shields.io/badge/Next.js-14-black.svg)](https://nextjs.org)
[![LangGraph](https://img.shields.io/badge/LangGraph-multi--agent-purple.svg)](https://github.com/langchain-ai/langgraph)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

</div>

---

## What is this?

Making good investment decisions requires synthesising a huge amount of information — macroeconomic conditions, sector trends, company fundamentals, institutional analyst sentiment, and technical chart signals — all at once. Doing this manually takes hours per stock, every week.

**Growth Stock Intelligence** automates the entire research process. Six specialised AI agents run in parallel, each with a focused job, and their findings are synthesised into a single actionable report with clear **BUY / HOLD / WAIT** signals, precise entry zones, stop-losses, and 6-month price targets for every stock in your watchlist.

Alongside the analysis engine is a **Market Chatbot** — an AI assistant grounded in every report the system has ever generated. Ask it anything: *"Why is NVDA pulling back?"*, *"What's the macro backdrop right now?"*, *"Compare AVGO vs MU technically."* It retrieves relevant context from the report database (RAG), pulls live market data, and gives a direct, cited answer in seconds.

The goal is simple: give every investor access to the depth of research that was previously only available to professional fund managers.

---

## Dashboard Preview

### Market Overview & Watchlist Signals

```
┌─────────────────────────────────────────────────────────────────────────────┐
│ UNFAVOURABLE │ SPY $545.12 (-1.79%) │ QQQ $473.49 (-2.39%) │ VIX 27.4·FEAR │
│  Fed: HAWKISH · PAUSING   │  Yield Curve: NORMAL  │  SPY Trend: BELOW 200MA │
└─────────────────────────────────────────────────────────────────────────────┘

  S&P 500 (SPY)        NASDAQ (QQQ)          VIX            Environment
  $545.12  -1.79%      $473.49  -2.39%       27.44          UNFAVOURABLE
  3M: -8.4%            1M: -5.7%             [FEAR]         Fed: Hawkish · Pausing

  ▼ Macro Backdrop ──────────────────────────────────────────────────────────
  The current macro environment is challenging for growth stocks, with elevated
  VIX signalling fear and SPY trading below its 200-day moving average...

  Key Risks                          Key Tailwinds
  ▸ Geopolitical tensions            ▸ Resilient labour market (4.4% UE)
  ▸ Sticky inflation                 ▸ Normal yield curve shape
  ▸ Rate uncertainty                 ▸ Strong AI capex cycle

  ▼ Watchlist Signals ────────────────────────────────────────────────────────
  ┌────────────────────────────┐  ┌────────────────────────────┐
  │ NVDA  ·  WAIT              │  │ MU  ·  WAIT                │
  │ Entry:  $115 – $125        │  │ Entry:  $80 – $88          │
  │ Target: $165  │  RSI: 41   │  │ Target: $120  │  RSI: 38   │
  │ Stop:   $108               │  │ Stop:   $75                │
  │ SA: Bullish long-term      │  │ SA: Buy on weakness        │
  └────────────────────────────┘  └────────────────────────────┘
  ┌────────────────────────────┐  ┌────────────────────────────┐
  │ AVGO  ·  WAIT              │  │ NBIS  ·  HOLD              │
  │ Entry:  $155 – $168        │  │ Entry:  $18 – $22          │
  │ Target: $220  │  RSI: 44   │  │ Target: $35   │  RSI: 52   │
  └────────────────────────────┘  └────────────────────────────┘
```

### Technical Chart (per stock — 4 panels)

```
  NVDA — 60-day Candlestick + Indicators
  ┌─────────────────────────────────────────────────────────────┐
  │  EMA20 ── EMA50 ···  EMA200 ━━  │ Bollinger Bands ░░░░░   │  Price
  │  ████ Entry zone (green)         │ ▬ Stop-loss (red)        │  Panel
  ├─────────────────────────────────────────────────────────────┤
  │  ▐▌▌▌▐▐▌▌▐▌▐▌▐▐▐▌▌  Volume Bars │ SMA-20 overlay           │  Volume
  ├─────────────────────────────────────────────────────────────┤
  │  RSI(14): 41.2   ──── Oversold (30) · Overbought (70)      │  RSI
  ├─────────────────────────────────────────────────────────────┤
  │  MACD: -2.14  Signal: -1.87  Histogram: ▁▂▃▄  Bullish xo  │  MACD
  └─────────────────────────────────────────────────────────────┘
```

### Market Chatbot

```
  ┌─────────────────────────────────────────────────────────────┐
  │  💬 Market Chatbot — RAG-Grounded AI Assistant              │
  │  Ticker context: [ NVDA ▼ ]                                 │
  ├─────────────────────────────────────────────────────────────┤
  │  You: Why is NVDA pulling back?                             │
  │                                                             │
  │  AI:  Based on the NVDA Technical report from 2026-04-02,  │
  │       NVDA is testing the $115 support zone after breaking  │
  │       below EMA50. RSI at 41 indicates mild oversold        │
  │       conditions. The Macro report notes elevated VIX (27)  │
  │       and SPY below 200MA — broad market weakness is the    │
  │       dominant driver, not NVDA-specific news...            │
  │                                                             │
  │  Sources: [Technical — NVDA] [Macro — MARKET] [SA — NVDA]  │
  │                                                             │
  │  Suggested: What is NVDA's entry zone? │ EMA outlook?...   │
  ├─────────────────────────────────────────────────────────────┤
  │  [ Ask anything about the market... ]          [ Send ▶ ]  │
  └─────────────────────────────────────────────────────────────┘
```

### News Feed

```
  [ World & Market ]  [ Tech & Innovation ]

  ▸ Fed signals caution as tariff uncertainty clouds inflation outlook
    Bloomberg · Apr 2, 1:45 PM

  ▸ NVIDIA announces next-gen Blackwell Ultra GPU roadmap
    The Verge · Apr 2, 11:30 AM                              NVDA

  ▸ Micron beats Q2 estimates on AI HBM memory demand
    WSJ · Apr 1, 6:00 PM                                     MU
```

---

## System Architecture

### High-Level Flow

```
                        ┌─────────────────────────────┐
                        │       INVESTOR / USER        │
                        │  Opens dashboard, asks chat  │
                        └──────────────┬──────────────┘
                                       │
                        ┌──────────────▼──────────────┐
                        │      Next.js 14 Frontend      │
                        │  (dashboard, charts, chatbot) │
                        └──────────────┬──────────────┘
                                       │  REST / SSE
                        ┌──────────────▼──────────────┐
                        │     FastAPI Backend (8000)    │
                        │  POST /api/analyze            │
                        │  GET  /api/dashboard          │
                        │  POST /api/chat               │
                        └──────────────┬──────────────┘
                                       │
                        ┌──────────────▼──────────────┐
                        │    LangGraph Orchestrator     │
                        │   (StateGraph, 6 AI agents)  │
                        └──────┬───────────┬──────────┘
                               │           │
               ┌───────────────┘           └───────────────┐
               │  LAYER 1 (parallel)                        │
    ┌──────────▼─────────┐               ┌─────────────────▼──────┐
    │    Macro Agent     │               │     Sector Agent        │
    │ FRED + yfinance    │               │  ETF rotation (XLK,     │
    │ SPY/QQQ/VIX/Fed    │               │  SMH, XBI, XLY…)        │
    └──────────┬─────────┘               └─────────────────┬──────┘
               │                                           │
               └─────────────────┬─────────────────────────┘
                                  │  LAYER 2 (parallel)
             ┌────────────────────┼───────────────────────┐
             │                    │                        │
  ┌──────────▼──────┐  ┌──────────▼──────┐  ┌────────────▼────────┐
  │  Fundamental    │  │   SA Agent      │  │  Technical Agent    │
  │  Agent          │  │  Seeking Alpha  │  │  RSI, MACD, EMA,    │
  │  earnings, moat,│  │  analyst reads, │  │  Bollinger Bands,   │
  │  FCF, valuation │  │  ratings, news  │  │  support/resistance │
  └──────────┬──────┘  └──────────┬──────┘  └────────────┬────────┘
             └────────────────────┼───────────────────────┘
                                  │
                       ┌──────────▼──────────┐
                       │   Synthesis Agent   │
                       │ BUY / HOLD / WAIT   │
                       │ Entry zone          │
                       │ Stop-loss           │
                       │ 6-month target      │
                       │ Weekly report (md)  │
                       └──────────┬──────────┘
                                  │
               ┌──────────────────┼──────────────────────┐
               │                  │                       │
  ┌────────────▼──────┐  ┌────────▼──────────┐  ┌───────▼───────────┐
  │  Dashboard API    │  │  RAG Ingestion    │  │  Streamlit App    │
  │  /api/dashboard   │  │  ChromaDB vector  │  │  (port 8501)      │
  │  /api/market      │  │  store (embedded  │  │  Alt UI with      │
  │  /api/news        │  │  reports)         │  │  chatbot tab      │
  └───────────────────┘  └────────┬──────────┘  └───────────────────┘
                                  │
                       ┌──────────▼──────────┐
                       │   Chatbot Agent     │
                       │  OpenAI function-   │
                       │  calling + ChromaDB │
                       │  RAG retrieval      │
                       └─────────────────────┘
```

### Data Flow — Single Analysis Run

```
  User clicks "Run Analysis"
       │
       ▼
  POST /api/analyze  ──────────────────────────────────────────────────────┐
       │                                                                    │
       ▼                                                                    │ SSE stream
  LangGraph kicks off                                                       │ events back
       │                                                                    │ to browser
       ├─[parallel]─► Macro Agent ──────────► MacroOutput                  │
       │                 FRED: Fed rate,       spy_price, vix_level,        │
       │                 CPI, unemployment     growth_backdrop              │
       │                 yfinance: SPY/QQQ                                  │
       │                                                                    │
       ├─[parallel]─► Sector Agent ─────────► SectorOutput                 │
       │                 yfinance ETFs:         strongest/weakest sectors,   │
       │                 XLK, SMH, XBI…         dominant themes              │
       │                                                                    │
  [Layer 1 complete]                                                        │
       │                                                                    │
       ├─[parallel]─► Fundamental Agent ───► FundamentalOutputs            │
       │                 yfinance per stock:    P/E, FCF, earnings growth,  │
       │                 income statement       competitive moat             │
       │                                                                    │
       ├─[parallel]─► SA Agent ────────────► SAOutput                      │
       │                 Seeking Alpha API:     analyst ratings, article     │
       │                 market news feed       sentiment, watchlist thesis  │
       │                                                                    │
       ├─[parallel]─► Technical Agent ─────► TechnicalOutputs              │
       │                 yfinance OHLCV:        RSI, EMA20/50/200, MACD,    │
       │                 pandas-ta indicators   entry zone, signal           │
       │                                                                    │
  [Layer 2 complete]                                                        │
       │                                                                    │
       └────────────► Synthesis Agent ─────► AnalysisState                 │
                        gpt-4o-mini:           BUY/HOLD/WAIT per stock,     │
                        all agent outputs       weekly markdown report       │
                              │                                             │
                              ├──► /api/dashboard (in-memory state)         │
                              │                                             │
                              └──► ChromaDB (vector embeddings)             │
                                    for chatbot RAG retrieval               │
                                                                            │
  ◄───────────────────────────────────────────────────────────────────────┘
  Dashboard refreshes with new signals, charts, and summary
```

### Chatbot RAG Flow

```
  User asks: "What is the entry zone for NVDA?"
       │
       ▼
  POST /api/chat  {message, ticker_context: "NVDA", session_id}
       │
       ▼
  Chatbot Agent (OpenAI function-calling)
       │
       ├─► Tool: retrieve_reports(query, ticker="NVDA")
       │        ChromaDB cosine similarity search
       │        Returns top-5 chunks: synthesis, technical, fundamental reports
       │
       ├─► Tool: get_live_market_data("NVDA")
       │        yfinance: current price, RSI, EMA20/50/200
       │
       └─► Final answer with cited sources + 3 follow-up suggestions
               │
               ▼
       {response, sources: ["Technical — NVDA — 2026-04-02", ...], followups}
```

---

## Tech Stack

| Layer | Technology | How it's used |
|---|---|---|
| **Orchestration** | [LangGraph](https://github.com/langchain-ai/langgraph) `StateGraph` | Defines the 6-agent pipeline as a directed graph with two parallel execution layers. Each agent is a graph node; outputs are merged into a shared `AnalysisState`. |
| **LLM** | OpenAI `gpt-4o-mini` | JSON-mode structured generation for all 6 agents and the chatbot. Every agent receives a strict Pydantic schema — the LLM must return valid JSON conforming to it. |
| **Backend API** | FastAPI + `sse-starlette` | REST API for all data endpoints. `/api/analyze` returns a Server-Sent Events stream so the frontend can show real-time agent-completion progress without polling. |
| **Frontend** | Next.js 14 App Router + Tailwind CSS | React server components for the main dashboard, client components for interactive charts and the live market strip. |
| **Alt UI** | Streamlit (port 8501) | Two-tab dark-theme app: Stock Analyzer with SSE streaming and Plotly candlestick charts, and Market Chatbot with source tags and follow-up suggestions. |
| **Market Data** | yfinance | Price history (OHLCV), fundamentals (P/E, EPS, FCF), index data (SPY, QQQ, VIX), and sector ETF prices. |
| **Technical Analysis** | pandas-ta | Computes RSI, MACD, EMA(20/50/200), Bollinger Bands, and volume SMA from raw OHLCV data. Also powers the backtesting module. |
| **Macro Data** | FRED API | Federal Funds Rate, CPI, unemployment rate, 2Y/10Y Treasury yields for yield-curve analysis. |
| **News** | Finnhub | General market news and technology sector news feeds. Earnings calendar for upcoming catalysts. |
| **SA Intelligence** | Seeking Alpha via RapidAPI | Market-wide news feed parsed through the lens of trusted analysts (e.g. Deep Value Investing) to extract stock-specific ratings and thesis bullets. |
| **Vector Store** | ChromaDB | Stores embedded analysis reports. Each run ingests one document per (ticker × agent), enabling semantic search over the full history of generated reports. |
| **Embeddings** | OpenAI `text-embedding-3-small` | Converts report text to vectors for ChromaDB ingestion and cosine-similarity retrieval. |
| **Chatbot** | OpenAI function-calling | Three tools: `retrieve_reports`, `get_live_market_data`, `get_macro_snapshot`. The model decides which tools to call and in what order, then synthesises a grounded answer. |
| **Observability** | LangSmith `@traceable` | Every agent function is decorated with `@traceable`, sending latency, token usage, and input/output traces to LangSmith for debugging and cost monitoring. |
| **Backtesting** | Pure pandas-ta (no LLM) | No-lookahead signal generation over the last 30 trading days. Rules: RSI < 38 + (above EMA200 OR MACD bull cross OR near BB lower) → BUY. Outcome: D+5 hit +8% target or -5% stop. |
| **Scheduling** | APScheduler | Cron-based weekly auto-run (configurable day/time in `watchlist.yaml`). |
| **Containerisation** | Docker + docker-compose | Three services: `backend` (FastAPI), `frontend` (Next.js), `chromadb` (vector store on port 8002). |

---

## Getting Started

### Prerequisites

- Python **3.11+**
- Node.js **18+**
- Docker + Docker Compose (optional, for containerised setup)

### API Keys Required

| Key | Where to get it | Free? |
|---|---|---|
| `OPENAI_API_KEY` | [platform.openai.com](https://platform.openai.com) | Pay-per-use (~$0.02/run) |
| `FRED_API_KEY` | [fred.stlouisfed.org/docs/api/api_key.html](https://fred.stlouisfed.org/docs/api/api_key.html) | Free |
| `FINNHUB_API_KEY` | [finnhub.io](https://finnhub.io) | Free tier available |
| `RAPIDAPI_KEY` | [rapidapi.com](https://rapidapi.com) — subscribe to "Seeking Alpha" | Freemium |
| `LANGCHAIN_API_KEY` | [smith.langchain.com](https://smith.langchain.com) | Free tier (optional — for tracing) |

### Step 1 — Clone the repo

```bash
git clone https://github.com/RichardHuang24/growth-stock-intelligence.git
cd growth-stock-intelligence
```

### Step 2 — Configure environment variables

```bash
cp .env.example .env
```

Open `.env` and fill in your keys:

```env
# Required
OPENAI_API_KEY=sk-...
FRED_API_KEY=...
FINNHUB_API_KEY=...
RAPIDAPI_KEY=...

# Optional — enables LangSmith tracing
LANGCHAIN_API_KEY=ls__...
LANGCHAIN_PROJECT=growth-stock-intelligence
```

### Step 3 — Start the backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Start FastAPI
PYTHONPATH=. uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload
```

Backend will be available at [http://localhost:8000](http://localhost:8000).
Interactive API docs at [http://localhost:8000/docs](http://localhost:8000/docs).

### Step 4 — Start the Next.js frontend

```bash
cd frontend
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000).

### Step 5 (optional) — Start the Streamlit UI

The Streamlit app is an alternative interface with a built-in chatbot tab:

```bash
# From the backend venv
cd frontend
../.venv/bin/streamlit run app.py --server.port 8501
```

Open [http://localhost:8501](http://localhost:8501).

### Step 6 (optional) — Or run everything with Docker

```bash
docker-compose up --build
```

This starts three containers:
- `backend` — FastAPI on port 8000
- `frontend` — Next.js on port 3000
- `chromadb` — Vector store on port 8002

### Step 7 — Run your first analysis

1. Open [http://localhost:3000](http://localhost:3000)
2. Click **Run Analysis** (or select Quick mode to skip Seeking Alpha)
3. Watch the 6 agents complete in real time via the SSE progress bar
4. Explore watchlist signals, technical charts, and the macro summary

---

## Configuration

Edit `backend/config/watchlist.yaml` to customise your watchlist and trusted analysts:

```yaml
watchlist:
  - symbol: NVDA
    company: NVIDIA Corporation
    sector: semiconductor
    thesis_one_liner: AI GPU dominance + data centre infrastructure supercycle
  - symbol: MU
    company: Micron Technology
    sector: semiconductor_memory
    thesis_one_liner: HBM memory demand driven by AI training infrastructure

trusted_analysts:
  - id: "102135"           # Seeking Alpha numeric author ID
    name: Deep Value Investing
    style: >
      Contrarian value investor focused on undervalued companies with strong
      balance sheets, high FCF yield, and margin of safety.

settings:
  weekly_run_day: saturday
  weekly_run_time: "09:00"
  weekly_run_timezone: America/New_York
  technical_daily_bars: 60
```

**Finding a Seeking Alpha author ID:** Go to their profile on seekingalpha.com. The URL is `seekingalpha.com/author/XXXXXXX` — use that number as the `id`.

---

## API Reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Health check + API version |
| `POST` | `/api/analyze` | Run full analysis, returns SSE stream |
| `GET` | `/api/dashboard` | All dashboard data (macro, sector, watchlist cards) |
| `GET` | `/api/market` | Live SPY / QQQ / VIX prices |
| `GET` | `/api/news` | Market + tech news from Finnhub |
| `GET` | `/api/report/latest` | Latest weekly markdown report |
| `GET` | `/api/stock/{symbol}` | Full analysis output for one stock |
| `GET` | `/api/backtest/{symbol}` | 30-day backtest results for a stock |
| `GET` | `/api/watchlist` | Current watchlist configuration |
| `PUT` | `/api/watchlist` | Update watchlist |
| `POST` | `/api/chat` | Send a message to the chatbot agent |
| `GET` | `/api/scheduler/status` | Scheduler next/last run info |
| `POST` | `/api/scheduler/trigger` | Manually trigger the weekly run |

---

## Project Structure

```
growth-stock-intelligence/
├── backend/
│   ├── agents/
│   │   ├── graph.py                  # LangGraph StateGraph definition
│   │   ├── chatbot_agent.py          # OpenAI function-calling chatbot
│   │   └── nodes/
│   │       ├── macro_agent.py        # FRED + yfinance macro analysis
│   │       ├── sector_agent.py       # ETF sector rotation analysis
│   │       ├── fundamental_agent.py  # Earnings, moat, FCF, valuation
│   │       ├── sa_agent.py           # Seeking Alpha sentiment analysis
│   │       ├── technical_agent.py    # RSI, MACD, EMA, support/resistance
│   │       └── synthesis_agent.py    # Final BUY/HOLD/WAIT + report
│   ├── api/
│   │   └── main.py                   # FastAPI app + SSE streaming
│   ├── core/
│   │   └── observability.py          # LangSmith @traceable decorator
│   ├── evaluation/
│   │   └── backtest.py               # 30-day no-lookahead backtesting
│   ├── models/
│   │   └── state.py                  # Pydantic models (all agent outputs)
│   ├── rag/
│   │   ├── models.py                 # RAGDocument + RetrievedChunk models
│   │   ├── ingestion.py              # Embed + upsert reports into ChromaDB
│   │   ├── retriever.py              # Cosine similarity search
│   │   └── context_builder.py        # Format chunks for LLM context
│   ├── tools/
│   │   ├── llm_utils.py              # Shared gpt-4o-mini client
│   │   ├── yfinance_tools.py         # Price history + fundamentals
│   │   ├── fred_tools.py             # Macro data from FRED
│   │   ├── finnhub_tools.py          # News + earnings calendar
│   │   ├── sa_tools.py               # Seeking Alpha via RapidAPI
│   │   └── technical_calculator.py   # pandas-ta wrappers
│   ├── utils/
│   │   └── cost_tracker.py           # LLM token cost estimation
│   ├── config/
│   │   └── watchlist.yaml            # Watchlist + analyst configuration
│   └── requirements.txt
├── frontend/
│   ├── app.py                        # Streamlit UI (port 8501)
│   └── src/
│       ├── app/
│       │   ├── page.tsx              # Main dashboard
│       │   ├── charts/page.tsx       # TradingView chart page
│       │   ├── news/page.tsx         # News feed
│       │   ├── report/page.tsx       # Weekly report viewer
│       │   ├── seeking-alpha/page.tsx # SA intelligence page
│       │   └── stock/[symbol]/       # Per-stock deep-dive
│       ├── components/
│       │   ├── MacroStrip.tsx        # Sticky live market bar
│       │   ├── TradingViewWidget.tsx # Free TradingView Advanced Chart
│       │   ├── TechnicalChart.tsx    # Plotly 4-panel chart
│       │   ├── WatchlistCard.tsx     # Stock signal card
│       │   └── SynthesisPanel.tsx    # Agent synthesis summary
│       └── lib/
│           ├── api.ts                # API client
│           └── types.ts              # TypeScript interfaces
├── data/
│   ├── chroma/                       # ChromaDB persistent storage
│   └── backtest/                     # Backtest result JSON files
├── docker-compose.yml
└── .env.example
```

---

## Features

| Feature | Description |
|---|---|
| **6 AI Agents** | Macro · Sector · Fundamental · Seeking Alpha · Technical · Synthesis — each with a focused job |
| **Real-time SSE streaming** | Watch each agent complete live in the dashboard — no polling |
| **Actionable signals** | BUY / HOLD / WAIT with entry zone, stop-loss, and 6-month target per stock |
| **Market Chatbot** | RAG-grounded AI assistant with function-calling, cited sources, and follow-up suggestions |
| **Technical Charts** | 4-panel interactive Plotly chart per stock (price + EMA, volume, RSI, MACD) |
| **TradingView Charts** | Full TradingView Advanced Chart for SPY, QQQ, NDX, and all watchlist stocks |
| **Live Market Strip** | Sticky bar with SPY, QQQ, VIX, and Fed stance — updated on every run |
| **News Feed** | World & Market and Tech & Innovation tabs via Finnhub |
| **SA Analyst Tracking** | Follow trusted Seeking Alpha analysts and get their stock views synthesised |
| **30-day Backtesting** | No-lookahead signal accuracy test with win rate, R/R ratio, and best trade |
| **ChromaDB RAG** | Every report is embedded and stored — the chatbot can search the full analysis history |
| **LangSmith Tracing** | Full observability: latency, token usage, and agent traces in LangSmith |
| **Weekly Auto-run** | APScheduler cron job — runs every Saturday at 9AM ET by default |
| **Docker support** | `docker-compose up` starts backend, frontend, and ChromaDB in one command |

---

## Disclaimer

This project is for **educational and research purposes only**. Nothing in this repository constitutes financial advice. Always conduct your own due diligence and consult a qualified financial adviser before making any investment decisions.

---

## License

MIT © [RichardHuang24](https://github.com/RichardHuang24)
