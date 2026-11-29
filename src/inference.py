"""Model inference and feature contributions, shared by predict, explain and the demo."""
import numpy as np
import pandas as pd

from . import features, train_trips


def stop_matrix(art, df: pd.DataFrame) -> pd.DataFrame:
    raw = features.stop_features(df, art["spec"])
    return features.finalize(raw, art["levels"])[art["features"]]


def trip_matrix(art, df: pd.DataFrame) -> pd.DataFrame:
    raw = features.trip_features(df, art["spec"])
    return features.finalize(raw, art["levels"])[art["features"]]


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
    dist = train_trips._dist(df)
    pred = np.mean([b.predict(X) for b in art["boosters"]], axis=0)
    return train_trips.to_minutes(pred, dist, art["mode"])


def trip_contrib(art, df: pd.DataFrame, X: pd.DataFrame) -> np.ndarray:
    """Contributions in minutes, shape (rows, features + 1); last slot is the base value.

    In per_km mode the model predicts pace, so every contribution is scaled by distance;
    the sum still equals the predicted minutes (before clipping at zero).
    """
    c = np.mean([b.predict(X, pred_contrib=True) for b in art["boosters"]], axis=0)
    if art["mode"] == "per_km":
        c = c * train_trips._dist(df)[:, None]
    return c
