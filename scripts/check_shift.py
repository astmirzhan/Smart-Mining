"""Adversarial validation: can a classifier tell test rows from train rows?

The brief says about 20% of the test comes from another part of the pit. If a model
cannot separate test from train (AUC near 0.5), the features look the same and the
validation scores should carry over. Per-feature AUC shows what differs, if anything.
Writes the result to reports/metrics.json under "shift_check".
"""
import json
import sys
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src import config, data, features, modeling, train_stops, train_trips  # noqa: E402

TRIP_COLS = ["payload_t", "distance_km", "grade_pct", "queue_load", "queue_unload", "shift_hour",
             "truck_model", "road_surface", "weather"]


def adversarial_oof(X: pd.DataFrame, is_test: np.ndarray) -> np.ndarray:
    oof = np.zeros(len(X))
    for tr, va in StratifiedKFold(5, shuffle=True, random_state=0).split(X, is_test):
        m = lgb.LGBMClassifier(n_estimators=200, learning_rate=0.05, num_leaves=15, verbose=-1,
                               n_jobs=config.NUM_THREADS, random_state=0)
        m.fit(X.iloc[tr], is_test[tr])
        oof[va] = m.predict_proba(X.iloc[va])[:, 1]
    return oof


def trips_mae_on_test_like(p_test: np.ndarray) -> dict:
    """Last validation fold: MAE on the 20% of trips that look most like the test vs the rest."""
    df = data.load_trips("train")
    order, _ = data.order_key(df, "trip_id")
    _, tr, va = list(modeling.time_folds(order))[-1]
    pred = train_trips.predict(train_trips.fit_linear(df[tr]), df[va])
    err = np.abs(df.loc[va, "cycle_min"].to_numpy() - pred)
    p = p_test[: len(df)][va]
    like = p >= np.quantile(p, 0.8)
    return {"mae_test_like_20pct": round(float(err[like].mean()), 3), "mae_rest": round(float(err[~like].mean()), 3)}


def per_feature(X: pd.DataFrame, is_test: np.ndarray) -> dict:
    out = {}
    for c in X.columns:
        v = X[c].cat.codes if str(X[c].dtype) == "category" else X[c]
        auc = roc_auc_score(is_test, v.fillna(-1))
        out[c] = round(float(max(auc, 1 - auc)), 3)
    return dict(sorted(out.items(), key=lambda kv: -kv[1]))


def stops_matrix() -> tuple[pd.DataFrame, np.ndarray]:
    tr, te = data.load_stops("train"), data.load_stops("test")
    both = pd.concat([tr.drop(columns="cause"), te], ignore_index=True)
    spec = features.fit_stop_spec(tr)
    raw = features.stop_features(both, spec)
    X = features.finalize(raw, features.fit_levels(raw))[train_stops.MODEL_FEATURES]
    return X, np.r_[np.zeros(len(tr)), np.ones(len(te))].astype(int)


def trips_matrix() -> tuple[pd.DataFrame, np.ndarray]:
    tr, te = data.load_trips("train"), data.load_trips("test")
    both = pd.concat([tr[TRIP_COLS], te[TRIP_COLS]], ignore_index=True)
    for c in ["truck_model", "road_surface", "weather"]:
        both[c] = both[c].astype("category")
    return both, np.r_[np.zeros(len(tr)), np.ones(len(te))].astype(int)


def main():
    result = {}
    for name, build in [("stops", stops_matrix), ("trips", trips_matrix)]:
        X, y = build()
        p = adversarial_oof(X, y)
        result[name] = {"auc": round(float(roc_auc_score(y, p)), 3), "per_feature_auc": per_feature(X, y)}
        if name == "trips":
            result[name].update(trips_mae_on_test_like(p))
        top = list(result[name]["per_feature_auc"].items())[:3]
        print(f"{name}: train-vs-test AUC {result[name]['auc']}, most different features {top}")
        if name == "trips":
            print(f"  last-fold MAE: test-like 20% {result[name]['mae_test_like_20pct']}, rest {result[name]['mae_rest']}")
    path = config.REPORTS_DIR / "metrics.json"
    m = json.loads(path.read_text()) if path.exists() else {}
    m["shift_check"] = result
    path.write_text(json.dumps(m, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
