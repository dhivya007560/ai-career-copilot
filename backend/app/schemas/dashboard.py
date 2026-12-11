"""Pydantic schemas for dashboard summary stats and career analytics visualizations."""

from datetime import datetime
from typing import Any, Dict, List

from pydantic import BaseModel, Field

from app.schemas.analysis import AnalysisHistoryItem


class RecommendedRoleSummary(BaseModel):
    """Summary of top matched job roles for dashboard display."""

    job_id: int
    job_title: str
    company: str
    best_score: float
    matched_count: int
    missing_count: int


class DashboardStatsResponse(BaseModel):
    """Core KPI metrics derived from real user database records."""

    total_resumes_analyzed: int
    average_match_score: float
    total_skills_detected: int
    saved_jobs_count: int
    roadmaps_count: int
    roadmap_completion_pct: float
    recommended_roles: List[RecommendedRoleSummary] = Field(default_factory=list)
    recent_history: List[AnalysisHistoryItem] = Field(default_factory=list)


class SkillCategoryCount(BaseModel):
    """Skill count per taxonomy category."""

    category: str
    count: int


class JobScoreChartPoint(BaseModel):
    """Chart point comparing overall, skill, and semantic scores per job role."""

    job_id: int
    job_title: str
    overall_score: float
    skill_coverage_score: float
    semantic_similarity_score: float
    education_score: float
    experience_score: float


class SkillRoadmapProgressPoint(BaseModel):
    """Learning progress breakdown per skill."""

    skill_name: str
    total_steps: int
    completed_steps: int
    completion_pct: float


class ActivityTrendPoint(BaseModel):
    """Daily analysis activity trend point."""

    date: str
    analyses_count: int
    avg_score: float | None = None


class DashboardAnalyticsResponse(BaseModel):
    """Full analytics payload for Recharts career analytics dashboard."""

    stats: DashboardStatsResponse
    skills_by_category: List[SkillCategoryCount] = Field(default_factory=list)
    match_score_distribution: List[JobScoreChartPoint] = Field(default_factory=list)
    roadmap_progress_by_skill: List[SkillRoadmapProgressPoint] = Field(default_factory=list)
    analysis_activity: List[ActivityTrendPoint] = Field(default_factory=list)
    last_updated: datetime
    metadata: Dict[str, Any] = Field(default_factory=dict)
