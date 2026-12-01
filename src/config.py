"""Paths, seeds, class list and column aliases shared by the whole pipeline."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = Path(os.environ.get("DATA_DIR", ROOT / "data"))
MODELS_DIR = ROOT / "models"
REPORTS_DIR = ROOT / "reports"
SUBMISSION_DIR = Path(os.environ.get("SUBMISSION_DIR", ROOT / "submission"))

FILES = {
    "stops_train": "stops_train.csv",
    "stops_test": "stops_test.csv",
    "trips_train": "trips_train.csv",
    "trips_test": "trips_test.csv",
}

SEEDS = [42, 7, 2026]
NUM_THREADS = 4

CLASSES = [
    "queue_load",
    "queue_unload",
    "excavator_move",
    "breakdown",
    "refuel",
    "shift_change",
    "weather",
    "blasting",
    "no_reason",
]

# Idle fuel burn of a haul truck with the engine on, litres per hour. Not in the data: an
# editable assumption (open sources give 30-50 l/h for heavy trucks idling).
FUEL_RATE_LPH = 35.0

# Dispatcher confirmations and corrections from the demo. They are made on test stops, so
# they live outside git and nothing in training or prediction reads them (brief: no manual
# labelling of the hidden test). FEEDBACK_PATH overrides the location (tests use a temp file).
FEEDBACK_PATH = Path(os.environ.get("FEEDBACK_PATH", ROOT / "data" / "feedback" / "stop_labels.json"))

# Stops longer than this many minutes are flagged as long in the demo (top ~10% of stops).
LONG_STOP_MIN = 30

# Stops with model confidence below this go to the "check by hand" list in the demo.
REVIEW_CONF = 0.5

# Shift change hours (local time). Used for "minutes to shift boundary" features.
SHIFT_BOUNDARY_HOURS = [0, 12]

# Time-ordered validation windows as fractions of the train period.
# Each fold trains on everything before `lo` and validates on (lo, hi].
# The last window is the main hold-out (last 20% of train by time).
VAL_WINDOWS = [(0.50, 0.65), (0.65, 0.80), (0.80, 1.00)]

# Canonical column name -> accepted spellings in the source CSV (lower case).
STOP_ALIASES = {
    "stop_id": ["stop_id", "id"],
    "truck_id": ["truck_id", "truck", "vehicle_id"],
    "start_time": ["start_time", "start", "started_at", "start_ts", "timestamp", "time_start", "ts", "datetime"],
    "duration_min": ["duration_min", "duration", "duration_minutes", "stop_duration_min", "stop_duration"],
    "location_type": ["location_type", "location", "place_type", "loc_type", "place", "zone_type"],
    "engine_on": ["engine_on", "engine_running", "engine", "is_engine_on", "engine_state"],
    "queue_ahead": ["queue_ahead", "queue_len", "queue_length", "queue", "queue_size"],
    "speed_before": ["speed_before", "prior_speed_kmh", "prior_speed", "speed_before_kmh", "speed_before_stop", "speed_kmh_before", "speed_kmh"],
    "weather": ["weather", "weather_type"],
    "shift": ["shift", "shift_id", "shift_name", "shift_type"],
    "blasting_nearby": ["blasting_nearby", "blasting", "blast_nearby", "is_blasting", "blasting_near"],
    "site": ["site", "site_id", "pit_area", "area", "section", "sector"],
    "excavator_id": ["excavator_id", "excavator", "shovel_id"],
    "cause": ["cause", "reason", "label", "target"],
}
STOP_REQUIRED = ["stop_id", "start_time", "duration_min", "location_type", "engine_on",
                 "queue_ahead", "speed_before", "weather", "blasting_nearby"]

TRIP_ALIASES = {
    "trip_id": ["trip_id", "id"],
    "truck_id": ["truck_id", "truck", "vehicle_id"],
    "truck_model": ["truck_model", "model", "truck_type", "vehicle_model"],
    "payload_t": ["payload_t", "payload", "load_t", "load", "payload_tons", "cargo_t", "mass_t"],
    "distance_km": ["distance_km", "distance", "dist_km", "route_km", "distance_m"],
    "grade_pct": ["grade_pct", "avg_grade_pct", "mean_grade_pct", "grade", "avg_slope_pct", "slope_deg", "slope", "slope_pct", "avg_grade", "avg_slope", "mean_grade"],
    "road_surface": ["road_surface", "surface", "road_type", "road_condition", "pavement"],
    "weather": ["weather", "weather_type"],
    "queue_load": ["queue_load", "queue_loading", "load_queue", "queue_at_load", "queue_excavator"],
    "queue_unload": ["queue_unload", "queue_unloading", "unload_queue", "queue_at_unload", "queue_dump"],
    "shift_hour": ["shift_hour", "hour_of_shift", "hour_in_shift", "hour"],
    "start_time": ["start_time", "start", "started_at", "timestamp", "datetime"],
    "site": ["site", "site_id", "pit_area", "area", "section", "sector"],
    "excavator_id": ["excavator_id", "excavator", "shovel_id"],
    "cycle_min": ["cycle_min", "cycle_time_min", "cycle_minutes", "cycle", "target"],
}
TRIP_REQUIRED = ["trip_id", "payload_t", "distance_km", "grade_pct", "road_surface",
                 "weather", "queue_load", "queue_unload"]

# Columns that are never used as model features (IDs and the other-site marker).
NEVER_FEATURES = {"stop_id", "trip_id", "truck_id", "excavator_id", "site", "cause", "cycle_min",
                  "start_time"}
