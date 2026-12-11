"""Phase 5 tests: NLP skill extraction, synonym normalization, DB persistence, and evaluation."""

import pymupdf as fitz

from app.models.skill import UserSkill
from ml.evaluation import evaluate_skill_extraction
from ml.skill_extractor import SKILL_CATEGORIES, extract_skills, normalize_skill_name


def test_synonym_normalization_and_categories():
    """Verify abbreviations/synonyms map to canonical names and 8 categories."""
    assert normalize_skill_name("ml") == "Machine Learning"
    assert normalize_skill_name("sklearn") == "Scikit-learn"
    assert normalize_skill_name("postgres") == "PostgreSQL"
    assert normalize_skill_name("powerbi") == "Power BI"
    assert normalize_skill_name("reactjs") == "React"
    assert normalize_skill_name("nlp") == "Natural Language Processing"

    sample = (
        "Skills: py, sklearn, dl, PyTorch, ReactJS, postgres, AWS, C++, Go, "
        "PowerBI, Communication, Problem Solving"
    )
    result = extract_skills(sample)
    detected_names = {s["name"] for s in result["skills"]}
    assert {
        "Python",
        "Scikit-learn",
        "Deep Learning",
        "PyTorch",
        "React",
        "PostgreSQL",
        "AWS",
        "C++",
        "Go",
        "Power BI",
        "Communication",
        "Problem Solving",
    }.issubset(detected_names)

    for cat in SKILL_CATEGORIES:
        assert cat in result["by_category"]
    assert "Communication" in result["soft_skills"]
    assert "Python" in result["technical_skills"]


def test_analyze_skills_endpoint_and_db_persistence(client, db_session):
    """Verify POST /analyze/skills extracts skills and saves UserSkill rows."""
    reg = client.post(
        "/auth/register",
        json={
            "name": "Skill Tester",
            "email": "skilltester@example.com",
            "password": "StrongPassword123!",
        },
    )
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    doc = fitz.open()
    page = doc.new_page()
    page.insert_text(
        (50, 50),
        "Rohan Kulkarni\nrohan@example.com\nSKILLS\nPython, SQL, FastAPI, Docker, PostgreSQL, Teamwork",
        fontsize=11,
    )
    pdf_bytes = doc.tobytes()
    doc.close()

    up = client.post(
        "/resume/upload",
        headers=headers,
        files={"file": ("rohan.pdf", pdf_bytes, "application/pdf")},
    )
    assert up.status_code == 201
    resume_id = up.json()["id"]

    resp = client.post(
        "/analyze/skills",
        headers=headers,
        json={"resume_id": resume_id},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["resume_id"] == resume_id
    assert data["total_detected"] >= 6
    assert "Python" in data["technical_skills"]
    assert "Teamwork" in data["soft_skills"]

    saved_count = db_session.query(UserSkill).filter(UserSkill.resume_id == resume_id).count()
    assert saved_count == data["total_detected"]

    history_resp = client.get("/analyze/history", headers=headers)
    assert history_resp.status_code == 200
    assert any(item["analysis_type"] == "skill_extraction" for item in history_resp.json())


def test_skill_extraction_evaluation_metrics():
    """Verify Precision, Recall, and F1 on labeled skill evaluation dataset."""
    report = evaluate_skill_extraction()
    assert report["num_samples"] == 8
    assert report["micro_precision"] >= 0.85
    assert report["micro_recall"] >= 0.85
    assert report["micro_f1"] >= 0.85
