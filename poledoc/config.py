import os
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class Settings(BaseSettings):
    BACKEND_PORT: int = Field(default=8000)
    FRONTEND_PORT: int = Field(default=5173)
    DATABASE_URL: str = Field(default="postgresql://localhost:5432/poledoc")

    LLM_PROVIDER: str = Field(default="openrouter")
    LLM_API_KEY: str = Field(default="")
    LLM_MODEL: str = Field(default="google/gemini-2.0-flash")
    LLM_BASE_URL: str = Field(default="https://openrouter.ai/api/v1")

    EMBEDDING_PROVIDER: str = Field(default="openrouter")
    EMBEDDING_API_KEY: str = Field(default="")
    EMBEDDING_MODEL: str = Field(default="openai/text-embedding-3-small")
    EMBEDDING_BASE_URL: str = Field(default="https://openrouter.ai/api/v1")

    FALLBACK_1_LLM_PROVIDER: str = Field(default="")
    FALLBACK_1_LLM_API_KEY: str = Field(default="")
    FALLBACK_1_LLM_MODEL: str = Field(default="")
    FALLBACK_1_LLM_BASE_URL: str = Field(default="")

    FALLBACK_1_EMBEDDING_PROVIDER: str = Field(default="")
    FALLBACK_1_EMBEDDING_API_KEY: str = Field(default="")
    FALLBACK_1_EMBEDDING_MODEL: str = Field(default="")
    FALLBACK_1_EMBEDDING_BASE_URL: str = Field(default="")

    FALLBACK_2_LLM_PROVIDER: str = Field(default="")
    FALLBACK_2_LLM_API_KEY: str = Field(default="")
    FALLBACK_2_LLM_MODEL: str = Field(default="")
    FALLBACK_2_LLM_BASE_URL: str = Field(default="")

    FALLBACK_2_EMBEDDING_PROVIDER: str = Field(default="")
    FALLBACK_2_EMBEDDING_API_KEY: str = Field(default="")
    FALLBACK_2_EMBEDDING_MODEL: str = Field(default="")
    FALLBACK_2_EMBEDDING_BASE_URL: str = Field(default="")

    OCR_API_KEY: str = Field(default="")
    OCR_API_MODEL: str = Field(default="google/gemini-2.0-flash")
    OCR_API_URL: str = Field(default="https://openrouter.ai/api/v1")

    DOC_PARSER_PROVIDER: str = Field(default="google")
    DOC_PARSER_API_KEY: str = Field(default="")
    DOC_PARSER_MODEL: str = Field(default="gemini-2.5-flash")
    DOC_PARSER_BASE_URL: str = Field(default="https://generativelanguage.googleapis.com")

    API_KEY: str = Field(default="")
    API_KEY_HEADER: str = Field(default="X-API-Key")
    RATE_LIMIT_PER_MINUTE: int = Field(default=60)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
