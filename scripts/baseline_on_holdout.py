"""Organisers' baseline (LogReg / Ridge from data/baseline/run.py) scored on our time folds."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import f1_score, mean_absolute_error
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src import config, data, modeling  # noqa: E402

out = {}
for name, id_col, y, model in [("stops", "stop_id", "cause", LogisticRegression(max_iter=1000)),
                               ("trips", "trip_id", "cycle_min", Ridge())]:
    raw = pd.read_csv(config.DATA_DIR / f"{name}_train.csv")
    order = pd.to_datetime(raw["start_time"]) if "start_time" in raw else data.id_order(raw[id_col])
    folds = list(modeling.time_folds(pd.Series(order)))

    def feats(d):
        d = d.drop(columns=[id_col, "truck_id", y], errors="ignore").copy()
        if "start_time" in d:
            d["hour"] = pd.to_datetime(d.pop("start_time")).dt.hour
        return d

    x = feats(raw)
    cat = x.select_dtypes(include="object").columns.tolist()
    num = x.columns.difference(cat).tolist()
    pre = ColumnTransformer([("cat", OneHotEncoder(handle_unknown="ignore"), cat), ("num", StandardScaler(), num)])
    scores = []
    for _, tr, va in folds:
        pred = make_pipeline(pre, model).fit(x[tr], raw[y][tr]).predict(x[va])
        scores.append(f1_score(raw[y][va], pred, average="macro") if name == "stops"
                      else mean_absolute_error(raw[y][va], pred))
    out["macro_f1_per_fold" if name == "stops" else "mae_per_fold"] = [round(float(v), 4) for v in scores]
print(out)
modeling.write_report("organisers_baseline", out)
