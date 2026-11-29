"""Shared LightGBM helpers: deterministic params, time folds, save/load."""
import json

import joblib
import lightgbm as lgb
import numpy as np
import pandas as pd

from . import config

BASE_PARAMS = {
    "learning_rate": 0.04,
    "num_leaves": 31,
    "min_data_in_leaf": 20,
    "feature_fraction": 0.8,
    "bagging_fraction": 0.8,
    "bagging_freq": 1,
    "lambda_l2": 1.0,
    "max_cat_to_onehot": 8,
    "cat_smooth": 10,
    "deterministic": True,
    "force_row_wise": True,
    "num_threads": config.NUM_THREADS,
    "verbosity": -1,
}
MAX_ROUNDS = 4000
EARLY_STOP = 150


def time_folds(order: pd.Series):
    """Yields (name, train_mask, val_mask) for expanding-window folds by time."""
    rank = order.rank(method="first").to_numpy() / len(order)
    for lo, hi in config.VAL_WINDOWS:
        yield f"{lo:.2f}-{hi:.2f}", rank <= lo, (rank > lo) & (rank <= hi)


def group_folds(groups: pd.Series):
    """Leave-one-group-out folds, used to imitate an unseen pit site."""
    for g in sorted(groups.dropna().unique()):
        val = (groups == g).to_numpy()
        if 0.05 < val.mean() < 0.6:
            yield f"site={g}", ~val, val


def train_booster(params, X_tr, y_tr, w_tr=None, X_va=None, y_va=None, w_va=None, rounds=None, seed=0):
    p = {**BASE_PARAMS, **params, "seed": seed}
    dtr = lgb.Dataset(X_tr, y_tr, weight=w_tr, free_raw_data=False)
    if X_va is None:
        return lgb.train(p, dtr, num_boost_round=rounds)
    dva = lgb.Dataset(X_va, y_va, weight=w_va, reference=dtr, free_raw_data=False)
    return lgb.train(
        p, dtr, num_boost_round=MAX_ROUNDS, valid_sets=[dva],
        callbacks=[lgb.early_stopping(EARLY_STOP, verbose=False)],
    )


def final_rounds(best_iters: list[int]) -> int:
    """Full train set is ~25% larger than the last fold's train part."""
    return max(50, int(np.mean(best_iters) * 1.15))


def save(obj, name: str):
    config.MODELS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(obj, config.MODELS_DIR / f"{name}.joblib")


def load(name: str):
    path = config.MODELS_DIR / f"{name}.joblib"
    if not path.exists():
        raise FileNotFoundError(f"{path} not found. Run `make train` first.")
    return joblib.load(path)


def write_report(name: str, report: dict):
    config.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    path = config.REPORTS_DIR / "metrics.json"
    data = json.loads(path.read_text()) if path.exists() else {}
    data[name] = report
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=float))
