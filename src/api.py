"""FastAPI backend for the dispatcher demo.

Serves model outputs as JSON and the built React app (frontend/dist).
Run: make demo   ->  http://localhost:8501
"""
from functools import lru_cache

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, HTMLResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import config, export_demo, feedback, i18n, insights, modeling, trip_linear, train_trips

DIST = config.ROOT / "frontend" / "dist"

app = FastAPI(title="Smart Mining API", docs_url="/api/docs", openapi_url="/api/openapi.json")


@lru_cache(maxsize=1)
def _stops() -> list[dict]:
    return export_demo.stops_payload()


@lru_cache(maxsize=1)
def _trips():
    rows, model = export_demo.trips_payload()
    return rows, model


@lru_cache(maxsize=1)
def _trip_art():
    return modeling.load("trips")


class Trip(BaseModel):
    model: str
    pay: float = Field(ge=0)
    dist: float = Field(gt=0)
    grade: float
    surf: str
    weather: str
    ql: int = Field(ge=0)
    qu: int = Field(ge=0)
    sh: int = Field(ge=0, le=11)


@app.get("/api/meta")
def meta():
    rows, model = _trips()
    shifts = sorted({s["shift"] for s in _stops()}, reverse=True)
    return {
        "classes": config.CLASSES,
        "i18n": {"causes": i18n.CAUSES, "values": i18n.VALUES},
        "metrics": export_demo.metrics_payload(),
        "shifts": shifts,
        "review_conf": config.REVIEW_CONF,
        "long_stop_min": config.LONG_STOP_MIN,
        "fuel_rate": config.FUEL_RATE_LPH,
        "trip_options": {
            "models": model["spec"]["models"],
            "weathers": ["clear", *model["spec"]["weathers"]],
            "surfaces": sorted({r["surf"] for r in rows}),
        },
    }


@app.get("/api/stops")
def stops(shift: str):
    rows = [s for s in _stops() if s["shift"] == shift]
    if not rows:
        raise HTTPException(404, f"no stops for shift {shift}")
    return rows


def _shift_rows(shift: str) -> list[dict]:
    rows = [s for s in _stops() if s["shift"] == shift]
    if not rows:
        raise HTTPException(404, f"no stops for shift {shift}")
    return rows


@app.get("/api/insights")
def shift_insights(shift: str, rate: float = Query(config.FUEL_RATE_LPH, gt=0, le=500)):
    """Manager summary: losses by cause, idle fuel, excavator load by hour, model-estimated savings.

    rate is the idle fuel burn in litres per hour (an assumption the manager can change).
    """
    ins = insights.shift_insights(_shift_rows(shift), rate, feedback.load())
    ins["compare"] = insights.compare_shifts(_stops(), shift, rate)
    return ins


@app.get("/api/report", response_class=HTMLResponse)
def shift_report(shift: str, lang: str = "ru", rate: float = Query(config.FUEL_RATE_LPH, gt=0, le=500)):
    """Printable shift report as a standalone HTML file."""
    if lang not in i18n.LANGS:
        raise HTTPException(400, f"lang must be one of {i18n.LANGS}")
    ins = insights.shift_insights(_shift_rows(shift), rate, feedback.load())
    ins["compare"] = insights.compare_shifts(_stops(), shift, rate)
    html = insights.report_html(shift, ins, lang)
    name = f"shift-report-{shift[:10]}-{shift[11:13]}-{lang}.html"
    return HTMLResponse(html, headers={"Content-Disposition": f'attachment; filename="{name}"'})


class Label(BaseModel):
    id: str
    cause: str


@app.get("/api/feedback")
def get_feedback(shift: str | None = None):
    """Dispatcher confirmations / corrections, by stop id (optionally one shift)."""
    data = feedback.load()
    if shift:
        ids = {s["id"] for s in _shift_rows(shift)}
        data = {k: v for k, v in data.items() if k in ids}
    return data


@app.post("/api/feedback")
def post_feedback(label: Label):
    """Confirm the model's cause (same code) or correct it (another code)."""
    stop = next((s for s in _stops() if s["id"] == label.id), None)
    if stop is None:
        raise HTTPException(404, f"no stop {label.id}")
    if label.cause not in config.CLASSES:
        raise HTTPException(400, f"cause must be one of {config.CLASSES}")
    return feedback.save(label.id, stop["cause"], label.cause)


@app.delete("/api/feedback/{stop_id}")
def delete_feedback(stop_id: str):
    feedback.remove(stop_id)
    return {"ok": True}


@app.get("/api/feedback.csv", response_class=PlainTextResponse)
def export_feedback():
    """Labels for retraining on a real site (not used by this pipeline)."""
    return PlainTextResponse(feedback.to_csv(feedback.load()), media_type="text/csv",
                             headers={"Content-Disposition": 'attachment; filename="stop-labels.csv"'})


@app.get("/api/trips")
def trips(limit: int = 200):
    rows, _ = _trips()
    return rows[:limit]


@app.post("/api/forecast")
def forecast(t: Trip):
    """Cycle forecast in minutes with per-factor minutes relative to an average trip.

    lo..hi is the range that held about 80% of held-out trips (split-conformal).
    """
    art = _trip_art()
    import pandas as pd

    df = pd.DataFrame([{
        "truck_model": t.model, "payload_t": t.pay, "distance_km": t.dist, "grade_pct": t.grade,
        "road_surface": t.surf, "weather": t.weather, "queue_load": t.ql, "queue_unload": t.qu, "shift_hour": t.sh,
    }])
    X = trip_linear.design(df, art["spec"])[art["features"]]
    x = X.iloc[0].to_numpy(float)
    coef = art["model"].coef_
    mean = [art["mean"][c] for c in art["features"]]
    raw = float(art["model"].intercept_ + x @ coef)
    base = float(art["model"].intercept_ + sum(c * m for c, m in zip(coef, mean)))
    groups: dict[str, float] = {}
    for name, c, v, m in zip(art["features"], coef, x, mean):
        g = trip_linear.group_of(name)
        if g:
            groups[g] = groups.get(g, 0.0) + float(c * (v - m))
    factors = sorted(groups.items(), key=lambda kv: -abs(kv[1]))
    minutes = max(raw, train_trips.MIN_MINUTES)
    iv = art.get("interval", {"lo": 0.0, "hi": 0.0, "coverage": 0.0})
    return {"minutes": minutes, "base": base, "factors": factors,
            "lo": max(raw + iv["lo"], train_trips.MIN_MINUTES), "hi": raw + iv["hi"], "coverage": iv["coverage"]}


if DIST.exists():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        target = DIST / path
        if path and target.is_file():
            return FileResponse(target)
        return FileResponse(DIST / "index.html")
