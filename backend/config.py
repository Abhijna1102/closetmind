from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_DIR = BASE_DIR / "storage" / "uploads"
TEMP_UPLOAD_DIR = BASE_DIR / "storage" / "temp_uploads"
PROFILE_UPLOAD_DIR = BASE_DIR / "storage" / "profiles"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
TEMP_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
PROFILE_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


class Settings(BaseSettings):
    app_name: str = "ClosetMind"
    database_url: str = "sqlite:///./closetmind.db"
    jwt_secret_key: str = "change_me_for_production"
    jwt_algorithm: str = "HS256"
    token_expire_minutes: int = 60 * 24
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-1.5-flash"
    openweather_api_key: str | None = None
    weather_base_url: str = "https://api.openweathermap.org/data/2.5/weather"
    serpapi_api_key: str | None = None
    frontend_url: str = "http://localhost:8501"

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
