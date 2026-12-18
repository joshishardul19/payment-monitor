"""App settings, read from environment variables or the repo-root .env file.

Environment variables win over .env, and .env wins over the defaults below.
"""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# This file is backend/src/payment_monitor/settings.py; the repo root is three
# folders up.
REPO_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    # extra="ignore": .env also holds settings for later milestones (FX, AI).
    model_config = SettingsConfigDict(env_file=REPO_ROOT / ".env", extra="ignore")

    # DATABASE_URL. A relative SQLite path is relative to where you run the
    # command, normally backend/.
    database_url: str = "sqlite:///./payment_monitor.db"


@lru_cache
def get_settings() -> Settings:
    """The settings, read once and then reused."""
    return Settings()
