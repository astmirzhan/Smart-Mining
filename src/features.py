"""Feature engineering for stops and trips.

The same functions run on train and test. Anything learned from data (category
levels, nominal payloads, extra columns) is fitted on train only and stored in
a `spec` dict that is saved next to the model. Row-context features (truck
history, concurrency) are computed inside one file at a time, so test rows never
feed train features and vice versa.
"""
import numpy as np
import pandas as pd

from . import config

FUEL_TOKENS = ("fuel", "refuel", "gas", "petrol", "diesel", "заправ", "жанармай")
MAX_EXTRA_CATEGORIES = 30


# ---------------------------------------------------------------- helpers

def _is_fuel(loc: pd.Series) -> pd.Series:
    low = loc.astype(str).str.lower()
    return low.apply(lambda v: any(tok in v for tok in FUEL_TOKENS))


def _overlap_counts(start: np.ndarray, end: np.ndarray) -> np.ndarray:
    """For each interval, how many other intervals overlap it."""
    s, e = np.sort(start), np.sort(end)
    started_before_end = np.searchsorted(s, end, side="left")
    ended_before_start = np.searchsorted(e, start, side="right")
    return np.clip(started_before_end - ended_before_start - 1, 0, None)


def _starts_within(start: np.ndarray, window: float) -> np.ndarray:
    s = np.sort(start)
    return np.searchsorted(s, start + window, side="right") - np.searchsorted(s, start - window, side="left") - 1


def _signed_min_to_boundary(minute_of_day: pd.Series) -> pd.Series:
    """Signed minutes to the nearest shift boundary: negative before it, positive after."""
    best = None
    for h in config.SHIFT_BOUNDARY_HOURS:
        d = (minute_of_day - h * 60 + 720) % 1440 - 720
        best = d if best is None else best.where(best.abs() <= d.abs(), d)
    return best


def _extra_columns(df: pd.DataFrame, known: set) -> tuple[list, list]:
    """Unknown columns in the data that look like features (not IDs)."""
    num, cat = [], []
    for c in df.columns:
        if c in known or c in config.NEVER_FEATURES or "id" in c.lower().split("_"):
            continue
        if np.issubdtype(df[c].dtype, np.number):
            num.append(c)
        elif df[c].nunique() <= MAX_EXTRA_CATEGORIES:
            cat.append(c)
    return num, cat


def _apply_categories(f: pd.DataFrame, levels: dict) -> pd.DataFrame:
    for col, cats in levels.items():
        f[col] = pd.Categorical(f[col].astype(str), categories=cats)
    return f


# ---------------------------------------------------------------- stops

STOP_KNOWN = {"duration_min", "location_type", "engine_on", "queue_ahead", "speed_before", "weather",
              "shift", "blasting_nearby", "t_min", "minute_of_day", "dow", "hour", "date", "on_minute"}


def _truck_context(df: pd.DataFrame) -> pd.DataFrame:
    out = pd.DataFrame(index=df.index)
    if "truck_id" not in df.columns or "t_min" not in df.columns:
        return out
    d = df[["truck_id", "t_min", "duration_min", "location_type"]].copy()
    d["end"] = d["t_min"] + d["duration_min"]
    d["fuel_t"] = np.where(_is_fuel(d["location_type"]), d["t_min"], np.nan)
    d = d.sort_values(["truck_id", "t_min"], kind="mergesort")
    g = d.groupby("truck_id", sort=False)
    ctx = pd.DataFrame(index=d.index)
    ctx["since_prev_stop"] = d["t_min"] - g["end"].shift(1)
    ctx["prev_duration"] = g["duration_min"].shift(1)
    ctx["prev_location"] = g["location_type"].shift(1).astype(str)
    last_fuel = g["fuel_t"].transform(lambda s: s.shift(1).ffill())
    ctx["since_fuel_stop"] = d["t_min"] - last_fuel
    ctx["truck_stops_6h"] = g["t_min"].transform(lambda s: _count_back(s.to_numpy(), 360.0))
    return ctx.reindex(df.index)


def _count_back(t: np.ndarray, window: float) -> np.ndarray:
    return np.arange(len(t)) - np.searchsorted(t, t - window, side="left")


def _concurrency(df: pd.DataFrame) -> pd.DataFrame:
    out = pd.DataFrame(index=df.index)
    if "t_min" not in df.columns:
        return out
    start = df["t_min"].to_numpy(float)
    end = start + df["duration_min"].to_numpy(float)
    out["conc_all"] = _overlap_counts(start, end)
    out["starts_10min"] = _starts_within(start, 10.0)
    same = np.zeros(len(df))
    for _, idx in df.groupby("location_type").indices.items():
        same[idx] = _overlap_counts(start[idx], end[idx])
    out["conc_same_location"] = same
    off = df["engine_on"].to_numpy() == 0
    out["conc_engine_off"] = _overlap_with(start, end, start[off], end[off], off)
    return out


def _overlap_with(start, end, s_sub, e_sub, is_member):
    """Count intervals of a subset overlapping each interval (excluding itself)."""
    s, e = np.sort(s_sub), np.sort(e_sub)
    n = np.searchsorted(s, end, side="left") - np.searchsorted(e, start, side="right")
    return np.clip(n - is_member.astype(int), 0, None)


def fit_stop_spec(train: pd.DataFrame) -> dict:
    extra_num, extra_cat = _extra_columns(train, STOP_KNOWN)
    return {"extra_num": extra_num, "extra_cat": extra_cat}


def stop_features(df: pd.DataFrame, spec: dict) -> pd.DataFrame:
    f = pd.DataFrame(index=df.index)
    f["duration_min"] = df["duration_min"].astype(float)
    f["log_duration"] = np.log1p(f["duration_min"].clip(lower=0))
    f["engine_on"] = df["engine_on"].astype(int)
    f["queue_ahead"] = df["queue_ahead"].astype(float)
    f["queue_zero"] = (f["queue_ahead"] == 0).astype(int)
    f["speed_before"] = df["speed_before"].astype(float)
    f["blasting_nearby"] = df["blasting_nearby"].astype(int)
    f["location_type"] = df["location_type"].astype(str)
    f["weather"] = df["weather"].astype(str)
    f["loc_engine"] = f["location_type"] + "|" + f["engine_on"].astype(str)
    f["loc_queue"] = f["location_type"] + "|" + f["queue_zero"].astype(str)
    if "shift" in df.columns:
        f["shift"] = df["shift"].astype(str)
    if "minute_of_day" in df.columns:
        f["hour"] = df["hour"]
        f["minute_of_day"] = df["minute_of_day"]
        f["min_to_shift_boundary"] = _signed_min_to_boundary(df["minute_of_day"])
        f["abs_min_to_shift_boundary"] = f["min_to_shift_boundary"].abs()
        f["dow"] = df["dow"]
    if "on_minute" in df.columns:
        f["on_minute"] = df["on_minute"].astype(int)
    f = f.join(_truck_context(df)).join(_concurrency(df))
    for c in spec["extra_num"]:
        f[f"x_{c}"] = df[c] if c in df.columns else np.nan
    for c in spec["extra_cat"]:
        f[f"x_{c}"] = df[c].astype(str) if c in df.columns else "nan"
    return f


# ---------------------------------------------------------------- trips

TRIP_KNOWN = {"truck_model", "payload_t", "distance_km", "grade_pct", "road_surface", "weather",
              "queue_load", "queue_unload", "shift_hour", "t_min", "minute_of_day", "dow", "hour", "date"}


def fit_trip_spec(train: pd.DataFrame) -> dict:
    extra_num, extra_cat = _extra_columns(train, TRIP_KNOWN)
    spec = {"extra_num": extra_num, "extra_cat": extra_cat, "nominal": {}, "shift_len": None}
    if "truck_model" in train.columns:
        spec["nominal"] = train.groupby(train["truck_model"].astype(str))["payload_t"].quantile(0.95).to_dict()
    if "shift_hour" in train.columns:
        spec["shift_len"] = float(train["shift_hour"].max() + 1)
    return spec


def trip_features(df: pd.DataFrame, spec: dict) -> pd.DataFrame:
    f = pd.DataFrame(index=df.index)
    payload = df["payload_t"].astype(float)
    dist = df["distance_km"].astype(float)
    grade = df["grade_pct"].astype(float)
    f["distance_km"] = dist
    f["payload_t"] = payload
    f["grade_pct"] = grade
    f["payload_x_grade"] = payload * grade
    f["distance_x_grade"] = dist * grade
    f["payload_x_distance"] = payload * dist
    f["road_surface"] = df["road_surface"].astype(str)
    f["weather"] = df["weather"].astype(str)
    f["surface_weather"] = f["road_surface"] + "|" + f["weather"]
    f["queue_load"] = df["queue_load"].astype(float)
    f["queue_unload"] = df["queue_unload"].astype(float)
    f["queue_sum"] = f["queue_load"] + f["queue_unload"]
    if "truck_model" in df.columns:
        f["truck_model"] = df["truck_model"].astype(str)
        nominal = df["truck_model"].astype(str).map(spec["nominal"]).astype(float)
        f["load_ratio"] = payload / nominal
    if "shift_hour" in df.columns:
        h = df["shift_hour"].astype(float)
        f["shift_hour"] = h
        if spec["shift_len"]:
            f["shift_edge"] = np.minimum(h, spec["shift_len"] - 1 - h)
    if "minute_of_day" in df.columns:
        f["hour_of_day"] = df["hour"]
    for c in spec["extra_num"]:
        f[f"x_{c}"] = df[c] if c in df.columns else np.nan
    for c in spec["extra_cat"]:
        f[f"x_{c}"] = df[c].astype(str) if c in df.columns else "nan"
    return f


# ---------------------------------------------------------------- categories

def fit_levels(f: pd.DataFrame) -> dict:
    return {c: sorted(f[c].astype(str).unique().tolist()) for c in f.columns if f[c].dtype == object}


def finalize(f: pd.DataFrame, levels: dict) -> pd.DataFrame:
    return _apply_categories(f.copy(), levels)
