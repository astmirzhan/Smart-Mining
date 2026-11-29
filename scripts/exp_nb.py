"""Naive Bayes with per-feature class-conditional histograms vs LightGBM, on the time folds."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src import config, data, features, modeling
from src.train_stops import PARAMS, class_weights, macro_f1, K, tune_multipliers

df = data.load_stops("train")
order, _ = data.order_key(df, "stop_id")
raw = features.stop_features(df, features.fit_stop_spec(df))
y = df["cause"].map(config.CLASSES.index).to_numpy()
folds = list(modeling.time_folds(order))

def disc(d):
    out = pd.DataFrame(index=d.index)
    out["loc"] = d["location_type"].astype(str)
    out["wea"] = d["weather"].astype(str)
    out["eng"] = d["engine_on"].astype(int)
    out["bla"] = d["blasting_nearby"].astype(int)
    out["q"] = d["queue_ahead"].clip(upper=7).astype(int)
    out["dur"] = np.digitize(np.log1p(d["duration_min"]), np.linspace(0, 5.5, 34))
    out["spd"] = np.digitize(d["speed_before"], np.linspace(0, 35, 22))
    out["bnd"] = np.digitize(raw.loc[d.index, "abs_min_to_shift_boundary"], [2, 5, 10, 15, 20, 25, 30, 40, 50, 60, 90, 120, 180, 240, 300])
    out["shf"] = d["shift"].astype(str)
    return out

def nb_fit(D, yy, alpha=1.0):
    prior = np.bincount(yy, minlength=K) + 1.0
    tables = {}
    for c in D.columns:
        vals = sorted(D[c].unique())
        t = pd.crosstab(D[c], yy).reindex(index=vals, columns=range(K), fill_value=0) + alpha
        tables[c] = np.log(t / t.sum(0))
    return np.log(prior / prior.sum()), tables

def nb_logp(model, D, cols):
    lp, tables = model
    out = np.tile(lp, (len(D), 1))
    for c in cols:
        t = tables[c]
        v = t.reindex(D[c].values).fillna(np.log(1e-3)).to_numpy()
        out += v
    return out

def softmax(z):
    z = z - z.max(1, keepdims=True); e = np.exp(z); return e / e.sum(1, keepdims=True)

D = disc(df)
for cols in [list(D.columns), [c for c in D.columns if c != "shf"]]:
    sc, sc_t = [], []
    for _, tr, va in folds:
        m = nb_fit(D[tr], y[tr])
        P = softmax(nb_logp(m, D[va], cols))
        sc.append(macro_f1(y[va], P.argmax(1)))
        # macro-F1 likes balanced priors: divide by prior
        Pb = P / (np.bincount(y[tr], minlength=K) / tr.sum()) ** 0.5
        sc_t.append(macro_f1(y[va], Pb.argmax(1)))
    print("NB", cols, np.round(sc, 4), np.mean(sc).round(4), "| prior^-0.5", np.round(sc_t, 4), np.mean(sc_t).round(4))
