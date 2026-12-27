"""Central configuration. All settings come from environment / .env."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    # LLM: the model name is configured here only; business logic never names a model.
    llm_provider: str = "ollama"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen3:1.7b"

    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str = "nexus"
    postgres_admin_user: str = "postgres"
    postgres_admin_password: str = ""
    db_readonly_user: str = "nexus_readonly"
    db_readonly_password: str = ""
    db_ticket_writer_user: str = "nexus_ticket_writer"
    db_ticket_writer_password: str = ""

    mcp_host: str = "127.0.0.1"
    mcp_port: int = 8765
    mcp_server_url: str = "http://127.0.0.1:8765/mcp"
    identity_signing_key: str = Field(default="", repr=False)
    identity_token_ttl_seconds: int = 300

    embedding_model: str = "BAAI/bge-small-en-v1.5"
    chroma_path: str = "data/chroma"
    policy_dir: str = "data/policies"
    retrieval_top_k: int = 4
    retrieval_min_score: float = 0.65

    checkpoint_db: str = "data/checkpoints.sqlite"
    history_window: int = 6

    whisper_model: str = "base.en"
    kokoro_voice: str = "af_heart"

    backend_url: str = "http://127.0.0.1:8000"

    def path(self, p: str) -> Path:
        q = Path(p)
        return q if q.is_absolute() else ROOT / q

    def db_url(self, user: str, password: str) -> str:
        from urllib.parse import quote_plus

        return (
            f"postgresql+psycopg://{quote_plus(user)}:{quote_plus(password)}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def readonly_url(self) -> str:
        return self.db_url(self.db_readonly_user, self.db_readonly_password)

    @property
    def ticket_writer_url(self) -> str:
        return self.db_url(self.db_ticket_writer_user, self.db_ticket_writer_password)

    @property
    def admin_url(self) -> str:
        return self.db_url(self.postgres_admin_user, self.postgres_admin_password)


@lru_cache
def get_settings() -> Settings:
    return Settings()
