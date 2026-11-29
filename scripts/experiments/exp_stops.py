"""Quick experiments for task A on the time folds (not part of the pipeline)."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src import config, data, features, modeling
from src.train_stops import PARAMS, class_weights, macro_f1, K

df = data.load_stops("train")
order, _ = data.order_key(df, "stop_id")
spec = features.fit_stop_spec(df)
raw = features.stop_features(df, spec)
levels = features.fit_levels(raw)
X = features.finalize(raw, levels)
y = df["cause"].map(config.CLASSES.index).to_numpy()
folds = list(modeling.time_folds(order))

truck = ["since_prev_stop", "prev_duration", "prev_location", "since_fuel_stop", "truck_stops_6h"]
conc = ["conc_all", "starts_10min", "conc_same_location", "conc_engine_off"]

def run(cols, params=None, power=0.5, tag=""):
    sc = []
    for _, tr, va in folds:
        b = modeling.train_booster({**PARAMS, **(params or {})}, X.loc[tr, cols], y[tr], class_weights(y[tr], power),
                                   X.loc[va, cols], y[va], class_weights(y[va], power), seed=42)
        sc.append(macro_f1(y[va], b.predict(X.loc[va, cols], num_iteration=b.best_iteration).argmax(1)))
    print(f"{tag:40s} {np.round(sc,4)} mean {np.mean(sc):.4f}")

allc = list(X.columns)
base = [c for c in allc if c not in truck + conc]
run(allc, tag="all")
run([c for c in allc if c not in truck], tag="no truck history")
run([c for c in allc if c not in conc], tag="no concurrency")
run(base, tag="no truck, no conc")
reg = {"learning_rate": 0.02, "num_leaves": 7, "min_data_in_leaf": 60, "lambda_l2": 5.0}
run(base, reg, tag="no truck/conc, regularized")
run(allc, reg, tag="all, regularized")
core = ["duration_min", "engine_on", "queue_ahead", "speed_before", "blasting_nearby", "location_type", "weather",
        "abs_min_to_shift_boundary", "minute_of_day"]
run(core, reg, tag="core raw only, regularized")
run(core + ["shift"], reg, tag="core + shift, regularized")
