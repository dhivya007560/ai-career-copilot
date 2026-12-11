"""Pydantic schemas for skill extraction, matching, skill gap, and history endpoints."""

from datetime import datetime
from typing import Any, Dict, List

from pydantic import BaseModel, ConfigDict, Field


class SkillAnalyzeRequest(BaseModel):
    """Request payload for POST /analyze/skills."""

    resume_id: int | None = None
    text: str | None = Field(default=None, max_length=50000)


class ExtractedSkillItem(BaseModel):
    """Single detected skill item."""

    id: int | None = None
    name: str
    normalized_name: str
    category: str
    confidence: float


class SkillAnalyzeResponse(BaseModel):
    """Categorized skill extraction result."""

    resume_id: int | None = None
    skills: List[ExtractedSkillItem]
    by_category: Dict[str, List[str]]
    technical_skills: List[str]
    soft_skills: List[str]
    total_detected: int


class ScoringWeightsSchema(BaseModel):
    """Configurable compatibility scoring weights (default 50/30/10/10)."""

    skill_coverage: float = Field(default=0.50, ge=0.0, le=1.0)
    semantic_similarity: float = Field(default=0.30, ge=0.0, le=1.0)
    education_relevance: float = Field(default=0.10, ge=0.0, le=1.0)
    experience_relevance: float = Field(default=0.10, ge=0.0, le=1.0)


class JobMatchRequest(BaseModel):
    """Request payload for POST /analyze/match."""

    resume_id: int
    job_id: int
    weights: ScoringWeightsSchema | None = None


class JobMatchResponse(BaseModel):
    """Detailed compatibility breakdown for one resume-job pair."""

    match_id: int
    resume_id: int
    job_id: int
    job_title: str
    company: str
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
    created_at: datetime


class GapSkillItem(BaseModel):
    """Skill entry within skill gap diagnostics."""

    skill_id: int
    name: str
    category: str
    importance: str
    matched: bool


class CategoryCoverageItem(BaseModel):
    """Per-category skill coverage summary."""

    category: str
    required: int
    matched: int
    coverage_pct: float


class SkillGapResponse(BaseModel):
    """Full skill gap analysis between a resume and a target job."""

    resume_id: int
    job_id: int
    job_title: str
    company: str
    overall_score: float
    skill_coverage_score: float
    semantic_similarity_score: float
    education_score: float
    experience_score: float
    score_disclaimer: str
    matching_skills: List[GapSkillItem]
    missing_skills: List[GapSkillItem]
    important_skills: List[GapSkillItem]
    optional_skills: List[GapSkillItem]
    category_coverage: List[CategoryCoverageItem]
    suggested_improvements: List[str]


class AnalysisHistoryItem(BaseModel):
    """Analysis history entry returned by GET /analyze/history."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    resume_id: int | None = None
    job_id: int | None = None
    analysis_type: str
    summary: str
    score: float | None = None
    metadata_json: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
