"""Writes submission/predictions_stops.csv and submission/predictions_trips.csv."""
import numpy as np
import pandas as pd

from . import config, data, inference, modeling


def check(pred: pd.DataFrame, source: pd.DataFrame, id_col: str, name: str):
    assert pred[id_col].is_unique, f"{name}: duplicate {id_col}"
    assert set(pred[id_col]) == set(source[id_col]), f"{name}: ids differ from test"
    assert not pred.isna().any().any(), f"{name}: NaN in predictions"


def main():
    config.SUBMISSION_DIR.mkdir(parents=True, exist_ok=True)

    art = modeling.load("stops")
    stops = data.load_stops("test")
    idx, _ = inference.stop_predict(art, inference.stop_matrix(art, stops))
    out = pd.DataFrame({"stop_id": stops["stop_id"], "cause": np.array(config.CLASSES)[idx]})
    check(out, stops, "stop_id", "stops")
    assert out["cause"].isin(config.CLASSES).all()
    out.to_csv(config.SUBMISSION_DIR / "predictions_stops.csv", index=False)
    print("predictions_stops.csv:", len(out), "rows")
    print(out["cause"].value_counts(normalize=True).round(3).to_string())

    art = modeling.load("trips")
    trips = data.load_trips("test")
    pred = inference.trip_predict(art, trips, inference.trip_matrix(art, trips))
    out = pd.DataFrame({"trip_id": trips["trip_id"], "cycle_min_pred": np.round(pred, 3)})
    check(out, trips, "trip_id", "trips")
    out.to_csv(config.SUBMISSION_DIR / "predictions_trips.csv", index=False)
    print("predictions_trips.csv:", len(out), "rows, mean", round(float(pred.mean()), 2), "min")


if __name__ == "__main__":
    main()
