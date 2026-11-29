"""Model inference and feature contributions, shared by predict, explain and the demo."""
import numpy as np
import pandas as pd

from . import features, train_trips, trip_linear


def stop_matrix(art, df: pd.DataFrame) -> pd.DataFrame:
    raw = features.stop_features(df, art["spec"])
    return features.finalize(raw, art["levels"])[art["features"]]


def trip_matrix(art, df: pd.DataFrame) -> pd.DataFrame:
    return trip_linear.design(df, art["spec"])[art["features"]]


def stop_proba(art, X: pd.DataFrame) -> np.ndarray:
    """Averaged class probabilities, before the macro-F1 multipliers."""
    return np.mean([b.predict(X) for b in art["boosters"]], axis=0)


def stop_predict(art, X: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    """Returns (class index, calibrated-looking confidence) per row."""
    p = stop_proba(art, X)
    adj = p * art["multipliers"]
    idx = adj.argmax(1)
    conf = (adj / adj.sum(1, keepdims=True))[np.arange(len(idx)), idx]
    return idx, np.minimum(conf, 0.99)


def stop_contrib(art, X: pd.DataFrame) -> np.ndarray:
    """SHAP-style contributions, shape (rows, classes, features + 1); last slot is the bias."""
    k = len(art["classes"])
    c = np.mean([b.predict(X, pred_contrib=True) for b in art["boosters"]], axis=0)
    return c.reshape(len(X), k, -1)


def trip_predict(art, df: pd.DataFrame, X: pd.DataFrame) -> np.ndarray:
    return train_trips.to_minutes(trip_linear.predict(art["model"], X))


def trip_contrib(art, df: pd.DataFrame, X: pd.DataFrame) -> np.ndarray:
    """Per-feature minutes relative to an average train trip, shape (rows, features + 1).

    The last slot is the prediction for the average trip, so each row sums to the
    predicted minutes (before clipping).
    """
    coef = art["model"].coef_
    mean = np.array([art["mean"][c] for c in art["features"]])
    contrib = (X.to_numpy(float) - mean) * coef
    base = np.full((len(X), 1), art["model"].intercept_ + float(mean @ coef))
    return np.hstack([contrib, base])
