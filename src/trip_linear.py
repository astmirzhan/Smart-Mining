"""Linear median regression for cycle time.

The synthetic cycle time is close to linear in distance, grade, payload, queues and
weather/surface effects, with right-skewed noise. A linear model fitted on the median
(L1 loss) matches that structure, extrapolates sensibly to the changed site, and gives
exact per-factor minutes for the explanations.
"""
import numpy as np
import pandas as pd
from sklearn.linear_model import QuantileRegressor


def fit_spec(train: pd.DataFrame) -> dict:
    return {
        "nominal": train.groupby(train["truck_model"].astype(str))["payload_t"].quantile(0.95).to_dict(),
        "models": sorted(train["truck_model"].astype(str).unique()),
        "weathers": [w for w in sorted(train["weather"].astype(str).unique()) if w != "clear"],
    }


def design(d: pd.DataFrame, spec: dict) -> pd.DataFrame:
    dist = d["distance_km"].astype(float)
    grade = d["grade_pct"].astype(float)
    pay = d["payload_t"].astype(float)
    model = d["truck_model"].astype(str)
    weather = d["weather"].astype(str)
    rough = (d["road_surface"].astype(str) != "compacted_gravel").astype(float)
    nominal = model.map(spec["nominal"]).astype(float)
    load = (pay / nominal).fillna(1.0)

    o = pd.DataFrame(index=d.index)
    o["distance_km"] = dist
    o["grade_pct"] = grade
    o["distance_x_grade"] = dist * grade
    o["payload_t"] = pay
    o["payload_x_grade"] = pay * grade
    o["payload_x_distance"] = pay * dist
    o["payload_x_distance_x_grade"] = pay * dist * grade
    o["load_ratio"] = load
    o["load_x_grade"] = load * grade
    o["load_x_distance"] = load * dist
    o["load_x_distance_x_grade"] = load * dist * grade
    o["queue_load"] = d["queue_load"].astype(float)
    o["queue_unload"] = d["queue_unload"].astype(float)
    o["queue_load_sq"] = o["queue_load"] ** 2
    o["queue_unload_sq"] = o["queue_unload"] ** 2
    o["rough"] = rough
    o["rough_x_distance"] = rough * dist
    for w in spec["weathers"]:
        flag = (weather == w).astype(float)
        o[f"weather_{w}"] = flag
        o[f"weather_{w}_x_distance"] = flag * dist
        o[f"weather_{w}_x_rough"] = flag * rough
    for m in spec["models"][1:]:
        o[f"model_{m}"] = (model == m).astype(float)
    if "shift_hour" in d.columns:
        h = d["shift_hour"].astype(float)
        o["shift_hour"] = h
        o["shift_edge"] = np.minimum(h, 11 - h)
    return o


def fit(X: pd.DataFrame, y: np.ndarray) -> QuantileRegressor:
    return QuantileRegressor(quantile=0.5, alpha=0.0, solver="highs").fit(X, y)


def predict(model: QuantileRegressor, X: pd.DataFrame) -> np.ndarray:
    # Plain dot product: avoids spurious matmul warnings from Accelerate BLAS on Apple silicon.
    return X.to_numpy(float).dot(model.coef_) + model.intercept_


GROUPS = {
    "distance_km": "distance", "payload_x_distance": "payload", "load_x_distance": "payload",
    "grade_pct": "grade", "distance_x_grade": "grade", "payload_x_grade": "grade",
    "payload_x_distance_x_grade": "grade", "load_x_grade": "grade", "load_x_distance_x_grade": "grade",
    "payload_t": "payload", "load_ratio": "payload",
    "queue_load": "queue_load", "queue_load_sq": "queue_load",
    "queue_unload": "queue_unload", "queue_unload_sq": "queue_unload",
    "rough": "surface", "rough_x_distance": "surface",
    "shift_hour": "shift_hour", "shift_edge": "shift_hour",
}


def group_of(name: str) -> str | None:
    if name in GROUPS:
        return GROUPS[name]
    if name.startswith("weather_"):
        return "weather"
    if name.startswith("model_"):
        return "truck_model"
    return None
