from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        frozen=True,
    )

    # --- LLM ---
    llm_api_key: SecretStr
    llm_model: str
    llm_temperature: float = 0.0

    # --- Embeddings ---
    embedding_api_key: SecretStr
    embedding_model: str



    # --- External services ---
    serp_api: SecretStr
    db_url: SecretStr


@lru_cache
def get_settings() -> Settings:
    return Settings()