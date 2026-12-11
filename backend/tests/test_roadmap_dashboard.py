"""Phase 9 tests: Personalized learning roadmaps, progress tracking, and dashboard analytics."""

import pymupdf as fitz


def _register_and_upload(client):
    reg = client.post(
        "/auth/register",
        json={
            "name": "Roadmap Learner",
            "email": "learner@example.com",
            "password": "StrongPassword123!",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    doc = fitz.open()
    page = doc.new_page()
    page.insert_text(
        (45, 45),
        "Siddharth Rao\nsiddharth@example.com\nEDUCATION\nB.Tech Data Science\nSKILLS\nPython, Pandas, SQL, Communication",
        fontsize=11,
    )
    pdf_bytes = doc.tobytes()
    doc.close()

    up = client.post(
        "/resume/upload",
        headers=headers,
        files={"file": ("siddharth.pdf", pdf_bytes, "application/pdf")},
    )
    assert up.status_code == 201
    return headers, up.json()["id"]


def test_roadmap_generation_progress_and_dashboard_analytics(client):
    """Verify roadmap creation, topic completion updates, and DB-backed dashboard stats/analytics."""
    headers, resume_id = _register_and_upload(client)

    jobs = client.get("/jobs", headers=headers).json()
    data_analyst = next(j for j in jobs if j["title"] == "Data Analyst")

    # Save a job and run recommendations so dashboard metrics are populated from real DB records
    client.post("/jobs/save", headers=headers, json={"job_id": data_analyst["id"]})
    rec_resp = client.post(
        "/jobs/recommend",
        headers=headers,
        json={"resume_id": resume_id, "top_k": 5},
    )
    assert rec_resp.status_code == 200

    # Generate roadmap from resume + Data Analyst (missing Power BI, Excel, etc.)
    gen_resp = client.post(
        "/roadmap/generate",
        headers=headers,
        json={"resume_id": resume_id, "job_id": data_analyst["id"]},
    )
    assert gen_resp.status_code == 201
    roadmap = gen_resp.json()
    assert roadmap["target_role"] == "Data Analyst"
    assert "Power BI" in roadmap["missing_skills"]
    assert roadmap["total_topics"] >= 5
    assert roadmap["completed_topics"] == 0
    assert roadmap["progress_pct"] == 0.0

    # Check Power BI topics match Step 7 curated blueprint
    power_bi_topics = [i["topic_title"] for i in roadmap["items"] if i["skill_name"] == "Power BI"]
    assert "Introduction to Power BI" in power_bi_topics
    assert "DAX fundamentals" in power_bi_topics
    assert "Dashboard creation" in power_bi_topics

    # Mark first 2 topics completed
    first_item_id = roadmap["items"][0]["id"]
    second_item_id = roadmap["items"][1]["id"]
    p1 = client.patch(
        "/roadmap/progress",
        headers=headers,
        json={"progress_id": first_item_id, "is_completed": True},
    )
    assert p1.status_code == 200
    assert p1.json()["completed_topics"] == 1

    p2 = client.patch(
        "/roadmap/progress",
        headers=headers,
        json={"progress_id": second_item_id, "is_completed": True},
    )
    assert p2.status_code == 200
    assert p2.json()["completed_topics"] == 2
    assert p2.json()["progress_pct"] > 0.0

    # Retrieve roadmaps list
    list_resp = client.get("/roadmap", headers=headers)
    assert list_resp.status_code == 200
    assert len(list_resp.json()) == 1
    assert list_resp.json()[0]["completed_topics"] == 2

    # Verify /dashboard/stats reflects real database records
    stats_resp = client.get("/dashboard/stats", headers=headers)
    assert stats_resp.status_code == 200
    stats = stats_resp.json()
    assert stats["total_resumes_analyzed"] == 1
    assert stats["total_skills_detected"] >= 4
    assert stats["saved_jobs_count"] == 1
    assert stats["roadmaps_count"] == 1
    assert stats["average_match_score"] > 0.0
    assert stats["roadmap_completion_pct"] > 0.0
    assert len(stats["recommended_roles"]) >= 1
    assert len(stats["recent_history"]) >= 2

    # Verify /dashboard/analytics returns structured Recharts datasets
    analytics_resp = client.get("/dashboard/analytics", headers=headers)
    assert analytics_resp.status_code == 200
    analytics = analytics_resp.json()
    assert len(analytics["skills_by_category"]) == 8
    assert len(analytics["match_score_distribution"]) >= 1
    assert len(analytics["roadmap_progress_by_skill"]) >= 1
    assert len(analytics["analysis_activity"]) >= 1
