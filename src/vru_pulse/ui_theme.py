"""Modern dark-slate UI design system, CSS, KPI cards, and Plotly styling for VRU-Pulse."""

from __future__ import annotations

from html import escape

import plotly.graph_objects as go
import streamlit as st

DARK_THEME_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;700&display=swap');

:root {
  --vru-bg: #060B18;
  --vru-surface: #0D1528;
  --vru-surface-hi: #131F3A;
  --vru-border: rgba(148, 163, 184, 0.18);
  --vru-cyan: #38BDF8;
  --vru-amber: #F59E0B;
  --vru-emerald: #10B981;
  --vru-red: #EF4444;
  --vru-text: #F1F5F9;
  --vru-muted: #94A3B8;
}

html, body, [class*="css"] {
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
}

/* Keep top toggle clean while stripping visual clutter */
#MainMenu, footer, [data-testid="stDeployButton"], [data-testid="stAppDeployButton"], .stAppDeployButton {
  visibility: hidden !important;
  display: none !important;
}

[data-testid="stHeader"] {
  background: rgba(6, 11, 24, 0.65);
  backdrop-filter: blur(8px);
}

.stApp {
  background: radial-gradient(circle at 18% 0%, rgba(56, 189, 248, 0.08) 0%, transparent 42%),
              radial-gradient(circle at 86% 6%, rgba(245, 158, 11, 0.06) 0%, transparent 38%),
              #060B18;
}

.block-container {
  padding-top: 2.2rem;
  padding-bottom: 2.5rem;
  max-width: 1420px;
}

/* Sidebar Glass Styling */
[data-testid="stSidebar"] {
  background: linear-gradient(180deg, #091122 0%, #060B18 100%);
  border-right: 1px solid var(--vru-border);
}

[data-testid="stSidebar"] .stButton > button {
  border-radius: 10px;
  border: 1px solid rgba(148, 163, 184, 0.22);
  background: rgba(19, 31, 58, 0.72);
  color: #F1F5F9;
  font-weight: 600;
  transition: all 0.18s ease;
}

[data-testid="stSidebar"] .stButton > button:hover {
  border-color: var(--vru-cyan);
  background: rgba(56, 189, 248, 0.14);
}

/* Pill Tab Bar */
[data-baseweb="tab-list"] {
  background: rgba(13, 21, 40, 0.88);
  border: 1px solid var(--vru-border);
  border-radius: 14px;
  padding: 6px;
  gap: 6px;
  margin-bottom: 1.1rem;
}

[data-baseweb="tab"] {
  border-radius: 10px !important;
  padding: 0.52rem 1.05rem !important;
  font-weight: 600 !important;
  font-size: 0.92rem !important;
  color: var(--vru-muted) !important;
  background: transparent !important;
  border: none !important;
  transition: all 0.18s ease !important;
}

[data-baseweb="tab"]:hover {
  color: var(--vru-text) !important;
  background: rgba(148, 163, 184, 0.08) !important;
}

[data-baseweb="tab"][aria-selected="true"] {
  color: #FFFFFF !important;
  background: linear-gradient(135deg, rgba(56, 189, 248, 0.22), rgba(14, 165, 233, 0.12)) !important;
  border: 1px solid rgba(56, 189, 248, 0.42) !important;
  box-shadow: 0 4px 16px rgba(14, 165, 233, 0.16) !important;
}

[data-baseweb="tab-highlight"], [data-baseweb="tab-border"] {
  display: none !important;
}

/* Primary Buttons */
.stButton > button[kind="primary"] {
  background: linear-gradient(135deg, #0EA5E9 0%, #0284C7 100%);
  border: 1px solid rgba(125, 211, 252, 0.45);
  color: #FFFFFF;
  font-weight: 700;
  border-radius: 12px;
  padding: 0.58rem 1.25rem;
  box-shadow: 0 6px 22px rgba(14, 165, 233, 0.28);
  transition: transform 0.15s ease, box-shadow 0.15s ease;
}

.stButton > button[kind="primary"]:hover {
  transform: translateY(-1px);
  box-shadow: 0 10px 28px rgba(14, 165, 233, 0.42);
}

.stDownloadButton > button {
  background: rgba(16, 185, 129, 0.14);
  border: 1px solid rgba(16, 185, 129, 0.45);
  color: #6EE7B7;
  font-weight: 600;
  border-radius: 10px;
}

.stDownloadButton > button:hover {
  background: rgba(16, 185, 129, 0.24);
  border-color: #34D399;
}

/* Clean Card Wrappers for Dataframes, Expanders & Uploader */
[data-testid="stDataFrame"] {
  border: 1px solid var(--vru-border);
  border-radius: 14px;
  overflow: hidden;
  background: rgba(13, 21, 40, 0.72);
}

[data-testid="stExpander"] {
  background: rgba(13, 21, 40, 0.78);
  border: 1px solid var(--vru-border);
  border-radius: 14px;
}

[data-testid="stFileUploader"] section {
  background: rgba(13, 21, 40, 0.75);
  border: 1.5px dashed rgba(56, 189, 248, 0.38);
  border-radius: 14px;
}

/* Custom Hero & Card Classes */
.vru-hero {
  background: linear-gradient(125deg, rgba(13, 23, 46, 0.94) 0%, rgba(19, 34, 68, 0.86) 60%, rgba(15, 36, 56, 0.92) 100%);
  border: 1px solid rgba(56, 189, 248, 0.26);
  border-radius: 18px;
  padding: 20px 26px;
  margin-bottom: 16px;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  box-shadow: 0 14px 38px rgba(0, 0, 0, 0.35);
}

.vru-hero-eyebrow {
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.76rem;
  font-weight: 700;
  letter-spacing: 0.1em;
  color: #FBBF24;
  text-transform: uppercase;
  margin-bottom: 4px;
}

.vru-hero-title {
  font-size: 2.05rem;
  font-weight: 800;
  letter-spacing: -0.02em;
  line-height: 1.1;
  color: #F8FAFC;
  margin: 0;
}

.vru-hero-sub {
  font-size: 0.92rem;
  color: #94A3B8;
  margin-top: 6px;
}

.vru-pill-group {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.vru-pill {
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.78rem;
  font-weight: 700;
  padding: 6px 12px;
  border-radius: 999px;
  background: rgba(15, 23, 42, 0.85);
  border: 1px solid var(--vru-border);
  color: #CBD5E1;
}

.vru-pill-cyan { border-color: rgba(56, 189, 248, 0.45); color: #7DD3FC; }
.vru-pill-emerald { border-color: rgba(16, 185, 129, 0.45); color: #6EE7B7; }
.vru-pill-amber { border-color: rgba(245, 158, 11, 0.45); color: #FCD34D; }

.vru-kpi-card {
  background: linear-gradient(180deg, rgba(16, 26, 51, 0.92) 0%, rgba(10, 17, 34, 0.92) 100%);
  border: 1px solid var(--vru-border);
  border-radius: 15px;
  padding: 16px 18px;
  min-height: 128px;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.25);
}

.vru-kpi-label {
  font-size: 0.78rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: #94A3B8;
}

.vru-kpi-value {
  font-size: 1.85rem;
  font-weight: 800;
  line-height: 1.15;
  margin: 6px 0 4px 0;
  color: #F8FAFC;
}

.vru-kpi-hint {
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.74rem;
  color: #64748B;
}

.vru-sec-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 8px;
  margin: 4px 0 12px 0;
  padding-bottom: 8px;
  border-bottom: 1px solid rgba(148, 163, 184, 0.14);
}

.vru-sec-title {
  font-size: 1.25rem;
  font-weight: 700;
  color: #F8FAFC;
}

.vru-sec-tag {
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.75rem;
  color: #7DD3FC;
  background: rgba(56, 189, 248, 0.1);
  border: 1px solid rgba(56, 189, 248, 0.28);
  padding: 3px 10px;
  border-radius: 999px;
}

.vru-info-panel {
  background: rgba(13, 21, 40, 0.85);
  border: 1px solid var(--vru-border);
  border-radius: 14px;
  padding: 14px 16px;
  margin-bottom: 12px;
}

/* Keep Folium container cleanly rounded */
iframe[title="streamlit_folium.st_folium"] {
  border-radius: 14px;
  border: 1px solid var(--vru-border);
}
</style>
"""


def inject_modern_theme() -> None:
    """Inject global dark-slate CSS tokens and component refinements."""
    st.markdown(DARK_THEME_CSS, unsafe_allow_html=True)


def render_hero_header(
    cv_events: int,
    custom_model_active: bool,
    corridor_count: int,
) -> None:
    """Render compact mission-control top header aligned with CoERS Theme 02."""
    model_badge = (
        '<span class="vru-pill vru-pill-emerald">Helmet AI: 92.1% Day / 93.7% Night</span>'
        if custom_model_active
        else '<span class="vru-pill vru-pill-amber">Helmet AI: Rule-02 Heuristic Preview</span>'
    )
    html = (
        '<div class="vru-hero">'
        '<div>'
        '<div class="vru-hero-eyebrow">CoERS IIT Madras 2027 · Theme 02 · Software-Only Stack</div>'
        '<h1 class="vru-hero-title">VRU-Pulse <span style="font-size:1.02rem;font-weight:600;color:#38BDF8;margin-left:8px;">| Vulnerable Road User Intelligence</span></h1>'
        '<div class="vru-hero-sub">The missing Safety Layer navigation maps ignore: camera-verified close-passes &amp; night glare turned into safer routing tonight and junction fixes tomorrow.</div>'
        '</div>'
        '<div class="vru-pill-group">'
        f'<span class="vru-pill vru-pill-cyan">{corridor_count} Corridors Monitored</span>'
        f'<span class="vru-pill vru-pill-amber">{cv_events} Live CV_VIDEO Events</span>'
        f'{model_badge}'
        '</div>'
        '</div>'
    )
    st.markdown(html, unsafe_allow_html=True)


def render_section_header(title: str, tag: str) -> None:
    """Render clean section divider with right-aligned telemetry tag."""
    st.markdown(
        f'<div class="vru-sec-head"><div class="vru-sec-title">{escape(title)}</div>'
        f'<span class="vru-sec-tag">{escape(tag)}</span></div>',
        unsafe_allow_html=True,
    )


def render_kpi_card(label: str, value: str, hint: str, accent: str = "#38BDF8") -> str:
    """Return HTML snippet for a single accent-bordered KPI card."""
    return (
        f'<div class="vru-kpi-card" style="border-top: 3px solid {accent};">'
        f'<div class="vru-kpi-label">{escape(label)}</div>'
        f'<div class="vru-kpi-value">{escape(value)}</div>'
        f'<div class="vru-kpi-hint">{escape(hint)}</div>'
        f'</div>'
    )


def style_plotly_dark(fig: go.Figure, height: int = 390) -> go.Figure:
    """Apply consistent midnight-slate styling with top-aligned legend cleanly separated from titles."""
    fig.update_traces(marker_line_width=0)
    fig.update_layout(
        template="plotly_dark",
        height=height,
        paper_bgcolor="rgba(13, 21, 40, 0.72)",
        plot_bgcolor="rgba(6, 11, 24, 0.45)",
        font=dict(family="Inter, Segoe UI, sans-serif", color="#E2E8F0", size=12),
        title=dict(font=dict(size=15, color="#F8FAFC"), x=0.02, y=0.96, xanchor="left"),
        margin=dict(l=20, r=20, t=82, b=36),
        legend=dict(
            orientation="h",
            title_text="",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0.0,
            bgcolor="rgba(0,0,0,0)",
            font=dict(size=11, color="#CBD5E1"),
        ),
    )
    fig.update_xaxes(showgrid=False, linecolor="rgba(148,163,184,0.22)")
    fig.update_yaxes(gridcolor="rgba(148,163,184,0.12)", zerolinecolor="rgba(148,163,184,0.2)")
    return fig
