"""Dispatcher demo: stop causes, trip forecasts and a shift summary in RU / KZ.

Run: make demo   (needs trained models: make train)
Deep links: ?tab=stops|trips|shift  and  ?lang=ru|kz
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src import config, data, explain, features, i18n, inference, modeling

st.set_page_config(page_title="Smart Mining", page_icon="⛏️", layout="wide")

INK, MUTED, LINE = "#15171C", "#8A8F9C", "#ECEDF1"
VIOLET, AMBER, GREEN = "#8E6CF0", "#F2B33D", "#7BC96F"
FONT = '-apple-system, BlinkMacSystemFont, "SF Pro Display", "Inter", "Segoe UI", Roboto, sans-serif'
CAUSE_COLORS = {
    "queue_load": "#8E6CF0", "queue_unload": "#5B8DEF", "excavator_move": "#B58AF5",
    "breakdown": "#EF6B5B", "refuel": "#F2B33D", "shift_change": "#9AA1AE",
    "weather": "#4FB6C9", "blasting": "#F08A3C", "no_reason": "#C9CDD5",
}

CSS = f"""
<style>
html, body, [class*="css"], .stApp, button, input, textarea {{ font-family: {FONT}; }}
.stApp {{ background: radial-gradient(1400px 700px at 50% 18%, #F7F7FA 0%, #E9EAEF 62%, #E3E4EA 100%); }}
header[data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"] {{ display: none; }}
.block-container {{ padding: 1.6rem 2.2rem 2rem; max-width: 1480px; }}
[class*="st-key-card"] {{
  box-sizing: border-box; background: #FFFFFF; border-radius: 24px; padding: 18px 20px 20px; overflow: hidden;
  box-shadow: 0 1px 2px rgba(21,23,28,.04), 0 12px 32px -12px rgba(21,23,28,.10);
}}
[class*="st-key-card"] [data-testid="stVerticalBlock"] {{ gap: .55rem; }}
[class*="st-key-card"] [data-testid="stElementContainer"], [class*="st-key-card"] .element-container,
[class*="st-key-card"] [data-testid="stHorizontalBlock"],
[class*="st-key-card"] [data-testid="stElementContainer"] > div,
[class*="st-key-card"] [data-testid="stDataFrame"], [class*="st-key-card"] [data-testid="stDataFrameResizable"]
  {{ width: 100% !important; max-width: 100%; }}
.sm-h {{ font-size: 1.12rem; font-weight: 600; color: {INK}; letter-spacing: -.01em; margin: 0; }}
.sm-sub {{ color: {MUTED}; font-size: .86rem; }}
.sm-big {{ font-size: 2.6rem; font-weight: 400; letter-spacing: -.03em; color: {INK}; line-height: 1.05; }}
.sm-mid {{ font-size: 1.6rem; font-weight: 500; letter-spacing: -.02em; color: {INK}; }}
.sm-pill {{ display: inline-block; padding: 4px 12px; border-radius: 999px; font-size: .86rem; font-weight: 500; }}
.sm-row {{ display: flex; justify-content: space-between; align-items: center; gap: 12px; }}
.sm-bar {{ height: 8px; border-radius: 99px; background: #EEEEF3; overflow: hidden; }}
.sm-bar > div {{ height: 100%; border-radius: 99px; background: {VIOLET}; }}
.sm-logo {{ display: flex; align-items: center; gap: 10px; font-size: 1.5rem; font-weight: 700; letter-spacing: -.03em; color: {INK}; }}
.sm-user {{ display: flex; justify-content: flex-end; align-items: center; gap: 10px; color: {INK}; }}
.sm-avatar {{ width: 40px; height: 40px; border-radius: 14px; background: #FFFFFF; display: grid; place-items: center;
  box-shadow: 0 1px 2px rgba(21,23,28,.06); font-size: 1.1rem; }}
.sm-strip {{ display: flex; gap: 12px; overflow-x: auto; padding: 4px 2px 10px; scrollbar-width: none; }}
.sm-truck {{ flex: 0 0 214px; background: rgba(255,255,255,.55); border-radius: 20px; padding: 12px 14px;
  display: flex; justify-content: space-between; align-items: center; color: {MUTED}; }}
.sm-truck.on {{ background: #FFFFFF; color: {INK}; box-shadow: 0 10px 28px -14px rgba(21,23,28,.25); }}
.sm-truck b {{ display: block; font-size: 1rem; font-weight: 600; }}
.sm-truck span {{ font-size: .8rem; }}
.sm-factor {{ display: grid; grid-template-columns: 1fr 64px; gap: 8px; align-items: center; font-size: .9rem; color: {INK}; }}
.sm-hero svg {{ width: 100%; height: auto; display: block; }}
div[data-testid="stSegmentedControl"] button, div[data-testid="stPills"] button {{ border-radius: 14px; }}
[data-testid="stDataFrame"] {{ border-radius: 16px; overflow: hidden; }}
.st-key-card_table {{ padding: 18px 0 0 !important; overflow: hidden; }}
.st-key-card_table [data-testid="stElementContainer"] {{ padding: 0 20px; box-sizing: border-box; }}
.st-key-card_table [data-testid="stElementContainer"]:has([data-testid="stDataFrame"]) {{ padding: 0; }}
.st-key-card_table [data-testid="stDataFrame"] {{ border-radius: 0 0 24px 24px; max-width: 100% !important; }}
</style>
"""


# ------------------------------------------------------------------ illustration

def truck_svg(ore: str, width: int | None = None) -> str:
    """Side view of a rigid haul truck; the ore in the bed takes the colour of the cause."""
    w = f'width="{width}"' if width else ""
    return f"""
<svg viewBox="0 0 760 420" {w} xmlns="http://www.w3.org/2000/svg" role="img" aria-label="haul truck">
  <defs>
    <linearGradient id="body" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFFFFF"/><stop offset="1" stop-color="#DFE2E8"/></linearGradient>
    <linearGradient id="glass" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#5A6272"/><stop offset="1" stop-color="#2C313B"/></linearGradient>
    <linearGradient id="ore" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{ore}"/><stop offset="1" stop-color="{ore}" stop-opacity=".72"/></linearGradient>
    <clipPath id="bed"><path d="M250 96 L700 70 Q712 70 710 84 L690 246 L300 246 L272 122 L250 116 Z"/></clipPath>
    <filter id="soft" x="-20%" y="-50%" width="140%" height="200%"><feGaussianBlur stdDeviation="9"/></filter>
  </defs>
  <ellipse cx="390" cy="392" rx="330" ry="16" fill="rgba(21,23,28,.16)" filter="url(#soft)"/>
  <rect x="236" y="56" width="11" height="66" rx="5" fill="#A3A9B4"/>
  <path d="M280 98 Q320 58 372 82 Q420 40 482 74 Q540 34 600 66 Q650 46 698 70 L250 96 Z" fill="url(#ore)"/>
  <path d="M250 96 L700 70 Q712 70 710 84 L690 246 L300 246 L272 122 L250 116 Z" fill="url(#body)" stroke="#D3D7DE"/>
  <g clip-path="url(#bed)" stroke="#D6D9E0" stroke-width="7">
    <line x1="360" y1="60" x2="360" y2="250"/><line x1="440" y1="60" x2="440" y2="250"/>
    <line x1="520" y1="60" x2="520" y2="250"/><line x1="600" y1="60" x2="600" y2="250"/>
  </g>
  <path d="M108 104 L252 96 L252 116 L108 118 Z" fill="url(#body)" stroke="#D3D7DE"/>
  <rect x="120" y="248" width="540" height="34" rx="9" fill="#C6CAD3"/>
  <rect x="92" y="190" width="176" height="66" rx="12" fill="url(#body)" stroke="#D3D7DE"/>
  <rect x="120" y="118" width="120" height="92" rx="12" fill="url(#body)" stroke="#D3D7DE"/>
  <rect x="136" y="130" width="74" height="50" rx="7" fill="url(#glass)"/>
  <path d="M146 136 L170 136 L150 172 L140 172 Z" fill="rgba(255,255,255,.18)"/>
  <line x1="222" y1="134" x2="222" y2="200" stroke="#D3D7DE" stroke-width="3"/>
  <line x1="120" y1="150" x2="96" y2="160" stroke="#A3A9B4" stroke-width="4"/>
  <rect x="86" y="154" width="12" height="22" rx="3" fill="#A3A9B4"/>
  <rect x="68" y="232" width="44" height="44" rx="8" fill="#BBC0C9"/>
  <rect x="74" y="212" width="18" height="11" rx="3" fill="{AMBER}"/>
  <g stroke="#B3B8C2" stroke-width="4"><line x1="104" y1="262" x2="104" y2="322"/><line x1="124" y1="262" x2="124" y2="322"/>
    <line x1="104" y1="278" x2="124" y2="278"/><line x1="104" y1="296" x2="124" y2="296"/><line x1="104" y1="314" x2="124" y2="314"/></g>
  <path d="M112 270 A82 82 0 0 1 272 270" fill="none" stroke="#C6CAD3" stroke-width="12" stroke-linecap="round"/>
  <path d="M478 270 A82 82 0 0 1 642 270" fill="none" stroke="#C6CAD3" stroke-width="12" stroke-linecap="round"/>
  {''.join(_wheel(cx) for cx in (192, 560))}
  <circle cx="676" cy="252" r="9" fill="#A3A9B4"/>
</svg>"""


def _wheel(cx: int) -> str:
    bolts = "".join(
        f'<circle cx="{cx + 19 * np.cos(a):.1f}" cy="{322 + 19 * np.sin(a):.1f}" r="3.2" fill="#8F95A0"/>'
        for a in np.linspace(0, 2 * np.pi, 7)[:-1])
    return (f'<circle cx="{cx}" cy="322" r="70" fill="#24272E"/>'
            f'<circle cx="{cx}" cy="322" r="62" fill="none" stroke="#31353D" stroke-width="7" stroke-dasharray="9 7"/>'
            f'<circle cx="{cx}" cy="322" r="42" fill="#DADDE3"/><circle cx="{cx}" cy="322" r="31" fill="#C3C7CF"/>'
            f'<circle cx="{cx}" cy="322" r="12" fill="#8F95A0"/>{bolts}')


def gauge_svg(value: float, color: str = AMBER) -> str:
    length = np.pi * 80
    return f"""
<svg viewBox="0 0 200 118" width="100%" xmlns="http://www.w3.org/2000/svg">
  <path d="M20 104 A80 80 0 0 1 180 104" fill="none" stroke="#F1F1F4" stroke-width="16" stroke-linecap="round"/>
  <path d="M20 104 A80 80 0 0 1 180 104" fill="none" stroke="{color}" stroke-width="16" stroke-linecap="round"
        stroke-dasharray="{value * length:.1f} {length:.1f}"/>
  <text x="100" y="98" text-anchor="middle" font-size="34" font-weight="400" fill="{INK}"
        font-family='{FONT}' letter-spacing="-1">{round(value * 100)}%</text>
</svg>"""


def soft(hex_color: str, alpha: float = .16) -> str:
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r},{g},{b},{alpha})"


def pill(text: str, color: str) -> str:
    return f'<span class="sm-pill" style="background:{soft(color, .18)};color:{INK}">{text}</span>'


def html(markup: str):
    st.markdown(markup, unsafe_allow_html=True)


def style(fig, height, top=4):
    # Streamlit sizes charts to the card's outer width; the right margin keeps them inside the padding.
    fig.update_layout(height=height, margin=dict(l=0, r=46, t=top, b=0), paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", font=dict(family=FONT, color=INK, size=12), showlegend=False)
    fig.update_xaxes(gridcolor=LINE, zeroline=False)
    fig.update_yaxes(gridcolor=LINE, zeroline=False)
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})


# ------------------------------------------------------------------ data

@st.cache_resource
def models():
    return modeling.load("stops"), modeling.load("trips")


def _shift_key(df: pd.DataFrame) -> pd.Series:
    """Start of the shift each row belongs to, e.g. '2026-11-03 12:00'."""
    bounds = sorted(h * 60 for h in config.SHIFT_BOUNDARY_HOURS)
    t = df["t_min"].to_numpy(float)
    day, mod = np.floor(t / 1440), t % 1440
    pos = np.searchsorted(bounds, mod, side="right") - 1
    start = np.where(pos >= 0, day * 1440 + np.take(bounds, np.clip(pos, 0, None)), (day - 1) * 1440 + bounds[-1])
    ts = pd.Timestamp("2000-01-01") + pd.to_timedelta(start, unit="min")
    return pd.Series(ts.strftime("%Y-%m-%d %H:%M"), index=df.index)


@st.cache_resource
def stops_table():
    art, _ = models()
    df = data.load_stops("test")
    raw = features.stop_features(df, art["spec"])
    X = features.finalize(raw, art["levels"])[art["features"]]
    idx, conf = inference.stop_predict(art, X)
    key = _shift_key(df)
    shift_start = pd.to_datetime(key)
    hour_in_shift = ((df["t_min"] - (shift_start - pd.Timestamp("2000-01-01")).dt.total_seconds() / 60) // 60).clip(0, 11)
    df = df.assign(pred=np.array(config.CLASSES)[idx], conf=conf, shift_key=key, hour_in_shift=hour_in_shift)
    return df, raw


@st.cache_resource
def trips_table():
    return data.load_trips("test")


@st.cache_data
def quality():
    path = config.REPORTS_DIR / "metrics.json"
    if not path.exists():
        return None
    m = json.loads(path.read_text())
    stops = m.get("stops", {})
    base = m.get("organisers_baseline", {})
    return {
        "f1": float(np.mean(list(stops.get("macro_f1_per_fold", {}).values()) or [np.nan])),
        "f1_base": float(np.mean(base.get("macro_f1_per_fold", [np.nan]))),
        "per_class": stops.get("last_fold", {}).get("f1_per_class", {}),
        "mae": float(np.mean(list(m.get("trips", {}).get("mae_per_fold", {}).get("linear_median", {}).values()) or [np.nan])),
        "mae_base": float(np.mean(base.get("mae_per_fold", [np.nan]))),
    }


# ------------------------------------------------------------------ shell

html(CSS)
try:
    models()
except FileNotFoundError:
    st.error(i18n.ui("no_models", "ru") + " / " + i18n.ui("no_models", "kz"))
    st.stop()

VIEWS = ["stops", "trips", "shift"]
default_view = st.query_params.get("tab", "stops")
default_lang = "kz" if st.query_params.get("lang") == "kz" else "ru"

top_l, top_c, top_r = st.columns([1.2, 2.2, 1.2], vertical_alignment="center")
with top_r:
    r1, r2 = st.columns([1, 1.3], vertical_alignment="center")
    with r1:
        lang = st.segmented_control("lang", ["ru", "kz"], default=default_lang, format_func=str.upper,
                                    label_visibility="collapsed", key="lang") or default_lang
    T = lambda k: i18n.ui(k, lang)
    with r2:
        html(f'<div class="sm-user"><div class="sm-avatar">⛏️</div><div>{T("dispatcher")}<br>'
             f'<span class="sm-sub">Smart Mining</span></div></div>')
with top_l:
    html('<div class="sm-logo">'
         '<svg width="34" height="34" viewBox="0 0 34 34"><rect x="3" y="3" width="28" height="28" rx="9" fill="none" '
         f'stroke="{INK}" stroke-width="4"/><path d="M10 22 L17 12 L24 22 Z" fill="{VIOLET}"/></svg>Smart Mining.</div>')
with top_c:
    view = st.segmented_control("view", VIEWS, default=default_view if default_view in VIEWS else "stops",
                                format_func=lambda v: T(f"tab_{v}"), label_visibility="collapsed", key="view") or "stops"

stops, stops_raw = stops_table()
art_s, art_t = models()
q = quality()
shift_keys = sorted(stops["shift_key"].unique().tolist(), reverse=True)
sel_shift = st.session_state.get("shift_sel", shift_keys[0])
in_shift = stops[stops["shift_key"] == sel_shift]


def factor_rows(items, labeler, unit):
    if not items:
        return ""
    top = max(abs(v) for _, v in items) or 1
    rows = []
    for k, v in items:
        color = VIOLET if v >= 0 else GREEN
        rows.append(f'<div class="sm-factor"><div>{labeler(k)}<div class="sm-bar" style="margin-top:6px">'
                    f'<div style="width:{abs(v) / top * 100:.0f}%;background:{color}"></div></div></div>'
                    f'<div style="text-align:right;color:{MUTED}">{v:+.1f}{unit}</div></div>')
    return "".join(rows)


def truck_strip(df: pd.DataFrame, active: str | None):
    per_truck = df.groupby(df["truck_id"].astype(str)).agg(minutes=("duration_min", "sum"))
    main = df.groupby([df["truck_id"].astype(str), "pred"])["duration_min"].sum().reset_index()
    main = main.sort_values("duration_min").groupby("truck_id").tail(1).set_index("truck_id")["pred"]
    order = per_truck["minutes"].sort_values(ascending=False).index.tolist()
    if active in order:
        order.remove(active)
        order.insert(2, active)
    cards = []
    for tid in order[:10]:
        cause = main.get(tid, "no_reason")
        on = " on" if tid == active else ""
        cards.append(f'<div class="sm-truck{on}"><div><b>{tid}</b><span>{i18n.cause(cause, lang)}<br>'
                     f'{per_truck.loc[tid, "minutes"]:.0f} {T("minutes")}</span></div>'
                     f'{truck_svg(CAUSE_COLORS[cause], 92)}</div>')
    html(f'<div class="sm-strip">{"".join(cards)}</div>')


# ------------------------------------------------------------------ view: stops

if view == "stops":
    cause_filter = st.session_state.get("cause_pill") or "all"
    table = in_shift if cause_filter == "all" else in_shift[in_shift["pred"] == cause_filter]
    table = table.sort_values("t_min", ascending=False)
    sel_rows = st.session_state.get("stops_tbl", {}).get("selection", {}).get("rows", [])
    pos = sel_rows[0] if sel_rows and sel_rows[0] < len(table) else 0
    one = table.iloc[[pos]] if len(table) else in_shift.iloc[[0]]
    ex = explain.explain_stops(art_s, one, lang, raw=stops_raw.loc[one.index]).iloc[0]
    row = one.iloc[0]
    color = CAUSE_COLORS[ex["cause"]]
    ctx = explain._context_row(row, stops_raw.loc[one.index[0]])

    left, mid, right = st.columns([1.08, 2.0, 1.5], gap="medium")
    with left:
        with st.container(key="card_stop"):
            html(f'<div class="sm-row"><span class="sm-mid">#{row["stop_id"]}</span>{pill(i18n.cause(ex["cause"], lang), color)}</div>'
                 f'<div class="sm-row" style="margin-top:12px"><span>{row["duration_min"]:.0f} {T("minutes")}</span>'
                 f'<span>{str(row["start_time"])[11:16]}</span><span>{row["truck_id"]}</span></div>'
                 f'<div class="sm-bar" style="margin:12px 0 10px"><div style="width:{ex["confidence"] * 100:.0f}%;background:{color}"></div></div>'
                 f'<div class="sm-sub">{i18n.value(row["location_type"], lang).capitalize()}, '
                 f'{i18n.value(row["weather"], lang)}</div>')
        with st.container(key="card_why"):
            html(f'<p class="sm-h">{T("why")}</p>' + factor_rows(ex["factors"], lambda k: i18n.STOP_FACTORS[k](ctx, lang), ""))
        if q:
            with st.container(key="card_quality"):
                bars = "".join(f'<div title="{i18n.cause(c, lang)} {v:.2f}" style="flex:1;height:{max(v, .05) * 100:.0f}%;'
                               f'background:{CAUSE_COLORS[c]};border-radius:4px"></div>' for c, v in q["per_class"].items())
                html(f'<div class="sm-row"><p class="sm-h">{T("model_quality")}</p><span class="sm-sub">macro-F1</span></div>'
                     f'<div class="sm-row" style="align-items:flex-end;margin-top:8px">'
                     f'<div style="display:flex;gap:4px;align-items:flex-end;height:46px;flex:1">{bars}</div>'
                     f'<div style="text-align:right;margin-left:14px"><div class="sm-mid">{q["f1"]:.3f}</div>'
                     f'<div class="sm-sub">{T("vs_baseline")} {q["f1_base"]:.3f}</div></div></div>')
    with mid:
        html(f'<div class="sm-hero" style="padding:26px 6px 0">{truck_svg(color)}</div>')
    with right:
        g1, g2 = st.columns([1, 1.25], gap="small")
        idle = float(in_shift["duration_min"].sum())
        with g1:
            with st.container(key="card_idle"):
                html(f'<div style="background:{soft(GREEN, .28)};margin:-18px -20px -14px;padding:22px 18px;border-radius:24px;min-height:178px">'
                     f'<div style="font-size:1.6rem">⏱</div><div class="sm-mid" style="margin-top:22px">{idle:,.0f}</div>'
                     f'<div class="sm-sub" style="color:{INK}">{T("idle_shift")}, {T("minutes")}</div></div>')
        with g2:
            with st.container(key="card_gauge"):
                html(f'<p class="sm-h">{T("confidence_gauge")}</p>{gauge_svg(ex["confidence"], AMBER)}')
        with st.container(key="card_hours"):
            by_hour = in_shift.groupby("hour_in_shift")["duration_min"].sum().reindex(range(12), fill_value=0)
            top_cause = in_shift.groupby("pred")["duration_min"].sum().idxmax() if len(in_shift) else "no_reason"
            html(f'<div class="sm-row"><p class="sm-h">{T("idle_by_hour")}</p><span class="sm-sub">{sel_shift}</span></div>'
                 f'<div class="sm-sub">{T("main_cause")}: <b style="color:{INK}">{i18n.cause(top_cause, lang)}</b></div>')
            fig = go.Figure(go.Scatter(x=list(range(1, 13)), y=by_hour.values, mode="lines+markers", line_shape="spline",
                                       line=dict(color=VIOLET, width=3), marker=dict(size=7, color="#FFFFFF", line=dict(color=VIOLET, width=2)),
                                       fill="tozeroy", fillcolor=soft(VIOLET, .14)))
            fig.update_xaxes(dtick=1, showgrid=False)
            style(fig, 196)

    truck_strip(in_shift, str(row["truck_id"]))

    b_left, b_right = st.columns([1, 2.1], gap="medium")
    with b_left:
        with st.container(key="card_causes"):
            by_cause = in_shift.groupby("pred")["duration_min"].sum().sort_values()
            html(f'<div class="sm-row"><p class="sm-h">{T("idle_by_cause")}</p><span class="sm-sub">{T("minutes")}</span></div>')
            fig = go.Figure(go.Bar(x=by_cause.values, y=[i18n.cause(c, lang) for c in by_cause.index], orientation="h",
                                   marker=dict(color=[CAUSE_COLORS[c] for c in by_cause.index], cornerradius=6),
                                   text=[f"{v:.0f}" for v in by_cause.values], textposition="outside", cliponaxis=False))
            fig.update_xaxes(visible=False)
            style(fig, 360)
            st.selectbox(T("shift"), shift_keys, key="shift_sel")
    with b_right:
        with st.container(key="card_table"):
            counts = in_shift["pred"].value_counts()
            html(f'<div class="sm-row"><p class="sm-h">{T("tab_stops")} '
                 f'<span class="sm-pill" style="background:#F1F1F5;font-size:.8rem">{len(in_shift)}</span></p></div>')
            options = ["all"] + [c for c in config.CLASSES if c in counts.index]
            st.pills("cause", options, default="all", key="cause_pill", label_visibility="collapsed",
                     format_func=lambda c: f'{T("all")} {len(in_shift)}' if c == "all" else f"{i18n.cause(c, lang)} {counts[c]}")
            view_df = pd.DataFrame({
                "ID": table["stop_id"],
                T("time"): table["start_time"].astype(str).str.slice(11, 16),
                T("truck"): table["truck_id"].astype(str),
                T("place"): table["location_type"].map(lambda v: i18n.value(v, lang)),
                T("duration"): table["duration_min"].round(0).astype(int),
                T("cause"): table["pred"].map(lambda c: i18n.cause(c, lang)),
                T("confidence"): table["conf"].to_numpy() * 100,
            })
            st.dataframe(view_df, hide_index=True, height=330, use_container_width=True, key="stops_tbl",
                         on_select="rerun", selection_mode="single-row",
                         column_config={T("confidence"): st.column_config.ProgressColumn(
                             T("confidence"), format="%.0f%%", min_value=0, max_value=100)})


# ------------------------------------------------------------------ view: trips

elif view == "trips":
    trips = trips_table()
    left, mid, right = st.columns([1.15, 1.9, 1.5], gap="medium")
    with left:
        with st.container(key="card_inputs"):
            html(f'<p class="sm-h">{T("inputs")}</p>')
            mode = st.segmented_control("mode", ["list", "whatif"], default="list", key="trip_mode",
                                        format_func=lambda m: T("mode_list") if m == "list" else T("mode_whatif"),
                                        label_visibility="collapsed") or "list"
            if mode == "list":
                trip_id = st.selectbox(T("trip_pick"), trips["trip_id"].astype(str).tolist())
                row_df = trips[trips["trip_id"].astype(str) == trip_id].head(1)
            else:
                med = trips.median(numeric_only=True)
                cats = lambda c: sorted(trips[c].astype(str).unique().tolist())
                a, b = st.columns(2)
                values = {
                    "payload_t": a.number_input(T("payload"), 0.0, 400.0, float(round(med["payload_t"])), 5.0),
                    "distance_km": b.number_input(T("distance"), 0.5, 15.0, float(round(med["distance_km"], 1)), 0.1),
                    "grade_pct": a.number_input(T("grade"), -5.0, 15.0, float(round(med["grade_pct"], 1)), 0.5),
                    "queue_load": b.number_input(T("queue_load"), 0, 10, int(med["queue_load"])),
                    "queue_unload": a.number_input(T("queue_unload"), 0, 10, int(med["queue_unload"])),
                    "shift_hour": b.number_input(T("shift_hour"), 0, 11, int(med["shift_hour"])),
                    "road_surface": a.selectbox(T("surface"), cats("road_surface"), format_func=lambda v: i18n.value(v, lang)),
                    "weather": b.selectbox(T("weather"), cats("weather"), format_func=lambda v: i18n.value(v, lang)),
                    "truck_model": st.selectbox(T("model"), cats("truck_model")),
                }
                row_df = trips.iloc[[0]].copy()
                for k, v in values.items():
                    row_df[k] = v
    ex = explain.explain_trips(art_t, row_df, lang)[0]
    r = ex["row"]
    with mid:
        html(f'<div class="sm-hero" style="padding:34px 6px 0">{truck_svg(VIOLET)}</div>')
        html(f'<div class="sm-sub" style="text-align:center;margin-top:-6px">{r.get("truck_model", "")}, '
             f'{r["payload_t"]:.0f} т, {r["distance_km"]:.1f} км</div>')
    with right:
        with st.container(key="card_forecast"):
            html(f'<div class="sm-row"><p class="sm-h">{T("forecast")}</p>{pill(i18n.value(r["weather"], lang), AMBER)}</div>'
                 f'<div class="sm-big" style="margin-top:10px">{ex["minutes"]:.0f} <span style="font-size:1.3rem;color:{MUTED}">'
                 f'{T("minutes")}</span></div><div class="sm-sub">{T("base")}: {ex["base"]:.0f} {T("minutes")}</div>')
        with st.container(key="card_tfactors"):
            shown = [g for g in ex["factors"] if abs(g[1]) >= 0.1][:6]
            html(f'<p class="sm-h">{T("factors")}</p>' + factor_rows(shown, lambda k: i18n.TRIP_FACTORS[k](r, lang), ""))
    with st.container(key="card_waterfall"):
        html(f'<p class="sm-h">{ex["text"]}</p>')
        shown = [g for g in ex["factors"] if abs(g[1]) >= 0.1][:7]
        rest = ex["minutes"] - ex["base"] - sum(v for _, v in shown)
        labels = [T("base")] + [i18n.TRIP_FACTORS[k](r, lang) for k, _ in shown]
        measures = ["absolute"] + ["relative"] * len(shown)
        vals = [ex["base"]] + [v for _, v in shown]
        if abs(rest) >= 0.1:
            labels, measures, vals = labels + ["…"], measures + ["relative"], vals + [rest]
        labels, measures, vals = labels + [T("forecast")], measures + ["total"], vals + [0]
        fig = go.Figure(go.Waterfall(
            measure=measures, x=labels, y=vals,
            text=[f"{v:.0f}" if m == "absolute" else ("" if m == "total" else f"{v:+.1f}") for v, m in zip(vals, measures)],
            increasing={"marker": {"color": VIOLET}}, decreasing={"marker": {"color": GREEN}},
            totals={"marker": {"color": INK}}, connector={"line": {"color": "#D9DBE2"}}))
        peak = max(np.cumsum(vals[:-1]).max(), ex["minutes"])
        fig.update_yaxes(title=T("minutes"), range=[0, peak * 1.12])
        fig.update_xaxes(tickangle=-25)
        style(fig, 340, top=10)


# ------------------------------------------------------------------ view: shift

else:
    by_cause = in_shift.groupby("pred")["duration_min"].sum().sort_values(ascending=False)
    total = float(by_cause.sum())
    k1, k2, k3, k4 = st.columns([1, 1, 1.3, 1.3], gap="medium")
    with k1:
        with st.container(key="card_k1"):
            html(f'<div class="sm-sub">{T("total_idle")}</div><div class="sm-big">{total:,.0f}</div><div class="sm-sub">{T("minutes")}</div>')
    with k2:
        with st.container(key="card_k2"):
            html(f'<div class="sm-sub">{T("stops_count")}</div><div class="sm-big">{len(in_shift)}</div><div class="sm-sub">{sel_shift}</div>')
    with k3:
        with st.container(key="card_k3"):
            if len(by_cause):
                c0 = by_cause.index[0]
                html(f'<div class="sm-sub">{T("main_cause")}</div><div class="sm-mid" style="margin:8px 0">{i18n.cause(c0, lang)}</div>'
                     f'<div class="sm-bar"><div style="width:{by_cause.iloc[0] / max(total, 1) * 100:.0f}%;background:{CAUSE_COLORS[c0]}"></div></div>')
    with k4:
        with st.container(key="card_k4"):
            st.selectbox(T("shift"), shift_keys, key="shift_sel")
    if len(by_cause):
        html(f'<div style="background:#FFFFFF;border-radius:20px;padding:16px 20px;margin:4px 0 12px;font-size:1.05rem">'
             f'{i18n.what_to_change(by_cause.index[0], by_cause.iloc[0], by_cause.iloc[0] / max(total, 1), lang)}</div>')
    truck_strip(in_shift, None)
    c1, c2 = st.columns(2, gap="medium")
    with c1:
        with st.container(key="card_sc"):
            html(f'<p class="sm-h">{T("idle_by_cause")}</p>')
            bc = by_cause.sort_values()
            fig = go.Figure(go.Bar(x=bc.values, y=[i18n.cause(c, lang) for c in bc.index], orientation="h",
                                   marker=dict(color=[CAUSE_COLORS[c] for c in bc.index], cornerradius=6),
                                   text=[f"{v:.0f}" for v in bc.values], textposition="outside", cliponaxis=False))
            fig.update_xaxes(visible=False)
            style(fig, 380)
    with c2:
        with st.container(key="card_st"):
            html(f'<p class="sm-h">{T("top_trucks")}</p>')
            per = in_shift.groupby([in_shift["truck_id"].astype(str), "pred"])["duration_min"].sum().reset_index()
            top = per.groupby("truck_id")["duration_min"].sum().nlargest(8).index
            per = per[per["truck_id"].isin(top)]
            per["label"] = per["pred"].map(lambda c: i18n.cause(c, lang))
            fig = px.bar(per, x="duration_min", y="truck_id", color="pred", orientation="h",
                         color_discrete_map=CAUSE_COLORS, category_orders={"truck_id": list(top)},
                         hover_data={"label": True, "pred": False})
            fig.update_traces(marker_cornerradius=4)
            fig.update_layout(xaxis_title=T("minutes_col"), yaxis_title="")
            style(fig, 380)
