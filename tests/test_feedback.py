"""Dispatcher confirms or corrects a cause; the manager sees progress; labels export to CSV.
Brief, section 6: the hidden test must not be labelled by hand, so the training and
prediction code must never read these labels."""
from pathlib import Path

import pytest

from src import config


@pytest.fixture
def store(tmp_path, monkeypatch):
    path = tmp_path / "labels.json"
    monkeypatch.setattr(config, "FEEDBACK_PATH", path)
    return path


def test_confirm_and_correct_are_saved(client, shift, store):
    rows = client.get("/api/stops", params={"shift": shift}).json()
    a, b = rows[0], rows[1]
    other = next(c for c in config.CLASSES if c != b["cause"])
    assert client.post("/api/feedback", json={"id": a["id"], "cause": a["cause"]}).json()["verdict"] == "ok"
    assert client.post("/api/feedback", json={"id": b["id"], "cause": other}).json()["verdict"] == "fixed"
    got = client.get("/api/feedback", params={"shift": shift}).json()
    assert got[a["id"]]["cause"] == a["cause"] and got[b["id"]]["model_cause"] == b["cause"]
    csv = client.get("/api/feedback.csv").text.splitlines()
    assert csv[0] == "stop_id,cause,model_cause,verdict,at" and len(csv) == 3
    client.delete(f"/api/feedback/{a['id']}")
    assert a["id"] not in client.get("/api/feedback").json()


def test_feedback_rejects_unknown_cause_and_stop(client, shift, store):
    sid = client.get("/api/stops", params={"shift": shift}).json()[0]["id"]
    assert client.post("/api/feedback", json={"id": sid, "cause": "aliens"}).status_code == 400
    assert client.post("/api/feedback", json={"id": "NOPE", "cause": "weather"}).status_code == 404


def test_review_progress_counts_checked_low_confidence_stops(client, shift, store):
    low = [r for r in client.get("/api/stops", params={"shift": shift}).json() if r["conf"] < config.REVIEW_CONF]
    if not low:
        pytest.skip("no low-confidence stops in this shift")
    other = next(c for c in config.CLASSES if c != low[0]["cause"])
    client.post("/api/feedback", json={"id": low[0]["id"], "cause": other})
    rv = client.get("/api/insights", params={"shift": shift}).json()["review"]
    assert rv["done"] == 1 and rv["fixed"] == 1 and low[0]["id"] not in rv["ids"]


def test_training_and_prediction_never_read_feedback():
    src = Path(config.ROOT / "src")
    for name in ["train_stops.py", "train_trips.py", "predict.py", "features.py", "data.py", "modeling.py"]:
        text = (src / name).read_text()
        assert "feedback" not in text.lower() and "FEEDBACK" not in text, name


def test_shift_comparison_covers_every_shift(client, shift):
    meta = client.get("/api/meta").json()
    cmp = client.get("/api/insights", params={"shift": shift}).json()["compare"]
    assert {r["shift"] for r in cmp["shifts"]} == set(meta["shifts"])
    cur = next(r for r in cmp["shifts"] if r["shift"] == shift)
    assert abs(cur["idle_hours"] / cmp["avg_idle_hours"] - 1 - cmp["delta"]) < 1e-9
    assert cmp["text"]["ru"] and cmp["text"]["kz"]
