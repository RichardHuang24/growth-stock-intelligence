# Growth Stock Intelligence

> An AI-powered multi-agent research platform for growth stock analysis — built with LangGraph, FastAPI, and Next.js.

**Growth Stock Intelligence** is a fully autonomous weekly research system. Six specialised AI agents collaborate in parallel — analysing macroeconomics, sector rotation, company fundamentals, Seeking Alpha sentiment, and technical charts — then synthesise everything into an actionable report with buy/hold/wait signals for your watchlist.

---

## Dashboard Preview

### Main Dashboard — Market Overview & Watchlist
The sticky top bar shows live SPY, QQQ, VIX, and Fed stance data. Below it, the market overview cards give instant context on the current environment, with watchlist cards showing each stock's action signal, conviction, entry zone, and RSI.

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

  ▼ Watchlist ────────────────────────────────────────────────────────────────
  ┌──────────────────────┐  ┌──────────────────────┐
  │ NVDA  ·  WAIT        │  │ MU  ·  WAIT          │
  │ Entry: $115–$125     │  │ Entry: $80–$88        │
  │ Target: $165  RSI:41 │  │ Target: $120  RSI:38  │
  └──────────────────────┘  └──────────────────────┘
  ┌──────────────────────┐  ┌──────────────────────┐
  │ AVGO  ·  WAIT        │  │ NBIS  ·  HOLD        │
  │ Entry: $155–$168     │  │ Entry: $18–$22        │
  │ Target: $220  RSI:44 │  │ Target: $35   RSI:52  │
  └──────────────────────┘  └──────────────────────┘
```

### News Feed — World & Tech
```
  [ World & Market ]  [ Tech & Innovation ]

  ▸ Netflix raises prices across all streaming plans
    Reuters · Mar 26, 3:00 PM                        NFLX

  ▸ Fed signals caution as tariff uncertainty clouds inflation outlook
    Bloomberg · Mar 26, 1:45 PM

  ▸ NVIDIA announces next-gen Blackwell Ultra GPU roadmap
    The Verge · Mar 26, 11:30 AM                     NVDA

  ▸ Micron beats Q2 estimates on AI HBM memory demand
    WSJ · Mar 25, 6:00 PM                            MU
```

### Technical Chart — 4-Panel Interactive Chart
Each stock page includes a full interactive Plotly chart with:
- **Price panel** — candlestick + EMA 20/50/200, Bollinger Bands, entry zone (green), stop loss (red)
- **Volume panel** — bar chart + 20-bar SMA
- **RSI panel** — 14-period RSI with overbought/oversold lines
- **MACD panel** — MACD line, signal, histogram

### Weekly Report
A full markdown report downloadable as `.md` — covering macro conditions, sector rotation, per-stock thesis, and the synthesis agent's final recommendations.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                        LangGraph Orchestrator                           │
│                                                                         │
│   Layer 1 (parallel)          Layer 2 (parallel)                       │
│   ┌──────────────┐            ┌──────────────────┐                     │
│   │  Macro Agent │            │ Fundamental Agent│  ← yfinance, FRED   │
│   │  (FRED, VIX, │            │ (earnings, moat, │                     │
│   │   SPY/QQQ)   │            │  valuation)      │                     │
│   └──────────────┘            └──────────────────┘                     │
│   ┌──────────────┐            ┌──────────────────┐                     │
│   │ Sector Agent │            │  SA Agent        │  ← Seeking Alpha    │
│   │ (ETF rotation│            │  (analyst reads, │     RapidAPI        │
│   │  XLK, SMH…)  │            │   SA ratings)    │                     │
│   └──────────────┘            └──────────────────┘                     │
│                               ┌──────────────────┐                     │
│                               │ Technical Agent  │  ← pandas-ta        │
│                               │ (RSI, MACD, EMA, │                     │
│                               │  S/R, patterns)  │                     │
│                               └──────────────────┘                     │
│                                        │                               │
│                               ┌──────────────────┐                     │
│                               │ Synthesis Agent  │  ← gpt-4o-mini     │
│                               │ (BUY/HOLD/WAIT + │                     │
│                               │  weekly report)  │                     │
│                               └──────────────────┘                     │
└─────────────────────────────────────────────────────────────────────────┘

Frontend (Next.js 14)  ←──SSE streaming──→  Backend (FastAPI)
```

**6 agents total.** All LLM calls go through `gpt-4o-mini` via a shared `llm_utils` module. The graph runs two parallel layers before synthesis, minimising total wall-clock time.

---

## Features

| Feature | Description |
|---|---|
| **6 AI Agents** | Macro · Sector · Fundamental · Seeking Alpha · Technical · Synthesis |
| **Live Market Strip** | Sticky bar with SPY, QQQ, VIX, Fed stance — updated each analysis run |
| **Market Overview Cards** | SPY/QQQ/VIX/Environment tiles with day % and multi-period returns |
| **Macro Backdrop** | Key risks + tailwinds from FRED + Finnhub + LLM synthesis |
| **Technical Charts** | 4-panel interactive Plotly chart per stock (price, volume, RSI, MACD) |
| **News Feed** | World & Market and Tech & Innovation tabs, powered by Finnhub |
| **SA Analyst Tracking** | Track trusted Seeking Alpha analysts — reads their articles + style |
| **Watchlist Cards** | Action signal, conviction, entry zone, stop loss, 6-month target |
| **Weekly Report** | Full markdown report, downloadable |
| **APScheduler** | Automated weekly run (configurable day/time) |
| **SSE Streaming** | Real-time progress stream as each agent completes |
| **Add Stocks via UI** | Add tickers to watchlist directly from the dashboard |
| **Docker support** | `docker-compose up` to run the full stack |

---

## Tech Stack

| Layer | Technology |
|---|---|
| **Orchestration** | [LangGraph](https://github.com/langchain-ai/langgraph) (StateGraph with parallel nodes) |
| **LLM** | OpenAI `gpt-4o-mini` (JSON mode) |
| **Backend** | FastAPI + SSE streaming (sse-starlette) |
| **Frontend** | Next.js 14 App Router · Tailwind CSS · react-plotly.js |
| **Market Data** | yfinance (prices, fundamentals) |
| **Technical Analysis** | pandas-ta (RSI, MACD, EMA, Bollinger Bands) |
| **Macro Data** | FRED API (Fed Funds, CPI, unemployment, yield curve) |
| **News** | Finnhub (general + technology news, earnings calendar) |
| **SA Articles** | Seeking Alpha via RapidAPI |
| **Scheduling** | APScheduler (cron-based weekly runs) |
| **Containerisation** | Docker + docker-compose |

---

## Getting Started

### Prerequisites
- Python 3.11+
- Node.js 18+
- API keys (see below)

### 1. Clone the repo
```bash
git clone https://github.com/RichardHuang24/growth-stock-intelligence.git
cd growth-stock-intelligence
```

### 2. Configure environment variables
```bash
cp .env.example .env
# Edit .env and fill in your API keys
```

Required keys:

| Key | Where to get it | Free tier? |
|---|---|---|
| `OPENAI_API_KEY` | [platform.openai.com](https://platform.openai.com) | Pay-per-use |
| `FRED_API_KEY` | [fred.stlouisfed.org/docs/api/api_key.html](https://fred.stlouisfed.org/docs/api/api_key.html) | Free |
| `FINNHUB_API_KEY` | [finnhub.io](https://finnhub.io) | Free tier |
| `RAPIDAPI_KEY` | [rapidapi.com](https://rapidapi.com) — search "Seeking Alpha" | Freemium |

### 3. Start the backend
```bash
cd backend
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate
pip install -r requirements.txt
PYTHONPATH=. uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload
```

### 4. Start the frontend
```bash
cd frontend
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000).

### 5. Or use Docker
```bash
docker-compose up --build
```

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

**Finding a Seeking Alpha author ID:** Go to their profile page on seekingalpha.com — the URL is `seekingalpha.com/author/XXXXXXX`. Use that number as the `id`.

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Health check |
| `POST` | `/api/analyze` | Run full analysis (SSE stream) |
| `POST` | `/api/analyze/{symbol}` | Run single-stock analysis |
| `GET` | `/api/dashboard` | All dashboard data in one call |
| `GET` | `/api/market` | Live SPY/QQQ/VIX prices |
| `GET` | `/api/news` | Market + tech news (Finnhub) |
| `GET` | `/api/report/latest` | Latest weekly report (markdown) |
| `GET` | `/api/stock/{symbol}` | Full analysis for one stock |
| `GET` | `/api/watchlist` | Current watchlist config |
| `PUT` | `/api/watchlist` | Update watchlist |
| `GET` | `/api/scheduler/status` | Scheduler next/last run |
| `POST` | `/api/scheduler/trigger` | Manually trigger weekly run |

---

## Project Structure

```
growth-stock-intelligence/
├── backend/
│   ├── agents/
│   │   ├── graph.py              # LangGraph StateGraph definition
│   │   └── nodes/
│   │       ├── macro_agent.py    # FRED + yfinance macro analysis
│   │       ├── sector_agent.py   # ETF sector rotation
│   │       ├── fundamental_agent.py  # Earnings, moat, valuation
│   │       ├── sa_agent.py       # Seeking Alpha article analysis
│   │       ├── technical_agent.py    # RSI, MACD, support/resistance
│   │       └── synthesis_agent.py    # Final BUY/HOLD/WAIT + report
│   ├── api/
│   │   └── main.py               # FastAPI app + SSE streaming
│   ├── models/
│   │   └── state.py              # Pydantic models for all agent outputs
│   ├── tools/
│   │   ├── llm_utils.py          # Shared LLM client (gpt-4o-mini)
│   │   ├── yfinance_tools.py     # Price history, fundamentals
│   │   ├── fred_tools.py         # FRED macro data
│   │   ├── finnhub_tools.py      # News, earnings, recommendations
│   │   ├── sa_tools.py           # Seeking Alpha RapidAPI
│   │   └── technical_calculator.py  # pandas-ta wrappers
│   ├── config/
│   │   └── watchlist.yaml        # Watchlist + analyst config
│   └── requirements.txt
├── frontend/
│   └── src/
│       ├── app/
│       │   ├── page.tsx          # Dashboard
│       │   ├── news/page.tsx     # News feed
│       │   ├── report/page.tsx   # Weekly report viewer
│       │   ├── stock/[symbol]/   # Per-stock deep-dive
│       │   └── watchlist/page.tsx
│       ├── components/
│       │   ├── MacroStrip.tsx    # Sticky market data bar
│       │   ├── TechnicalChart.tsx  # Plotly 4-panel chart
│       │   ├── WatchlistCard.tsx
│       │   └── SynthesisPanel.tsx
│       └── lib/
│           ├── api.ts            # API client
│           └── types.ts          # TypeScript interfaces
├── docker-compose.yml
└── .env.example
```

---

## Disclaimer

This project is for **educational and research purposes only**. Nothing in this repository constitutes financial advice. Always do your own due diligence before making any investment decisions.

---

## License

MIT © [RichardHuang24](https://github.com/RichardHuang24)
