"""
FIFTH THIRD BANK — AI RISK INTELLIGENCE PLATFORM
UI/UX: Bloomberg Terminal × Swiss Banking Design System
- Light warm parchment base (NOT dark navy)
- Crimson/scarlet accent (NOT blue)
- Playfair Display serif headers (NOT Inter)
- Top navigation bar (NOT left sidebar)
- Mosaic card grid layout (NOT standard columns)
- Dense data tables, terminal-style readouts
- Completely differentiated from Walmart platform
"""
import sys, os, time, random
from datetime import datetime, timedelta

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px

ROOT = os.path.dirname(os.path.dirname(__file__))
sys.path.insert(0, ROOT)

from data.generators.engine import engine
from agents.orchestration.engine import FifthThirdOrchestrator

st.set_page_config(
    page_title="5/3 Risk Intelligence",
    page_icon="🏛️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ═══════════════════════════════════════════════════════════════════════════════
#  DESIGN SYSTEM — Bloomberg × Swiss Banking
#  Completely different from Walmart: Light, Serif, Crimson, Top-nav, Mosaic
# ═══════════════════════════════════════════════════════════════════════════════
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@400;500;600;700;800&family=IBM+Plex+Mono:wght@300;400;500;600&family=Source+Serif+4:wght@300;400;500;600&family=DM+Sans:wght@300;400;500;600&display=swap');

/* ── ROOT TOKENS ─────────────────────────────────────────────────────────── */
:root {
  /* Base — warm parchment (NOT dark) */
  --bg:       #F4F1EB;
  --bg-1:     #EDE9E0;
  --bg-2:     #E6E1D5;
  --bg-card:  #FAFAF7;
  --bg-dark:  #1C1C1A;
  --bg-panel: #F0ECE4;

  /* Accent — crimson scarlet (NOT blue) */
  --red:      #B91C1C;
  --red-l:    #DC2626;
  --red-xl:   #FEE2E2;
  --red-gl:   rgba(185,28,28,0.08);

  /* Typography */
  --ink:      #1A1714;
  --ink-2:    #3D3830;
  --ink-3:    #6B6257;
  --ink-4:    #A09890;
  --rule:     rgba(26,23,20,0.12);

  /* Status — NOT blue system */
  --crit:     #991B1B;
  --high:     #92400E;
  --med:      #1E40AF;
  --low:      #166534;
  --reg:      #4C1D95;

  /* Terminal green for live data */
  --term:     #15803D;
  --term-bg:  #F0FDF4;
}

/* ── RESET ───────────────────────────────────────────────────────────────── */
html, body, [class*="css"] {
  font-family: 'DM Sans', sans-serif !important;
  background: var(--bg) !important;
  color: var(--ink) !important;
}
.stApp { background: var(--bg) !important; }
.main .block-container {
  padding: 0 !important;
  max-width: 100% !important;
}

/* ── HIDE SIDEBAR COMPLETELY ─────────────────────────────────────────────── */
[data-testid="stSidebar"] { display: none !important; }
[data-testid="collapsedControl"] { display: none !important; }
section[data-testid="stSidebarContent"] { display: none !important; }

/* ── TOP NAVIGATION BAR ──────────────────────────────────────────────────── */
.topbar {
  background: var(--bg-dark);
  padding: 0 32px;
  display: flex;
  align-items: center;
  gap: 0;
  height: 52px;
  border-bottom: 2px solid var(--red);
  position: sticky;
  top: 0;
  z-index: 999;
}
.topbar-brand {
  display: flex;
  align-items: baseline;
  gap: 10px;
  margin-right: 40px;
}
.topbar-brand-name {
  font-family: 'Playfair Display', serif;
  font-size: 17px;
  font-weight: 700;
  color: #FAFAF7;
  letter-spacing: 0.01em;
}
.topbar-brand-sub {
  font-family: 'IBM Plex Mono', monospace;
  font-size: 9px;
  color: var(--red-l);
  letter-spacing: 0.15em;
  text-transform: uppercase;
}
.topbar-time {
  margin-left: auto;
  font-family: 'IBM Plex Mono', monospace;
  font-size: 11px;
  color: #A09880;
  letter-spacing: 0.05em;
}
.topbar-status {
  font-family: 'IBM Plex Mono', monospace;
  font-size: 10px;
  color: #22C55E;
  margin-left: 24px;
  letter-spacing: 0.08em;
}

/* ── NAV PILLS (horizontal) ──────────────────────────────────────────────── */
.nav-row {
  background: var(--bg-1);
  border-bottom: 1px solid var(--rule);
  padding: 0 32px;
  display: flex;
  gap: 2px;
  overflow-x: auto;
}
.stRadio [role="radiogroup"] {
  display: flex !important;
  flex-direction: row !important;
  gap: 2px !important;
  flex-wrap: nowrap !important;
  overflow-x: auto;
}
.stRadio label {
  white-space: nowrap !important;
  font-family: 'DM Sans', sans-serif !important;
  font-size: 11.5px !important;
  font-weight: 500 !important;
  color: var(--ink-3) !important;
  padding: 10px 16px !important;
  border-radius: 0 !important;
  border: none !important;
  border-bottom: 2px solid transparent !important;
  background: transparent !important;
  cursor: pointer !important;
  transition: all 0.15s !important;
  letter-spacing: 0.02em !important;
}
.stRadio label:hover {
  color: var(--red) !important;
  background: rgba(185,28,28,0.04) !important;
}

/* ── CONTENT WRAPPER ─────────────────────────────────────────────────────── */
.content-wrap {
  padding: 28px 32px;
  max-width: 1680px;
}

/* ── PAGE HEADER — serif style ────────────────────────────────────────────── */
.page-head {
  border-left: 4px solid var(--red);
  padding-left: 18px;
  margin-bottom: 28px;
}
.page-head-rule {
  font-family: 'IBM Plex Mono', monospace;
  font-size: 9.5px;
  color: var(--red);
  letter-spacing: 0.22em;
  text-transform: uppercase;
  margin-bottom: 4px;
}
.page-head-title {
  font-family: 'Playfair Display', serif;
  font-size: 26px;
  font-weight: 700;
  color: var(--ink);
  line-height: 1.2;
}
.page-head-sub {
  font-family: 'DM Sans', sans-serif;
  font-size: 12.5px;
  color: var(--ink-3);
  margin-top: 5px;
}

/* ── REG TICKER — horizontal scrolling banner ─────────────────────────────── */
.reg-ticker {
  background: var(--bg-dark);
  color: #A09880;
  font-family: 'IBM Plex Mono', monospace;
  font-size: 10px;
  padding: 6px 32px;
  letter-spacing: 0.05em;
  border-bottom: 1px solid rgba(255,255,255,0.06);
  white-space: nowrap;
  overflow: hidden;
}
.reg-ticker span { color: var(--red-l); margin: 0 8px; }

/* ── KPI MOSAIC TILES ─────────────────────────────────────────────────────── */
.kpi-grid {
  display: grid;
  grid-template-columns: repeat(6, 1fr);
  gap: 1px;
  background: var(--rule);
  border: 1px solid var(--rule);
  border-radius: 6px;
  overflow: hidden;
  margin-bottom: 28px;
}
.kpi-tile {
  background: var(--bg-card);
  padding: 18px 20px;
}
.kpi-tile:first-child { border-radius: 6px 0 0 6px; }
.kpi-tile:last-child  { border-radius: 0 6px 6px 0; }
.kpi-label {
  font-family: 'IBM Plex Mono', monospace;
  font-size: 9px;
  font-weight: 600;
  color: var(--ink-4);
  text-transform: uppercase;
  letter-spacing: 0.18em;
  margin-bottom: 8px;
}
.kpi-value {
  font-family: 'Playfair Display', serif;
  font-size: 28px;
  font-weight: 700;
  color: var(--ink);
  line-height: 1;
  margin-bottom: 4px;
}
.kpi-value.alert { color: var(--crit); }
.kpi-value.warn  { color: var(--high); }
.kpi-value.ok    { color: var(--low);  }
.kpi-delta {
  font-family: 'DM Sans', sans-serif;
  font-size: 10.5px;
  color: var(--ink-4);
}

/* ── SECTION DIVIDER ─────────────────────────────────────────────────────── */
.sdiv {
  display: flex;
  align-items: center;
  gap: 14px;
  margin: 28px 0 16px;
}
.sdiv-label {
  font-family: 'IBM Plex Mono', monospace;
  font-size: 9.5px;
  font-weight: 600;
  color: var(--red);
  letter-spacing: 0.22em;
  text-transform: uppercase;
  white-space: nowrap;
}
.sdiv-line {
  flex: 1;
  height: 1px;
  background: var(--rule);
}

/* ── CARDS ────────────────────────────────────────────────────────────────── */
.card {
  background: var(--bg-card);
  border: 1px solid var(--rule);
  border-radius: 6px;
  padding: 20px 22px;
  margin: 6px 0;
}
.card-sm {
  background: var(--bg-card);
  border: 1px solid var(--rule);
  border-radius: 5px;
  padding: 14px 16px;
  margin: 4px 0;
}
.card-dark {
  background: var(--bg-dark);
  border: 1px solid rgba(255,255,255,0.06);
  border-radius: 6px;
  padding: 20px 22px;
  margin: 6px 0;
}
.card-accent {
  background: var(--bg-card);
  border: 1px solid var(--rule);
  border-left: 3px solid var(--red);
  border-radius: 0 6px 6px 0;
  padding: 14px 16px;
  margin: 5px 0;
}
.card-accent.sev-high { border-left-color: #B45309; }
.card-accent.sev-med  { border-left-color: #1D4ED8; }
.card-accent.sev-low  { border-left-color: #15803D; }
.card-accent.sev-reg  { border-left-color: #6D28D9; }

/* ── ALERT ROWS ───────────────────────────────────────────────────────────── */
.alert-title {
  font-family: 'DM Sans', sans-serif;
  font-size: 12.5px;
  font-weight: 600;
  color: var(--ink);
}
.alert-body {
  font-family: 'Source Serif 4', serif;
  font-size: 13px;
  color: var(--ink-2);
  margin: 5px 0 3px;
  line-height: 1.55;
}
.alert-meta {
  font-family: 'IBM Plex Mono', monospace;
  font-size: 10px;
  color: var(--ink-4);
}

/* ── BADGES ───────────────────────────────────────────────────────────────── */
.tag {
  display: inline-block;
  padding: 1.5px 8px;
  border-radius: 3px;
  font-family: 'IBM Plex Mono', monospace;
  font-size: 9.5px;
  font-weight: 600;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  margin: 0 2px;
}
.tag-crit { background: #FEE2E2; color: #991B1B; }
.tag-high { background: #FEF3C7; color: #92400E; }
.tag-med  { background: #DBEAFE; color: #1E40AF; }
.tag-low  { background: #DCFCE7; color: #166534; }
.tag-reg  { background: #EDE9FE; color: #4C1D95; }
.tag-dark { background: var(--bg-dark); color: #A09880; }

/* ── TERMINAL READOUT ─────────────────────────────────────────────────────── */
.terminal {
  background: #111110;
  border: 1px solid #2A2A28;
  border-radius: 5px;
  padding: 16px 18px;
  font-family: 'IBM Plex Mono', monospace;
  font-size: 11px;
  color: #C8C4BC;
  line-height: 2;
  max-height: 380px;
  overflow-y: auto;
}
.term-ts   { color: #6B6257; }
.term-ok   { color: #22C55E; }
.term-warn { color: #EAB308; }
.term-err  { color: #EF4444; }
.term-blue { color: #60A5FA; }
.term-bold { color: #FAFAF7; font-weight: 500; }

/* ── TRACE STEPS ─────────────────────────────────────────────────────────── */
.tstep {
  border-left: 2px solid var(--rule);
  padding: 4px 12px;
  margin: 2px 0;
  font-family: 'IBM Plex Mono', monospace;
  font-size: 11px;
  color: var(--ink-3);
  background: var(--bg-panel);
}
.tstep-T { border-left-color: #6D28D9; }
.tstep-A { border-left-color: #92400E; }
.tstep-O { border-left-color: #166534; }
.tstep-F { border-left-color: var(--red); color: var(--ink); font-weight: 500; }

/* ── CHAT BUBBLES ─────────────────────────────────────────────────────────── */
.chat-wrap { overflow: hidden; min-height: 8px; }
.chat-user {
  background: var(--bg-dark);
  color: #FAFAF7;
  padding: 11px 16px;
  border-radius: 14px 14px 3px 14px;
  max-width: 72%;
  float: right;
  clear: both;
  margin: 8px 0;
  font-family: 'DM Sans', sans-serif;
  font-size: 13.5px;
}
.chat-ai {
  background: var(--bg-card);
  border: 1px solid var(--rule);
  border-left: 3px solid var(--red);
  color: var(--ink);
  padding: 14px 18px;
  border-radius: 0 14px 14px 14px;
  max-width: 88%;
  float: left;
  clear: both;
  margin: 8px 0;
  font-family: 'Source Serif 4', serif;
  font-size: 13.5px;
  line-height: 1.72;
}
.chat-meta {
  font-family: 'IBM Plex Mono', monospace;
  font-size: 9.5px;
  color: var(--ink-4);
  margin-bottom: 8px;
  border-bottom: 1px solid var(--rule);
  padding-bottom: 6px;
}
.chat-cite {
  font-family: 'IBM Plex Mono', monospace;
  font-size: 9.5px;
  color: var(--red);
  border-top: 1px solid var(--rule);
  margin-top: 10px;
  padding-top: 6px;
}

/* ── STREAMLIT OVERRIDES ─────────────────────────────────────────────────── */
[data-testid="metric-container"] {
  background: var(--bg-card) !important;
  border: 1px solid var(--rule) !important;
  border-radius: 5px !important;
  padding: 16px 18px !important;
}
[data-testid="stMetricValue"] {
  font-family: 'Playfair Display', serif !important;
  font-size: 1.8rem !important;
  font-weight: 700 !important;
  color: var(--ink) !important;
}
[data-testid="stMetricLabel"] {
  font-family: 'IBM Plex Mono', monospace !important;
  font-size: 9.5px !important;
  color: var(--ink-4) !important;
  text-transform: uppercase !important;
  letter-spacing: 0.14em !important;
  font-weight: 600 !important;
}
.stButton > button {
  background: var(--bg-dark) !important;
  color: #FAFAF7 !important;
  border: none !important;
  border-radius: 4px !important;
  font-family: 'IBM Plex Mono', monospace !important;
  font-size: 12px !important;
  font-weight: 600 !important;
  letter-spacing: 0.06em !important;
  padding: 10px 22px !important;
  transition: background 0.15s !important;
}
.stButton > button:hover {
  background: var(--red) !important;
}
.stTabs [data-baseweb="tab-list"] {
  background: var(--bg-panel) !important;
  border: 1px solid var(--rule) !important;
  border-radius: 5px !important;
  padding: 3px !important;
  gap: 2px !important;
}
.stTabs [data-baseweb="tab"] {
  background: transparent !important;
  color: var(--ink-3) !important;
  border-radius: 3px !important;
  font-family: 'IBM Plex Mono', monospace !important;
  font-size: 11px !important;
  letter-spacing: 0.04em !important;
}
.stTabs [aria-selected="true"] {
  background: var(--bg-dark) !important;
  color: #FAFAF7 !important;
}
.stDataFrame {
  border: 1px solid var(--rule) !important;
  border-radius: 5px !important;
}
.stTextInput input {
  background: var(--bg-card) !important;
  border: 1px solid var(--rule) !important;
  color: var(--ink) !important;
  border-radius: 4px !important;
  font-family: 'DM Sans', sans-serif !important;
}
.stTextInput input:focus {
  border-color: var(--red) !important;
  box-shadow: 0 0 0 2px rgba(185,28,28,0.10) !important;
}
.streamlit-expanderHeader {
  background: var(--bg-panel) !important;
  border: 1px solid var(--rule) !important;
  border-radius: 4px !important;
  font-family: 'IBM Plex Mono', monospace !important;
  font-size: 11px !important;
  color: var(--ink-3) !important;
}
::-webkit-scrollbar { width: 4px; height: 4px; }
::-webkit-scrollbar-track { background: var(--bg-1); }
::-webkit-scrollbar-thumb { background: var(--rule); border-radius: 2px; }
::-webkit-scrollbar-thumb:hover { background: var(--ink-4); }

/* ── AGENT PIPELINE BUTTON ────────────────────────────────────────────────── */
.run-btn-wrap {
  background: linear-gradient(135deg, #1C1C1A 0%, #2A2A26 100%);
  border: 1px solid rgba(185,28,28,0.4);
  border-radius: 6px;
  padding: 20px 24px;
  margin-bottom: 20px;
}

/* ── DATA TABLE HEADER ────────────────────────────────────────────────────── */
.tbl-head {
  font-family: 'IBM Plex Mono', monospace;
  font-size: 9px;
  color: var(--ink-4);
  text-transform: uppercase;
  letter-spacing: 0.18em;
  padding: 8px 0;
  border-bottom: 2px solid var(--rule);
  margin-bottom: 4px;
}
.tbl-row {
  padding: 8px 0;
  border-bottom: 1px solid rgba(26,23,20,0.06);
  font-size: 12.5px;
  color: var(--ink-2);
}

/* ── NODE LABEL ───────────────────────────────────────────────────────────── */
.node-label {
  font-family: 'IBM Plex Mono', monospace;
  font-size: 9px;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--ink-4);
}
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
#  PLOTLY THEME — warm paper + crimson accents
# ─────────────────────────────────────────────────────────────────────────────
BG_PLOT  = "#FAFAF7"
GRID_C   = "rgba(26,23,20,0.07)"
TICK_C   = "#A09890"
CRIT     = "#B91C1C"
HIGH     = "#B45309"
MED      = "#1D4ED8"
LOW      = "#15803D"
PURPLE   = "#6D28D9"
CHARCOAL = "#1C1C1A"
SAND     = "#C8A86A"

def _fig(fig, h=280):
    fig.update_layout(
        height=h, margin=dict(t=10, b=10, l=10, r=10),
        plot_bgcolor=BG_PLOT, paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color=TICK_C, family="IBM Plex Mono, monospace", size=10),
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color=TICK_C, size=9.5)),
        xaxis=dict(gridcolor=GRID_C, linecolor=GRID_C, tickcolor=TICK_C, zerolinecolor=GRID_C),
        yaxis=dict(gridcolor=GRID_C, linecolor=GRID_C, tickcolor=TICK_C, zerolinecolor=GRID_C),
    )
    return fig

def tag(sev, label=None):
    classes = {"Critical":"tag-crit","High":"tag-high","Medium":"tag-med","Low":"tag-low","Regulatory":"tag-reg"}
    cls = classes.get(sev, "tag-med")
    return f'<span class="tag {cls}">{label or sev}</span>'

def rtag(label):
    return f'<span class="tag tag-reg">{label}</span>'

def sdiv(label):
    return f'<div class="sdiv"><span class="sdiv-label">{label}</span><div class="sdiv-line"></div></div>'

# ─────────────────────────────────────────────────────────────────────────────
#  SESSION STATE
# ─────────────────────────────────────────────────────────────────────────────
for k, v in [("orc", None), ("pipeline", None), ("chat_hist", []), ("data_ready", False)]:
    if k not in st.session_state:
        st.session_state[k] = v
if st.session_state.orc is None:
    st.session_state.orc = FifthThirdOrchestrator()
ORC = st.session_state.orc

if not st.session_state.data_ready:
    with st.spinner("Initializing data engine…"):
        engine.initialize(verbose=False)
        st.session_state.data_ready = True

# ─────────────────────────────────────────────────────────────────────────────
#  TOP BAR
# ─────────────────────────────────────────────────────────────────────────────
now_ = datetime.now()
pr   = st.session_state.pipeline
live_status = "● LIVE" if pr else "● STANDBY"

st.markdown(f"""
<div class="topbar">
  <div class="topbar-brand">
    <span class="topbar-brand-name">Fifth Third Bank</span>
    <span class="topbar-brand-sub">AI Risk Intelligence</span>
  </div>
  <div style="width:1px;height:26px;background:rgba(255,255,255,0.12);margin-right:32px;"></div>
  <span style="font-family:'IBM Plex Mono',monospace;font-size:10px;color:#6B6257;letter-spacing:.04em;">
    SR 11-7 &nbsp;·&nbsp; BCBS 239 &nbsp;·&nbsp; SOX ITGC &nbsp;·&nbsp; NIST AI RMF &nbsp;·&nbsp; BSA/AML &nbsp;·&nbsp; CCAR/DFAST
  </span>
  <span class="topbar-status">{live_status}</span>
  <span class="topbar-time">{now_.strftime('%Y-%m-%d %H:%M:%S ET')}</span>
</div>
<div class="reg-ticker">
  REGULATORY &nbsp;<span>▶</span>&nbsp; SR 11-7: Model Risk Management Framework &nbsp;|&nbsp;
  BCBS 239: Risk Data Aggregation &nbsp;|&nbsp; SOX ITGC: IT General Controls &nbsp;|&nbsp;
  NIST AI RMF 1.0: Responsible AI Governance &nbsp;|&nbsp; BSA/AML: Bank Secrecy Act Compliance &nbsp;|&nbsp;
  CCAR/DFAST: Capital Adequacy Stress Testing &nbsp;|&nbsp; ECOA/Reg B: Fair Lending &nbsp;|&nbsp;
  CECL/ASC 326: Current Expected Credit Loss &nbsp;|&nbsp; FRTB/Basel III: Market Risk &nbsp;<span>◀</span>
</div>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
#  HORIZONTAL NAV (replaces sidebar)
# ─────────────────────────────────────────────────────────────────────────────
st.markdown('<div style="background:var(--bg-1);border-bottom:1px solid var(--rule);padding:0 32px;">', unsafe_allow_html=True)
page = st.radio("page", [
    "COMMAND", "INGESTION", "AGENTS", "FRAUD", "CREDIT", "MARKET", "AML", "GOVERNANCE", "QUERY", "LLMOPS", "ARCHITECTURE"
], horizontal=True, label_visibility="collapsed")
st.markdown('</div>', unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
#  CONTENT AREA wrapper helper
# ─────────────────────────────────────────────────────────────────────────────
def wrap_start():
    st.markdown('<div style="padding:28px 32px;">', unsafe_allow_html=True)
def wrap_end():
    st.markdown('</div>', unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
#  SHARED DATA
# ─────────────────────────────────────────────────────────────────────────────
txns  = engine.transactions
loans = engine.loans
pos   = engine.market_positions
mods  = engine.model_registry
obs   = engine.llm_observability


# ══════════════════════════════════════════════════════════════════════════════
#  COMMAND CENTER
# ══════════════════════════════════════════════════════════════════════════════
if page == "COMMAND":
    wrap_start()

    st.markdown("""
    <div class="page-head">
      <div class="page-head-rule">Enterprise Risk Command</div>
      <div class="page-head-title">Risk Intelligence Dashboard</div>
      <div class="page-head-sub">Real-time monitoring across Fraud · Credit · Market · AML · Governance · Model Risk</div>
    </div>
    """, unsafe_allow_html=True)

    # KPI mosaic
    fraud_rate = txns["fraud_label"].mean() * 100
    ecl_total  = loans["ecl_estimate"].sum() / 1e6
    var_total  = pos["var_1d_99pct"].sum() / 1e6
    aml_ct     = int(txns["aml_flag"].sum())
    dpd30      = int((loans["days_past_due"] >= 30).sum())
    crit_alts  = engine.credit_alerts[engine.credit_alerts["severity"] == "Critical"].shape[0]

    st.markdown(f"""
    <div class="kpi-grid">
      <div class="kpi-tile">
        <div class="kpi-label">Daily Transactions</div>
        <div class="kpi-value">{len(txns):,}</div>
        <div class="kpi-delta">+3.2% vs prior period</div>
      </div>
      <div class="kpi-tile">
        <div class="kpi-label">Fraud Rate</div>
        <div class="kpi-value {'alert' if fraud_rate > 0.4 else 'ok'}">{fraud_rate:.3f}%</div>
        <div class="kpi-delta">Target &lt; 0.50%</div>
      </div>
      <div class="kpi-tile">
        <div class="kpi-label">ECL Provision</div>
        <div class="kpi-value">${ecl_total:.1f}M</div>
        <div class="kpi-delta">CECL/ASC 326 monitored</div>
      </div>
      <div class="kpi-tile">
        <div class="kpi-label">Portfolio VaR (1d)</div>
        <div class="kpi-value {'alert' if var_total > 85 else 'warn' if var_total > 70 else 'ok'}">${var_total:.1f}M</div>
        <div class="kpi-delta">Limit: $85M &nbsp;|&nbsp; FRTB</div>
      </div>
      <div class="kpi-tile">
        <div class="kpi-label">AML Alerts</div>
        <div class="kpi-value {'warn' if aml_ct > 50 else ''}">{aml_ct:,}</div>
        <div class="kpi-delta">BSA monitoring active</div>
      </div>
      <div class="kpi-tile">
        <div class="kpi-label">Critical Risk Alerts</div>
        <div class="kpi-value {'alert' if crit_alts > 0 else 'ok'}">{crit_alts}</div>
        <div class="kpi-delta">SLA: 4h escalation</div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    # Charts row 1
    col_a, col_b = st.columns([3, 2])
    with col_a:
        st.markdown(sdiv("TRANSACTION VOLUME & FRAUD SIGNAL — 90 DAYS"), unsafe_allow_html=True)
        daily = txns.groupby("date").agg({"txn_id":"count","fraud_label":"sum","amount":"sum"}).reset_index()
        daily["date"] = pd.to_datetime(daily["date"])
        daily["fr"] = daily["fraud_label"] / daily["txn_id"] * 100
        fig = go.Figure()
        fig.add_trace(go.Bar(x=daily["date"], y=daily["txn_id"], name="Transactions",
            marker_color="rgba(28,28,26,0.12)", yaxis="y1"))
        fig.add_trace(go.Scatter(x=daily["date"], y=daily["fr"], name="Fraud %",
            line=dict(color=CRIT, width=2), yaxis="y2", mode="lines"))
        fig.update_layout(
            yaxis=dict(title="Volume", gridcolor=GRID_C),
            yaxis2=dict(title="Fraud %", overlaying="y", side="right", gridcolor=GRID_C, ticksuffix="%")
        )
        _fig(fig, 270)
        fig.update_layout(title=dict(text="Fraud Rate Overlay", font=dict(size=11, color=TICK_C)))
        st.plotly_chart(fig, use_container_width=True)

    with col_b:
        st.markdown(sdiv("LOAN PORTFOLIO STATUS"), unsafe_allow_html=True)
        sc = loans["status"].value_counts().reset_index(); sc.columns = ["s","c"]
        clrs = {"Current":LOW,"30-59 DPD":HIGH,"60-89 DPD":"#EA580C","90+ DPD":CRIT,"Non-Accrual":"#7F1D1D","Charged-Off":CHARCOAL}
        fig2 = go.Figure(go.Pie(labels=sc["s"], values=sc["c"], hole=0.58,
            marker_colors=[clrs.get(s, MED) for s in sc["s"]],
            textfont=dict(family="IBM Plex Mono", size=9)))
        _fig(fig2, 270)
        fig2.update_layout(title=dict(text="Portfolio Health", font=dict(size=11, color=TICK_C)))
        st.plotly_chart(fig2, use_container_width=True)

    # Charts row 2
    col_c, col_d = st.columns(2)
    with col_c:
        st.markdown(sdiv("CREDIT GRADE EXPOSURE"), unsafe_allow_html=True)
        gd = loans.groupby("credit_grade")["outstanding_balance"].sum().reset_index()
        ORDER = ["AAA","AA","A","BBB","BB","B","CCC"]
        gd["credit_grade"] = pd.Categorical(gd["credit_grade"], categories=ORDER, ordered=True)
        gd = gd.sort_values("credit_grade")
        gcols = [LOW, LOW, "#1D4ED8", SAND, HIGH, CRIT, "#7F1D1D"]
        fig3 = go.Figure(go.Bar(x=gd["credit_grade"], y=gd["outstanding_balance"]/1e6,
            marker_color=gcols, marker_line_width=0))
        fig3.update_yaxes(tickprefix="$", ticksuffix="M")
        _fig(fig3, 250)
        fig3.update_layout(title=dict(text="Exposure by Rating ($M)", font=dict(size=11, color=TICK_C)))
        st.plotly_chart(fig3, use_container_width=True)

    with col_d:
        st.markdown(sdiv("RECENT RISK ALERTS"), unsafe_allow_html=True)
        for _, row in engine.credit_alerts.head(5).iterrows():
            sev_cls = {"Critical":"","High":"sev-high","Medium":"sev-med","Low":"sev-low"}.get(row["severity"],"")
            reg_txt = rtag(row["regulatory_ref"]) if row.get("regulatory_ref") else ""
            st.markdown(f"""
            <div class="card-accent {sev_cls}">
              <div style="display:flex;justify-content:space-between;align-items:baseline;">
                <span class="alert-title">{row['alert_type'].replace('_',' ')}</span>
                {tag(row['severity'])} {reg_txt}
              </div>
              <div class="alert-body">{row['description']}</div>
              <div class="alert-meta">{str(row['timestamp'])[:16]} &nbsp;|&nbsp; ECL Δ ${row['ecl_delta_mm']:.1f}M &nbsp;|&nbsp; {row['status']}</div>
            </div>
            """, unsafe_allow_html=True)

    wrap_end()


# ══════════════════════════════════════════════════════════════════════════════
#  REAL-TIME INGESTION
# ══════════════════════════════════════════════════════════════════════════════
elif page == "INGESTION":
    wrap_start()
    st.markdown("""
    <div class="page-head">
      <div class="page-head-rule">Data Ingestion Layer</div>
      <div class="page-head-title">Real-Time Pipeline Monitor</div>
      <div class="page-head-sub">Apache Kafka · Snowpipe · PostgreSQL · MongoDB · Neo4j · Kinesis</div>
    </div>
    """, unsafe_allow_html=True)

    TOPICS = {
        "ft53.txn.card":       {"p":32,"m":random.randint(400,1200),"l":random.randint(0,60)},
        "ft53.txn.ach":        {"p":16,"m":random.randint(100,400), "l":random.randint(0,30)},
        "ft53.fraud.scores":   {"p":8, "m":random.randint(200,800), "l":random.randint(0,20)},
        "ft53.aml.alerts":     {"p":4, "m":random.randint(5,40),    "l":random.randint(0,8)},
        "ft53.credit.events":  {"p":8, "m":random.randint(20,80),   "l":random.randint(0,15)},
        "ft53.market.pos":     {"p":4, "m":random.randint(10,50),   "l":0},
    }

    col1, col2, col3 = st.columns(3)
    for i, (topic, s_) in enumerate(TOPICS.items()):
        lag_ok = s_["l"] < 30
        dot = "●" ; dot_c = "#22C55E" if lag_ok else "#EAB308"
        with [col1, col2, col3][i % 3]:
            st.markdown(f"""
            <div class="card-sm">
              <div style="font-family:'IBM Plex Mono',monospace;font-size:9px;color:var(--ink-4);margin-bottom:8px;">
                <span style="color:{dot_c};">{dot}</span> {topic}
              </div>
              <div style="font-family:'Playfair Display',serif;font-size:24px;font-weight:700;color:var(--ink);">
                {s_['m']:,} <span style="font-size:12px;font-family:'IBM Plex Mono',monospace;color:var(--ink-4);">msg/s</span>
              </div>
              <div style="font-family:'IBM Plex Mono',monospace;font-size:9.5px;color:var(--ink-4);margin-top:5px;">
                P={s_['p']} &nbsp;·&nbsp; lag={s_['l']}ms
              </div>
            </div>
            """, unsafe_allow_html=True)

    st.markdown(sdiv("LIVE TRANSACTION STREAM"), unsafe_allow_html=True)
    ttypes = ["DEBIT_CARD","CREDIT_CARD","ACH_DEBIT","WIRE","ACH_CREDIT","ATM","ZELLE"]
    states_ = list(engine.banking_centers["state"].unique())
    evs = sorted([{
        "ts": (datetime.now() - timedelta(seconds=random.randint(0, 90))).strftime("%H:%M:%S.%f")[:12],
        "type": random.choice(ttypes),
        "cust": f"CUST-{random.randint(1,50000):09d}",
        "amt": f"${random.uniform(10,50000):.2f}",
        "state": random.choice(states_),
        "score": round(random.uniform(0, 0.99), 3),
    } for _ in range(40)], key=lambda x: x["ts"], reverse=True)

    feed = '<div class="terminal">'
    for ev in evs:
        sc = ev["score"]
        sc_class = "term-err" if sc > 0.92 else "term-warn" if sc > 0.65 else "term-ok"
        sc_lbl   = "⛔ BLOCKED" if sc > 0.92 else "⚠ STEP-UP" if sc > 0.65 else "✓ APPROVED"
        feed += (f'<div><span class="term-ts">{ev["ts"]}</span>'
                 f' &nbsp;<span class="term-blue">{ev["type"]:<18}</span>'
                 f' &nbsp;<span style="color:#A09880;">{ev["cust"]}</span>'
                 f' &nbsp;<span class="term-bold" style="min-width:90px;display:inline-block;">{ev["amt"]}</span>'
                 f' &nbsp;<span class="{sc_class}">{sc_lbl} ({sc:.3f})</span></div>')
    feed += '</div>'
    st.markdown(feed, unsafe_allow_html=True)

    st.markdown(sdiv("SOURCE SYSTEM HEALTH"), unsafe_allow_html=True)
    col_x, col_y = st.columns(2)
    sources = [
        ("PostgreSQL — Core Banking","99.98%","PRIMARY","Active"),
        ("MongoDB — Customer 360","99.95%","SECONDARY","Active"),
        ("Neo4j — Entity Graph","99.97%","GRAPH","Active"),
        ("Snowflake — Lakehouse","99.99%","WAREHOUSE","Active"),
        ("Databricks — Feature Store","99.94%","COMPUTE","Active"),
        ("Azure Data Lake — Archive","99.90%","ARCHIVE","Active"),
    ]
    for i, (name, uptime, role, status) in enumerate(sources):
        with (col_x if i < 3 else col_y):
            st.markdown(f"""
            <div style="display:flex;justify-content:space-between;align-items:center;padding:9px 0;border-bottom:1px solid var(--rule);">
              <span style="font-size:12.5px;color:var(--ink-2);">● {name}</span>
              <span style="font-family:'IBM Plex Mono',monospace;font-size:10px;color:var(--ink-4);">{role}</span>
              <span style="font-family:'IBM Plex Mono',monospace;font-size:10.5px;font-weight:600;color:{LOW};">{uptime}</span>
            </div>
            """, unsafe_allow_html=True)

    wrap_end()


# ══════════════════════════════════════════════════════════════════════════════
#  AGENT ORCHESTRATION
# ══════════════════════════════════════════════════════════════════════════════
elif page == "AGENTS":
    wrap_start()
    st.markdown("""
    <div class="page-head">
      <div class="page-head-rule">AI Agent Orchestration</div>
      <div class="page-head-title">Multi-Agent Risk Pipeline</div>
      <div class="page-head-sub">LangGraph execution graph · 7 risk agents · A2A messaging · HITL gating · SR 11-7 compliant</div>
    </div>
    """, unsafe_allow_html=True)

    # Run button in dark panel
    st.markdown('<div class="run-btn-wrap">', unsafe_allow_html=True)
    col_b, col_s = st.columns([3, 1])
    with col_b:
        st.markdown('<p style="font-family:\'IBM Plex Mono\',monospace;font-size:11px;color:#A09880;margin-bottom:12px;letter-spacing:.04em;">EXECUTE ENTERPRISE RISK PIPELINE — Runs all 7 agents with full regulatory compliance checks</p>', unsafe_allow_html=True)
        if st.button("▶  RUN ENTERPRISE RISK PIPELINE", use_container_width=True):
            ctx = {
                "transactions": txns, "loans": loans, "market_positions": pos,
                "customers": engine.customers, "credit_alerts": engine.credit_alerts,
                "model_registry": mods, "feature_store": engine.feature_store,
                "shap_reports": engine.shap_reports, "policy_docs": engine.policy_docs,
            }
            ALIST = [
                ("FraudIntelAgent",     "XGBoost scoring 80K txns + SHAP adverse action codes"),
                ("CreditRiskAgent",     "CECL/ASC 326 PD/LGD/EAD across 25K loans"),
                ("MarketRiskAgent",     "Historical Sim VaR + FRTB sensitivity analysis"),
                ("AMLComplianceAgent",  "BSA/AML screening — CTR/SAR + Neo4j graph"),
                ("ModelGovernanceAgent","SR 11-7 audit — PSI drift + revalidation"),
                ("RiskSynthesisAgent",  "Enterprise risk synthesis — CRO narrative"),
                ("RegQueryAgent",       "GraphRAG index initialized — 8 policy docs"),
            ]
            prog = st.progress(0); box = st.empty()
            for i, (ag, msg) in enumerate(ALIST):
                box.markdown(f'<div class="terminal" style="padding:10px 16px;"><span class="term-ok">▶</span> <span class="term-bold">[{ag}]</span> <span style="color:#A09880;">{msg}</span></div>', unsafe_allow_html=True)
                prog.progress((i + 1) / len(ALIST)); time.sleep(0.45)
            result = ORC.run_pipeline(ctx, "SCHEDULED")
            st.session_state.pipeline = result
            prog.empty(); box.empty()
            reg_ct = sum(1 for a in result.alerts if a.get("regulatory"))
            st.success(f"✓ {result.run_id} · {result.metadata['elapsed_sec']:.2f}s · {len(result.alerts)} alerts ({reg_ct} regulatory) · {len(result.hitl_queue)} HITL · ${result.metadata['total_cost_usd']:.5f}")
    with col_s:
        if st.session_state.pipeline:
            res = st.session_state.pipeline
            st.markdown(f"""
            <div class="card-dark" style="margin-top:0;">
              <div style="font-family:'IBM Plex Mono',monospace;font-size:10px;color:#A09880;line-height:2.2;">
                <div><span style="color:#6B6257;">RUN</span> {res.run_id}</div>
                <div><span style="color:#6B6257;">STATUS</span> <span style="color:#22C55E;">{res.status}</span></div>
                <div><span style="color:#6B6257;">ALERTS</span> {len(res.alerts)}</div>
                <div><span style="color:#6B6257;">HITL</span> {len(res.hitl_queue)}</div>
                <div><span style="color:#6B6257;">COST</span> ${res.metadata.get('total_cost_usd',0):.5f}</div>
              </div>
            </div>
            """, unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

    # Agent graph
    st.markdown(sdiv("AGENT EXECUTION GRAPH — 5-LAYER LANGGRAPH"), unsafe_allow_html=True)
    spec = ORC.graph_spec()
    LX = {1: .08, 2: .32, 3: .55, 4: .75, 5: .94}
    by_layer = {}
    for n in spec["nodes"]: by_layer.setdefault(n["layer"], []).append(n)
    np_ = {}
    for ln, nodes in sorted(by_layer.items()):
        for i, n in enumerate(nodes): np_[n["id"]] = (LX[ln], (i+1)/(len(nodes)+1))

    res = st.session_state.pipeline
    node_colors = {"FraudIntelAgent":"#991B1B","CreditRiskAgent":"#92400E","MarketRiskAgent":"#6D28D9",
                   "AMLComplianceAgent":"#1E40AF","ModelGovernanceAgent":"#166534",
                   "RiskSynthesisAgent":"#1C1C1A","RegQueryAgent":"#A09880"}

    fig_g = go.Figure()
    for e in spec["edges"]:
        x0, y0 = np_[e["from"]]; x1, y1 = np_[e["to"]]
        ec = CRIT if e["type"] == "regulatory" else HIGH if e["type"] == "alert" else "rgba(26,23,20,0.2)"
        fig_g.add_trace(go.Scatter(x=[x0,x1,None], y=[y0,y1,None], mode="lines",
            line=dict(color=ec, width=1.2), hoverinfo="none", showlegend=False))
        fig_g.add_annotation(x=(x0+x1)/2, y=(y0+y1)/2, text=e["label"],
            showarrow=False, font=dict(size=7.5, color=TICK_C, family="IBM Plex Mono"),
            bgcolor="rgba(244,241,235,0.9)", borderpad=2)

    for n in spec["nodes"]:
        x, y = np_[n["id"]]
        done = res and res.agent_outputs.get(n["id"], {}).get("status") in ("COMPLETED", "READY")
        nc = node_colors.get(n["id"], CHARCOAL)
        fig_g.add_trace(go.Scatter(x=[x], y=[y], mode="markers+text", showlegend=False,
            marker=dict(size=60, color=nc if done else "#E6E1D5",
                        line=dict(color=nc, width=2)),
            text=[n["id"].replace("Agent","")], textposition="middle center",
            textfont=dict(size=8, color="white" if done else TICK_C, family="IBM Plex Mono")))

    LL = {1:"PARALLEL L1", 2:"DEPENDENT L2", 3:"GOVERNANCE L3", 4:"SYNTHESIS L4", 5:"INTERFACE L5"}
    for ln, lx in LX.items():
        fig_g.add_annotation(x=lx, y=0.03, text=LL[ln], showarrow=False,
            font=dict(size=8, color=TICK_C, family="IBM Plex Mono"), xanchor="center")

    fig_g.update_layout(height=360, plot_bgcolor=BG_PLOT, paper_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(showgrid=False, showticklabels=False, zeroline=False, range=[0, 1.05]),
        yaxis=dict(showgrid=False, showticklabels=False, zeroline=False, range=[0, 1.05]),
        margin=dict(t=8, b=30, l=8, r=8))
    st.plotly_chart(fig_g, use_container_width=True)

    if not st.session_state.pipeline:
        st.info("Run the pipeline above to see detailed agent outputs and traces.")
    else:
        res = st.session_state.pipeline
        tabs = st.tabs(["FRAUD","CREDIT","MARKET","AML","GOVERNANCE","SYNTHESIS","TRACE","ALERTS","HITL","MESSAGES"])

        with tabs[0]:
            out = res.agent_outputs.get("FraudIntelAgent", {})
            c1,c2,c3,c4 = st.columns(4)
            c1.metric("Scored",f"{out.get('total_scored',0):,}"); c2.metric("Fraud",out.get("fraud_detected",0))
            c3.metric("Blocked",out.get("blocked",0)); c4.metric("AML Flags",out.get("aml_flag_count",0))
            for f in out.get("fraud_findings",[])[:5]:
                reg_lbl = rtag("SAR") if f.get("sar_required") else ""
                st.markdown(f'<div class="card-accent"><span class="alert-title">{f.get("pattern","").replace("_"," ").title()}</span> {tag("High")} {reg_lbl}<div class="alert-body">{f.get("description","")}</div><div class="alert-meta">count:{f.get("count",0)} · action:{f.get("action","")} · Reg B/ECOA</div></div>', unsafe_allow_html=True)

        with tabs[1]:
            out = res.agent_outputs.get("CreditRiskAgent", {})
            c1,c2,c3,c4 = st.columns(4)
            c1.metric("Exposure",f"${out.get('total_exposure_mm',0):.0f}M"); c2.metric("ECL",f"${out.get('total_ecl_mm',0):.1f}M")
            c3.metric("30+ DPD",f"{out.get('dpd_30_plus',0):,}"); c4.metric("Non-Accrual",out.get("non_accrual",0))
            bp = pd.DataFrame(out.get("by_product",[]))
            if len(bp): st.dataframe(bp[["product","outstanding_balance","ecl_estimate","pd_estimate"]].head(9),use_container_width=True,height=260)

        with tabs[2]:
            out = res.agent_outputs.get("MarketRiskAgent", {})
            c1,c2,c3,c4 = st.columns(4)
            c1.metric("VaR (1d)",f"${out.get('total_var_mm',0):.1f}M"); c2.metric("Stressed VaR",f"${out.get('total_stressed_var_mm',0):.1f}M")
            c3.metric("Breaches",len(out.get("limit_breaches",[]))); c4.metric("BT Exceptions",out.get("backtesting_exceptions",0))
            for br in out.get("limit_breaches",[]):
                st.markdown(f'<div class="card-accent">{tag("Critical")} {rtag("FRTB/Basel III")} <span class="alert-title">{br["desk"]}</span> VaR ${br["var_mm"]}M vs limit ${br["limit_mm"]}M (+{br["excess_pct"]:.1f}%)<div class="alert-meta">Escalation: CRO + Front Office within 2h</div></div>', unsafe_allow_html=True)

        with tabs[3]:
            out = res.agent_outputs.get("AMLComplianceAgent", {})
            c1,c2,c3,c4 = st.columns(4)
            c1.metric("AML Alerts",f"{out.get('aml_alerts',0):,}"); c2.metric("CTR Filings",out.get("ctr_filings",0))
            c3.metric("SAR Candidates",out.get("sar_candidates",0)); c4.metric("Structuring",out.get("structuring_suspects",0))
            for s_ in out.get("sar_filings",[])[:5]:
                st.markdown(f'<div class="card-accent sev-reg">{tag("High")} {rtag("BSA/AML")} {rtag("FinCEN")} <span class="alert-title">{s_.get("pattern","")}</span><div class="alert-meta">ID:{s_.get("sar_id")} · ${s_.get("amount",0):,.0f} · Deadline:{s_.get("filing_deadline")} · {s_.get("status")}</div></div>', unsafe_allow_html=True)

        with tabs[4]:
            out = res.agent_outputs.get("ModelGovernanceAgent", {})
            c1,c2,c3 = st.columns(3)
            c1.metric("Models Audited",out.get("total_models",0)); c2.metric("Drift Alerts",len(out.get("drift_alerts",[])))
            c3.metric("SR 11-7","✓ Compliant" if out.get("sr11_7_compliant",True) else "✗ Issues")
            for da in out.get("drift_alerts",[])[:5]:
                sev = "Critical" if da.get("psi",0) > 0.25 else "High"
                st.markdown(f'<div class="card-accent">{tag(sev)} {rtag("SR 11-7")} <span class="alert-title">{da.get("model_name","")}</span> — PSI={da.get("psi",0):.4f}<div class="alert-meta">Tier:{da.get("tier","")} · {da.get("action","")}</div></div>', unsafe_allow_html=True)

        with tabs[5]:
            out = res.agent_outputs.get("RiskSynthesisAgent", {}); kpis = out.get("kpis", {})
            c1,c2,c3,c4 = st.columns(4)
            c1.metric("Total Alerts",kpis.get("total_alerts",0)); c2.metric("Critical",kpis.get("critical_alerts",0))
            c3.metric("HITL Pending",kpis.get("hitl_pending",0)); c4.metric("Reg Flags",kpis.get("regulatory_flags",0))
            st.markdown(f'<div class="terminal">{out.get("narrative","").replace(chr(10),"<br/>")}</div>', unsafe_allow_html=True)
            for risk in out.get("strategic_risks",[]):
                st.markdown(f'<div class="card-accent">{tag(risk["severity"])} {rtag(risk["category"])} <span class="alert-title">{risk["title"]}</span><div class="alert-body">{risk["impact"]}</div><div class="alert-meta">Owner: {risk["owner"]} · {risk["risk_id"]}</div></div>', unsafe_allow_html=True)

        with tabs[6]:
            st.caption(f"{len(res.trace)} trace steps")
            sc_ = {"THOUGHT":"tstep-T","ACTION":"tstep-A","OBSERVATION":"tstep-O","DECISION":"tstep-F","FINAL":"tstep-F"}
            for step in res.trace[-55:]:
                cls = sc_.get(step.step_type, "")
                tool = f" → {step.tool_name}" if step.tool_name else ""
                st.markdown(f'<div class="tstep {cls}"><b>[{step.agent.replace("Agent","")}]</b> {step.step_type}{tool} — {step.content[:130]}</div>', unsafe_allow_html=True)

        with tabs[7]:
            for a in res.alerts:
                sev_cls = {"Critical":"","High":"sev-high","Medium":"sev-med"}.get(a["severity"],"")
                reg_lbl = rtag("REGULATORY") if a.get("regulatory") else ""
                st.markdown(f'<div class="card-accent {sev_cls}">{tag(a.get("severity","Medium"))} {reg_lbl} <span class="alert-title">{a.get("alert_type","")}</span> <span style="font-size:10px;color:var(--ink-4);">· {str(a.get("ts",""))[:16]} · {a.get("source_agent","")}</span><div class="alert-body" style="font-size:12.5px;">{a.get("description","")}</div></div>', unsafe_allow_html=True)

        with tabs[8]:
            if res.hitl_queue:
                for h in res.hitl_queue:
                    reg_lbl = rtag("REGULATORY") if h.regulatory else ""
                    st.markdown(f'<div class="card-accent">{tag(h.severity)} {reg_lbl} <span class="alert-title">HITL — {h.flag_id}</span> &nbsp; SLA: {h.sla_hours}h<div class="alert-body" style="font-size:12.5px;">{h.reason}</div><div class="alert-meta">{h.agent} · {h.created_ts[:16]}</div></div>', unsafe_allow_html=True)
            else:
                st.success("No HITL items — all decisions within auto-approval thresholds.")

        with tabs[9]:
            st.caption(f"{len(res.messages)} A2A messages")
            for msg in res.messages[:30]:
                pc = CRIT if msg.priority <= 2 else HIGH if msg.priority <= 4 else MED
                reg = rtag("REG") if msg.regulatory else ""
                st.markdown(f'<div class="terminal" style="padding:5px 12px;margin:2px 0;"><span style="color:{pc};">P{msg.priority}</span> &nbsp;<span style="color:#C8A86A;font-weight:500;">{msg.from_agent.replace("Agent","")}</span> → <span style="color:#A09880;">{msg.to_agent.replace("Agent","")}</span> [{msg.msg_type}] {msg.msg_id} {reg}</div>', unsafe_allow_html=True)

    wrap_end()


# ══════════════════════════════════════════════════════════════════════════════
#  FRAUD INTELLIGENCE
# ══════════════════════════════════════════════════════════════════════════════
elif page == "FRAUD":
    wrap_start()
    st.markdown("""
    <div class="page-head">
      <div class="page-head-rule">Fraud Risk Domain</div>
      <div class="page-head-title">Fraud Intelligence Center</div>
      <div class="page-head-sub">XGBoost v4.2 · SHAP Adverse Action Codes · Reg B / ECOA · Real-time decisioning at 200ms P99</div>
    </div>
    """, unsafe_allow_html=True)

    c1,c2,c3,c4,c5 = st.columns(5)
    c1.metric("Transactions",f"{len(txns):,}"); c2.metric("Fraud Events",f"{txns['fraud_label'].sum():,}")
    c3.metric("Fraud Rate",f"{txns['fraud_label'].mean()*100:.3f}%")
    c4.metric("Auto-Blocked",f"{(txns['status']=='BLOCKED').sum():,}"); c5.metric("AML Flags",f"{txns['aml_flag'].sum():,}")

    col_a, col_b = st.columns([3, 2])
    with col_a:
        st.markdown(sdiv("FRAUD PATTERN ANALYSIS"), unsafe_allow_html=True)
        pc = txns[txns["fraud_label"]==1]["fraud_pattern"].value_counts().reset_index()
        pc.columns = ["pattern","count"]
        fig = go.Figure(go.Bar(
            x=pc["count"], y=pc["pattern"].str.replace("_"," ").str.title(),
            orientation="h",
            marker_color=[CRIT if c > 30 else HIGH if c > 15 else MED for c in pc["count"]],
            marker_line_width=0,
        ))
        _fig(fig, 300); fig.update_layout(margin=dict(l=170,r=10,t=10,b=10),
            title=dict(text="", font=dict(size=11, color=TICK_C)))
        st.plotly_chart(fig, use_container_width=True)

    with col_b:
        st.markdown(sdiv("GEOGRAPHIC FRAUD DISTRIBUTION"), unsafe_allow_html=True)
        sf = txns[txns["fraud_label"]==1].groupby("state")["fraud_label"].count().reset_index()
        sf.columns = ["state","count"]
        fig2 = px.choropleth(sf, locations="state", locationmode="USA-states", color="count",
            scope="usa", color_continuous_scale=[[0,"rgba(185,28,28,0.05)"],[0.5,HIGH],[1,CRIT]])
        fig2.update_layout(height=300, margin=dict(t=8,b=8,l=8,r=8),
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor=BG_PLOT,
            geo=dict(bgcolor="rgba(0,0,0,0)", lakecolor=BG_PLOT, showland=True, landcolor="#F0ECE4"))
        st.plotly_chart(fig2, use_container_width=True)

    st.markdown(sdiv("XGBOOST RISK SCORE DISTRIBUTION — SHAP EXPLAINABILITY"), unsafe_allow_html=True)
    col_c, col_d = st.columns(2)
    with col_c:
        fig3 = px.histogram(txns, x="fraud_risk_score", nbins=40, color="fraud_label",
            color_discrete_map={0:"rgba(26,23,20,0.15)",1:CRIT},
            barmode="overlay", opacity=0.8)
        fig3.add_vline(x=0.65, line_dash="dash", line_color=HIGH, annotation_text="Step-Up threshold")
        fig3.add_vline(x=0.92, line_dash="dash", line_color=CRIT, annotation_text="Auto-Block")
        _fig(fig3, 260); st.plotly_chart(fig3, use_container_width=True)
    with col_d:
        st.markdown(sdiv("SHAP REPORT SAMPLE — REG B / ECOA"), unsafe_allow_html=True)
        shap = engine.shap_reports[["txn_id","prediction_score","decision","top_reason_1","top_reason_2","adverse_action_code"]].head(8)
        st.dataframe(shap, use_container_width=True, height=265)

    wrap_end()


# ══════════════════════════════════════════════════════════════════════════════
#  CREDIT RISK & CECL
# ══════════════════════════════════════════════════════════════════════════════
elif page == "CREDIT":
    wrap_start()
    st.markdown("""
    <div class="page-head">
      <div class="page-head-rule">Credit Risk Domain</div>
      <div class="page-head-title">Credit Risk & CECL/ASC 326</div>
      <div class="page-head-sub">PD/LGD/EAD · LightGBM ensemble · CECL provisioning · CCAR/DFAST stress scenarios · BCBS 239</div>
    </div>
    """, unsafe_allow_html=True)

    c1,c2,c3,c4,c5 = st.columns(5)
    c1.metric("Total Loans",f"{len(loans):,}"); c2.metric("Exposure",f"${loans['outstanding_balance'].sum()/1e9:.2f}B")
    c3.metric("ECL (CECL)",f"${loans['ecl_estimate'].sum()/1e6:.1f}M")
    c4.metric("ECL Coverage",f"{loans['ecl_estimate'].sum()/loans['outstanding_balance'].sum()*100:.3f}%")
    c5.metric("Non-Accrual",f"{(loans['status']=='Non-Accrual').sum():,}")

    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown(sdiv("ECL BY CREDIT GRADE ($M)"), unsafe_allow_html=True)
        ge = loans.groupby("credit_grade")["ecl_estimate"].sum().reset_index()
        ORDER = ["AAA","AA","A","BBB","BB","B","CCC"]
        ge["credit_grade"] = pd.Categorical(ge["credit_grade"], categories=ORDER, ordered=True)
        ge = ge.sort_values("credit_grade")
        fig = go.Figure(go.Bar(x=ge["credit_grade"], y=ge["ecl_estimate"]/1e6,
            marker_color=[LOW,LOW,MED,SAND,HIGH,CRIT,"#7F1D1D"], marker_line_width=0))
        fig.update_yaxes(tickprefix="$", ticksuffix="M")
        _fig(fig, 270); st.plotly_chart(fig, use_container_width=True)
    with col_b:
        st.markdown(sdiv("DFAST STRESS SCENARIOS"), unsafe_allow_html=True)
        base = loans["ecl_estimate"].sum()/1e6
        sc_data = [("Base","Current macro",base),("Adverse","GDP -2%, UE 8%",base*2.1),("Severe","GDP -6%, UE 12%",base*3.8)]
        fig2 = go.Figure(go.Bar(
            x=[s[0] for s in sc_data], y=[s[2] for s in sc_data],
            text=[f"${v:.0f}M" for _,_,v in sc_data], textposition="outside",
            marker_color=[LOW, HIGH, CRIT], marker_line_width=0,
            textfont=dict(family="IBM Plex Mono", size=11, color=TICK_C)
        ))
        fig2.update_yaxes(tickprefix="$", ticksuffix="M")
        _fig(fig2, 270)
        fig2.update_layout(title=dict(text="CCAR/DFAST — ECL Scenarios ($M)", font=dict(size=11, color=TICK_C)))
        st.plotly_chart(fig2, use_container_width=True)

    st.markdown(sdiv("LOAN PORTFOLIO DETAIL"), unsafe_allow_html=True)
    filt_status = st.selectbox("Filter Status", ["All"] + sorted(loans["status"].unique().tolist()))
    filt = loans if filt_status == "All" else loans[loans["status"] == filt_status]
    st.dataframe(filt[["loan_id","product","credit_grade","outstanding_balance","pd_estimate","lgd_estimate","ecl_estimate","days_past_due","status","watchlist_flag"]].head(200), use_container_width=True, height=360)

    wrap_end()


# ══════════════════════════════════════════════════════════════════════════════
#  MARKET RISK & VAR
# ══════════════════════════════════════════════════════════════════════════════
elif page == "MARKET":
    wrap_start()
    st.markdown("""
    <div class="page-head">
      <div class="page-head-rule">Market Risk Domain</div>
      <div class="page-head-title">Market Risk & VaR Intelligence</div>
      <div class="page-head-sub">Historical Simulation VaR · FRTB Sensitivity-Based Method · Stressed VaR · Basel III capital</div>
    </div>
    """, unsafe_allow_html=True)

    c1,c2,c3,c4,c5 = st.columns(5)
    c1.metric("Positions",f"{len(pos):,}"); c2.metric("Total VaR (1d 99%)",f"${pos['var_1d_99pct'].sum()/1e6:.1f}M")
    c3.metric("Stressed VaR",f"${pos['stressed_var'].sum()/1e6:.1f}M")
    c4.metric("Daily P&L",f"${pos['mtm_pnl_daily'].sum()/1e6:+.1f}M")
    c5.metric("VaR Breaches",f"{pos['breach_var_limit'].sum():,}",delta_color="inverse")

    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown(sdiv("VAR BY DESK vs LIMITS"), unsafe_allow_html=True)
        bd = pos.groupby("desk")["var_1d_99pct"].sum().reset_index(); bd.columns=["desk","var"]
        LMAP = {"Rates Trading":45e6,"FX Desk":12e6,"Credit Trading":28e6,"Structured Products":20e6,"ALM":10e6}
        bd["limit"] = bd["desk"].map(LMAP).fillna(15e6)
        bd["breach"] = bd["var"] > bd["limit"]
        fig = go.Figure()
        fig.add_trace(go.Bar(x=bd["desk"], y=bd["var"]/1e6, name="Actual VaR",
            marker_color=[CRIT if b else MED for b in bd["breach"]], marker_line_width=0))
        fig.add_trace(go.Scatter(x=bd["desk"], y=bd["limit"]/1e6, mode="lines+markers",
            name="Limit", line=dict(color=HIGH, dash="dash", width=2)))
        fig.update_yaxes(tickprefix="$", ticksuffix="M")
        _fig(fig, 280); st.plotly_chart(fig, use_container_width=True)
    with col_b:
        st.markdown(sdiv("VAR BY ASSET CLASS"), unsafe_allow_html=True)
        ba = pos.groupby("asset_class")["var_1d_99pct"].sum().reset_index()
        fig2 = go.Figure(go.Pie(labels=ba["asset_class"], values=ba["var_1d_99pct"], hole=0.56,
            marker_colors=[CRIT, HIGH, MED, LOW, PURPLE, CHARCOAL],
            textfont=dict(family="IBM Plex Mono", size=9)))
        _fig(fig2, 280); st.plotly_chart(fig2, use_container_width=True)

    st.markdown(sdiv("POSITION DETAIL — LIMIT BREACH ANALYSIS"), unsafe_allow_html=True)
    breach = pos[pos["breach_var_limit"]].sort_values("var_1d_99pct", ascending=False)
    st.dataframe(breach[["position_id","instrument_name","asset_class","desk","notional_usd","var_1d_99pct","stressed_var","frtb_bucket"]].head(20), use_container_width=True, height=320)

    wrap_end()


# ══════════════════════════════════════════════════════════════════════════════
#  AML / BSA
# ══════════════════════════════════════════════════════════════════════════════
elif page == "AML":
    wrap_start()
    st.markdown("""
    <div class="page-head">
      <div class="page-head-rule">AML/BSA Compliance Domain</div>
      <div class="page-head-title">BSA / AML Compliance Center</div>
      <div class="page-head-sub">Transaction monitoring · CTR/SAR automation · Neo4j entity graph · FinCEN reporting · KYC refresh</div>
    </div>
    """, unsafe_allow_html=True)

    c1,c2,c3,c4 = st.columns(4)
    c1.metric("AML Alerts",f"{txns['aml_flag'].sum():,}"); c2.metric("CTR Required",f"{txns['ctr_required'].sum():,}")
    c3.metric("Velocity Flags",f"{txns['velocity_flag'].sum():,}"); c4.metric("Geo Anomalies",f"{txns['geo_anomaly'].sum():,}")

    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown(sdiv("STRUCTURING DETECTION — NEAR-$10K TRANSACTIONS"), unsafe_allow_html=True)
        struct = txns[(txns["amount"] >= 9000) & (txns["amount"] < 10000)]
        fig = go.Figure(go.Histogram(x=struct["amount"], nbinsx=30, marker_color=CRIT, opacity=0.75, marker_line_width=0))
        fig.add_vline(x=10000, line_dash="dash", line_color=HIGH, annotation_text="$10K CTR threshold")
        fig.update_xaxes(tickprefix="$", tickformat=",.0f")
        _fig(fig, 280); st.plotly_chart(fig, use_container_width=True)
    with col_b:
        st.markdown(sdiv("AML ALERTS BY STATE"), unsafe_allow_html=True)
        sa = txns[txns["aml_flag"]==1].groupby("state")["aml_flag"].count().reset_index()
        sa.columns=["state","count"]
        fig2 = go.Figure(go.Bar(x=sa.sort_values("count",ascending=False)["state"].head(11),
            y=sa.sort_values("count",ascending=False)["count"].head(11),
            marker_color=CRIT, marker_line_width=0))
        _fig(fig2, 280); st.plotly_chart(fig2, use_container_width=True)

    st.markdown(sdiv("MERCHANT CATEGORY RISK MATRIX"), unsafe_allow_html=True)
    cm = txns.groupby("merchant_cat").agg({"aml_flag":"mean","fraud_label":"mean","amount":"sum"}).reset_index()
    cm.columns = ["category","aml_rate","fraud_rate","total"]
    fig3 = px.scatter(cm, x="fraud_rate", y="aml_rate", size="total", color="total", hover_name="category",
        color_continuous_scale=[[0,"rgba(26,23,20,0.1)"],[0.5,HIGH],[1,CRIT]],
        labels={"fraud_rate":"Fraud Rate","aml_rate":"AML Alert Rate"})
    _fig(fig3, 320); st.plotly_chart(fig3, use_container_width=True)

    wrap_end()


# ══════════════════════════════════════════════════════════════════════════════
#  MODEL GOVERNANCE
# ══════════════════════════════════════════════════════════════════════════════
elif page == "GOVERNANCE":
    wrap_start()
    st.markdown("""
    <div class="page-head">
      <div class="page-head-rule">Model Governance Domain</div>
      <div class="page-head-title">SR 11-7 / NIST AI RMF</div>
      <div class="page-head-sub">Model inventory · PSI drift detection · SHAP explainability · Revalidation scheduling · OPA policy-as-code</div>
    </div>
    """, unsafe_allow_html=True)

    c1,c2,c3,c4 = st.columns(4)
    c1.metric("Total Models",len(mods)); c2.metric("PSI > 0.10",f"{(mods['psi_latest']>0.10).sum()}")
    c3.metric("Tier 1 Models",f"{(mods['tier']=='Tier 1').sum()}"); c4.metric("Avg AUC-ROC",f"{mods['auc_roc'].mean():.4f}")

    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown(sdiv("MODEL HEALTH — AUC vs PSI DRIFT"), unsafe_allow_html=True)
        fig = px.scatter(mods, x="auc_roc", y="psi_latest", color="tier", size="ks_statistic",
            hover_name="model_name",
            color_discrete_map={"Tier 1":CRIT,"Tier 2":HIGH,"Tier 3":MED},
            labels={"auc_roc":"AUC-ROC","psi_latest":"PSI (Drift)"})
        fig.add_hline(y=0.10, line_dash="dash", line_color=HIGH, annotation_text="PSI 0.10 — Alert")
        fig.add_hline(y=0.25, line_dash="dash", line_color=CRIT, annotation_text="PSI 0.25 — Revalidate")
        _fig(fig, 320); st.plotly_chart(fig, use_container_width=True)
    with col_b:
        st.markdown(sdiv("INVENTORY BY TIER & STATUS"), unsafe_allow_html=True)
        tc = mods.groupby(["tier","status"]).size().reset_index(name="count")
        fig2 = px.bar(tc, x="tier", y="count", color="status", barmode="stack",
            color_discrete_sequence=[LOW, MED, HIGH, CRIT])
        _fig(fig2, 320); st.plotly_chart(fig2, use_container_width=True)

    st.markdown(sdiv("MODEL REGISTRY — SR 11-7 AUDIT VIEW"), unsafe_allow_html=True)
    st.dataframe(mods[["model_name","algorithm","use_case","tier","status","auc_roc","psi_latest","drift_flag","revalidation_due","shap_available","regulatory_tags"]].sort_values("psi_latest", ascending=False), use_container_width=True, height=380)

    wrap_end()


# ══════════════════════════════════════════════════════════════════════════════
#  REGULATORY AI QUERY
# ══════════════════════════════════════════════════════════════════════════════
elif page == "QUERY":
    wrap_start()
    st.markdown("""
    <div class="page-head">
      <div class="page-head-rule">Regulatory Query Interface</div>
      <div class="page-head-title">GraphRAG Policy Assistant</div>
      <div class="page-head-sub">Neo4j entity graph · Pinecone semantic search · LangChain · 8 policy docs · Multi-turn memory</div>
    </div>
    """, unsafe_allow_html=True)

    if not st.session_state.pipeline:
        st.warning("Run the **AGENTS** pipeline first to initialize the regulatory knowledge context.")
        wrap_end()
        st.stop()

    SUGGS = [
        "What is our current fraud detection accuracy and active patterns?",
        "Explain CECL provision methodology and current ECL coverage.",
        "Which desks have VaR limit breaches and what action is required?",
        "What BSA/AML alerts require FinCEN CTR/SAR filing?",
        "Which Tier 1 models need SR 11-7 revalidation?",
        "Summarize all critical alerts for CRO review in BCBS 239 format.",
        "What are our NIST AI RMF obligations for the fraud model?",
        "Explain CCAR/DFAST stress testing results for credit portfolio.",
    ]

    st.markdown(sdiv("SUGGESTED REGULATORY QUERIES"), unsafe_allow_html=True)
    cols = st.columns(4)
    for i, sug in enumerate(SUGGS):
        with cols[i % 4]:
            if st.button(f"{sug[:42]}…", key=f"s{i}"):
                st.session_state.chat_hist.append({"role":"user","content":sug})
                with st.spinner("GraphRAG retrieval + synthesis…"):
                    resp = ORC.chat(sug)
                st.session_state.chat_hist.append({"role":"ai","content":resp})
                st.rerun()

    st.markdown(sdiv("CONVERSATION THREAD"), unsafe_allow_html=True)

    for msg in st.session_state.chat_hist:
        if msg["role"] == "user":
            st.markdown(f'<div class="chat-wrap"><div class="chat-user">{msg["content"]}</div></div>', unsafe_allow_html=True)
        else:
            resp = msg["content"]
            meta = resp.get("llm_metadata", {})
            cit  = f'<div class="chat-cite">📚 ' + " · ".join(resp.get("citations",[])) + '</div>' if resp.get("citations") else ""
            st.markdown(f"""
            <div class="chat-wrap">
              <div class="chat-ai">
                <div class="chat-meta">
                  {meta.get("model","claude-3-5-sonnet")} &nbsp;·&nbsp;
                  {meta.get("tokens_in",0)+meta.get("tokens_out",0):,} tokens &nbsp;·&nbsp;
                  {meta.get("latency_ms",0)}ms &nbsp;·&nbsp;
                  conf:{resp.get("confidence",0):.3f} &nbsp;·&nbsp;
                  intent:{resp.get("intent","")}
                </div>
                {resp['response'].replace(chr(10),'<br/>')}
                {cit}
              </div>
            </div>
            """, unsafe_allow_html=True)

            with st.expander("▸ GraphRAG + ReAct Trace"):
                for step in resp.get("react_trace", []):
                    cls_ = {"THOUGHT":"tstep-T","ACTION":"tstep-A","OBSERVATION":"tstep-O","FINAL":"tstep-F"}.get(step["step"],"")
                    st.markdown(f'<div class="tstep {cls_}"><b>[{step["step"]}]</b> {step["content"]}</div>', unsafe_allow_html=True)
                if resp.get("rag_docs"):
                    for doc in resp["rag_docs"]:
                        st.markdown(f'<div class="card-sm"><div style="font-family:\'IBM Plex Mono\',monospace;font-size:10px;color:var(--red);">📄 {doc["title"]}</div><div style="font-size:12px;color:var(--ink-3);margin-top:4px;">{doc["excerpt"]}</div></div>', unsafe_allow_html=True)

    st.markdown("---")
    with st.form("cf", clear_on_submit=True):
        ci, cs = st.columns([5, 1])
        uq = ci.text_input("", placeholder="Ask about SR 11-7, CECL, VaR limits, AML/BSA, CCAR/DFAST, model governance…", label_visibility="collapsed")
        send = cs.form_submit_button("SEND →")
    if send and uq.strip():
        st.session_state.chat_hist.append({"role":"user","content":uq})
        with st.spinner("Reasoning…"):
            resp = ORC.chat(uq)
        st.session_state.chat_hist.append({"role":"ai","content":resp})
        st.rerun()
    if st.button("CLEAR THREAD"):
        st.session_state.chat_hist = []
        st.rerun()

    wrap_end()


# ══════════════════════════════════════════════════════════════════════════════
#  LLMOPS OBSERVABILITY
# ══════════════════════════════════════════════════════════════════════════════
elif page == "LLMOPS":
    wrap_start()
    st.markdown("""
    <div class="page-head">
      <div class="page-head-rule">LLMOps Domain</div>
      <div class="page-head-title">AI Observability — Prometheus · Grafana · LangSmith</div>
      <div class="page-head-sub">Per-agent latency · Token accounting · Hallucination monitoring · Cost attribution</div>
    </div>
    """, unsafe_allow_html=True)

    c1,c2,c3,c4 = st.columns(4)
    c1.metric("Avg P50 Latency",f"{obs['p50_latency_ms'].mean():.0f}ms")
    c2.metric("Avg P99 Latency",f"{obs['p99_latency_ms'].mean():.0f}ms")
    c3.metric("Avg Hallucination",f"{obs['hallucination_rate'].mean():.2%}")
    c4.metric("Total Cost (72h)",f"${obs['cost_usd'].sum():.3f}")

    ba = obs.groupby("agent_name").agg({
        "avg_latency_ms":"mean","p99_latency_ms":"mean",
        "accuracy_score":"mean","hallucination_rate":"mean",
        "cost_usd":"sum","tokens_in":"sum","tokens_out":"sum","errors_count":"sum"
    }).reset_index()

    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown(sdiv("LATENCY P50 vs P99 BY AGENT"), unsafe_allow_html=True)
        fig = go.Figure()
        fig.add_trace(go.Bar(x=ba["agent_name"], y=ba["avg_latency_ms"], name="P50",
            marker_color="rgba(26,23,20,0.25)", marker_line_width=0))
        fig.add_trace(go.Bar(x=ba["agent_name"], y=ba["p99_latency_ms"], name="P99",
            marker_color=CRIT, opacity=0.7, marker_line_width=0))
        _fig(fig, 300); fig.update_xaxes(tickangle=-30); fig.update_yaxes(ticksuffix="ms")
        fig.update_layout(barmode="overlay"); st.plotly_chart(fig, use_container_width=True)
    with col_b:
        st.markdown(sdiv("ACCURACY vs HALLUCINATION RATE"), unsafe_allow_html=True)
        fig2 = go.Figure()
        fig2.add_trace(go.Bar(x=ba["agent_name"], y=ba["accuracy_score"]*100, name="Accuracy %",
            marker_color=LOW, marker_line_width=0))
        fig2.add_trace(go.Bar(x=ba["agent_name"], y=ba["hallucination_rate"]*100, name="Hallucination %",
            marker_color=CRIT, marker_line_width=0))
        _fig(fig2, 300); fig2.update_xaxes(tickangle=-30); fig2.update_yaxes(ticksuffix="%")
        fig2.update_layout(barmode="group"); st.plotly_chart(fig2, use_container_width=True)

    st.markdown(sdiv("LATENCY TIME SERIES — 72H"), unsafe_allow_html=True)
    ts_ = obs[obs["agent_name"].isin(["FraudIntelAgent","RiskSynthesisAgent","RegQueryAgent"])]
    fig3 = px.line(ts_.reset_index(), x="index", y="avg_latency_ms", color="agent_name",
        color_discrete_map={"FraudIntelAgent":CRIT,"RiskSynthesisAgent":CHARCOAL,"RegQueryAgent":LOW})
    _fig(fig3, 240); fig3.update_yaxes(ticksuffix="ms"); st.plotly_chart(fig3, use_container_width=True)

    st.markdown(sdiv("PER-AGENT COST & TOKEN ACCOUNTING"), unsafe_allow_html=True)
    cdf = ba[["agent_name","tokens_in","tokens_out","cost_usd","errors_count"]].copy()
    cdf["cost_usd"] = cdf["cost_usd"].round(5)
    cdf.columns = ["Agent","Tokens In","Tokens Out","Cost USD","Errors"]
    st.dataframe(cdf, use_container_width=True, height=280)

    wrap_end()


# ══════════════════════════════════════════════════════════════════════════════
#  ARCHITECTURE
# ══════════════════════════════════════════════════════════════════════════════
elif page == "ARCHITECTURE":
    wrap_start()
    st.markdown("""
    <div class="page-head">
      <div class="page-head-rule">System Architecture</div>
      <div class="page-head-title">End-to-End Enterprise Banking AI</div>
      <div class="page-head-sub">10-layer stack · Full regulatory coverage · BCBS 239 data lineage · SR 11-7 governance</div>
    </div>
    """, unsafe_allow_html=True)

    LAYERS = [
        ("#1C1C1A","#FAFAF7","LAYER 01 — DATA INGESTION",
         ["PostgreSQL Core Banking","Apache Kafka (32 partitions)","MongoDB Customer 360","Neo4j Entity Graph","Snowpipe / Kinesis"]),
        ("#2A1F1A","#F5EEE8","LAYER 02 — STREAMING ENGINE",
         ["Kafka Consumers","Azure Event Hubs","AML Real-Time Rules","Stream Processing","Dead-Letter Queue"]),
        ("#1A1F2A","#EEF0F8","LAYER 03 — LAKEHOUSE",
         ["Databricks Delta Lake","Snowflake Regulatory WH","PySpark Transformations","Collibra + Apache Atlas","BCBS 239 Lineage"]),
        ("#1A2A1F","#EEF8F2","LAYER 04 — FEATURE STORE",
         ["Feast Feature Store","Behavioral Features","DVC Versioning","MLflow Tracking","Real-time Serving"]),
        ("#2A1A1F","#F8EEF0","LAYER 05 — ML MODELS",
         ["XGBoost Fraud v4.2","LightGBM Credit PD","Beta Regression LGD","Historical Sim VaR","SHAP Explainability"]),
        ("#1A1A2A","#EEEEF8","LAYER 06 — AI ORCHESTRATION",
         ["LangGraph 7-Agent Graph","A2A Typed Messaging","HITL Gating (SR 11-7)","Agent Memory","Decision Fusion"]),
        ("#2A2A1A","#F8F8EE","LAYER 07 — RAG & POLICY",
         ["Neo4j GraphRAG","Pinecone Vector Search","8 Policy Documents","LangChain","Multi-turn Memory"]),
        ("#1C2A2A","#EEF8F8","LAYER 08 — API & LLM RUNTIME",
         ["FastAPI Microservices","Amazon Bedrock","Vertex AI","OPA/Conftest","MLflow Registry"]),
        ("#2A1C2A","#F8EEF8","LAYER 09 — OBSERVABILITY",
         ["Prometheus + Grafana","LangSmith Traces","MLflow Model Cards","Collibra Catalog","SHAP Reports"]),
        ("#1A1A1A","#E8E8E8","LAYER 10 — INFRASTRUCTURE",
         ["Docker + Kubernetes","Terraform IaC","GitHub Actions","Azure DevOps","Sigstore Cosign"]),
    ]
    for bg, txt_c, label, comps in LAYERS:
        chips = "".join(f'<span style="background:rgba(255,255,255,0.08);color:rgba(255,255,255,0.75);padding:3px 10px;border-radius:3px;font-family:\'IBM Plex Mono\',monospace;font-size:10px;margin:2px 3px;display:inline-block;">{c}</span>' for c in comps)
        st.markdown(f'<div style="background:{bg};border-radius:5px;padding:14px 20px;margin:3px 0;"><div style="font-family:\'IBM Plex Mono\',monospace;font-size:9.5px;font-weight:600;color:{CRIT};letter-spacing:.15em;margin-bottom:8px;">{label}</div><div>{chips}</div></div>', unsafe_allow_html=True)

    st.markdown(sdiv("REGULATORY FRAMEWORK COVERAGE"), unsafe_allow_html=True)
    regs = [
        ("SR 11-7","Federal Reserve","Tier 1/2/3 model inventory · independent validation · SHAP · annual revalidation"),
        ("BCBS 239","Basel Committee","Data lineage · completeness >99.5% · T+1 VaR · T+5 credit report · Collibra"),
        ("SOX ITGC","SEC/PCAOB","OPA/Conftest CI/CD gates · dual-approval · 7yr audit log · Sigstore signing"),
        ("NIST AI RMF","NIST","GOVERN/MAP/MEASURE/MANAGE · disparate impact · HITL high-stakes decisions"),
        ("CCAR/DFAST","Federal Reserve","Base/Adverse/Severe stress · CECL quarterly submission · capital adequacy"),
        ("BSA/AML","FinCEN","CTR T+15 · SAR T+30 · structuring detection · FATF/PEP · Neo4j graph"),
        ("ECOA/Reg B","CFPB","SHAP adverse action codes · disparate impact <80% rule · fair lending"),
        ("CECL/ASC 326","FASB","PD×LGD×EAD monthly · three macro scenarios · provision adequacy"),
    ]
    for fw, auth, detail in regs:
        st.markdown(f'<div style="display:flex;gap:16px;padding:9px 0;border-bottom:1px solid var(--rule);"><span style="font-family:\'IBM Plex Mono\',monospace;font-size:11px;font-weight:600;color:{CRIT};min-width:120px;">{fw}</span><span style="font-family:\'IBM Plex Mono\',monospace;font-size:10px;color:var(--ink-4);min-width:150px;">{auth}</span><span style="font-size:12.5px;color:var(--ink-2);">{detail}</span></div>', unsafe_allow_html=True)

    st.markdown(sdiv("DATA SCALE"), unsafe_allow_html=True)
    summ = engine.summary()
    scale = [("Banking Centers",f"{summ.get('banking_centers',0):,}","600 across 11 states"),
             ("Customers",f"{summ.get('customers',0):,}","Retail/Commercial/Institutional"),
             ("Transactions (90d)",f"{summ.get('transactions',0):,}","0.33% fraud rate"),
             ("Loan Portfolio",f"{summ.get('loans',0):,}","Full PD/LGD/EAD/ECL"),
             ("Market Positions",f"{summ.get('market_positions',0):,}","All asset classes"),
             ("ML Models",f"{summ.get('models',0):,}","SR 11-7 Tier 1/2/3"),
             ("Feature Records",f"{summ.get('feature_records',0):,}","Behavioral features"),
             ("SHAP Reports",f"{summ.get('shap_reports',0):,}","Reg B adverse action")]
    cx, cy = st.columns(2)
    for i, (lbl, val, desc) in enumerate(scale):
        with (cx if i < 4 else cy):
            st.markdown(f'<div style="display:flex;justify-content:space-between;align-items:baseline;padding:8px 0;border-bottom:1px solid var(--rule);"><span style="font-size:12.5px;color:var(--ink-2);">{lbl}</span><span style="font-family:\'Playfair Display\',serif;font-size:16px;font-weight:700;color:var(--ink);">{val}</span><span style="font-family:\'IBM Plex Mono\',monospace;font-size:10px;color:var(--ink-4);">{desc}</span></div>', unsafe_allow_html=True)

    wrap_end()
