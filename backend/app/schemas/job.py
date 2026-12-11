"""Pydantic schemas for job listings, recommendations, and saved jobs."""

from datetime import datetime
from typing import Dict, List

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.analysis import ScoringWeightsSchema

SAMPLE_JOB_NOTICE = (
    "Curated sample role for career guidance and skill gap benchmarking — not a live vacancy."
)


class JobSkillBadge(BaseModel):
    """Skill requirement attached to a job role."""

    skill_id: int
    name: str
    category: str
    importance: str
    weight: float


class JobResponse(BaseModel):
    """Job listing payload with required/optional skills and sample notice."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    company: str
    location: str
    description: str
    education_requirement: str
    experience_requirement: str
    min_experience_years: float
    is_sample: bool = True
    sample_notice: str = SAMPLE_JOB_NOTICE
    skills: List[JobSkillBadge] = Field(default_factory=list)
    is_saved: bool = False


class JobRecommendRequest(BaseModel):
    """Request payload for POST /jobs/recommend."""

    resume_id: int
    top_k: int = Field(default=10, ge=1, le=20)
    weights: ScoringWeightsSchema | None = None


class RecommendedJobItem(BaseModel):
    """Ranked job recommendation with compatibility score breakdown."""

    job: JobResponse
    overall_score: float
    skill_coverage_score: float
    semantic_similarity_score: float
    education_score: float
    experience_score: float
    matched_skills: List[str]
    missing_skills: List[str]
    missing_important_skills: List[str]
    missing_optional_skills: List[str]
    weights_used: Dict[str, float]
    suggested_improvements: List[str]
    score_disclaimer: str


class JobRecommendResponse(BaseModel):
    """Response payload for POST /jobs/recommend."""

    resume_id: int
    total_evaluated: int
    recommendations: List[RecommendedJobItem]


class SaveJobRequest(BaseModel):
    """Bookmark a job for the current user."""

    job_id: int
    notes: str | None = Field(default=None, max_length=1000)


class SavedJobResponse(BaseModel):
    """Saved job entry with embedded job details."""

    id: int
    job_id: int
    notes: str | None = None
    created_at: datetime
    job: JobResponse
