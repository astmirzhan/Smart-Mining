import sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src import config, data, features, modeling
from src.train_stops import PARAMS, class_weights, macro_f1, K
sys.argv = ["x"]; exec(open("scripts/experiments/exp_nb.py").read().split("D = disc(df)")[0])  # reuse NB helpers
D = disc(df)
spec = features.fit_stop_spec(df); lv = features.fit_levels(raw); X = features.finalize(raw, lv)
core = ["duration_min", "engine_on", "queue_ahead", "speed_before", "blasting_nearby", "location_type", "weather",
        "abs_min_to_shift_boundary", "minute_of_day"]
reg = {"learning_rate": 0.02, "num_leaves": 7, "min_data_in_leaf": 60, "lambda_l2": 5.0}
res = {}
for power in [0.0, 0.25, 0.5, 0.75, 1.0]:
    sc, scb = [], []
    for _, tr, va in folds:
        b = modeling.train_booster({**PARAMS, **reg}, X.loc[tr, core], y[tr], class_weights(y[tr], power),
                                   X.loc[va, core], y[va], class_weights(y[va], power), seed=42)
        P = b.predict(X.loc[va, core], num_iteration=b.best_iteration)
        m = nb_fit(D[tr], y[tr]); Q = softmax(nb_logp(m, D[va], list(D.columns)))
        Q = Q / (np.bincount(y[tr], minlength=K) / tr.sum()) ** power
        Q = Q / Q.sum(1, keepdims=True)
        sc.append(macro_f1(y[va], P.argmax(1)))
        scb.append(macro_f1(y[va], (0.7 * P + 0.3 * Q).argmax(1)))
    print(f"power {power}: lgbm {np.round(sc,4)} {np.mean(sc):.4f} | blend NB {np.round(scb,4)} {np.mean(scb):.4f}")
