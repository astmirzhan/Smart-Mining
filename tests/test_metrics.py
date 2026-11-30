"""Brief, section 5.3: better than the organisers' baseline on both metrics, and the
trip interval covers about the share of trips it promises on held-out data."""
import json

import numpy as np
import pytest

from src import config


@pytest.fixture(scope="module")
def metrics():
    path = config.REPORTS_DIR / "metrics.json"
    if not path.exists():
        pytest.skip("no metrics: run make train")
    return json.loads(path.read_text())


def test_beats_baseline_on_every_fold(metrics):
    base = metrics.get("organisers_baseline")
    if not base or config.DATA_DIR != config.ROOT / "data":
        pytest.skip("baseline scores are for the hackathon data only")
    f1 = list(metrics["stops"]["macro_f1_per_fold"].values())
    mae = list(metrics["trips"]["mae_per_fold"]["linear_median"].values())
    assert np.all(np.array(f1) > np.array(base["macro_f1_per_fold"]))
    assert np.all(np.array(mae) < np.array(base["mae_per_fold"]))


def test_trip_interval_coverage_holds_on_last_fold(metrics):
    iv = metrics["trips"]["interval"]
    assert abs(iv["coverage_last_fold"] - iv["target"]) < 0.05
