from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "Service Booking API"
    DATABASE_URL: str = (
        "postgresql+psycopg://postgres:Psql%40123@localhost:5432/service_booking_db"
    )
    SECRET_KEY: str = "change-me"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    UPLOAD_DIR: str = "uploads"
    MAX_UPLOAD_SIZE: int = 5 * 1024 * 1024
    BACKEND_CORS_ORIGINS: list[str] = ["http://localhost:5173", "http://localhost:3000"]
    CANCELLATION_MIN_HOURS: int = 24
    REDIS_URL: str | None = None
    CACHE_TTL_SECONDS: int = 300
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USERNAME: str = "atlaveerasurendra@gmail.com"
    SMTP_PASSWORD: str = "SkFd@146"
    SMTP_FROM_EMAIL: str = "atlaveerasurendra@gmail.com"
    SMTP_USE_TLS: bool = True
    REMINDER_LOOKAHEAD_HOURS: int = 24
    REMINDER_POLL_SECONDS: int = 300
    model_config = SettingsConfigDict(env_file=".env", case_sensitive=True)


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
