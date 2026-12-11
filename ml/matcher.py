"""Semantic job matching and weighted compatibility scoring using all-MiniLM-L6-v2."""

from dataclasses import dataclass
from functools import lru_cache
import re
from typing import Any, Dict, Iterable, List, Sequence, Set

import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

SCORE_DISCLAIMER = (
    "Compatibility score is an AI-assisted alignment estimate based on skill, semantic, "
    "education, and experience signals — not a hiring probability."
)

DEFAULT_MODEL_NAME = "all-MiniLM-L6-v2"


@dataclass(frozen=True)
class ScoringWeights:
    """Configurable weights for compatibility score components."""

    skill_coverage: float = 0.50
    semantic_similarity: float = 0.30
    education_relevance: float = 0.10
    experience_relevance: float = 0.10

    def normalized(self) -> "ScoringWeights":
        total = (
            self.skill_coverage
            + self.semantic_similarity
            + self.education_relevance
            + self.experience_relevance
        )
        if total <= 0:
            return ScoringWeights()
        return ScoringWeights(
            skill_coverage=self.skill_coverage / total,
            semantic_similarity=self.semantic_similarity / total,
            education_relevance=self.education_relevance / total,
            experience_relevance=self.experience_relevance / total,
        )


@lru_cache(maxsize=2)
def get_embedding_model(model_name: str = DEFAULT_MODEL_NAME):
    """Load and cache the SentenceTransformer model."""
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(model_name)


def encode_texts(texts: Sequence[str], model_name: str = DEFAULT_MODEL_NAME) -> np.ndarray:
    """Encode one or more texts into normalized dense embeddings."""
    if not texts:
        return np.empty((0, 384), dtype=np.float32)
    model = get_embedding_model(model_name)
    embeddings = model.encode(
        list(texts),
        normalize_embeddings=True,
        show_progress_bar=False,
    )
    return np.asarray(embeddings, dtype=np.float32)


def compute_semantic_similarity_score(
    resume_text: str,
    job_text: str,
    model_name: str = DEFAULT_MODEL_NAME,
    resume_embedding: np.ndarray | None = None,
    job_embedding: np.ndarray | None = None,
) -> float:
    """Compute cosine similarity between resume and job embeddings scaled to 0-100."""
    if not resume_text.strip() or not job_text.strip():
        return 0.0

    if resume_embedding is None:
        resume_embedding = encode_texts([resume_text], model_name=model_name)[0]
    if job_embedding is None:
        job_embedding = encode_texts([job_text], model_name=model_name)[0]

    sim = float(
        cosine_similarity(
            resume_embedding.reshape(1, -1),
            job_embedding.reshape(1, -1),
        )[0][0]
    )
    return round(max(0.0, min(100.0, sim * 100.0)), 2)


def compute_skill_coverage_score(
    candidate_skills: Set[str],
    job_skills: Iterable[Dict[str, Any]],
) -> Dict[str, Any]:
    """Evaluate weighted skill overlap and identify matched/missing skills."""
    candidate_lower = {s.strip().lower() for s in candidate_skills if s and s.strip()}

    total_weight = 0.0
    matched_weight = 0.0
    matched: List[str] = []
    missing_important: List[str] = []
    missing_optional: List[str] = []

    for js in job_skills:
        name = js["name"]
        importance = (js.get("importance") or "important").lower()
        weight = float(js.get("weight") or (1.0 if importance == "important" else 0.6))
        total_weight += weight

        if name.lower() in candidate_lower:
            matched_weight += weight
            matched.append(name)
        else:
            if importance == "important":
                missing_important.append(name)
            else:
                missing_optional.append(name)

    score = (matched_weight / total_weight * 100.0) if total_weight > 0 else 0.0
    return {
        "score": round(max(0.0, min(100.0, score)), 2),
        "matched_skills": matched,
        "missing_important_skills": missing_important,
        "missing_optional_skills": missing_optional,
        "missing_skills": missing_important + missing_optional,
    }


_FIELD_KEYWORDS = {
    "artificial intelligence",
    "ai",
    "data science",
    "computer science",
    "cs",
    "information technology",
    "it",
    "software engineering",
    "statistics",
    "mathematics",
    "analytics",
    "engineering",
    "economics",
    "electronics",
}


def compute_education_relevance_score(
    candidate_education_items: Sequence[str],
    candidate_full_text: str,
    job_education_requirement: str,
) -> float:
    """Compute 0-100 education alignment score from degree and field signals."""
    edu_text = " ".join(candidate_education_items).strip() or candidate_full_text
    if not edu_text.strip() or not job_education_requirement.strip():
        return 30.0

    edu_lower = edu_text.lower()
    req_lower = job_education_requirement.lower()

    has_bachelors = bool(
        re.search(r"\b(b\.?tech|b\.?e\.?|b\.?sc|bachelor|bca|b\.com|bba)\b", edu_lower)
    )
    has_masters_or_phd = bool(
        re.search(r"\b(m\.?tech|m\.?sc|master|mca|mba|ph\.?d)\b", edu_lower)
    )

    degree_score = 25.0
    if has_masters_or_phd:
        degree_score = 60.0
    elif has_bachelors:
        degree_score = 55.0

    req_fields = {kw for kw in _FIELD_KEYWORDS if re.search(rf"\b{re.escape(kw)}\b", req_lower)}
    cand_fields = {kw for kw in _FIELD_KEYWORDS if re.search(rf"\b{re.escape(kw)}\b", edu_lower)}

    if req_fields and cand_fields:
        overlap = len(req_fields & cand_fields)
        field_score = 40.0 if overlap >= 1 else 20.0
    elif cand_fields:
        field_score = 25.0
    else:
        field_score = 15.0

    return round(min(100.0, degree_score + field_score), 2)


def compute_experience_relevance_score(
    candidate_experience_years: float,
    candidate_experience_items: Sequence[str],
    candidate_project_items: Sequence[str],
    min_experience_years: float,
) -> float:
    """Compute 0-100 experience alignment score considering internships & projects."""
    years = max(0.0, float(candidate_experience_years or 0.0))
    has_exp_items = len(candidate_experience_items) > 0
    num_projects = len(candidate_project_items)

    if min_experience_years <= 0.0:
        if years >= 1.0:
            return 100.0
        if years > 0.0 or has_exp_items:
            return 90.0
        if num_projects >= 2:
            return 80.0
        if num_projects == 1:
            return 70.0
        return 50.0

    ratio = min(1.0, years / min_experience_years)
    base = ratio * 85.0
    project_bonus = min(15.0, num_projects * 5.0)
    if years >= min_experience_years:
        return 100.0
    return round(min(100.0, max(30.0 if has_exp_items or num_projects > 0 else 15.0, base + project_bonus)), 2)


def score_candidate_against_job(
    *,
    resume_text: str,
    candidate_skills: Set[str],
    candidate_education: Sequence[str],
    candidate_experience: Sequence[str],
    candidate_projects: Sequence[str],
    candidate_experience_years: float,
    job_title: str,
    job_description: str,
    job_education_requirement: str,
    job_min_experience_years: float,
    job_skills: Iterable[Dict[str, Any]],
    weights: ScoringWeights | None = None,
    model_name: str = DEFAULT_MODEL_NAME,
    resume_embedding: np.ndarray | None = None,
    job_embedding: np.ndarray | None = None,
) -> Dict[str, Any]:
    """Compute full compatibility breakdown between a candidate resume and a job."""
    w = (weights or ScoringWeights()).normalized()
    job_skills_list = list(job_skills)

    skill_cov = compute_skill_coverage_score(candidate_skills, job_skills_list)
    skill_list_text = ", ".join(js["name"] for js in job_skills_list)
    combined_job_text = f"{job_title}. {job_description} Required skills: {skill_list_text}"

    semantic_score = compute_semantic_similarity_score(
        resume_text=resume_text,
        job_text=combined_job_text,
        model_name=model_name,
        resume_embedding=resume_embedding,
        job_embedding=job_embedding,
    )
    education_score = compute_education_relevance_score(
        candidate_education_items=candidate_education,
        candidate_full_text=resume_text,
        job_education_requirement=job_education_requirement,
    )
    experience_score = compute_experience_relevance_score(
        candidate_experience_years=candidate_experience_years,
        candidate_experience_items=candidate_experience,
        candidate_project_items=candidate_projects,
        min_experience_years=job_min_experience_years,
    )

    overall_score = round(
        (skill_cov["score"] * w.skill_coverage)
        + (semantic_score * w.semantic_similarity)
        + (education_score * w.education_relevance)
        + (experience_score * w.experience_relevance),
        2,
    )

    return {
        "overall_score": overall_score,
        "skill_coverage_score": skill_cov["score"],
        "semantic_similarity_score": semantic_score,
        "education_score": education_score,
        "experience_score": experience_score,
        "matched_skills": skill_cov["matched_skills"],
        "missing_skills": skill_cov["missing_skills"],
        "missing_important_skills": skill_cov["missing_important_skills"],
        "missing_optional_skills": skill_cov["missing_optional_skills"],
        "weights_used": {
            "skill_coverage": round(w.skill_coverage, 4),
            "semantic_similarity": round(w.semantic_similarity, 4),
            "education_relevance": round(w.education_relevance, 4),
            "experience_relevance": round(w.experience_relevance, 4),
        },
        "score_disclaimer": SCORE_DISCLAIMER,
    }
