"""Brief, section 8: the models must not rely on truck or excavator identifiers."""
import pytest

from src import config, modeling

ID_MARKERS = ("truck_id", "excavator", "stop_id", "trip_id", "site")


@pytest.mark.parametrize("name", ["stops", "trips"])
def test_model_features_have_no_identifiers(name):
    if not (config.MODELS_DIR / f"{name}.joblib").exists():
        pytest.skip("models not trained: run make train")
    feats = modeling.load(name)["features"]
    assert not set(feats) & config.NEVER_FEATURES
    assert not [f for f in feats if any(m in f for m in ID_MARKERS)]
