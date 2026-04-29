from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration loaded from environment variables and .env."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Autonomous Multi-Agent Deep Research System"
    environment: str = "local"
    log_level: str = "INFO"
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    cors_origins: str | list[str] = Field(default_factory=lambda: ["http://localhost:5173"])

    llm_provider: Literal["mock", "openai", "gemini", "claude"] = "mock"
    openai_api_key: str | None = None
    openai_model: str = "gpt-4.1-mini"
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-2.5-pro"
    anthropic_api_key: str | None = None
    anthropic_model: str = "claude-sonnet-4-20250514"

    embedding_provider: Literal["local", "openai"] = "local"
    openai_embedding_model: str = "text-embedding-3-small"
    local_embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"

    vector_db: Literal["faiss", "pinecone"] = "faiss"
    faiss_index_path: str = "data/faiss/index.bin"
    faiss_docstore_path: str = "data/faiss/docstore.json"
    pinecone_api_key: str | None = None
    pinecone_index: str | None = None

    redis_url: str = "redis://localhost:6379/0"
    memory_ttl_seconds: int = 86_400

    serpapi_api_key: str | None = None
    web_search_provider: Literal["mock", "serpapi"] = "mock"
    web_search_timeout_seconds: int = 12
    cache_ttl_seconds: int = 600
    max_subtasks: int = 4
    request_timeout_seconds: int = 60

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
