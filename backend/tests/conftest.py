"""Pytest fixtures providing an isolated temporary DataStore and FastAPI TestClient."""
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import app
from app.services.firebase_service import reset_store_for_tests


@pytest.fixture()
def client(tmp_path: Path):
    test_settings = Settings(
        veriflow_env="test",
        local_jwt_secret="test-secret-key-for-veriflow-pytest-suite-only-123456",
        local_data_dir=str(tmp_path / "veriflow_data"),
        firebase_project_id="",
        firebase_credentials_path="",
        firebase_service_account_json="",
        gemini_api_key="",
        rate_limit_per_minute=500,
    )
    os.makedirs(test_settings.data_path, exist_ok=True)
    reset_store_for_tests(test_settings)
    with TestClient(app) as tc:
        yield tc
