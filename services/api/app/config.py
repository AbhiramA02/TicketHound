"""Settings come from the environment. This module does not open a dotenv file."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore")

    database_url: str = "postgresql://tickethound:tickethound@localhost:5432/tickethound"
    demo_mode: bool = True
    cors_origins: str = (
        "http://127.0.0.1:43123,http://localhost:43123,http://127.0.0.1:3000,http://localhost:3000"
    )

    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
