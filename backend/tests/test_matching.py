"""Phase 7 & 8 tests: Sentence Transformer matching, recommendations, skill gaps, and Precision@5/Recall@5."""

import pymupdf as fitz

from app.models.job import JobMatch
from ml.evaluation import evaluate_recommendations


def _make_pdf(lines: list[str]) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    y = 45
    for line in lines:
        page.insert_text((45, y), line, fontsize=10.5)
        y += 16
    raw = doc.tobytes()
    doc.close()
    return raw


def _setup_user_and_resume(client, email: str, lines: list[str]) -> tuple[dict[str, str], int]:
    reg = client.post(
        "/auth/register",
        json={"name": "Candidate", "email": email, "password": "StrongPassword123!"},
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    up = client.post(
        "/resume/upload",
        headers=headers,
        files={"file": ("resume.pdf", _make_pdf(lines), "application/pdf")},
    )
    assert up.status_code == 201
    return headers, up.json()["id"]


def test_semantic_match_recommendations_and_gaps(client, db_session):
    """Verify all-MiniLM-L6-v2 matching, weighted 50/30/10/10 score, recommendations, and gap diagnostics."""
    ds_resume = [
        "Arjun Mehta",
        "arjun@example.com",
        "EDUCATION",
        "B.Tech in Artificial Intelligence and Data Science (2022 - 2026)",
        "SKILLS",
        "Python, Pandas, NumPy, Scikit-learn, Machine Learning, SQL, Statistics, Feature Engineering, Communication",
        "PROJECTS",
        "Credit Risk Modeling using Random Forest and Scikit-learn cross validation",
        "Student Placement Predictor with Python and Pandas",
        "EXPERIENCE",
        "Data Science Intern (2025 - 2025)",
    ]
    headers, resume_id = _setup_user_and_resume(client, "arjun.ds@example.com", ds_resume)

    # 1. Job Recommendations
    rec_resp = client.post(
        "/jobs/recommend",
        headers=headers,
        json={"resume_id": resume_id, "top_k": 5},
    )
    assert rec_resp.status_code == 200
    rec_data = rec_resp.json()
    assert rec_data["total_evaluated"] == 5
    recs = rec_data["recommendations"]
    top_titles = [item["job"]["title"] for item in recs]

    # Data Scientist / Applied Data Scientist / Data Analyst should rank in top 5
    assert "Data Scientist" in top_titles[:3]
    assert recs[0]["overall_score"] >= recs[-1]["overall_score"]
    assert "not a hiring probability" in recs[0]["score_disclaimer"].lower()
    assert "not a live vacancy" in recs[0]["job"]["sample_notice"].lower()

    # Verify exact weighted formula 50/30/10/10
    first = recs[0]
    expected_overall = round(
        first["skill_coverage_score"] * 0.50
        + first["semantic_similarity_score"] * 0.30
        + first["education_score"] * 0.10
        + first["experience_score"] * 0.10,
        2,
    )
    assert abs(first["overall_score"] - expected_overall) <= 0.05

    # 2. Direct single job match with custom weights
    jobs_list = client.get("/jobs", headers=headers).json()
    data_analyst = next(j for j in jobs_list if j["title"] == "Data Analyst")

    match_resp = client.post(
        "/analyze/match",
        headers=headers,
        json={
            "resume_id": resume_id,
            "job_id": data_analyst["id"],
            "weights": {
                "skill_coverage": 0.60,
                "semantic_similarity": 0.20,
                "education_relevance": 0.10,
                "experience_relevance": 0.10,
            },
        },
    )
    assert match_resp.status_code == 200
    match_data = match_resp.json()
    assert match_data["weights_used"]["skill_coverage"] == 0.6
    assert "Python" in match_data["matched_skills"]
    assert "Power BI" in match_data["missing_skills"]
    assert db_session.query(JobMatch).filter(JobMatch.resume_id == resume_id).count() >= 5

    # 3. Skill Gap Analysis
    gap_resp = client.get(
        f"/analyze/gaps?resume_id={resume_id}&job_id={data_analyst['id']}",
        headers=headers,
    )
    assert gap_resp.status_code == 200
    gap_data = gap_resp.json()
    assert len(gap_data["matching_skills"]) >= 3
    assert any(s["name"] == "Power BI" for s in gap_data["missing_skills"])
    assert len(gap_data["important_skills"]) >= 5
    assert len(gap_data["optional_skills"]) >= 1
    assert len(gap_data["category_coverage"]) >= 2
    assert len(gap_data["suggested_improvements"]) >= 1


def test_recommendation_precision_and_recall_at_5(client):
    """Verify Precision@5 and Recall@5 across distinct persona resumes."""
    personas = [
        {
            "id": "ds_persona",
            "email": "p_ds@example.com",
            "lines": [
                "Meera Nair",
                "B.Tech Artificial Intelligence and Data Science",
                "SKILLS",
                "Python, Pandas, NumPy, Scikit-learn, Machine Learning, Statistics, Feature Engineering, XGBoost, SQL",
            ],
            "relevant_titles": {"Data Scientist", "Applied Data Scientist", "Data Analyst", "Machine Learning Engineer"},
        },
        {
            "id": "fs_persona",
            "email": "p_fs@example.com",
            "lines": [
                "Kabir Rao",
                "B.Tech Computer Science",
                "SKILLS",
                "React, TypeScript, JavaScript, HTML5, CSS3, Tailwind CSS, FastAPI, Node.js, PostgreSQL, Git",
            ],
            "relevant_titles": {"Full Stack Developer", "Full Stack JavaScript Developer", "Python Developer"},
        },
        {
            "id": "ai_persona",
            "email": "p_ai@example.com",
            "lines": [
                "Divya Menon",
                "M.Tech Artificial Intelligence",
                "SKILLS",
                "Python, Deep Learning, PyTorch, TensorFlow, Natural Language Processing, Transformers, Large Language Models, Computer Vision, FastAPI",
            ],
            "relevant_titles": {"AI Engineer", "Computer Vision AI Engineer", "MLOps & Machine Learning Engineer"},
        },
    ]

    cases = []
    for p in personas:
        headers, resume_id = _setup_user_and_resume(client, p["email"], p["lines"])
        rec_resp = client.post(
            "/jobs/recommend",
            headers=headers,
            json={"resume_id": resume_id, "top_k": 5},
        )
        assert rec_resp.status_code == 200
        recommended_titles = [r["job"]["title"] for r in rec_resp.json()["recommendations"]]
        cases.append(
            {
                "id": p["id"],
                "recommended": recommended_titles,
                "relevant": p["relevant_titles"],
            }
        )

    metrics = evaluate_recommendations(cases, k=5)
    assert metrics["mean_precision@5"] >= 0.50
    assert metrics["mean_recall@5"] >= 0.75
