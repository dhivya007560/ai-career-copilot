"""Phase 6 tests: Sample job database seeding, listings, details, and saved jobs."""

from app.database.seed import seed_database


def _auth_headers(client, email: str) -> dict[str, str]:
    resp = client.post(
        "/auth/register",
        json={"name": "Job Explorer", "email": email, "password": "StrongPassword123!"},
    )
    assert resp.status_code == 201
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_seed_database_idempotent(db_session):
    """Verify seeding loads all 14 sample jobs and is idempotent across repeated runs."""
    first = seed_database(db_session)
    assert first["total_jobs"] == 14
    assert first["jobs_created"] == 14
    assert first["total_skills"] >= 60
    assert first["job_skills_created"] > 100

    second = seed_database(db_session)
    assert second["jobs_created"] == 0
    assert second["job_skills_created"] == 0
    assert second["total_jobs"] == 14


def test_jobs_endpoints_and_bookmarks(client):
    """Verify /jobs, /jobs/{id}, /jobs/save, and /jobs/saved with user isolation."""
    headers1 = _auth_headers(client, "user1@example.com")
    headers2 = _auth_headers(client, "user2@example.com")

    list_resp = client.get("/jobs", headers=headers1)
    assert list_resp.status_code == 200
    jobs = list_resp.json()
    assert len(jobs) == 14

    titles = {j["title"] for j in jobs}
    for expected_title in {
        "Data Analyst",
        "Data Scientist",
        "Machine Learning Engineer",
        "AI Engineer",
        "Python Developer",
        "Full Stack Developer",
        "Business Analyst",
    }:
        assert expected_title in titles

    assert all(j["is_sample"] is True for j in jobs)
    assert all("not a live vacancy" in j["sample_notice"].lower() for j in jobs)

    # Filter query
    search_resp = client.get("/jobs?q=FastAPI", headers=headers1)
    assert search_resp.status_code == 200
    assert len(search_resp.json()) >= 2

    # Single job detail
    job_id = jobs[0]["id"]
    detail_resp = client.get(f"/jobs/{job_id}", headers=headers1)
    assert detail_resp.status_code == 200
    assert len(detail_resp.json()["skills"]) >= 5

    # Save & list saved jobs (isolated per user)
    save_resp = client.post(
        "/jobs/save",
        headers=headers1,
        json={"job_id": job_id, "notes": "Great campus placement target"},
    )
    assert save_resp.status_code == 201
    assert save_resp.json()["job"]["is_saved"] is True

    saved_u1 = client.get("/jobs/saved", headers=headers1).json()
    saved_u2 = client.get("/jobs/saved", headers=headers2).json()
    assert len(saved_u1) == 1
    assert len(saved_u2) == 0

    # Unsave
    del_resp = client.delete(f"/jobs/save/{job_id}", headers=headers1)
    assert del_resp.status_code == 200
    assert len(client.get("/jobs/saved", headers=headers1).json()) == 0
