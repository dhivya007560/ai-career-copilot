"""AI analysis routes: skill extraction, semantic matching, skill gaps, and history."""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.database.connection import get_db
from app.database.seed import ensure_jobs_seeded
from app.models.job import Job, JobSkill
from app.models.resume import Resume
from app.models.roadmap import AnalysisHistory
from app.models.user import User
from app.schemas.analysis import (
    AnalysisHistoryItem,
    JobMatchRequest,
    JobMatchResponse,
    SkillAnalyzeRequest,
    SkillAnalyzeResponse,
    SkillGapResponse,
)
from app.services.matching_service import analyze_skill_gaps, match_resume_to_job
from app.services.skill_service import extract_and_persist_resume_skills
from app.utils.dependencies import get_current_user
from ml.matcher import ScoringWeights
from ml.skill_extractor import extract_skills

router = APIRouter(prefix="/analyze", tags=["Analysis"])


def _get_owned_resume(db: Session, resume_id: int, user_id: int) -> Resume:
    resume = (
        db.query(Resume)
        .filter(Resume.id == resume_id, Resume.user_id == user_id)
        .first()
    )
    if not resume:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found.",
        )
    return resume


def _get_job_with_skills(db: Session, job_id: int) -> Job:
    ensure_jobs_seeded(db)
    job = (
        db.query(Job)
        .options(joinedload(Job.job_skills).joinedload(JobSkill.skill))
        .filter(Job.id == job_id)
        .first()
    )
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found.",
        )
    return job


@router.post("/skills", response_model=SkillAnalyzeResponse)
def analyze_skills(
    payload: SkillAnalyzeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Extract and categorize skills from an uploaded resume or provided text."""
    if payload.resume_id is not None:
        resume = _get_owned_resume(db, payload.resume_id, current_user.id)
        result = extract_and_persist_resume_skills(
            db=db,
            user_id=current_user.id,
            resume=resume,
            override_text=payload.text,
            record_history=True,
        )
        return SkillAnalyzeResponse(**result)

    if not payload.text or not payload.text.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Either resume_id or non-empty text must be provided.",
        )

    extraction = extract_skills(payload.text)
    return SkillAnalyzeResponse(
        resume_id=None,
        skills=extraction["skills"],
        by_category=extraction["by_category"],
        technical_skills=extraction["technical_skills"],
        soft_skills=extraction["soft_skills"],
        total_detected=extraction["total_detected"],
    )


@router.post("/match", response_model=JobMatchResponse)
def match_resume_job(
    payload: JobMatchRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Compute Sentence-Transformer compatibility score between a resume and a job."""
    resume = _get_owned_resume(db, payload.resume_id, current_user.id)
    job = _get_job_with_skills(db, payload.job_id)

    weights = (
        ScoringWeights(
            skill_coverage=payload.weights.skill_coverage,
            semantic_similarity=payload.weights.semantic_similarity,
            education_relevance=payload.weights.education_relevance,
            experience_relevance=payload.weights.experience_relevance,
        )
        if payload.weights
        else None
    )

    result = match_resume_to_job(
        db=db,
        user=current_user,
        resume=resume,
        job=job,
        weights=weights,
        record_history=True,
    )
    return JobMatchResponse(**result)


@router.get("/gaps", response_model=SkillGapResponse)
def get_skill_gaps(
    resume_id: int = Query(..., description="Owned resume ID"),
    job_id: int = Query(..., description="Target sample job ID"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return matching, missing, important, optional skills and improvement suggestions."""
    resume = _get_owned_resume(db, resume_id, current_user.id)
    job = _get_job_with_skills(db, job_id)
    result = analyze_skill_gaps(db=db, user=current_user, resume=resume, job=job)
    return SkillGapResponse(**result)


@router.get("/history", response_model=List[AnalysisHistoryItem])
def get_analysis_history(
    limit: int = 25,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return recent analysis history records for the authenticated user."""
    capped_limit = max(1, min(limit, 100))
    rows = (
        db.query(AnalysisHistory)
        .filter(AnalysisHistory.user_id == current_user.id)
        .order_by(AnalysisHistory.created_at.desc(), AnalysisHistory.id.desc())
        .limit(capped_limit)
        .all()
    )
    return [AnalysisHistoryItem.model_validate(r) for r in rows]
