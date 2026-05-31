from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Wealth Manager Backend"
    database_url: str = "sqlite:///./wealth_manager.db"
    jwt_secret_key: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    model_config = SettingsConfigDict(env_file=".env", env_prefix="WEALTH_MANAGER_")


@lru_cache
def get_settings() -> Settings:
    return Settings()

