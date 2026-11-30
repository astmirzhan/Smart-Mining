"""Turns LightGBM feature contributions into short RU / KZ explanations."""
import numpy as np
import pandas as pd

from . import config, features, i18n, inference, trip_linear

STOP_GROUPS = {
    "duration_min": "duration", "log_duration": "duration",
    "engine_on": "engine", "loc_engine": "engine",
    "queue_ahead": "queue", "queue_zero": "queue", "loc_queue": "queue",
    "location_type": "location",
    "speed_before": "speed",
    "weather": "weather",
    "blasting_nearby": "blasting",
    "shift": "shift_time", "hour": "shift_time", "minute_of_day": "shift_time",
    "min_to_shift_boundary": "shift_time", "abs_min_to_shift_boundary": "shift_time", "dow": "shift_time",
    "on_minute": "schedule",
    "since_prev_stop": "prev_stop", "prev_duration": "prev_stop", "prev_location": "prev_stop",
    "truck_stops_6h": "prev_stop",
    "since_fuel_stop": "since_fuel",
    "conc_all": "concurrency", "starts_10min": "concurrency", "conc_same_location": "concurrency",
    "conc_engine_off": "concurrency",
}

TRIP_GROUPS = {
    "distance_km": "distance", "payload_x_distance": "payload",
    "payload_t": "payload", "load_ratio": "payload",
    "grade_pct": "grade", "payload_x_grade": "grade", "distance_x_grade": "grade",
    "road_surface": "surface", "surface_weather": "surface",
    "weather": "weather",
    "queue_load": "queue_load", "queue_unload": "queue_unload", "queue_sum": "queue_load",
    "truck_model": "truck_model",
    "shift_hour": "shift_hour", "shift_edge": "shift_hour", "hour_of_day": "shift_hour",
}


def _grouped(contrib: np.ndarray, names: list, groups, known: dict) -> dict:
    out = {}
    lookup = groups if callable(groups) else groups.get
    for value, name in zip(contrib, names):
        g = lookup(name)
        if g is None or g not in known:
            continue
        out[g] = out.get(g, 0.0) + float(value)
    return out


def _context_row(df_row: pd.Series, feat_row: pd.Series) -> dict:
    row = df_row.to_dict()
    for k in ("since_prev_stop", "since_fuel_stop", "conc_all", "min_to_shift_boundary"):
        if k in feat_row.index:
            row[k] = feat_row[k]
    return row


def explain_stops(art, df: pd.DataFrame, lang: str, raw: pd.DataFrame | None = None, top: int = 3) -> pd.DataFrame:
    """One explanation per row of df (normalized stops).

    Truck-history and concurrency features depend on the whole file, so when
    explaining a subset pass `raw`: stop_features() of the full file, sliced to df.index.
    """
    if raw is None:
        raw = features.stop_features(df, art["spec"])
    X = features.finalize(raw, art["levels"])[art["features"]]
    idx, conf = inference.stop_predict(art, X)
    contrib = inference.stop_contrib(art, X)
    rows = []
    for i in range(len(df)):
        k = idx[i]
        grouped = _grouped(contrib[i, k, :-1], art["features"], STOP_GROUPS, i18n.STOP_FACTORS)
        best = sorted((g for g in grouped.items() if g[1] > 0), key=lambda g: -g[1])[:top]
        ctx = _context_row(df.iloc[i], raw.iloc[i])
        phrases = [i18n.STOP_FACTORS[g](ctx, lang) for g, _ in best]
        code = config.CLASSES[k]
        rows.append({
            "cause": code, "confidence": float(conf[i]),
            "factors": [(g, v) for g, v in best],
            "reason": (", ".join(phrases)[:1].upper() + ", ".join(phrases)[1:] + ".") if phrases else "",
            "text": i18n.stop_sentence(code, conf[i], phrases, lang) if phrases
            else f"{i18n.cause(code, lang)} ({round(conf[i] * 100)}%)",
        })
    return pd.DataFrame(rows, index=df.index)


def explain_trips(art, df: pd.DataFrame, lang: str, top: int = 3) -> list[dict]:
    X = inference.trip_matrix(art, df)
    pred = inference.trip_predict(art, df, X)
    contrib = inference.trip_contrib(art, df, X)
    out = []
    for i in range(len(df)):
        grouped = _grouped(contrib[i, :-1], art["features"], trip_linear.group_of, i18n.TRIP_FACTORS)
        row = df.iloc[i].to_dict()
        ranked = sorted(grouped.items(), key=lambda g: -abs(g[1]))
        ups = [g for g in ranked if g[1] >= 0.5][:top]
        downs = [g for g in ranked if g[1] <= -0.5][:2]
        fmt = lambda g: f"{i18n.TRIP_FACTORS[g[0]](row, lang)} ({g[1]:+.0f} {i18n.ui('minutes', lang)})"
        out.append({
            "minutes": float(pred[i]), "base": float(contrib[i, -1]),
            "factors": ranked, "row": row,
            "text": i18n.trip_sentence(pred[i], [fmt(g) for g in ups], [fmt(g) for g in downs], lang),
        })
    return out
