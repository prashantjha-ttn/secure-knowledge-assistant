"""Environment-based application settings."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration loaded from the environment and an optional .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Secure Knowledge Assistant"
    app_env: str = "local"
    log_level: str = "INFO"
    database_url: str = (
        "postgresql+psycopg://knowledge:change-me@localhost:5432/knowledge"
    )
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2"
    ollama_temperature: float = 0
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    embedding_dimension: int = 384
    documents_dir: str = "documents"
    section_max_chars: int = 1000
    section_overlap_chars: int = 150
    retrieval_top_k: int = 5
    retrieval_candidate_k: int = 20
    retrieval_vector_weight: float = 0.6
    mcp_api_key: str | None = None


def get_settings() -> Settings:
    """Return application settings from the current environment."""
    return Settings()
