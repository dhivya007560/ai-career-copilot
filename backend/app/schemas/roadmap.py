"""Pydantic schemas for learning roadmap generation and progress tracking."""

from datetime import datetime
from typing import List

from pydantic import BaseModel, ConfigDict, Field


class RoadmapGenerateRequest(BaseModel):
    """Request payload for POST /roadmap/generate."""

    resume_id: int | None = None
    job_id: int | None = None
    missing_skills: List[str] | None = None
    target_role: str | None = Field(default=None, max_length=150)


class LearningProgressItemResponse(BaseModel):
    """Single topic step inside a learning roadmap."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    roadmap_id: int
    skill_name: str
    step_order: int
    topic_title: str
    topic_description: str
    resource_title: str
    resource_url: str
    is_completed: bool
    completed_at: datetime | None = None


class LearningRoadmapResponse(BaseModel):
    """Learning roadmap with ordered topics and progress metrics."""

    id: int
    job_id: int | None = None
    resume_id: int | None = None
    title: str
    target_role: str
    missing_skills: List[str]
    total_topics: int
    completed_topics: int
    progress_pct: float
    created_at: datetime
    items: List[LearningProgressItemResponse]


class RoadmapProgressUpdateRequest(BaseModel):
    """Request payload for PATCH /roadmap/progress."""

    progress_id: int
    is_completed: bool


class RoadmapProgressUpdateResponse(BaseModel):
    """Updated topic and parent roadmap completion metrics."""

    item: LearningProgressItemResponse
    roadmap_id: int
    total_topics: int
    completed_topics: int
    progress_pct: float
