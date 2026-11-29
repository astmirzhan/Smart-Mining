import sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from sklearn.linear_model import QuantileRegressor
from src import data, features, modeling
from src.train_trips import PARAMS, mae

df = data.load_trips("train")
order, _ = data.order_key(df, "trip_id")
folds = list(modeling.time_folds(order))
y = df["cycle_min"].to_numpy()
spec = features.fit_trip_spec(df); raw = features.trip_features(df, spec); lv = features.fit_levels(raw); X = features.finalize(raw, lv)

def lin(d):
    o = pd.DataFrame(index=d.index)
    o["dist"] = d.distance_km; o["grade"] = d.grade_pct; o["dg"] = d.distance_km * d.grade_pct
    o["pay"] = d.payload_t; o["pg"] = d.payload_t * d.grade_pct; o["pd"] = d.payload_t * d.distance_km
    o["pdg"] = d.payload_t * d.distance_km * d.grade_pct
    o["ql"] = d.queue_load; o["qu"] = d.queue_unload
    o["rough"] = (d.road_surface == "rough_gravel").astype(int); o["rough_d"] = o.rough * d.distance_km
    for w in ["rain", "dust", "fog"]:
        o[w] = (d.weather == w).astype(int); o[w + "_d"] = o[w] * d.distance_km
    o["rain_rough"] = o["rain"] * o["rough"]
    for m in sorted(d.truck_model.unique())[1:]:
        o[m] = (d.truck_model == m).astype(int)
    o["sh"] = d.shift_hour; o["edge"] = np.minimum(d.shift_hour, 11 - d.shift_hour)
    return o

L = lin(df)
def cv(fn, tag):
    sc = [mae(y[va], fn(tr, va)) for _, tr, va in folds]
    print(f"{tag:35s}", np.round(sc, 3), round(np.mean(sc), 4))
    return sc

cv(lambda tr, va: modeling.train_booster(PARAMS, X[tr], y[tr], None, X[va], y[va], None, seed=42).predict(X[va]), "lgbm l1")
reg = {"learning_rate": 0.02, "num_leaves": 7, "min_data_in_leaf": 100}
cv(lambda tr, va: modeling.train_booster({**PARAMS, **reg}, X[tr], y[tr], None, X[va], y[va], None, seed=42).predict(X[va]), "lgbm l1 regularized")
cv(lambda tr, va: modeling.train_booster({**PARAMS, **reg, "linear_tree": True}, X[tr], y[tr], None, X[va], y[va], None, seed=42).predict(X[va]), "lgbm l1 linear_tree")
def qr(tr, va):
    m = QuantileRegressor(quantile=0.5, alpha=0, solver="highs").fit(L[tr], y[tr]); return m.predict(L[va])
cv(qr, "linear median regression")
def qr_log(tr, va):
    m = QuantileRegressor(quantile=0.5, alpha=0, solver="highs").fit(L[tr], np.log(y[tr])); return np.exp(m.predict(L[va]))
cv(qr_log, "log-linear median regression")

nom = df.groupby("truck_model").payload_t.quantile(0.95)
def lin2(d):
    o = lin(d); lr = d.payload_t / d.truck_model.map(nom)
    o["lr"] = lr; o["lr_dg"] = lr * d.distance_km * d.grade_pct; o["lr_g"] = lr * d.grade_pct; o["lr_d"] = lr * d.distance_km
    o["qlq"] = d.queue_load ** 2; o["quq"] = d.queue_unload ** 2
    return o
L2 = lin2(df)
def qr2(tr, va):
    m = QuantileRegressor(quantile=0.5, alpha=0, solver="highs").fit(L2[tr], y[tr]); return m.predict(L2[va])
a = cv(qr2, "linear median + load ratio, squares")
def blend(tr, va, w=0.5):
    p1 = QuantileRegressor(quantile=0.5, alpha=0, solver="highs").fit(L[tr], y[tr]).predict(L[va])
    p2 = modeling.train_booster({**PARAMS, **reg, "linear_tree": True}, X[tr], y[tr], None, X[va], y[va], None, seed=42).predict(X[va])
    return w * p1 + (1 - w) * p2
cv(blend, "blend 0.5 linear median + linear_tree")
cv(lambda tr, va: blend(tr, va, 0.7), "blend 0.7")
