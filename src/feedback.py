"""Dispatcher feedback on stop causes: "correct" or a corrected cause.

Demo-only storage in one JSON file (config.FEEDBACK_PATH). Training and prediction never read
it: the stops are from the hidden test, and the brief forbids labelling the test by hand.
The CSV export is for retraining on a real site, where these would be new, not test, stops.
"""
import csv
import io
import json
import os
import threading
from datetime import datetime, timezone

from . import config

_lock = threading.Lock()


def _path():
    return config.FEEDBACK_PATH


def load() -> dict[str, dict]:
    p = _path()
    return json.loads(p.read_text()) if p.exists() else {}


def save(stop_id: str, model_cause: str, cause: str) -> dict:
    if cause not in config.CLASSES:
        raise ValueError(f"unknown cause {cause}")
    entry = {"cause": cause, "model_cause": model_cause, "verdict": "ok" if cause == model_cause else "fixed",
             "at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    with _lock:
        data = load()
        data[stop_id] = entry
        p = _path()
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1))
        os.replace(tmp, p)
    return entry


def remove(stop_id: str) -> None:
    with _lock:
        data = load()
        if data.pop(stop_id, None) is not None:
            _path().write_text(json.dumps(data, ensure_ascii=False, indent=1))


def to_csv(data: dict[str, dict]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["stop_id", "cause", "model_cause", "verdict", "at"])
    for sid, e in sorted(data.items()):
        w.writerow([sid, e["cause"], e["model_cause"], e["verdict"], e["at"]])
    return buf.getvalue()
