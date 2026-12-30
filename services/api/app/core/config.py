from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    project_name: str = "FalaPraMim API"
    app_env: str = "local"
    database_url: str = "sqlite:///./data/app.db"
    admin_secret: str | None = None
    auth_secret: str | None = None
    google_oauth_client_ids: str = ""
    cors_allowed_origins: str = ""
    routing_base_url: str = ""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


@lru_cache
def get_settings() -> Settings:
    return Settings()
