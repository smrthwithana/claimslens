from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "development"
    backend_host: str = "0.0.0.0"
    backend_port: int = 8000
    database_url: str = "postgresql+psycopg://claimslens:change-me-for-local-use@localhost:5432/claimslens"
    session_cookie_name: str = "claimslens_session"
    session_ttl_seconds: int = 28800
    session_cookie_secure: bool = False
    session_cookie_samesite: str = "lax"
    document_storage_dir: str = "storage"
    document_max_bytes: int = 10 * 1024 * 1024
    document_processing_timeout_seconds: int = 30
    embedding_dimension: int = 384
    embedding_model_id: str = "local-hash-384-v1"
    retrieval_chunk_size: int = 800
    retrieval_chunk_overlap: int = 100
    retrieval_default_top_k: int = 5
    retrieval_max_top_k: int = 20
    analysis_provider_id: str = "local-rules-v1"
    analysis_prompt_version: str = "ruleset-1"
    frontend_origin: str = "http://localhost:3000"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()

