"""Exports model outputs for the web demo to app/web/data/demo.json.

Stop causes and their explanations are computed here with the trained models.
The trip model is linear, so its coefficients are exported and the browser
recomputes forecasts (including "what if") exactly. The file holds hackathon
test rows, so it stays local (app/web/data/ is in .gitignore).
"""
import json

import numpy as np
import pandas as pd

from . import config, data, explain, features, i18n, inference, modeling, trip_linear

OUT = config.ROOT / "app" / "web" / "data" / "demo.json"


def _shift_key(t_min: pd.Series) -> tuple[pd.Series, pd.Series]:
    bounds = sorted(h * 60 for h in config.SHIFT_BOUNDARY_HOURS)
    t = t_min.to_numpy(float)
    day, mod = np.floor(t / 1440), t % 1440
    pos = np.searchsorted(bounds, mod, side="right") - 1
    start = np.where(pos >= 0, day * 1440 + np.take(bounds, np.clip(pos, 0, None)), (day - 1) * 1440 + bounds[-1])
    ts = pd.Timestamp("2000-01-01") + pd.to_timedelta(start, unit="min")
    hour = np.clip((t - start) // 60, 0, 11).astype(int)
    return pd.Series(ts.strftime("%Y-%m-%d %H:%M"), index=t_min.index), pd.Series(hour, index=t_min.index)


def stops_payload() -> list[dict]:
    art = modeling.load("stops")
    df = data.load_stops("test")
    raw = features.stop_features(df, art["spec"])
    shift, hour = _shift_key(df["t_min"])
    ex = {lang: explain.explain_stops(art, df, lang, raw=raw) for lang in i18n.LANGS}
    rows = []
    for i, (idx, r) in enumerate(df.iterrows()):
        ctx = explain._context_row(r, raw.loc[idx])
        e_ru = ex["ru"].loc[idx]
        rows.append({
            "id": r["stop_id"], "t": str(r["start_time"])[:16], "shift": shift[idx], "h": int(hour[idx]),
            "truck": str(r["truck_id"]), "loc": r["location_type"], "weather": r["weather"],
            "dur": round(float(r["duration_min"]), 1), "eng": int(r["engine_on"]), "q": int(r["queue_ahead"]),
            "spd": round(float(r["speed_before"]), 1), "blast": int(r["blasting_nearby"]),
            "cause": e_ru["cause"], "conf": round(float(e_ru["confidence"]), 3),
            "why": {lang: [[i18n.STOP_FACTORS[k](ctx, lang), round(float(v), 2)] for k, v in ex[lang].loc[idx]["factors"]]
                    for lang in i18n.LANGS},
        })
    return rows


def trips_payload():
    art = modeling.load("trips")
    df = data.load_trips("test")
    pred = inference.trip_predict(art, df, inference.trip_matrix(art, df))
    rows = [{
        "id": r["trip_id"], "truck": str(r["truck_id"]), "model": str(r["truck_model"]),
        "pay": float(r["payload_t"]), "dist": float(r["distance_km"]), "grade": float(r["grade_pct"]),
        "surf": str(r["road_surface"]), "weather": str(r["weather"]), "ql": int(r["queue_load"]),
        "qu": int(r["queue_unload"]), "sh": int(r["shift_hour"]), "py": round(float(p), 4),
    } for (_, r), p in zip(df.iterrows(), pred)]
    model = {
        "features": art["features"],
        "coef": [float(c) for c in art["model"].coef_],
        "intercept": float(art["model"].intercept_),
        "mean": [float(art["mean"][c]) for c in art["features"]],
        "groups": [trip_linear.group_of(c) for c in art["features"]],
        "spec": art["spec"],
        "min_minutes": 0.5,
    }
    return rows, model


def metrics_payload() -> dict:
    path = config.REPORTS_DIR / "metrics.json"
    m = json.loads(path.read_text()) if path.exists() else {}
    stops, trips, base = m.get("stops", {}), m.get("trips", {}), m.get("organisers_baseline", {})
    mean = lambda v: float(np.mean(list(v.values()) if isinstance(v, dict) else v)) if v else None
    return {
        "f1": mean(stops.get("macro_f1_per_fold")), "f1_base": mean(base.get("macro_f1_per_fold")),
        "mae": mean(trips.get("mae_per_fold", {}).get("linear_median")), "mae_base": mean(base.get("mae_per_fold")),
        "per_class": stops.get("last_fold", {}).get("f1_per_class", {}),
    }


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    trips, trip_model = trips_payload()
    payload = {
        "classes": config.CLASSES,
        "i18n": {"causes": i18n.CAUSES, "values": i18n.VALUES},
        "metrics": metrics_payload(),
        "stops": stops_payload(),
        "trips": trips,
        "trip_model": trip_model,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")))
    print(f"demo data: {OUT} ({OUT.stat().st_size / 1e6:.1f} MB, {len(payload['stops'])} stops, {len(trips)} trips)")


if __name__ == "__main__":
    main()
