"""Application configuration loaded from environment variables and .env."""

from functools import lru_cache
from pathlib import Path
import secrets
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = Path(__file__).resolve().parents[1]
ENV_FILE = PROJECT_ROOT / ".env"

_EPHEMERAL_DEV_SECRET = secrets.token_urlsafe(32)


class Settings(BaseSettings):
    """Typed application settings driven by environment variables."""

    APP_NAME: str = "AI Career Copilot"
    APP_ENV: str = "development"
    DEBUG: bool = True

    DATABASE_URL: str = "sqlite:///./ai_career_copilot.db"

    JWT_SECRET_KEY: str = Field(default="")
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"
    UPLOAD_DIR: str = "backend/uploads"
    MAX_UPLOAD_SIZE_MB: int = 5

    SPACY_MODEL: str = "en_core_web_sm"
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=True,
    )

    @property
    def resolved_database_url(self) -> str:
        """Return a normalized, portable SQLAlchemy database URL."""
        url = self.DATABASE_URL.strip()
        if url.startswith("postgres://"):
            url = url.replace("postgres://", "postgresql+psycopg2://", 1)
        elif url.startswith("postgresql://"):
            url = url.replace("postgresql://", "postgresql+psycopg2://", 1)
        elif url.startswith("sqlite:///./"):
            rel_path = url.removeprefix("sqlite:///./")
            abs_path = (PROJECT_ROOT / rel_path).resolve()
            url = f"sqlite:///{abs_path.as_posix()}"
        return url

    @property
    def is_sqlite(self) -> bool:
        return self.resolved_database_url.startswith("sqlite")

    @property
    def cors_origins_list(self) -> List[str]:
        origins = [
            origin.strip().rstrip("/")
            for origin in self.CORS_ORIGINS.split(",")
            if origin.strip()
        ]
        if self.APP_ENV.lower() == "production":
            origins = [o for o in origins if o != "*"]
        return origins

    @property
    def resolved_upload_dir(self) -> Path:
        path = Path(self.UPLOAD_DIR)
        if not path.is_absolute():
            path = (PROJECT_ROOT / path).resolve()
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def max_upload_size_bytes(self) -> int:
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024

    @property
    def jwt_secret(self) -> str:
        secret = self.JWT_SECRET_KEY.strip()
        placeholder_prefixes = (
            "change_this",
            "replace_with",
            "your_",
            "secret",
        )
        if self.APP_ENV.lower() == "production":
            if (
                not secret
                or len(secret) < 32
                or secret.lower().startswith(placeholder_prefixes)
            ):
                raise RuntimeError(
                    "JWT_SECRET_KEY must be a secure random value (>= 32 chars) in production."
                )
        if secret:
            return secret
        return _EPHEMERAL_DEV_SECRET


@lru_cache
def get_settings() -> Settings:
    """Return cached Settings instance."""
    return Settings()
