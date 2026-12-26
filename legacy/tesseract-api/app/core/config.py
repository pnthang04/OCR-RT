from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "OCR-RT API"
    max_upload_mb: int = 10
    default_language: str = "eng"
    tesseract_cmd: str | None = None

    model_config = SettingsConfigDict(env_file=".env", env_prefix="OCR_", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
