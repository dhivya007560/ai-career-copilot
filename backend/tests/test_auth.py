"""Phase 3 tests: Database tables and JWT authentication endpoints."""

from sqlalchemy import inspect

from app.models.user import User


EXPECTED_TABLES = {
    "users",
    "resumes",
    "skills",
    "user_skills",
    "jobs",
    "job_skills",
    "job_matches",
    "saved_jobs",
    "learning_roadmaps",
    "learning_progress",
    "analysis_history",
}


def test_all_required_tables_created(db_engine):
    """Verify all 11 schema tables exist in SQLAlchemy metadata and database."""
    inspector = inspect(db_engine)
    tables = set(inspector.get_table_names())
    assert EXPECTED_TABLES.issubset(tables)


def test_register_and_login_flow(client, db_session):
    """Verify user registration, password hashing, login, and /auth/me access."""
    register_resp = client.post(
        "/auth/register",
        json={
            "name": "Aarav Sharma",
            "email": "Aarav.Sharma@Example.com",
            "password": "StrongPassword123!",
        },
    )
    assert register_resp.status_code == 201
    reg_data = register_resp.json()
    assert reg_data["token_type"] == "bearer"
    assert reg_data["access_token"]
    assert reg_data["user"]["full_name"] == "Aarav Sharma"
    assert reg_data["user"]["email"] == "aarav.sharma@example.com"

    # Password must be hashed, never plaintext
    db_user = db_session.query(User).filter(User.email == "aarav.sharma@example.com").first()
    assert db_user is not None
    assert db_user.hashed_password != "StrongPassword123!"
    assert db_user.hashed_password.startswith("$2")

    # Duplicate email fails with 409
    dup_resp = client.post(
        "/auth/register",
        json={
            "full_name": "Duplicate User",
            "email": "aarav.sharma@example.com",
            "password": "AnotherPassword123!",
        },
    )
    assert dup_resp.status_code == 409

    # Login with valid credentials
    login_resp = client.post(
        "/auth/login",
        json={"email": "aarav.sharma@example.com", "password": "StrongPassword123!"},
    )
    assert login_resp.status_code == 200
    token = login_resp.json()["access_token"]

    # Protected /auth/me succeeds with valid JWT
    me_resp = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_resp.status_code == 200
    assert me_resp.json()["email"] == "aarav.sharma@example.com"

    # Profile update works
    update_resp = client.put(
        "/auth/me",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "target_role": "Data Scientist",
            "education_summary": "B.Tech AI & Data Science",
            "experience_years": 1.5,
        },
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["target_role"] == "Data Scientist"
    assert update_resp.json()["experience_years"] == 1.5


def test_auth_failure_cases(client):
    """Verify invalid credentials and missing/bad JWT tokens are rejected."""
    client.post(
        "/auth/register",
        json={
            "full_name": "Priya Nair",
            "email": "priya@example.com",
            "password": "ValidPassword99!",
        },
    )

    bad_login = client.post(
        "/auth/login",
        json={"email": "priya@example.com", "password": "WrongPassword!"},
    )
    assert bad_login.status_code == 401

    no_token = client.get("/auth/me")
    assert no_token.status_code == 401

    bad_token = client.get("/auth/me", headers={"Authorization": "Bearer invalid.jwt.token"})
    assert bad_token.status_code == 401
