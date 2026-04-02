"""
Task 7 — Streamlit Frontend
============================
Two-tab layout:
  Tab 1 — Stock Analyzer: run analysis, live SSE progress, candlestick chart,
           synthesis narrative, macro/fundamental/SA summaries, backtest results
  Tab 2 — Market Chatbot: RAG-grounded chat, sources, follow-up buttons

Run with:
  cd frontend && streamlit run app.py --server.port 8501
"""
from __future__ import annotations

import json
import time
import uuid
from typing import Optional

import requests
import streamlit as st

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Growth Stock Intelligence",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

API_BASE = "http://localhost:8000"

# ── Dark-theme CSS ────────────────────────────────────────────────────────────
st.markdown(
    """
<style>
/* Global dark background */
html, body, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {
    background-color: #0A0A0B !important;
    color: #F1F5F9 !important;
}
[data-testid="stSidebar"] {
    background-color: #111114 !important;
}
/* Card-style metric containers */
[data-testid="metric-container"] {
    background: #18181B;
    border: 1px solid #27272A;
    border-radius: 8px;
    padding: 12px;
}
/* Input fields */
.stTextInput > div > div > input,
.stSelectbox > div > div > div,
.stTextArea textarea {
    background-color: #18181B !important;
    color: #F1F5F9 !important;
    border: 1px solid #27272A !important;
}
/* Buttons */
.stButton > button {
    background-color: #3B82F6 !important;
    color: #fff !important;
    border: none !important;
    border-radius: 6px !important;
    font-weight: 600 !important;
}
.stButton > button:hover {
    background-color: #2563EB !important;
}
/* Tab labels */
button[data-baseweb="tab"] {
    color: #94A3B8 !important;
    font-size: 15px !important;
}
button[data-baseweb="tab"][aria-selected="true"] {
    color: #3B82F6 !important;
    border-bottom: 2px solid #3B82F6 !important;
}
/* Chat bubbles */
.user-bubble {
    background:#1E3A5F; border-radius:12px; padding:10px 14px;
    margin:6px 0; max-width:80%; margin-left:auto; text-align:right;
}
.bot-bubble {
    background:#18181B; border:1px solid #27272A; border-radius:12px;
    padding:10px 14px; margin:6px 0; max-width:85%;
}
.source-tag {
    display:inline-block; background:#27272A; color:#94A3B8;
    font-size:11px; border-radius:4px; padding:2px 7px; margin:2px;
}
.followup-hint { color:#60A5FA; font-size:12px; font-style:italic; }
/* Progress bar colour */
.stProgress > div > div > div { background-color: #3B82F6 !important; }
/* Hide Streamlit branding */
#MainMenu, footer { visibility: hidden; }
</style>
""",
    unsafe_allow_html=True,
)

# ── Session state defaults ────────────────────────────────────────────────────
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []          # [{role, content, sources, followups}]
if "last_analysis" not in st.session_state:
    st.session_state.last_analysis = None       # full dashboard JSON
if "last_backtest" not in st.session_state:
    st.session_state.last_backtest = {}         # {ticker: backtest JSON}
if "run_meta" not in st.session_state:
    st.session_state.run_meta = {"latency_s": None, "cost_usd": None}
if "pending_followup" not in st.session_state:
    st.session_state.pending_followup = None


# ── Helper: API calls ─────────────────────────────────────────────────────────

def _api_get(path: str, timeout: int = 10) -> Optional[dict]:
    try:
        r = requests.get(f"{API_BASE}{path}", timeout=timeout)
        r.raise_for_status()
        return r.json()
    except Exception as exc:
        st.error(f"API error: {exc}")
        return None


def _api_post(path: str, body: dict, timeout: int = 10) -> Optional[dict]:
    try:
        r = requests.post(f"{API_BASE}{path}", json=body, timeout=timeout)
        r.raise_for_status()
        return r.json()
    except Exception as exc:
        st.error(f"API error: {exc}")
        return None


# ── Sidebar ───────────────────────────────────────────────────────────────────

with st.sidebar:
    st.markdown("## 📈 Growth Stock Intelligence")
    st.markdown("---")

    # Health check
    try:
        health = requests.get(f"{API_BASE}/api/health", timeout=3).json()
        status_color = "🟢" if health.get("status") == "ok" else "🔴"
        has_state = health.get("has_latest_state", False)
        st.markdown(f"{status_color} **API** `v{health.get('version','?')}`")
        st.markdown(f"{'✅' if has_state else '⚠️'} {'Analysis ready' if has_state else 'No analysis yet'}")
    except Exception:
        st.markdown("🔴 **API offline** — start with `uvicorn api.main:app`")

    st.markdown("---")

    # Run meta
    if st.session_state.run_meta["latency_s"] is not None:
        st.markdown("**Last Run**")
        st.metric("Latency", f"{st.session_state.run_meta['latency_s']:.0f}s")
        if st.session_state.run_meta.get("cost_usd"):
            st.metric("Est. Cost", f"${st.session_state.run_meta['cost_usd']:.4f}")

    st.markdown("---")
    st.markdown("**Links**")
    st.markdown("[Next.js Dashboard](http://localhost:3000)")
    st.markdown("[API Docs](http://localhost:8000/docs)")


# ── Tabs ──────────────────────────────────────────────────────────────────────

tab1, tab2 = st.tabs(["📊  Stock Analyzer", "💬  Market Chatbot"])


# ═══════════════════════════════════════════════════════════════════════════════
# TAB 1 — Stock Analyzer
# ═══════════════════════════════════════════════════════════════════════════════

with tab1:
    st.markdown("## Stock Analyzer")

    # ── Controls ──────────────────────────────────────────────────────────────
    col_ticker, col_mode, col_btn, col_bt_btn = st.columns([2, 2, 1.5, 1.5])

    with col_ticker:
        ticker_input = st.text_input(
            "Ticker (blank = full watchlist)",
            placeholder="e.g. NVDA",
            key="analyzer_ticker",
        ).strip().upper()

    with col_mode:
        mode = st.selectbox(
            "Mode",
            ["full", "quick"],
            help="Full: all 6 agents | Quick: skips Seeking Alpha (faster)",
        )

    with col_btn:
        st.markdown("<br>", unsafe_allow_html=True)
        run_analysis = st.button("▶ Run Analysis", use_container_width=True)

    with col_bt_btn:
        st.markdown("<br>", unsafe_allow_html=True)
        run_backtest_btn = st.button("📉 Backtest", use_container_width=True,
                                     disabled=not ticker_input)

    # ── Run Analysis (SSE streaming) ──────────────────────────────────────────
    if run_analysis:
        agents_order = ["macro", "sector", "fundamental", "sa", "technical", "synthesis"]
        if mode == "quick":
            agents_order = [a for a in agents_order if a != "sa"]

        agents_done: list[str] = []
        progress_bar   = st.progress(0, text="Starting analysis...")
        status_area    = st.empty()
        t_start        = time.time()

        body = {"mode": mode}
        if ticker_input:
            body["ticker"] = ticker_input

        try:
            with requests.post(
                f"{API_BASE}/api/analyze",
                json=body,
                stream=True,
                timeout=300,
            ) as resp:
                for raw_line in resp.iter_lines():
                    if not raw_line:
                        continue
                    line = raw_line.decode("utf-8") if isinstance(raw_line, bytes) else raw_line
                    if not line.startswith("data:"):
                        continue
                    try:
                        ev = json.loads(line[5:].strip())
                    except json.JSONDecodeError:
                        continue

                    event = ev.get("event", "")
                    agent = ev.get("agent", "")

                    if event == "agent_complete" and agent:
                        agents_done.append(agent)
                        pct = len(agents_done) / len(agents_order)
                        elapsed = ev.get("elapsed_ms", 0) / 1000
                        progress_bar.progress(
                            min(pct, 1.0),
                            text=f"✓ {agent.upper()} complete ({elapsed:.1f}s)"
                        )
                        status_area.markdown(
                            f"Agents done: {' · '.join(f'**{a}**' for a in agents_done)}"
                        )

                    elif event == "complete":
                        progress_bar.progress(1.0, text="Analysis complete!")
                        status_area.empty()
                        elapsed_total = time.time() - t_start
                        st.session_state.run_meta["latency_s"] = elapsed_total
                        st.success(f"Analysis complete in {elapsed_total:.0f}s")

        except Exception as exc:
            st.error(f"Analysis stream error: {exc}")

    # ── Backtest ──────────────────────────────────────────────────────────────
    if run_backtest_btn and ticker_input:
        with st.spinner(f"Running 30-day backtest for {ticker_input}..."):
            bt = _api_get(f"/api/backtest/{ticker_input}", timeout=120)
            if bt and "error" not in bt:
                st.session_state.last_backtest[ticker_input] = bt

    # ── Load dashboard data ───────────────────────────────────────────────────
    dash = _api_get("/api/dashboard", timeout=10)
    if dash:
        st.session_state.last_analysis = dash

    # ── Market Overview ───────────────────────────────────────────────────────
    if dash and dash.get("macro"):
        m = dash["macro"]
        st.markdown("---")
        st.markdown("### Market Overview")

        env_colour = {"favourable": "#22C55E", "neutral": "#EAB308", "unfavourable": "#EF4444"}.get(
            m.get("environment", ""), "#94A3B8"
        )
        c1, c2, c3, c4, c5 = st.columns(5)
        c1.metric("SPY", f"${m.get('spy_price','—')}", f"{m.get('spy_1d_pct','—')}% today")
        c2.metric("QQQ", f"${m.get('qqq_price','—')}", f"{m.get('qqq_1d_pct','—')}% today")
        c3.metric("VIX", str(m.get("vix_level", "—")), m.get("vix_regime", "").upper())
        c4.metric("Env", m.get("environment", "—").upper())
        c5.metric("SPY vs 200MA", m.get("spy_posture", "—").replace("_", " "))

    # ── Watchlist cards ───────────────────────────────────────────────────────
    cards = dash.get("watchlist_cards", []) if dash else []
    if cards:
        st.markdown("---")
        st.markdown("### Watchlist Signals")

        for card in cards:
            action = card.get("action", "HOLD")
            conviction = card.get("conviction", "low")
            colour = {"BUY": "#22C55E", "STRONG BUY": "#16A34A", "WAIT": "#EAB308",
                      "HOLD": "#94A3B8", "SELL": "#EF4444"}.get(action, "#94A3B8")

            with st.expander(
                f"**{card['symbol']}** — {action}  |  conviction: {conviction}  |  "
                f"${card.get('current_price','—')}  |  RSI {card.get('rsi','—')}",
                expanded=False,
            ):
                c1, c2, c3 = st.columns(3)
                c1.markdown(f"**Entry zone:** {card.get('entry_zone','—')}")
                c1.markdown(f"**Stop loss:** {card.get('stop_loss','—')}")
                c2.markdown(f"**6-month target:** {card.get('six_month_target','—')}")
                c2.markdown(f"**SA rating:** {card.get('sa_rating','—')}")
                c3.markdown(f"**Trend:** {card.get('primary_trend','—')}")
                c3.markdown(f"**Conviction:** {conviction}")

                if card.get("thesis_summary"):
                    st.markdown(f"> {card['thesis_summary']}")

                # ── Plotly chart ──────────────────────────────────────────────
                _render_chart(card["symbol"], dash)

                # ── Backtest panel ────────────────────────────────────────────
                bt_data = st.session_state.last_backtest.get(card["symbol"])
                if bt_data and "error" not in bt_data:
                    st.markdown("##### Backtest (30d)")
                    b1, b2, b3, b4 = st.columns(4)
                    b1.metric("Buy Signals", bt_data.get("buy_signals", 0))
                    b2.metric("Win Rate", f"{bt_data.get('win_rate',0):.0%}")
                    b3.metric("Avg R/R", f"{bt_data.get('avg_rr_ratio',0):.2f}x")
                    b4.metric("Accuracy", f"{bt_data.get('signal_accuracy',0):.0%}")
                    if bt_data.get("best_trade"):
                        best = bt_data["best_trade"]
                        st.markdown(
                            f"**Best trade:** {best.get('date')} {best.get('signal','').upper()} "
                            f"@ ${best.get('entry')} → **{best.get('pnl_pct',0):+.1f}%**"
                        )

    # ── Three-column summary ──────────────────────────────────────────────────
    if dash:
        st.markdown("---")
        st.markdown("### Analysis Summary")
        col_macro, col_fund, col_sa = st.columns(3)

        with col_macro:
            st.markdown("#### Macro")
            if dash.get("macro"):
                m = dash["macro"]
                st.markdown(f"**Environment:** {m.get('environment','—').upper()}")
                st.markdown(f"**Fed:** {m.get('fed_stance','—')} / {m.get('rate_direction','—')}")
                st.markdown(f"**Yield curve:** {m.get('yield_curve','—')}")
                backdrop = m.get("growth_stock_backdrop", "")
                st.markdown(backdrop[:300] + ("…" if len(backdrop) > 300 else ""))
            else:
                st.info("Run analysis to see macro data")

        with col_fund:
            st.markdown("#### Sector")
            if dash.get("sector"):
                s = dash["sector"]
                st.markdown(f"**Strongest:** {', '.join(s.get('strongest_sectors', []))}")
                st.markdown(f"**Weakest:** {', '.join(s.get('weakest_sectors', [])[:3])}")
                themes = s.get("dominant_themes", [])
                if themes:
                    st.markdown("**Themes:**")
                    for t in themes[:3]:
                        st.markdown(f"- {t}")
            else:
                st.info("Run analysis to see sector data")

        with col_sa:
            st.markdown("#### Seeking Alpha")
            sa = dash.get("sa_highlights", {})
            if sa.get("analyst_consensus"):
                st.markdown(sa["analyst_consensus"][:280] + "…")
                ratings = sa.get("watchlist_ratings", {})
                if ratings:
                    for sym, rating in ratings.items():
                        icon = "🟢" if "buy" in rating.lower() else ("🔴" if "sell" in rating.lower() else "🟡")
                        st.markdown(f"{icon} **{sym}**: {rating}")
            else:
                st.info("Run analysis to see SA intelligence")


def _render_chart(symbol: str, dash: dict) -> None:
    """Render a Plotly candlestick + EMA + volume chart from technical output."""
    try:
        import plotly.graph_objects as go
        from plotly.subplots import make_subplots

        # Fetch technical data from API
        stock_data = _api_get(f"/api/stock/{symbol}", timeout=5)
        if not stock_data or not stock_data.get("technical"):
            st.caption("No chart data — run analysis first")
            return

        tech = stock_data["technical"]
        dates     = tech.get("date_labels", [])
        closes    = tech.get("close_series", [])
        ema20     = tech.get("ema20_series", [])
        ema50     = tech.get("ema50_series", [])
        ema200    = tech.get("ema200_series", [])
        bb_upper  = tech.get("bb_upper_series", [])
        bb_lower  = tech.get("bb_lower_series", [])
        volumes   = tech.get("volume_series", [])
        rsi_ser   = tech.get("rsi_series", [])

        if not dates or not closes:
            st.caption("Chart data not available")
            return

        fig = make_subplots(
            rows=3, cols=1,
            shared_xaxes=True,
            row_heights=[0.55, 0.2, 0.25],
            vertical_spacing=0.04,
            subplot_titles=[f"{symbol} Price + EMAs", "Volume", "RSI(14)"],
        )

        # Price line
        fig.add_trace(go.Scatter(
            x=dates, y=closes, name="Close",
            line=dict(color="#60A5FA", width=2),
        ), row=1, col=1)

        # EMAs
        if ema20:
            fig.add_trace(go.Scatter(x=dates, y=ema20, name="EMA20",
                line=dict(color="#FBBF24", width=1, dash="dot")), row=1, col=1)
        if ema50:
            fig.add_trace(go.Scatter(x=dates, y=ema50, name="EMA50",
                line=dict(color="#F97316", width=1, dash="dot")), row=1, col=1)
        if ema200:
            fig.add_trace(go.Scatter(x=dates, y=ema200, name="EMA200",
                line=dict(color="#A855F7", width=1.5, dash="dash")), row=1, col=1)

        # Bollinger Bands fill
        if bb_upper and bb_lower:
            fig.add_trace(go.Scatter(
                x=dates + dates[::-1],
                y=bb_upper + bb_lower[::-1],
                fill="toself",
                fillcolor="rgba(100,116,139,0.15)",
                line=dict(color="rgba(0,0,0,0)"),
                name="BB Bands",
                showlegend=True,
            ), row=1, col=1)

        # Volume bars
        if volumes:
            vol_colours = ["#22C55E" if i == 0 or closes[i] >= closes[i - 1] else "#EF4444"
                           for i in range(len(closes))]
            fig.add_trace(go.Bar(
                x=dates, y=volumes, name="Volume",
                marker_color=vol_colours, opacity=0.7,
            ), row=2, col=1)

        # RSI
        if rsi_ser:
            fig.add_trace(go.Scatter(
                x=dates, y=rsi_ser, name="RSI",
                line=dict(color="#34D399", width=1.5),
            ), row=3, col=1)
            fig.add_hline(y=70, line_dash="dash", line_color="#EF4444", opacity=0.5, row=3, col=1)
            fig.add_hline(y=30, line_dash="dash", line_color="#22C55E", opacity=0.5, row=3, col=1)

        fig.update_layout(
            height=500,
            paper_bgcolor="#0A0A0B",
            plot_bgcolor="#111114",
            font=dict(color="#94A3B8"),
            legend=dict(bgcolor="#111114", bordercolor="#27272A"),
            xaxis_rangeslider_visible=False,
            margin=dict(l=0, r=0, t=30, b=0),
        )
        for axis in ["xaxis", "xaxis2", "xaxis3", "yaxis", "yaxis2", "yaxis3"]:
            fig.update_layout(**{axis: dict(
                gridcolor="#1E1E24",
                zerolinecolor="#1E1E24",
            )})

        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

    except Exception as exc:
        st.caption(f"Chart error: {exc}")


# ═══════════════════════════════════════════════════════════════════════════════
# TAB 2 — Market Chatbot
# ═══════════════════════════════════════════════════════════════════════════════

with tab2:
    st.markdown("## Market Chatbot")
    st.markdown(
        "Ask anything about the market, your watchlist, or macro conditions. "
        "Grounded in AI-generated analysis reports via RAG."
    )

    # ── Ticker context selector ───────────────────────────────────────────────
    watchlist_tickers = ["All"]
    if st.session_state.last_analysis:
        for card in st.session_state.last_analysis.get("watchlist_cards", []):
            watchlist_tickers.append(card["symbol"])

    ticker_ctx = st.selectbox(
        "Ticker context (optional — narrows RAG retrieval)",
        options=watchlist_tickers,
        index=0,
        key="chat_ticker_ctx",
    )
    ticker_ctx_val = None if ticker_ctx == "All" else ticker_ctx

    st.markdown("---")

    # ── Chat history ──────────────────────────────────────────────────────────
    chat_container = st.container()
    with chat_container:
        for turn in st.session_state.chat_history:
            if turn["role"] == "user":
                st.markdown(
                    f'<div class="user-bubble">🧑 {turn["content"]}</div>',
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    f'<div class="bot-bubble">🤖 {turn["content"]}</div>',
                    unsafe_allow_html=True,
                )
                # Sources
                sources = turn.get("sources", [])
                if sources:
                    tags = " ".join(f'<span class="source-tag">{s}</span>' for s in sources)
                    st.markdown(f"<div style='margin:4px 0 8px 0'>📎 {tags}</div>", unsafe_allow_html=True)
                # Follow-up buttons
                followups = turn.get("followups", [])
                if followups and turn is st.session_state.chat_history[-1]:
                    st.markdown('<div class="followup-hint">Suggested follow-ups:</div>', unsafe_allow_html=True)
                    fu_cols = st.columns(len(followups))
                    for i, fu in enumerate(followups):
                        if fu_cols[i].button(fu, key=f"fu_{id(turn)}_{i}", use_container_width=True):
                            st.session_state.pending_followup = fu
                            st.rerun()

    # ── Input area ────────────────────────────────────────────────────────────
    st.markdown("---")
    msg_col, btn_col = st.columns([5, 1])

    with msg_col:
        # Pre-fill with follow-up if a button was clicked
        default_val = st.session_state.get("pending_followup") or ""
        user_msg = st.text_input(
            "Ask a question",
            value=default_val,
            placeholder="e.g. What is the market outlook for growth stocks?",
            label_visibility="collapsed",
            key="chat_input",
        )

    with btn_col:
        send = st.button("Send ➤", use_container_width=True)

    # Clear pending followup once it's been placed in the input
    if st.session_state.pending_followup and user_msg == st.session_state.pending_followup:
        st.session_state.pending_followup = None

    # ── Clear chat ────────────────────────────────────────────────────────────
    if st.button("🗑 Clear conversation", key="clear_chat"):
        st.session_state.chat_history = []
        st.session_state.session_id = str(uuid.uuid4())
        st.rerun()

    # ── Send message ──────────────────────────────────────────────────────────
    if send and user_msg.strip():
        message = user_msg.strip()
        st.session_state.chat_history.append({"role": "user", "content": message})

        with st.spinner("Thinking…"):
            result = _api_post(
                "/api/chat",
                {
                    "message": message,
                    "session_id": st.session_state.session_id,
                    "ticker_context": ticker_ctx_val,
                },
                timeout=45,
            )

        if result:
            st.session_state.chat_history.append({
                "role": "assistant",
                "content": result.get("response", "No response received."),
                "sources": result.get("sources", []),
                "followups": result.get("suggested_followups", []),
            })

        st.rerun()
