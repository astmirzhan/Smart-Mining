"""Shared fixtures. Tests run on whatever DATA_DIR / SUBMISSION_DIR point to
(hackathon data locally, synthetic sample data in CI) and need trained models."""
import pytest
from fastapi.testclient import TestClient

from src import api, config




@pytest.fixture(scope="session")
def client():
    if not (config.MODELS_DIR / "stops.joblib").exists():
        pytest.skip("models not trained: run make train")
    return TestClient(api.app)


@pytest.fixture(scope="session")
def shift(client):
    return client.get("/api/meta").json()["shifts"][0]
