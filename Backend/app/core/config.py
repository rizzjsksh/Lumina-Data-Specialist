"""Application settings loaded from environment variables.

All configuration is centralized here so the rest of the codebase never reads
``os.environ`` directly. Single source of truth = easier audits & reproducible
deploys.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, computed_field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_INSECURE_SECRET_KEYS = {"change-me-please", "secret", "changeme"}


class Settings(BaseSettings):
    """Application settings.

    Values are populated from environment variables (or a local ``.env`` file).
   #Region-of-origin priority: init args > env vars > .env file > defaults.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ---- Application ----
    app_name: str = "Lumina Data Backend"
    app_env: Literal["local", "staging", "production"] = "local"
    app_debug: bool = True
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    app_version: str = "0.1.0"
    app_log_level: Literal["debug", "info", "warning", "error", "critical"] = "info"

    # ---- Security ----
    secret_key: str = Field(default="change-me-please", min_length=8)
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7

    # ---- CORS ----
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000,http://localhost:5173,http://127.0.0.1:5173"

    # ---- Supabase ----
    supabase_url: str = "https://ylmpolxfdogchydwmast.supabase.co"
    supabase_key: str = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InlsbXBvbHhmZG9nY2h5ZHdtYXN0Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3ODQ0MTI4MzUsImV4cCI6MjA5OTk4ODgzNX0.nyPKeFLjlkZKJjHq3l110MgcVNE9ksYC8RNwZPMcbYk"
    supabase_service_role_key: str = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InlsbXBvbHhmZG9nY2h5ZHdtYXN0Iiwicm9sZSI6InNlcnZpY2Vfcm9sZSIsImlhdCI6MTc4NDQxMjgzNSwiZXhwIjoyMDk5OTg4ODM1fQ.8kQtAqUQpReSmORpuiaH1WX3FyoO1aTvM2RWht23PLE"
    supabase_jwt_secret: str = ""  # For local JWT verification (HS256)
    use_supabase_auth: bool = Field(default=True, validation_alias="USE_SUPABASE_AUTH")

    # ---- PostgreSQL (direct/pooler connection) ----
    # These are loaded from .env (POSTGRES_HOST, POSTGRES_PORT, etc.)
    postgres_host: str = "aws-0-us-east-1.pooler.supabase.com"
    postgres_port: int = 5432
    postgres_user: str = "postgres.ylmpolxfdogchydwmast"
    postgres_password: str = "Ue1CocIzdBvKGGhZ"
    postgres_db: str = "postgres"

    # Computed: built from the above fields so .env changes propagate automatically
    @computed_field  # type: ignore[misc]
    @property
    def database_url(self) -> str:
        """Async SQLAlchemy URL for direct Postgres access (asyncpg dialect)."""
        return f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"

    @computed_field  # type: ignore[misc]
    @property
    def sync_database_url(self) -> str:
        """Sync SQLAlchemy URL with psycopg2 driver for Alembic migrations."""
        return f"postgresql+psycopg2://{self.postgres_user}:{self.postgres_password}@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"

    # ---- LangChain / OpenAI ----
    openai_api_key: str = ""
    langchain_tracing_v2: bool = False
    langchain_project: str = "lumina-data"
    langsmith_api_key: str = ""

    # ---- LLM defaults ----
    llm_model: str = "gpt-4o-mini"
    llm_temperature: float = 0.0

    # ---- Multi-model routing (ModelRouter) ----
    # Default per-provider connection strings. Each provider is optional; the
    # ModelRouter falls back to whatever providers are configured.
    openai_api_base: str = "https://api.openai.com/v1"
    anthropic_api_key: str = ""
    anthropic_api_base: str = "https://api.anthropic.com"
    gemini_api_key: str = ""
    nemotron_api_base: str = "https://integrate.api.nvidia.com/v1"
    nemotron_api_key: str = ""
    nemotron_model: str = "nvidia/llama-3.1-nemotron-70b-instruct"
    local_model_base: str = "http://localhost:11434/v1"  # Ollama default
    local_model_name: str = "llama3.1:8b"
    # Comma-separated list of provider ids that should be eagerly registered.
    enabled_providers: str = "openai,local"

    # ---- Memory provider selection ----
    memory_backend: str = "in_memory"  # in_memory | cognee | future_graph | future_nvidia

    # ---- Cognee (memory) ----
    cognee_data_dir: str = ".cognee_data"
    cognee_dataset_prefix: str = "org_"
    cognee_auto_cognify: bool = True
    cognee_search_type: str = "auto"  # auto | GRAPH_COMPLETION | CHUNKS | INSIGHTS | etc.

    # ------------------------------------------------------------------ #
    # Validation
    # ------------------------------------------------------------------ #

    @model_validator(mode="after")
    def _validate_secret_key(self) -> Settings:
        """Reject insecure secret keys in production.

        A weak or default ``secret_key`` allows JWT signing-key forgery, which
        bypasses authentication entirely. Fail fast at startup rather than
        silently running with a known key.
        """
        if self.app_env == "production":
            if self.secret_key in _INSECURE_SECRET_KEYS:
                raise ValueError(
                    "secret_key must be overridden in production — "
                    "the default value is insecure."
                )
            if len(self.secret_key) < 32:
                raise ValueError(
                    "secret_key must be at least 32 characters in production "
                    f"(currently {len(self.secret_key)})."
                )
        return self

    # ------------------------------------------------------------------ #
    # Computed helpers
    # ------------------------------------------------------------------ #

    @computed_field  # type: ignore[misc]
    @property
    def cors_origins_list(self) -> list[str]:
        """Parse the comma-separated CORS origins into a clean list."""
        return [
            origin.strip()
            for origin in self.cors_origins.split(",")
            if origin.strip()
        ]

    @computed_field  # type: ignore[misc]
    @property
    def is_production(self) -> bool:
        """True when running in the production environment."""
        return self.app_env == "production"

    @computed_field  # type: ignore[misc]
    @property
    def enabled_providers_list(self) -> list[str]:
        """Parse ``enabled_providers`` into a clean list of provider ids."""
        return [
            p.strip().lower()
            for p in self.enabled_providers.split(",")
            if p.strip()
        ]

    @computed_field  # type: ignore[misc]
    @property
    def supabase_jwks_url(self) -> str:
        """JWKS endpoint for Supabase JWT verification."""
        return f"{self.supabase_url}/auth/v1/keys"


@lru_cache
def get_settings() -> Settings:
    """Return a cached :class:`Settings` singleton.

    Using ``lru_cache`` keeps the settings object stable for the lifetime of
    the process, which matters for performance in hot paths.
    """
    return Settings()
