"""Configuration management using pydantic-settings."""

from pathlib import Path

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Google Calendar
    google_credentials_path: Path = Path("credentials/credentials.json")
    google_token_path: Path = Path("credentials/token.json")

    # QWeather API (和风天气)
    qweather_api_key: str | None = None
    qweather_base_url: str = "https://devapi.qweather.com/v7"

    # Travel time (using OSRM public API)
    osrm_base_url: str = "https://router.project-osrm.org"

    # Nominatim for geocoding
    nominatim_base_url: str = "https://nominatim.openstreetmap.org"

    # General settings
    default_location: str = "北京"
    cache_ttl: int = 3600  # 1 hour cache

    class Config:
        env_prefix = "DAILY_BRIEFING_"
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
