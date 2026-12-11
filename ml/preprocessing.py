"""Resume text cleaning and structured section preprocessing."""

import re
from typing import Any, Dict, List


EMAIL_REGEX = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_REGEX = re.compile(
    r"(?:(?:\+?\d{1,3}[\s.-]?)?(?:\(\d{2,5}\)|\d{2,5})[\s.-]?\d{3,5}[\s.-]?\d{3,5})"
)
URL_REGEX = re.compile(r"https?://[^\s]+|www\.[^\s]+|(?:linkedin\.com|github\.com)/[^\s]+", re.I)

SECTION_HEADERS: Dict[str, tuple[str, ...]] = {
    "summary": (
        "summary",
        "professional summary",
        "career objective",
        "objective",
        "profile",
        "about me",
    ),
    "education": (
        "education",
        "academic background",
        "academic qualifications",
        "educational qualifications",
        "qualifications",
    ),
    "skills": (
        "skills",
        "technical skills",
        "core competencies",
        "key skills",
        "technologies",
        "tech stack",
    ),
    "projects": (
        "projects",
        "academic projects",
        "personal projects",
        "key projects",
        "selected projects",
    ),
    "experience": (
        "experience",
        "work experience",
        "professional experience",
        "employment history",
        "internships",
        "internship",
    ),
    "certifications": (
        "certifications",
        "certificates",
        "licenses & certifications",
        "courses & certifications",
        "achievements",
    ),
}

_HEADER_LOOKUP: Dict[str, str] = {
    alias: canonical
    for canonical, aliases in SECTION_HEADERS.items()
    for alias in aliases
}


def clean_resume_text(raw_text: str) -> str:
    """Normalize whitespace, bullet symbols, and control chars while keeping line breaks."""
    if not raw_text:
        return ""

    text = raw_text.replace("\r\n", "\n").replace("\r", "\n")
    text = text.replace("\u00a0", " ").replace("\uf0b7", "- ").replace("•", "- ")
    # Remove control characters except newline and tab
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)
    # Collapse spaces/tabs within each line
    cleaned_lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]
    # Collapse >2 consecutive blank lines
    result_lines: List[str] = []
    blank_count = 0
    for line in cleaned_lines:
        if not line:
            blank_count += 1
            if blank_count <= 1:
                result_lines.append("")
        else:
            blank_count = 0
            result_lines.append(line)
    return "\n".join(result_lines).strip()


def _detect_section_key(line: str) -> str | None:
    normalized = re.sub(r"[:|\-–—_]+$", "", line.strip()).strip().lower()
    if len(normalized) > 45:
        return None
    return _HEADER_LOOKUP.get(normalized)


def _extract_candidate_name(lines: List[str], email: str | None, phone: str | None) -> str | None:
    for line in lines[:6]:
        candidate = line.strip()
        if not candidate:
            continue
        if email and email in candidate:
            continue
        if phone and phone in candidate:
            continue
        if URL_REGEX.search(candidate):
            continue
        if _detect_section_key(candidate):
            continue
        # Typical name: 2 to 5 alphabetic words
        words = [w for w in re.split(r"\s+", candidate) if w]
        if 1 <= len(words) <= 5 and all(re.match(r"^[A-Za-z][A-Za-z.'-]*$", w) for w in words):
            return candidate
    return None


def _estimate_experience_years(experience_lines: List[str], full_text: str) -> float:
    explicit_matches = re.findall(
        r"(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)\s+(?:of\s+)?experience",
        full_text,
        flags=re.IGNORECASE,
    )
    if explicit_matches:
        try:
            return min(30.0, max(float(m) for m in explicit_matches))
        except ValueError:
            pass

    if not experience_lines:
        return 0.0

    # Heuristic based on internship/job date ranges or bullets
    joined = " ".join(experience_lines)
    year_ranges = re.findall(r"(20\d{2})\s*[-–—to]+\s*(20\d{2}|present|current)", joined, flags=re.I)
    if year_ranges:
        total = 0.0
        for start_y, end_y in year_ranges:
            start = int(start_y)
            end = 2026 if end_y.lower() in {"present", "current"} else int(end_y)
            if end >= start:
                total += max(0.5, float(end - start))
        return round(min(30.0, total), 1)

    if any("intern" in line.lower() for line in experience_lines):
        return 0.5
    return 1.0 if len(experience_lines) >= 2 else 0.0


def _group_bullets_or_lines(lines: List[str]) -> List[str]:
    items: List[str] = []
    for line in lines:
        cleaned = re.sub(r"^[-*•·\s]+", "", line).strip()
        if cleaned:
            items.append(cleaned)
    return items


def parse_resume_sections(cleaned_text: str) -> Dict[str, Any]:
    """Extract contact info and structured resume sections from cleaned text."""
    lines = [ln for ln in cleaned_text.split("\n") if ln.strip()]

    email_match = EMAIL_REGEX.search(cleaned_text)
    email = email_match.group(0) if email_match else None

    phone_match = PHONE_REGEX.search(cleaned_text)
    phone = phone_match.group(0).strip() if phone_match else None
    if phone and len(re.sub(r"\D", "", phone)) < 8:
        phone = None

    name = _extract_candidate_name(lines, email, phone)

    sections: Dict[str, List[str]] = {
        "summary": [],
        "education": [],
        "skills": [],
        "projects": [],
        "experience": [],
        "certifications": [],
    }
    current_section: str | None = None

    for line in lines:
        detected = _detect_section_key(line)
        if detected:
            current_section = detected
            continue
        if current_section:
            sections[current_section].append(line)

    education_items = _group_bullets_or_lines(sections["education"])
    project_items = _group_bullets_or_lines(sections["projects"])
    experience_items = _group_bullets_or_lines(sections["experience"])
    certification_items = _group_bullets_or_lines(sections["certifications"])

    # Fallback education detection if no explicit Education header was matched
    if not education_items:
        degree_pattern = re.compile(
            r"\b(B\.?Tech|B\.?E\.?|B\.?Sc|M\.?Tech|M\.?Sc|Bachelor|Master|MBA|Ph\.?D|CGPA|GPA|University|Institute|College)\b",
            re.I,
        )
        education_items = [ln for ln in lines if degree_pattern.search(ln)][:6]

    estimated_years = _estimate_experience_years(experience_items, cleaned_text)

    return {
        "name": name,
        "email": email,
        "phone": phone,
        "summary": " ".join(sections["summary"]).strip(),
        "education": education_items,
        "projects": project_items,
        "experience": experience_items,
        "certifications": certification_items,
        "technical_skills": [],
        "soft_skills": [],
        "estimated_experience_years": estimated_years,
        "sections": {k: "\n".join(v) for k, v in sections.items() if v},
    }
