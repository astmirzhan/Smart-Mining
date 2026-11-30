"""Task A: stop cause classification (9 classes, macro-F1)."""
import time

import numpy as np
import pandas as pd
from sklearn.metrics import confusion_matrix, f1_score

from . import config, data, features, modeling

K = len(config.CLASSES)
PARAMS = {"objective": "multiclass", "num_class": K, "metric": "multi_logloss",
          "learning_rate": 0.02, "num_leaves": 7, "min_data_in_leaf": 60, "lambda_l2": 5.0}
WEIGHT_POWERS = [0.25, 0.5]  # 1.0 would be sklearn "balanced"; softened weights score better here
# Stops are independent samples, not a dispatch log (starter README), so truck-history and
# concurrency features carry no signal; validation confirmed it. The model uses row features only.
MODEL_FEATURES = ["duration_min", "engine_on", "queue_ahead", "speed_before", "blasting_nearby",
                  "location_type", "weather", "abs_min_to_shift_boundary", "minute_of_day", "on_minute"]


def class_weights(y: np.ndarray, power: float) -> np.ndarray:
    counts = np.bincount(y, minlength=K).astype(float)
    w = np.where(counts > 0, (len(y) / (K * np.maximum(counts, 1))) ** power, 0.0)
    return w[y]


def macro_f1(y, pred) -> float:
    return f1_score(y, pred, labels=list(range(K)), average="macro", zero_division=0)


def tune_multipliers(P: np.ndarray, y: np.ndarray, passes: int = 3) -> np.ndarray:
    """Coordinate ascent over per-class probability multipliers to maximise macro-F1."""
    grid = np.exp(np.linspace(np.log(0.4), np.log(3.0), 25))
    w = np.ones(K)
    best = macro_f1(y, (P * w).argmax(1))
    for _ in range(passes):
        improved = False
        for k in range(K):
            for g in grid:
                cand = w.copy()
                cand[k] = g
                score = macro_f1(y, (P * cand).argmax(1))
                if score > best + 1e-6:
                    best, w, improved = score, cand, True
        if not improved:
            break
    return w / np.exp(np.log(w).mean())


def rule_baseline(train_df, val_df) -> np.ndarray:
    """Most frequent cause per (location_type, engine_on): a sanity floor."""
    key = ["location_type", "engine_on"]
    mode = train_df.groupby(key)["cause"].agg(lambda s: s.value_counts().index[0])
    fallback = train_df["cause"].value_counts().index[0]
    pred = val_df.join(mode.rename("p"), on=key)["p"].fillna(fallback)
    return pred.map(config.CLASSES.index).to_numpy()


def main():
    t0 = time.time()
    df = data.load_stops("train")
    unknown = set(df["cause"]) - set(config.CLASSES)
    if unknown:
        raise ValueError(f"Unknown cause codes in train: {unknown}")
    order, order_src = data.order_key(df, "stop_id")
    spec = features.fit_stop_spec(df)
    raw = features.stop_features(df, spec)
    levels = features.fit_levels(raw)
    X = features.finalize(raw, levels)[MODEL_FEATURES]
    y = df["cause"].map(config.CLASSES.index).to_numpy()
    folds = list(modeling.time_folds(order))
    print(f"stops: {len(df)} rows, {X.shape[1]} features, folds by {order_src}")

    runs = {}
    for power in WEIGHT_POWERS:
        oof = np.full((len(df), K), np.nan)
        iters, scores = [], []
        for name, tr, va in folds:
            b = modeling.train_booster(
                PARAMS, X[tr], y[tr], class_weights(y[tr], power),
                X[va], y[va], class_weights(y[va], power), seed=config.SEEDS[0],
            )
            oof[va] = b.predict(X[va], num_iteration=b.best_iteration)
            iters.append(b.best_iteration)
            scores.append(macro_f1(y[va], oof[va].argmax(1)))
        runs[power] = {"oof": oof, "iters": iters, "scores": scores}
        print(f"  weight power {power}: macro-F1 per fold {np.round(scores, 4)}, iters {iters}")

    power = max(runs, key=lambda p: np.mean(runs[p]["scores"]))
    run = runs[power]
    oof = run["oof"]

    # Honest check of the multipliers: tune on the first folds, score on the last one.
    (_, _, va_last) = folds[-1]
    early = np.zeros(len(df), bool)
    for _, _, va in folds[:-1]:
        early |= va
    w_early = tune_multipliers(oof[early], y[early])
    last_raw = macro_f1(y[va_last], oof[va_last].argmax(1))
    last_tuned = macro_f1(y[va_last], (oof[va_last] * w_early).argmax(1))
    covered = early | va_last
    multipliers = tune_multipliers(oof[covered], y[covered]) if last_tuned > last_raw else np.ones(K)
    print(f"  last fold macro-F1: raw {last_raw:.4f} -> with multipliers {last_tuned:.4f}")

    pred_last = (oof[va_last] * (w_early if last_tuned > last_raw else 1)).argmax(1)
    # Confidence as the demo shows it, on the last fold: how often low-confidence stops are wrong.
    adj = oof[va_last] * (w_early if last_tuned > last_raw else 1)
    conf_last = np.minimum((adj / adj.sum(1, keepdims=True)).max(1), 0.99)
    hit = pred_last == y[va_last]
    review = {}
    for thr in (0.4, 0.5, 0.6):
        low = conf_last < thr
        review[str(thr)] = {"share": float(low.mean()), "accuracy_below": float(hit[low].mean()) if low.any() else None,
                            "accuracy_above": float(hit[~low].mean())}
    print(f"  review thresholds: {review}")

    tr_last = folds[-1][1]
    base_last = rule_baseline(df[tr_last], df[va_last])
    per_class = f1_score(y[va_last], pred_last, labels=list(range(K)), average=None, zero_division=0)

    site_report = {}
    if "site" in df.columns:
        for name, tr, va in modeling.group_folds(df["site"]):
            b = modeling.train_booster(PARAMS, X[tr], y[tr], class_weights(y[tr], power),
                                       rounds=modeling.final_rounds(run["iters"]), seed=config.SEEDS[0])
            site_report[name] = macro_f1(y[va], (b.predict(X[va]) * multipliers).argmax(1))
        print(f"  unseen-site check: {site_report}")

    rounds = modeling.final_rounds(run["iters"])
    w_all = class_weights(y, power)
    boosters = [modeling.train_booster(PARAMS, X, y, w_all, rounds=rounds, seed=s) for s in config.SEEDS]
    modeling.save({
        "boosters": boosters, "multipliers": multipliers, "levels": levels, "spec": spec,
        "features": list(X.columns), "classes": config.CLASSES,
    }, "stops")

    report = {
        "rows": len(df), "features": list(X.columns), "validation_order": order_src,
        "class_weight_power": power, "rounds": rounds, "seeds": config.SEEDS,
        "macro_f1_per_fold": dict(zip([f[0] for f in folds], run["scores"])),
        "last_fold": {
            "macro_f1_raw": last_raw, "macro_f1_with_multipliers": last_tuned,
            "macro_f1_rule_baseline": macro_f1(y[va_last], base_last),
            "f1_per_class": dict(zip(config.CLASSES, per_class.round(4).tolist())),
            "confusion_matrix": {"labels": config.CLASSES,
                                 "matrix": confusion_matrix(y[va_last], pred_last, labels=list(range(K))).tolist()},
        },
        "review": {"threshold": config.REVIEW_CONF, "by_threshold": review},
        "multipliers": dict(zip(config.CLASSES, multipliers.round(3).tolist())),
        "unseen_site_macro_f1": site_report,
        "class_counts": df["cause"].value_counts().to_dict(),
    }
    modeling.write_report("stops", report)
    print(f"  per-class F1 (last fold): {report['last_fold']['f1_per_class']}")
    print(f"stops done in {time.time() - t0:.0f}s, {rounds} rounds x {len(config.SEEDS)} seeds")


if __name__ == "__main__":
    pd.set_option("display.width", 160)
    main()
