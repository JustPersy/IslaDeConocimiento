from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    portal_name: str = "Isla de Conocimiento"
    kiwix_base_url: str = "http://kiwix:8080"
    ollama_base_url: str = "http://host.docker.internal:11434"
    ollama_model: str = "llama3.2:3b"
    chat_top_k: int = Field(default=5, ge=1, le=10)
    request_timeout_seconds: float = Field(default=20, gt=0)
    cache_dir: Path = Path("/app/cache")


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.cache_dir.mkdir(parents=True, exist_ok=True)
    return settings
