"""Phase 2 & Production Security tests: DB portability, CORS, JWT guards, and API health."""

import pytest
from sqlalchemy import text

from app.config import Settings
from app.database.connection import check_db_connection, create_db_engine


def test_settings_database_url_portability():
    """Verify DATABASE_URL supports postgres://, postgresql://, and SQLite cleanly."""
    pg_short = Settings(
        DATABASE_URL="postgres://user:pass@localhost:5432/ai_career_copilot"
    )
    assert (
        pg_short.resolved_database_url
        == "postgresql+psycopg2://user:pass@localhost:5432/ai_career_copilot"
    )
    assert pg_short.is_sqlite is False

    pg_render = Settings(
        DATABASE_URL="postgresql://user:pass@dpg-host:5432/ai_career_copilot"
    )
    assert (
        pg_render.resolved_database_url
        == "postgresql+psycopg2://user:pass@dpg-host:5432/ai_career_copilot"
    )

    sqlite_settings = Settings(DATABASE_URL="sqlite:///./local_dev.db")
    assert sqlite_settings.is_sqlite is True
    assert sqlite_settings.resolved_database_url.startswith("sqlite:///")


def test_production_security_guards():
    """Verify production mode rejects placeholder/weak JWT secrets and sanitizes CORS."""
    prod_bad_placeholder = Settings(
        APP_ENV="production",
        JWT_SECRET_KEY="change_this_to_a_secure_random_secret_key",
    )
    with pytest.raises(RuntimeError):
        _ = prod_bad_placeholder.jwt_secret

    prod_bad_short = Settings(APP_ENV="production", JWT_SECRET_KEY="too_short")
    with pytest.raises(RuntimeError):
        _ = prod_bad_short.jwt_secret

    prod_good = Settings(
        APP_ENV="production",
        JWT_SECRET_KEY="a" * 40,
        CORS_ORIGINS="https://copilot.vercel.app/, *",
    )
    assert prod_good.jwt_secret == "a" * 40
    assert prod_good.cors_origins_list == ["https://copilot.vercel.app"]


def test_sqlite_engine_enforces_foreign_keys(tmp_path):
    """Verify SQLite connections enable PRAGMA foreign_keys=ON for PostgreSQL parity."""
    db_file = tmp_path / "fk_check.db"
    engine = create_db_engine(f"sqlite:///{db_file.as_posix()}")
    try:
        with engine.connect() as conn:
            result = conn.execute(text("PRAGMA foreign_keys")).scalar()
            assert result == 1
    finally:
        engine.dispose()


def test_check_db_connection_helper(db_session):
    """Verify check_db_connection returns connected status and sqlite dialect."""
    status_info = check_db_connection(db_session)
    assert status_info["status"] == "connected"
    assert status_info["dialect"] == "sqlite"


def test_root_and_health_endpoints(client):
    """Verify FastAPI root and /health endpoints succeed with DB connectivity."""
    root_resp = client.get("/")
    assert root_resp.status_code == 200
    assert root_resp.json()["application"] == "AI Career Copilot"

    health_resp = client.get("/health")
    assert health_resp.status_code == 200
    payload = health_resp.json()
    assert payload["status"] == "healthy"
    assert payload["database"]["status"] == "connected"
    assert payload["database"]["dialect"] == "sqlite"
