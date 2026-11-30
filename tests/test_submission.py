"""Brief, section 5.1: answer files contain every id once and only allowed cause codes."""
import numpy as np
import pandas as pd
import pytest

from src import config, data


def _read(name):
    path = config.SUBMISSION_DIR / f"{name}.csv"
    if not path.exists():
        pytest.skip(f"{path} missing: run make predict")
    return pd.read_csv(path)


def test_stops_file_covers_every_stop_with_known_cause():
    sub = _read("predictions_stops")
    test = data.load_stops("test")
    assert list(sub.columns) == ["stop_id", "cause"]
    assert sub["stop_id"].is_unique
    assert set(sub["stop_id"]) == set(test["stop_id"])
    assert set(sub["cause"]) <= set(config.CLASSES)


def test_trips_file_covers_every_trip_with_positive_minutes():
    sub = _read("predictions_trips")
    test = data.load_trips("test")
    assert list(sub.columns) == ["trip_id", "cycle_min_pred"]
    assert sub["trip_id"].is_unique
    assert set(sub["trip_id"]) == set(test["trip_id"])
    assert np.isfinite(sub["cycle_min_pred"]).all() and (sub["cycle_min_pred"] > 0).all()
