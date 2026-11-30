"""Brief, sections 2-3: the dispatcher sees a cause or forecast with an explanation;
the manager gets a shift summary of losses (time and fuel) and what to change."""


def test_stops_have_cause_confidence_and_reasons(client, shift):
    rows = client.get("/api/stops", params={"shift": shift}).json()
    assert rows
    r = rows[0]
    assert 0 < r["conf"] <= 1
    assert r["why"]["ru"] and r["why"]["kz"]


def test_forecast_has_interval_around_the_minutes(client):
    meta = client.get("/api/meta").json()
    trip = {"model": meta["trip_options"]["models"][0], "pay": 180, "dist": 4.2, "grade": 8,
            "surf": meta["trip_options"]["surfaces"][0], "weather": "clear", "ql": 2, "qu": 1, "sh": 3}
    f = client.post("/api/forecast", json=trip).json()
    assert f["lo"] < f["minutes"] < f["hi"]
    assert f["coverage"] > 0.5


def test_summary_counts_fuel_burnt_while_idle(client, shift):
    ins = client.get("/api/insights", params={"shift": shift, "rate": 30}).json()
    fuel = ins["fuel"]
    assert 0 < fuel["engine_hours"] <= ins["idle_hours"]
    assert abs(fuel["liters"] - fuel["engine_hours"] * 30) < 1e-6


def test_summary_shows_excavator_queue_by_shift_hour(client, shift):
    ins = client.get("/api/insights", params={"shift": shift}).json()
    hours = ins["by_hour"]
    assert [h["h"] for h in hours] == list(range(12))
    assert ins["peak_hour"] == max(hours, key=lambda h: h["queue_load"])["h"]


def test_summary_flags_low_confidence_stops_for_review(client, shift):
    rows = client.get("/api/stops", params={"shift": shift}).json()
    ins = client.get("/api/insights", params={"shift": shift}).json()
    thr = ins["review"]["threshold"]
    assert ins["review"]["count"] == sum(r["conf"] < thr for r in rows)


def test_report_downloads_in_kazakh(client, shift):
    r = client.get("/api/report", params={"shift": shift, "lang": "kz"})
    assert r.status_code == 200
    assert 'lang="kk"' in r.text and "Ауысым есебі" in r.text
    assert client.get("/api/report", params={"shift": shift, "lang": "en"}).status_code == 400
