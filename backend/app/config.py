"""VERIFLOW configuration loaded strictly from environment variables."""
from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Challenge alignment (never invent without official list)
    challenge_vertical: str = "PENDING_OFFICIAL_CONFIRMATION"

    # Server
    veriflow_env: str = "development"
    backend_host: str = "127.0.0.1"
    backend_port: int = 8000
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Auth & local persistence fallback
    local_jwt_secret: str = "veriflow-local-dev-secret-change-in-production"
    local_data_dir: str = ".veriflow_data"

    # Upload & execution safety limits
    max_upload_size_mb: int = 5
    max_zip_files: int = 250
    max_zip_uncompressed_mb: int = 15
    subprocess_timeout_seconds: int = 20
    rate_limit_per_minute: int = 120

    # Firebase Admin (optional — activates live Firebase Auth & Firestore)
    firebase_project_id: str = ""
    firebase_credentials_path: str = ""
    firebase_service_account_json: str = ""
    firebase_use_adc: bool = False

    # Optional external LLM for Assistant (falls back to deterministic rules engine)
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    @property
    def max_zip_uncompressed_bytes(self) -> int:
        return self.max_zip_uncompressed_mb * 1024 * 1024

    @property
    def data_path(self) -> Path:
        base = Path(__file__).resolve().parent.parent / self.local_data_dir
        base.mkdir(parents=True, exist_ok=True)
        return base

    @property
    def uploads_path(self) -> Path:
        up = self.data_path / "uploads"
        up.mkdir(parents=True, exist_ok=True)
        return up

    @property
    def firebase_configured(self) -> bool:
        return bool(
            self.firebase_project_id
            and (
                self.firebase_credentials_path
                or self.firebase_service_account_json
                or self.firebase_use_adc
            )
        )

    @property
    def gemini_configured(self) -> bool:
        return bool(self.gemini_api_key.strip())


@lru_cache
def get_settings() -> Settings:
    return Settings()
