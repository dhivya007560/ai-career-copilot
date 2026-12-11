"""Learning roadmap generation, retrieval, and progress tracking routes."""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.database.connection import get_db
from app.models.job import Job
from app.models.resume import Resume
from app.models.roadmap import LearningProgress, LearningRoadmap
from app.models.user import User
from app.schemas.roadmap import (
    LearningProgressItemResponse,
    LearningRoadmapResponse,
    RoadmapGenerateRequest,
    RoadmapProgressUpdateRequest,
    RoadmapProgressUpdateResponse,
)
from app.services.roadmap_service import generate_learning_roadmap, update_roadmap_progress
from app.utils.dependencies import get_current_user

router = APIRouter(prefix="/roadmap", tags=["Learning Roadmap"])


def _serialize_roadmap(roadmap: LearningRoadmap) -> LearningRoadmapResponse:
    items = sorted(roadmap.progress_items, key=lambda x: x.step_order)
    total = len(items)
    completed = sum(1 for item in items if item.is_completed)
    pct = round((completed / total) * 100.0, 1) if total > 0 else 0.0
    return LearningRoadmapResponse(
        id=roadmap.id,
        job_id=roadmap.job_id,
        resume_id=roadmap.resume_id,
        title=roadmap.title,
        target_role=roadmap.target_role,
        missing_skills=roadmap.missing_skills or [],
        total_topics=total,
        completed_topics=completed,
        progress_pct=pct,
        created_at=roadmap.created_at,
        items=[LearningProgressItemResponse.model_validate(i) for i in items],
    )


@router.post("/generate", response_model=LearningRoadmapResponse, status_code=status.HTTP_201_CREATED)
def create_roadmap(
    payload: RoadmapGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Generate a personalized learning roadmap from missing skills or resume-job comparison."""
    if payload.resume_id is not None:
        owned = (
            db.query(Resume.id)
            .filter(Resume.id == payload.resume_id, Resume.user_id == current_user.id)
            .first()
        )
        if not owned:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")

    if payload.job_id is not None:
        job_exists = db.query(Job.id).filter(Job.id == payload.job_id).first()
        if not job_exists:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")

    if not payload.missing_skills and payload.job_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide missing_skills or a target job_id to generate a roadmap.",
        )

    roadmap = generate_learning_roadmap(
        db=db,
        user=current_user,
        resume_id=payload.resume_id,
        job_id=payload.job_id,
        missing_skills=payload.missing_skills,
        target_role=payload.target_role,
    )
    if not roadmap.progress_items:
        db.delete(roadmap)
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No missing skills detected for this role — your resume already covers all listed skills.",
        )
    return _serialize_roadmap(roadmap)


@router.get("", response_model=List[LearningRoadmapResponse])
def list_roadmaps(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List all learning roadmaps owned by the authenticated user."""
    roadmaps = (
        db.query(LearningRoadmap)
        .options(joinedload(LearningRoadmap.progress_items))
        .filter(LearningRoadmap.user_id == current_user.id)
        .order_by(LearningRoadmap.created_at.desc(), LearningRoadmap.id.desc())
        .all()
    )
    return [_serialize_roadmap(rm) for rm in roadmaps]


@router.patch("/progress", response_model=RoadmapProgressUpdateResponse)
def patch_progress(
    payload: RoadmapProgressUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Mark a learning topic completed or incomplete and return updated progress."""
    item = update_roadmap_progress(
        db=db,
        user=current_user,
        progress_id=payload.progress_id,
        is_completed=payload.is_completed,
    )
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Learning topic not found.",
        )

    siblings = (
        db.query(LearningProgress)
        .filter(
            LearningProgress.roadmap_id == item.roadmap_id,
            LearningProgress.user_id == current_user.id,
        )
        .all()
    )
    total = len(siblings)
    completed = sum(1 for s in siblings if s.is_completed)
    pct = round((completed / total) * 100.0, 1) if total > 0 else 0.0

    return RoadmapProgressUpdateResponse(
        item=LearningProgressItemResponse.model_validate(item),
        roadmap_id=item.roadmap_id,
        total_topics=total,
        completed_topics=completed,
        progress_pct=pct,
    )
