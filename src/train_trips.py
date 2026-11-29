"""Task B: full cycle time regression (minutes, MAE)."""
import time

import numpy as np
import pandas as pd

from . import config, data, features, modeling

PARAMS = {"objective": "l1", "metric": "l1"}
MIN_DIST = 0.05
# "raw": predict minutes directly.
# "per_km": predict minutes per km with distance as sample weight, so the L1 loss
# on pace equals the MAE on minutes. Often generalises better to a new site.
TARGET_MODES = ["raw", "per_km"]


def _dist(df):
    return df["distance_km"].astype(float).clip(lower=MIN_DIST).to_numpy()


def make_target(y, dist, mode):
    return (y, None) if mode == "raw" else (y / dist, dist)


def to_minutes(pred, dist, mode):
    return np.clip(pred if mode == "raw" else pred * dist, 0, None)


def median_baseline(train_df, val_df) -> np.ndarray:
    """Median cycle per (road surface, distance decile)."""
    edges = np.unique(np.quantile(train_df["distance_km"], np.linspace(0, 1, 11)))
    bins = lambda d: np.clip(np.searchsorted(edges, d["distance_km"], side="right") - 1, 0, len(edges) - 2)
    tr = train_df.assign(b=bins(train_df), s=train_df["road_surface"].astype(str))
    va = val_df.assign(b=bins(val_df), s=val_df["road_surface"].astype(str))
    med = tr.groupby(["s", "b"])["cycle_min"].median().rename("p")
    return va.join(med, on=["s", "b"])["p"].fillna(tr["cycle_min"].median()).to_numpy()


def mae(a, b) -> float:
    return float(np.mean(np.abs(np.asarray(a) - np.asarray(b))))


def main():
    t0 = time.time()
    df = data.load_trips("train")
    order, order_src = data.order_key(df, "trip_id")
    spec = features.fit_trip_spec(df)
    raw = features.trip_features(df, spec)
    levels = features.fit_levels(raw)
    X = features.finalize(raw, levels)
    y = df["cycle_min"].astype(float).to_numpy()
    dist = _dist(df)
    folds = list(modeling.time_folds(order))
    print(f"trips: {len(df)} rows, {X.shape[1]} features, folds by {order_src}")

    runs = {}
    for mode in TARGET_MODES:
        oof = np.full(len(df), np.nan)
        iters, scores = [], []
        for name, tr, va in folds:
            t_tr, w_tr = make_target(y[tr], dist[tr], mode)
            t_va, w_va = make_target(y[va], dist[va], mode)
            b = modeling.train_booster(PARAMS, X[tr], t_tr, w_tr, X[va], t_va, w_va, seed=config.SEEDS[0])
            oof[va] = to_minutes(b.predict(X[va], num_iteration=b.best_iteration), dist[va], mode)
            iters.append(b.best_iteration)
            scores.append(mae(y[va], oof[va]))
        runs[mode] = {"oof": oof, "iters": iters, "scores": scores}
        print(f"  target {mode}: MAE per fold {np.round(scores, 3)}, iters {iters}")

    mode = min(runs, key=lambda m: np.mean(runs[m]["scores"]))
    run = runs[mode]
    name_last, tr_last, va_last = folds[-1]
    base_last = median_baseline(df[tr_last], df[va_last])

    va_df = df[va_last].assign(err=np.abs(y[va_last] - run["oof"][va_last]))
    by_surface = va_df.groupby(va_df["road_surface"].astype(str))["err"].mean().round(3).to_dict()
    by_weather = va_df.groupby(va_df["weather"].astype(str))["err"].mean().round(3).to_dict()

    site_report = {}
    if "site" in df.columns:
        for name, tr, va in modeling.group_folds(df["site"]):
            t_tr, w_tr = make_target(y[tr], dist[tr], mode)
            b = modeling.train_booster(PARAMS, X[tr], t_tr, w_tr, rounds=modeling.final_rounds(run["iters"]),
                                       seed=config.SEEDS[0])
            site_report[name] = mae(y[va], to_minutes(b.predict(X[va]), dist[va], mode))
        print(f"  unseen-site check: {site_report}")

    rounds = modeling.final_rounds(run["iters"])
    t_all, w_all = make_target(y, dist, mode)
    boosters = [modeling.train_booster(PARAMS, X, t_all, w_all, rounds=rounds, seed=s) for s in config.SEEDS]
    modeling.save({
        "boosters": boosters, "mode": mode, "levels": levels, "spec": spec, "features": list(X.columns),
    }, "trips")

    report = {
        "rows": len(df), "features": list(X.columns), "validation_order": order_src,
        "target_mode": mode, "rounds": rounds, "seeds": config.SEEDS,
        "mae_per_fold": dict(zip([f[0] for f in folds], run["scores"])),
        "mae_per_fold_other_mode": {m: runs[m]["scores"] for m in runs if m != mode},
        "last_fold": {
            "mae": mae(y[va_last], run["oof"][va_last]),
            "mae_median_baseline": mae(y[va_last], base_last),
            "mae_by_surface": by_surface, "mae_by_weather": by_weather,
        },
        "unseen_site_mae": site_report,
    }
    modeling.write_report("trips", report)
    print(f"  last fold MAE {report['last_fold']['mae']:.3f} vs median baseline "
          f"{report['last_fold']['mae_median_baseline']:.3f}")
    print(f"trips done in {time.time() - t0:.0f}s, mode={mode}, {rounds} rounds x {len(config.SEEDS)} seeds")


if __name__ == "__main__":
    pd.set_option("display.width", 160)
    main()
