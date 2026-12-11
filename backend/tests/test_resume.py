"""Phase 4 tests: Resume upload, PDF/DOCX extraction, validation, and user isolation."""

from io import BytesIO
from pathlib import Path

import docx
import fitz


SAMPLE_RESUME_LINES = [
    "Ananya Verma",
    "ananya.verma@example.com | +91 9876543210",
    "SUMMARY",
    "Final year B.Tech Artificial Intelligence and Data Science student.",
    "EDUCATION",
    "B.Tech in Artificial Intelligence and Data Science, VIT (2022 - 2026)",
    "SKILLS",
    "Python, SQL, Machine Learning, FastAPI, React, Communication",
    "PROJECTS",
    "Customer Churn Predictor using Scikit-learn and Pandas",
    "EXPERIENCE",
    "Data Science Intern at TechCorp (2025 - 2025)",
    "CERTIFICATIONS",
    "AWS Certified Cloud Practitioner",
]


def _make_sample_pdf_bytes() -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    y = 50
    for line in SAMPLE_RESUME_LINES:
        page.insert_text((50, y), line, fontsize=11)
        y += 18
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def _make_sample_docx_bytes() -> bytes:
    doc = docx.Document()
    for line in SAMPLE_RESUME_LINES:
        doc.add_paragraph(line)
    buf = BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _register_and_get_token(client, email: str, name: str = "Test User") -> str:
    resp = client.post(
        "/auth/register",
        json={"name": name, "email": email, "password": "StrongPassword123!"},
    )
    assert resp.status_code == 201
    return resp.json()["access_token"]


def test_pdf_and_docx_upload_extraction_and_crud(client):
    """Verify PDF & DOCX extraction, section parsing, verification update, and deletion."""
    token = _register_and_get_token(client, "ananya@example.com", "Ananya Verma")
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Upload PDF
    pdf_bytes = _make_sample_pdf_bytes()
    pdf_resp = client.post(
        "/resume/upload",
        headers=headers,
        files={"file": ("ananya_resume.pdf", pdf_bytes, "application/pdf")},
    )
    assert pdf_resp.status_code == 201
    pdf_data = pdf_resp.json()
    assert pdf_data["file_type"] == "pdf"
    assert pdf_data["parsed_data"]["name"] == "Ananya Verma"
    assert pdf_data["parsed_data"]["email"] == "ananya.verma@example.com"
    assert len(pdf_data["parsed_data"]["education"]) >= 1
    assert len(pdf_data["parsed_data"]["projects"]) >= 1
    assert len(pdf_data["parsed_data"]["certifications"]) >= 1

    # 2. Upload DOCX
    docx_bytes = _make_sample_docx_bytes()
    docx_resp = client.post(
        "/resume/upload",
        headers=headers,
        files={
            "file": (
                "ananya_resume.docx",
                docx_bytes,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert docx_resp.status_code == 201
    docx_data = docx_resp.json()
    assert docx_data["file_type"] == "docx"
    assert "Data Science Intern" in docx_data["cleaned_text"]

    # 3. List resumes
    list_resp = client.get("/resume/list", headers=headers)
    assert list_resp.status_code == 200
    assert len(list_resp.json()) == 2

    # 4. User verification & correction (PUT /resume/{id})
    resume_id = pdf_data["id"]
    update_resp = client.put(
        f"/resume/{resume_id}",
        headers=headers,
        json={"phone": "+91-9876543210", "estimated_experience_years": 0.5},
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["parsed_data"]["phone"] == "+91-9876543210"

    # 5. User isolation check
    other_token = _register_and_get_token(client, "other@example.com", "Other User")
    other_headers = {"Authorization": f"Bearer {other_token}"}
    assert client.get(f"/resume/{resume_id}", headers=other_headers).status_code == 404
    assert client.delete(f"/resume/{resume_id}", headers=other_headers).status_code == 404

    # 6. Secure deletion removes DB record and file
    del_resp = client.delete(f"/resume/{resume_id}", headers=headers)
    assert del_resp.status_code == 200
    assert client.get(f"/resume/{resume_id}", headers=headers).status_code == 404


def test_invalid_resume_upload_rejected(client):
    """Verify unsupported extension, spoofed PDF magic bytes, and oversized uploads fail."""
    token = _register_and_get_token(client, "validator@example.com", "Validator User")
    headers = {"Authorization": f"Bearer {token}"}

    # Unsupported extension
    bad_ext = client.post(
        "/resume/upload",
        headers=headers,
        files={"file": ("malware.exe", b"MZ...", "application/octet-stream")},
    )
    assert bad_ext.status_code == 400

    # Spoofed PDF bytes
    fake_pdf = client.post(
        "/resume/upload",
        headers=headers,
        files={"file": ("fake.pdf", b"NOT A REAL PDF", "application/pdf")},
    )
    assert fake_pdf.status_code == 400

    # Oversized upload (> 5 MB default)
    huge_payload = b"%PDF-1.4\n" + (b"0" * (6 * 1024 * 1024))
    oversized = client.post(
        "/resume/upload",
        headers=headers,
        files={"file": ("huge.pdf", huge_payload, "application/pdf")},
    )
    assert oversized.status_code == 413
