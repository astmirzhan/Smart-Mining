"""Task B: full cycle time regression (minutes, MAE).

Final model: linear median regression (src/trip_linear.py). LightGBM with L1 loss is
trained on the same folds only for comparison in reports/metrics.json.
"""
import time

import numpy as np
import pandas as pd

from . import config, data, features, modeling, trip_linear

LGBM_PARAMS = {"objective": "l1", "metric": "l1", "learning_rate": 0.02, "num_leaves": 7, "min_data_in_leaf": 100}
MIN_DIST = 0.05
MIN_MINUTES = 0.5  # validate.py requires strictly positive predictions
INTERVAL = 0.8  # share of trips the forecast range should cover


def _dist(df):
    return df["distance_km"].astype(float).clip(lower=MIN_DIST).to_numpy()


def to_minutes(pred, dist=None, mode="raw"):
    return np.clip(pred if mode == "raw" else pred * dist, MIN_MINUTES, None)


def mae(a, b) -> float:
    return float(np.mean(np.abs(np.asarray(a) - np.asarray(b))))


def median_baseline(train_df, val_df) -> np.ndarray:
    """Median cycle per (road surface, distance decile)."""
    edges = np.unique(np.quantile(train_df["distance_km"], np.linspace(0, 1, 11)))
    bins = lambda d: np.clip(np.searchsorted(edges, d["distance_km"], side="right") - 1, 0, len(edges) - 2)
    tr = train_df.assign(b=bins(train_df), s=train_df["road_surface"].astype(str))
    va = val_df.assign(b=bins(val_df), s=val_df["road_surface"].astype(str))
    med = tr.groupby(["s", "b"])["cycle_min"].median().rename("p")
    return va.join(med, on=["s", "b"])["p"].fillna(tr["cycle_min"].median()).to_numpy()


def interval_offsets(resid: np.ndarray, target: float = INTERVAL) -> tuple[float, float]:
    """Split-conformal range from held-out residuals (actual - predicted).

    Residuals are right-skewed, so the range is asymmetric: lower and upper tails
    each hold (1 - target) / 2 of the trips.
    """
    tail = (1 - target) / 2
    return float(np.quantile(resid, tail)), float(np.quantile(resid, 1 - tail))


def fit_linear(train: pd.DataFrame):
    spec = trip_linear.fit_spec(train)
    X = trip_linear.design(train, spec)
    model = trip_linear.fit(X, train["cycle_min"].to_numpy())
    return {"kind": "linear", "model": model, "spec": spec, "features": list(X.columns),
            "mean": X.mean().to_dict()}


def main():
    t0 = time.time()
    df = data.load_trips("train")
    order, order_src = data.order_key(df, "trip_id")
    y = df["cycle_min"].astype(float).to_numpy()
    folds = list(modeling.time_folds(order))
    print(f"trips: {len(df)} rows, folds by {order_src}")

    lgb_spec = features.fit_trip_spec(df)
    lgb_raw = features.trip_features(df, lgb_spec)
    X_lgb = features.finalize(lgb_raw, features.fit_levels(lgb_raw))

    scores = {"linear_median": [], "lgbm_l1": [], "median_by_surface_distance": []}
    oof = np.full(len(df), np.nan)
    for name, tr, va in folds:
        art = fit_linear(df[tr])
        oof[va] = predict(art, df[va])
        scores["linear_median"].append(mae(y[va], oof[va]))
        b = modeling.train_booster(LGBM_PARAMS, X_lgb[tr], y[tr], None, X_lgb[va], y[va], None, seed=config.SEEDS[0])
        scores["lgbm_l1"].append(mae(y[va], b.predict(X_lgb[va], num_iteration=b.best_iteration)))
        scores["median_by_surface_distance"].append(mae(y[va], median_baseline(df[tr], df[va])))
    for k, v in scores.items():
        print(f"  {k:28s} MAE per fold {np.round(v, 3)} mean {np.mean(v):.4f}")

    _, _, va_last = folds[-1]
    va_df = df[va_last].assign(err=np.abs(y[va_last] - oof[va_last]))
    # Interval: offsets from the early folds' residuals, coverage checked on the last fold.
    early = np.zeros(len(df), bool)
    for _, _, va in folds[:-1]:
        early |= va
    resid = y - oof
    lo_e, hi_e = interval_offsets(resid[early])
    coverage = float(np.mean((resid[va_last] >= lo_e) & (resid[va_last] <= hi_e)))
    covered = ~np.isnan(oof)
    lo, hi = interval_offsets(resid[covered])
    print(f"  interval {INTERVAL:.0%}: [{lo:+.2f}, {hi:+.2f}] min, last-fold coverage {coverage:.3f}")

    art = fit_linear(df)
    art["interval"] = {"lo": lo, "hi": hi, "target": INTERVAL, "coverage": coverage}
    modeling.save(art, "trips")

    report = {
        "rows": len(df), "model": "linear median regression (L1)", "features": art["features"],
        "validation_order": order_src,
        "mae_per_fold": {k: dict(zip([f[0] for f in folds], v)) for k, v in scores.items()},
        "last_fold": {
            "mae": scores["linear_median"][-1],
            "mae_lgbm_l1": scores["lgbm_l1"][-1],
            "mae_median_baseline": scores["median_by_surface_distance"][-1],
            "mae_by_surface": va_df.groupby(va_df["road_surface"].astype(str))["err"].mean().round(3).to_dict(),
            "mae_by_weather": va_df.groupby(va_df["weather"].astype(str))["err"].mean().round(3).to_dict(),
        },
        "interval": {"target": INTERVAL, "lo": lo, "hi": hi, "coverage_last_fold": coverage,
                     "width_min": hi - lo},
        "coefficients": dict(zip(art["features"], np.round(art["model"].coef_, 4).tolist())),
        "intercept": float(art["model"].intercept_),
    }
    modeling.write_report("trips", report)
    print(f"trips done in {time.time() - t0:.0f}s")


def predict(art, df: pd.DataFrame) -> np.ndarray:
    X = trip_linear.design(df, art["spec"])[art["features"]]
    return to_minutes(trip_linear.predict(art["model"], X))


if __name__ == "__main__":
    pd.set_option("display.width", 160)
    main()
