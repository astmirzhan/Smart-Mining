"""Dispatcher demo: stop causes, trip forecasts and a shift summary in RU / KZ.

Run: make demo   (needs trained models: make train)
"""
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

CAUSE_COLORS = {
    "queue_load": "#2563eb", "queue_unload": "#0891b2", "excavator_move": "#7c3aed",
    "breakdown": "#dc2626", "refuel": "#d97706", "shift_change": "#64748b",
    "weather": "#0d9488", "blasting": "#ea580c", "no_reason": "#a3a3a3",
}


# ------------------------------------------------------------------ data

@st.cache_resource
def models():
    return modeling.load("stops"), modeling.load("trips")


def _shift_key(df: pd.DataFrame) -> pd.Series:
    """Label of the shift each row belongs to: start date and hour of that shift."""
    if "t_min" not in df.columns or df["t_min"].isna().all():
        return df["shift"].astype(str) if "shift" in df.columns else pd.Series("—", index=df.index)
    bounds = sorted(h * 60 for h in config.SHIFT_BOUNDARY_HOURS)
    t = df["t_min"].to_numpy(float)
    day, mod = np.floor(t / 1440), t % 1440
    pos = np.searchsorted(bounds, mod, side="right") - 1
    start = np.where(pos >= 0, day * 1440 + np.take(bounds, np.clip(pos, 0, None)),
                     (day - 1) * 1440 + bounds[-1])
    ts = pd.Timestamp("2000-01-01") + pd.to_timedelta(start, unit="min")
    return pd.Series(ts.strftime("%Y-%m-%d %H:%M"), index=df.index)


@st.cache_resource
def stops_table():
    art, _ = models()
    df = data.load_stops("test")
    raw = features.stop_features(df, art["spec"])
    X = features.finalize(raw, art["levels"])[art["features"]]
    idx, conf = inference.stop_predict(art, X)
    df = df.assign(pred=np.array(config.CLASSES)[idx], conf=conf, shift_key=_shift_key(df))
    return df, raw


@st.cache_resource
def trips_table():
    return data.load_trips("test")


# ------------------------------------------------------------------ header

try:
    models()
except FileNotFoundError:
    st.error(i18n.ui("no_models", "ru") + " / " + i18n.ui("no_models", "kz"))
    st.stop()

head_l, head_r = st.columns([5, 1])
with head_r:
    lang = st.radio("lang", ["ru", "kz"], index=1 if st.query_params.get("lang") == "kz" else 0,
                    format_func=str.upper, horizontal=True, label_visibility="collapsed")
with head_l:
    st.markdown(f"### {i18n.ui('title', lang)}")
T = lambda k: i18n.ui(k, lang)

# ?tab=trips or ?tab=shift opens that tab first (deep links for screenshots and the video).
_order = ["stops", "trips", "shift"]
_first = st.query_params.get("tab", "stops")
if _first in _order:
    _order.remove(_first)
    _order.insert(0, _first)
_tabs = dict(zip(_order, st.tabs([T(f"tab_{k}") for k in _order])))
tab_stops, tab_trips, tab_shift = _tabs["stops"], _tabs["trips"], _tabs["shift"]
stops, stops_raw = stops_table()
art_s, art_t = models()


def factor_chart(items, labels, unit=""):
    if not items:
        return
    names = [labels(k) for k, _ in items][::-1]
    vals = [v for _, v in items][::-1]
    fig = go.Figure(go.Bar(x=vals, y=names, orientation="h",
                           marker_color=["#16a34a" if v >= 0 else "#dc2626" for v in vals],
                           text=[f"{v:+.1f}{unit}" for v in vals], textposition="auto"))
    fig.update_layout(height=60 + 38 * len(items), margin=dict(l=0, r=0, t=0, b=0),
                      xaxis=dict(visible=False), yaxis=dict(automargin=True))
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})


# ------------------------------------------------------------------ stops

with tab_stops:
    all_label = T("all")
    c1, c2, c3 = st.columns(3)
    shift_opts = [all_label] + sorted(stops["shift_key"].unique().tolist(), reverse=True)
    sel_shift = c1.selectbox(T("shift"), shift_opts)
    trucks = [all_label] + (sorted(stops["truck_id"].astype(str).unique().tolist()) if "truck_id" in stops else [])
    sel_truck = c2.selectbox(T("truck"), trucks)
    places = sorted(stops["location_type"].astype(str).unique().tolist())
    sel_place = c3.selectbox(T("place"), [all_label] + places,
                             format_func=lambda p: p if p == all_label else i18n.value(p, lang))

    view = stops
    if sel_shift != all_label:
        view = view[view["shift_key"] == sel_shift]
    if sel_truck != all_label:
        view = view[view["truck_id"].astype(str) == sel_truck]
    if sel_place != all_label:
        view = view[view["location_type"].astype(str) == sel_place]
    view = view.sort_values("t_min", ascending=False) if "t_min" in view else view

    left, right = st.columns([3, 2], gap="large")
    with left:
        table = pd.DataFrame({
            T("time"): view["start_time"].astype(str).str.slice(0, 16) if "start_time" in view else "",
            T("truck"): view["truck_id"].astype(str) if "truck_id" in view else "",
            T("place"): view["location_type"].map(lambda v: i18n.value(v, lang)),
            T("duration"): view["duration_min"].round(0).astype(int),
            T("cause"): view["pred"].map(lambda c: i18n.cause(c, lang)),
            T("confidence"): view["conf"].to_numpy() * 100,
        })
        event = st.dataframe(
            table, hide_index=True, height=520, use_container_width=True,
            on_select="rerun", selection_mode="single-row",
            column_config={T("confidence"): st.column_config.ProgressColumn(
                T("confidence"), format="%.0f%%", min_value=0, max_value=100)},
        )
    with right:
        rows = event.selection.rows if event and event.selection else []
        if len(view):
            pos = rows[0] if rows else 0
            one = view.iloc[[pos]]
            ex = explain.explain_stops(art_s, one, lang, raw=stops_raw.loc[one.index]).iloc[0]
            color = CAUSE_COLORS.get(ex["cause"], "#334155")
            st.markdown(
                f"<div style='border-left:6px solid {color};padding:6px 14px'>"
                f"<div style='font-size:0.9rem;opacity:.7'>{T('cause')}</div>"
                f"<div style='font-size:1.7rem;font-weight:700'>{i18n.cause(ex['cause'], lang)}</div>"
                f"<div style='font-size:1rem'>{T('confidence')}: {round(ex['confidence'] * 100)}%</div></div>",
                unsafe_allow_html=True,
            )
            st.write("")
            st.markdown(f"**{T('why')}.** {ex['reason']}")
            ctx = explain._context_row(one.iloc[0], stops_raw.loc[one.index[0]])
            factor_chart(ex["factors"], lambda k: i18n.STOP_FACTORS[k](ctx, lang))


# ------------------------------------------------------------------ trips

with tab_trips:
    trips = trips_table()
    mode = st.radio("mode", [T("mode_list"), T("mode_whatif")], horizontal=True, label_visibility="collapsed")
    if mode == T("mode_list"):
        trip_id = st.selectbox(T("trip_pick"), trips["trip_id"].astype(str).tolist())
        row = trips[trips["trip_id"].astype(str) == trip_id].head(1)
    else:
        med = trips.median(numeric_only=True)
        cats = lambda c: sorted(trips[c].astype(str).unique().tolist()) if c in trips else []
        with st.form("whatif"):
            a, b, c = st.columns(3)
            payload = a.number_input(T("payload"), 0.0, 1000.0, float(round(med["payload_t"])), 5.0)
            distance = b.number_input(T("distance"), 0.1, 100.0, float(round(med["distance_km"], 1)), 0.1)
            grade = c.number_input(T("grade"), -30.0, 30.0, float(round(med["grade_pct"], 1)), 0.5)
            surface = a.selectbox(T("surface"), cats("road_surface"), format_func=lambda v: i18n.value(v, lang))
            weather = b.selectbox(T("weather"), cats("weather"), format_func=lambda v: i18n.value(v, lang))
            model_opts = cats("truck_model")
            truck_model = c.selectbox(T("model"), model_opts) if model_opts else None
            q_load = a.number_input(T("queue_load"), 0, 50, int(med["queue_load"]))
            q_unload = b.number_input(T("queue_unload"), 0, 50, int(med["queue_unload"]))
            shift_hour = (c.number_input(T("shift_hour"), 0, 24, int(med["shift_hour"]))
                          if "shift_hour" in trips else None)
            st.form_submit_button(T("forecast"), type="primary")
        base_row = trips.iloc[[0]].copy()
        values = {"payload_t": payload, "distance_km": distance, "grade_pct": grade, "road_surface": surface,
                  "weather": weather, "queue_load": q_load, "queue_unload": q_unload}
        if truck_model is not None:
            values["truck_model"] = truck_model
        if shift_hour is not None:
            values["shift_hour"] = shift_hour
        for k, v in values.items():
            base_row[k] = v
        row = base_row

    ex = explain.explain_trips(art_t, row, lang)[0]
    m1, m2 = st.columns([1, 3], gap="large")
    with m1:
        st.metric(T("forecast"), f"{ex['minutes']:.0f} {T('minutes')}")
        st.caption(f"{T('base')}: {ex['base']:.0f} {T('minutes')}")
    with m2:
        st.markdown(ex["text"])
        shown = [g for g in ex["factors"] if abs(g[1]) >= 0.1][:6]
        rest = ex["minutes"] - ex["base"] - sum(v for _, v in shown)
        labels = [T("base")] + [i18n.TRIP_FACTORS[k](ex["row"], lang) for k, _ in shown]
        measures = ["absolute"] + ["relative"] * len(shown)
        values = [ex["base"]] + [v for _, v in shown]
        if abs(rest) >= 0.1:
            labels.append("…")
            measures.append("relative")
            values.append(rest)
        labels.append(T("forecast"))
        measures.append("total")
        values.append(0)
        fig = go.Figure(go.Waterfall(
            orientation="v", measure=measures, x=labels, y=values,
            text=[f"{v:.0f}" if m == "absolute" else ("" if m == "total" else f"{v:+.1f}")
                  for v, m in zip(values, measures)],
            increasing={"marker": {"color": "#dc2626"}}, decreasing={"marker": {"color": "#16a34a"}},
            totals={"marker": {"color": "#2563eb"}}, connector={"line": {"color": "#cbd5e1"}},
        ))
        fig.update_layout(height=360, margin=dict(l=0, r=0, t=10, b=0), yaxis_title=T("minutes"))
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})


# ------------------------------------------------------------------ shift summary

with tab_shift:
    counts = stops["shift_key"].value_counts()
    keys = sorted(counts.index.tolist(), reverse=True)
    sel = st.selectbox(T("shift"), keys, key="shift_summary")
    s = stops[stops["shift_key"] == sel]
    by_cause = s.groupby("pred")["duration_min"].sum().sort_values(ascending=False)
    total = float(by_cause.sum())

    k1, k2, k3 = st.columns(3)
    k1.metric(T("total_idle"), f"{total:.0f} {T('minutes')}")
    k2.metric(T("stops_count"), f"{len(s)}")
    if len(by_cause):
        k3.metric(T("cause"), i18n.cause(by_cause.index[0], lang))
        st.info(i18n.what_to_change(by_cause.index[0], by_cause.iloc[0], by_cause.iloc[0] / max(total, 1), lang))

    c1, c2 = st.columns(2, gap="large")
    with c1:
        st.markdown(f"**{T('idle_by_cause')}**")
        bar = pd.DataFrame({"cause": by_cause.index, "min": by_cause.values})
        bar["label"] = bar["cause"].map(lambda c: i18n.cause(c, lang))
        fig = px.bar(bar, x="min", y="label", orientation="h", color="cause",
                     color_discrete_map=CAUSE_COLORS, text=bar["min"].round(0))
        fig.update_layout(showlegend=False, height=380, margin=dict(l=0, r=0, t=0, b=0),
                          yaxis=dict(title="", autorange="reversed"), xaxis_title=T("minutes_col"))
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
    with c2:
        if "truck_id" in s:
            st.markdown(f"**{T('top_trucks')}**")
            per_truck = s.groupby([s["truck_id"].astype(str), "pred"])["duration_min"].sum().reset_index()
            top = per_truck.groupby("truck_id")["duration_min"].sum().nlargest(8).index
            per_truck = per_truck[per_truck["truck_id"].isin(top)]
            per_truck["label"] = per_truck["pred"].map(lambda c: i18n.cause(c, lang))
            fig = px.bar(per_truck, x="duration_min", y="truck_id", color="pred", orientation="h",
                         color_discrete_map=CAUSE_COLORS, category_orders={"truck_id": list(top)},
                         hover_data={"label": True, "pred": False})
            fig.update_layout(showlegend=False, height=380, margin=dict(l=0, r=0, t=0, b=0),
                              yaxis_title="", xaxis_title=T("minutes_col"))
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
