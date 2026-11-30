"""Brief, section 7: explanations in Russian and Kazakh. Every text the dispatcher
can see must exist in both languages and must not be an untranslated copy."""
import re

import pytest

from src import config, i18n, trip_linear

ROOT = config.ROOT


def _filled(d):
    return all(isinstance(d.get(l), str) and d[l].strip() for l in i18n.LANGS)


def test_every_cause_has_ru_and_kz():
    for code in config.CLASSES:
        names = i18n.CAUSES[code]
        assert _filled(names), code
        assert names["ru"] != names["kz"], code


ROW = {"location_type": "excavator", "engine_on": 1, "queue_ahead": 3, "duration_min": 12.0,
       "speed_before": 18.0, "weather": "rain", "blasting_nearby": 1, "min_to_shift_boundary": -15.0,
       "on_minute": 1, "since_prev_stop": 25.0, "since_fuel_stop": 300.0, "conc_all": 4,
       "distance_km": 4.2, "payload_t": 180.0, "grade_pct": 8.0, "road_surface": "rough_gravel",
       "queue_load": 2, "queue_unload": 1, "truck_model": "CAT-793", "shift_hour": 3}


@pytest.mark.parametrize("table", ["STOP_FACTORS", "TRIP_FACTORS"])
def test_every_factor_phrase_renders_in_both_languages(table):
    for key, phrase in getattr(i18n, table).items():
        ru, kz = phrase(ROW, "ru"), phrase(ROW, "kz")
        assert ru.strip() and kz.strip(), key
        if key != "truck_model":
            assert ru != kz, key


def test_every_trip_factor_group_has_a_phrase():
    groups = {trip_linear.GROUPS[k] for k in trip_linear.GROUPS} | {"weather", "truck_model"}
    assert groups <= set(i18n.TRIP_FACTORS)


def test_frontend_labels_have_kazakh():
    src = (ROOT / "frontend" / "src" / "lib" / "i18n.ts").read_text()
    pairs = re.findall(r'(\w+):\s*\["([^"]*)",\s*"([^"]*)"\]', src)
    assert len(pairs) > 30
    missing = [k for k, ru, kz in pairs if not kz.strip()]
    assert not missing, missing


def _texts(obj):
    if isinstance(obj, dict):
        if set(obj) == set(i18n.LANGS):
            yield obj
        else:
            for v in obj.values():
                yield from _texts(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _texts(v)


def test_shift_summary_texts_have_both_languages(client, shift):
    ins = client.get("/api/insights", params={"shift": shift}).json()
    texts = list(_texts(ins))
    assert len(texts) >= 5
    assert all(_filled(t) for t in texts)
