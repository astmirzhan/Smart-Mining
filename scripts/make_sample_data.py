"""Synthetic stand-in data with the schema from the brief, for testing the pipeline
before the organisers' data is available. Writes to data/sample/.

Usage: python scripts/make_sample_data.py   then   DATA_DIR=data/sample make train predict
"""
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parents[1] / "data" / "sample"
rng = np.random.default_rng(0)

CAUSES = ["queue_load", "queue_unload", "excavator_move", "breakdown", "refuel",
          "shift_change", "weather", "blasting", "no_reason"]
P = [0.25, 0.18, 0.08, 0.03, 0.08, 0.08, 0.06, 0.02, 0.22]
START = pd.Timestamp("2026-09-01")


def stops(n, day0, days, trucks):
    cause = rng.choice(CAUSES, n, p=P)
    t = START + pd.to_timedelta(day0 * 1440 + rng.uniform(0, days * 1440, n), unit="min")
    rows = []
    for c, ts in zip(cause, t):
        loc, eng, q, dur, spd, blast = "road", 1, 0, rng.gamma(2, 3), rng.uniform(5, 25), 0
        weather = rng.choice(["clear", "rain", "fog", "dust"], p=[0.75, 0.1, 0.07, 0.08])
        if c == "queue_load":
            loc, q, dur, spd = "excavator", rng.integers(1, 6), rng.gamma(3, 2.5), rng.uniform(0, 10)
        elif c == "queue_unload":
            loc, q, dur = rng.choice(["crusher", "dump"], p=[0.6, 0.4]), rng.integers(1, 5), rng.gamma(2.5, 2.5)
        elif c == "excavator_move":
            loc, q, dur = "excavator", rng.integers(0, 2), rng.gamma(4, 4)
        elif c == "breakdown":
            loc = rng.choice(["road", "excavator", "dump"], p=[0.7, 0.2, 0.1])
            eng, dur, spd = rng.choice([0, 1], p=[0.7, 0.3]), rng.gamma(3, 20), rng.uniform(15, 40)
        elif c == "refuel":
            loc, q, dur = "fuel_station", rng.integers(0, 3), rng.normal(15, 4)
        elif c == "shift_change":
            loc, eng, dur = rng.choice(["parking", "road"], p=[0.8, 0.2]), 0, rng.normal(25, 6)
            ts = ts.normalize() + pd.Timedelta(hours=rng.choice([8, 20])) + pd.Timedelta(minutes=rng.normal(-5, 10))
        elif c == "weather":
            weather = rng.choice(["rain", "fog", "dust"])
            dur, eng = rng.gamma(3, 8), rng.choice([0, 1])
        elif c == "blasting":
            loc, blast, eng, dur = rng.choice(["road", "parking", "excavator"]), 1, 0, rng.normal(30, 8)
            ts = ts.normalize() + pd.Timedelta(hours=13) + pd.Timedelta(minutes=rng.normal(0, 15))
        elif c == "no_reason":
            loc = rng.choice(["road", "parking", "dump", "excavator"], p=[0.5, 0.2, 0.15, 0.15])
            dur, eng = rng.gamma(2, 4), rng.choice([0, 1], p=[0.4, 0.6])
        if c != "blasting":
            blast = int(rng.random() < 0.03)
        hour = ts.hour
        rows.append({
            "truck_id": rng.choice(trucks), "start_time": ts.strftime("%Y-%m-%d %H:%M:%S"),
            "duration_min": round(max(dur, 0.5), 1), "location_type": loc, "engine_on": int(eng),
            "queue_ahead": int(q), "speed_before_kmh": round(spd, 1), "weather": weather,
            "shift": "day" if 8 <= hour < 20 else "night", "blasting_nearby": blast, "cause": c,
        })
    df = pd.DataFrame(rows).sort_values("start_time").reset_index(drop=True)
    return df


def trips(n, trucks, models_of):
    model = np.array([models_of[t] for t in rng.choice(trucks, n)])
    nominal = np.where(model == "CAT-793", 220, np.where(model == "BelAZ-75131", 130, 90))
    payload = nominal * rng.uniform(0.75, 1.05, n)
    dist = rng.uniform(1.0, 8.0, n)
    grade = rng.uniform(-2, 10, n)
    surface = rng.choice(["gravel", "dirt", "asphalt"], n, p=[0.5, 0.35, 0.15])
    weather = rng.choice(["clear", "rain", "fog", "dust"], n, p=[0.75, 0.1, 0.07, 0.08])
    ql, qu = rng.poisson(1.5, n), rng.poisson(1.0, n)
    hour = rng.integers(0, 12, n)
    speed = 35 - 1.2 * grade * (payload / nominal) - np.where(surface == "dirt", 6, np.where(surface == "asphalt", -4, 0))
    speed = speed - np.where((weather == "rain") & (surface == "dirt"), 8, np.where(weather != "clear", 3, 0))
    travel = dist / np.clip(speed, 8, None) * 60 * 1.8
    cycle = 4 + travel + 3.5 * ql + 2.5 * qu + np.where((hour == 0) | (hour == 11), 6, 0)
    cycle = cycle + rng.gamma(1.5, 1.5, n) + np.where(rng.random(n) < 0.02, rng.uniform(10, 40, n), 0)
    return pd.DataFrame({
        "truck_id": rng.choice(trucks, n), "truck_model": model, "payload_t": payload.round(1),
        "distance_km": dist.round(2), "avg_grade_pct": grade.round(1), "road_surface": surface,
        "weather": weather, "queue_load": ql, "queue_unload": qu, "shift_hour": hour,
        "cycle_min": cycle.round(2),
    })


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    site_a = [f"TR{i:03d}" for i in range(40)]
    site_b = [f"TR{i:03d}" for i in range(100, 110)]
    models_of = {t: rng.choice(["CAT-793", "BelAZ-75131", "Komatsu-HD785"]) for t in site_a + site_b}

    tr = stops(15000, 0, 60, site_a)
    te = pd.concat([stops(2400, 60, 12, site_a), stops(600, 60, 12, site_b)]).sort_values("start_time")
    tr.insert(0, "stop_id", [f"S{i:06d}" for i in range(len(tr))])
    te.insert(0, "stop_id", [f"S{i:06d}" for i in range(len(tr), len(tr) + len(te))])
    tr.to_csv(OUT / "stops_train.csv", index=False)
    te.drop(columns="cause").to_csv(OUT / "stops_test.csv", index=False)
    te[["stop_id", "cause"]].to_csv(OUT / "stops_test_answers.csv", index=False)

    ttr = trips(30000, site_a, models_of)
    tte = pd.concat([trips(4800, site_a, models_of), trips(1200, site_b, models_of)])
    ttr.insert(0, "trip_id", [f"T{i:06d}" for i in range(len(ttr))])
    tte.insert(0, "trip_id", [f"T{i:06d}" for i in range(len(ttr), len(ttr) + len(tte))])
    ttr.to_csv(OUT / "trips_train.csv", index=False)
    tte.drop(columns="cycle_min").to_csv(OUT / "trips_test.csv", index=False)
    tte[["trip_id", "cycle_min"]].to_csv(OUT / "trips_test_answers.csv", index=False)
    print("sample data written to", OUT)


if __name__ == "__main__":
    main()
