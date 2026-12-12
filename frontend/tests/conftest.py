import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def dependencies(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("API_BASE_URL", "http://127.0.0.1:8000")

    from app.api_client import ApiError, api_client
    from app.main import app

    return app, api_client, ApiError


@pytest.fixture
def client(dependencies) -> TestClient:
    return TestClient(dependencies[0])
