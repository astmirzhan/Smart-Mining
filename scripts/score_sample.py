"""Scores submission/ against the synthetic answers in data/sample/ (sanity check only)."""
from pathlib import Path

import pandas as pd
from sklearn.metrics import f1_score

ROOT = Path(__file__).resolve().parents[1]
s = pd.read_csv(ROOT / "submission/predictions_stops.csv").merge(pd.read_csv(ROOT / "data/sample/stops_test_answers.csv"), on="stop_id")
t = pd.read_csv(ROOT / "submission/predictions_trips.csv").merge(pd.read_csv(ROOT / "data/sample/trips_test_answers.csv"), on="trip_id")
print("sample test macro-F1:", round(f1_score(s["cause_y"], s["cause_x"], average="macro"), 4))
print("sample test MAE:", round((t["cycle_min_pred"] - t["cycle_min"]).abs().mean(), 3))
