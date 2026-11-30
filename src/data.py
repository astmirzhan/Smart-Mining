"""Loading CSVs and mapping their columns onto canonical names."""
import re

import numpy as np
import pandas as pd

from . import config

_TRUE = {"1", "true", "yes", "y", "on", "t", "да", "иә", "running", "on_"}
_EPOCH = pd.Timestamp("2000-01-01")


def _normalize_columns(df: pd.DataFrame, aliases: dict, required: list, name: str) -> pd.DataFrame:
    lower = {c.lower().strip(): c for c in df.columns}
    rename, used = {}, set()
    for canon, candidates in aliases.items():
        for cand in candidates:
            src = lower.get(cand)
            if src is not None and src not in used:
                rename[src] = canon
                used.add(src)
                break
    df = df.rename(columns=rename)
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(
            f"{name}: missing columns {missing}. Found: {list(df.columns)}. "
            "Add the real spelling to the aliases in src/config.py."
        )
    return df


def to_flag(s: pd.Series) -> pd.Series:
    if s.dtype == bool or np.issubdtype(s.dtype, np.number):
        return s.fillna(0).astype(float).gt(0).astype(int)
    return s.astype(str).str.strip().str.lower().isin(_TRUE).astype(int)


def _add_time(df: pd.DataFrame) -> pd.DataFrame:
    """Adds t_min (minutes on a common axis) and hour / minute_of_day / dow when a time column exists."""
    if "start_time" not in df.columns:
        return df
    raw = df["start_time"]
    if np.issubdtype(raw.dtype, np.number):
        t = raw.astype(float)
        df["t_min"] = t
        df["minute_of_day"] = (t % 1440)
        df["dow"] = (t // 1440) % 7
    else:
        ts = pd.to_datetime(raw, errors="coerce")
        df["t_min"] = (ts - _EPOCH) / pd.Timedelta(minutes=1)
        df["minute_of_day"] = ts.dt.hour * 60 + ts.dt.minute
        df["dow"] = ts.dt.dayofweek
        df["date"] = ts.dt.date.astype(str)
        # Scheduled events are logged on the exact minute; sensor-detected stops get arbitrary seconds.
        df["on_minute"] = (ts.dt.second == 0).astype(int)
    df["hour"] = df["minute_of_day"] // 60
    return df


def id_order(ids: pd.Series) -> pd.Series:
    """Sort key from IDs like 'T000123' when no timestamp is present."""
    digits = ids.astype(str).map(lambda v: re.sub(r"\D", "", v) or "0")
    return digits.astype("int64")


def load_stops(split: str) -> pd.DataFrame:
    df = pd.read_csv(config.DATA_DIR / config.FILES[f"stops_{split}"])
    df = _normalize_columns(df, config.STOP_ALIASES, config.STOP_REQUIRED, f"stops_{split}")
    df["engine_on"] = to_flag(df["engine_on"])
    df["blasting_nearby"] = to_flag(df["blasting_nearby"])
    df = _add_time(df)
    if "cause" in df.columns:
        df["cause"] = df["cause"].astype(str).str.strip()
    return df


def load_trips(split: str) -> pd.DataFrame:
    df = pd.read_csv(config.DATA_DIR / config.FILES[f"trips_{split}"])
    df = _normalize_columns(df, config.TRIP_ALIASES, config.TRIP_REQUIRED, f"trips_{split}")
    df = _add_time(df)
    return df


def order_key(df: pd.DataFrame, id_col: str) -> tuple[pd.Series, str]:
    """Chronological key for time-based validation and where it came from."""
    if "t_min" in df.columns and df["t_min"].notna().mean() > 0.95:
        return df["t_min"], "start_time"
    return id_order(df[id_col]), f"{id_col} order (no timestamp column)"
