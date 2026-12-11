"""Pydantic schemas for resume upload, parsing, verification, and retrieval."""

from datetime import datetime
from typing import Any, Dict, List

from pydantic import BaseModel, ConfigDict, Field


class ResumeParsedData(BaseModel):
    """Structured fields extracted from a resume for verification and editing."""

    name: str | None = None
    email: str | None = None
    phone: str | None = None
    summary: str = ""
    education: List[str] = Field(default_factory=list)
    projects: List[str] = Field(default_factory=list)
    experience: List[str] = Field(default_factory=list)
    certifications: List[str] = Field(default_factory=list)
    technical_skills: List[str] = Field(default_factory=list)
    soft_skills: List[str] = Field(default_factory=list)
    estimated_experience_years: float = 0.0
    sections: Dict[str, str] = Field(default_factory=dict)


class ResumeUpdateRequest(BaseModel):
    """Payload allowing the user to verify and correct parsed resume details."""

    name: str | None = Field(default=None, max_length=120)
    email: str | None = Field(default=None, max_length=255)
    phone: str | None = Field(default=None, max_length=40)
    summary: str | None = Field(default=None, max_length=3000)
    education: List[str] | None = None
    projects: List[str] | None = None
    experience: List[str] | None = None
    certifications: List[str] | None = None
    technical_skills: List[str] | None = None
    soft_skills: List[str] | None = None
    estimated_experience_years: float | None = Field(default=None, ge=0.0, le=50.0)


class ResumeSummaryResponse(BaseModel):
    """Lightweight resume item for listing."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    original_filename: str
    file_type: str
    file_size_bytes: int
    parsed_data: Dict[str, Any]
    created_at: datetime
    updated_at: datetime


class ResumeDetailResponse(ResumeSummaryResponse):
    """Full resume details including extracted text and structured data."""

    raw_text: str
    cleaned_text: str


class ResumeDeleteResponse(BaseModel):
    """Deletion confirmation response."""

    message: str
    deleted_resume_id: int
