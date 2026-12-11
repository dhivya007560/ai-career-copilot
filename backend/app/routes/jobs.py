"""Job catalog, saved jobs, and job recommendation routes."""

from typing import List, Set

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.database.connection import get_db
from app.database.seed import ensure_jobs_seeded
from app.models.job import Job, JobSkill, SavedJob
from app.models.resume import Resume
from app.models.user import User
from app.schemas.job import (
    JobRecommendRequest,
    JobRecommendResponse,
    JobResponse,
    JobSkillBadge,
    RecommendedJobItem,
    SAMPLE_JOB_NOTICE,
    SaveJobRequest,
    SavedJobResponse,
)
from app.services.matching_service import recommend_jobs_for_resume
from app.utils.dependencies import get_current_user
from ml.matcher import ScoringWeights

router = APIRouter(prefix="/jobs", tags=["Jobs"])


def serialize_job(job: Job, saved_job_ids: Set[int] | None = None) -> JobResponse:
    """Convert a Job ORM instance with preloaded skills into JobResponse."""
    badges = [
        JobSkillBadge(
            skill_id=js.skill.id,
            name=js.skill.name,
            category=js.skill.category,
            importance=js.importance,
            weight=js.weight,
        )
        for js in sorted(
            job.job_skills,
            key=lambda item: (0 if item.importance == "important" else 1, item.skill.name),
        )
        if js.skill is not None
    ]
    return JobResponse(
        id=job.id,
        title=job.title,
        company=job.company,
        location=job.location,
        description=job.description,
        education_requirement=job.education_requirement,
        experience_requirement=job.experience_requirement,
        min_experience_years=job.min_experience_years,
        is_sample=job.is_sample,
        sample_notice=SAMPLE_JOB_NOTICE,
        skills=badges,
        is_saved=(job.id in saved_job_ids) if saved_job_ids is not None else False,
    )


@router.get("", response_model=List[JobResponse])
def list_jobs(
    q: str | None = Query(default=None, description="Filter by title, description, or skill"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List curated sample job roles."""
    ensure_jobs_seeded(db)

    jobs = (
        db.query(Job)
        .options(joinedload(Job.job_skills).joinedload(JobSkill.skill))
        .order_by(Job.id.asc())
        .all()
    )
    saved_ids = {
        sj.job_id
        for sj in db.query(SavedJob.job_id).filter(SavedJob.user_id == current_user.id).all()
    }

    if q and q.strip():
        needle = q.strip().lower()
        filtered: List[Job] = []
        for job in jobs:
            skill_names = " ".join(js.skill.name.lower() for js in job.job_skills if js.skill)
            haystack = f"{job.title} {job.company} {job.location} {job.description} {skill_names}".lower()
            if needle in haystack:
                filtered.append(job)
        jobs = filtered

    return [serialize_job(job, saved_ids) for job in jobs]


@router.post("/recommend", response_model=JobRecommendResponse)
def recommend_jobs(
    payload: JobRecommendRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Recommend suitable sample jobs ranked by AI compatibility score."""
    resume = (
        db.query(Resume)
        .filter(Resume.id == payload.resume_id, Resume.user_id == current_user.id)
        .first()
    )
    if not resume:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found.",
        )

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

    ranked = recommend_jobs_for_resume(
        db=db,
        user=current_user,
        resume=resume,
        top_k=payload.top_k,
        weights=weights,
    )

    items = [
        RecommendedJobItem(
            job=serialize_job(entry["job"], {entry["job"].id} if entry["is_saved"] else set()),
            overall_score=entry["overall_score"],
            skill_coverage_score=entry["skill_coverage_score"],
            semantic_similarity_score=entry["semantic_similarity_score"],
            education_score=entry["education_score"],
            experience_score=entry["experience_score"],
            matched_skills=entry["matched_skills"],
            missing_skills=entry["missing_skills"],
            missing_important_skills=entry["missing_important_skills"],
            missing_optional_skills=entry["missing_optional_skills"],
            weights_used=entry["weights_used"],
            suggested_improvements=entry["suggested_improvements"],
            score_disclaimer=entry["score_disclaimer"],
        )
        for entry in ranked
    ]

    return JobRecommendResponse(
        resume_id=resume.id,
        total_evaluated=len(items),
        recommendations=items,
    )


@router.get("/saved", response_model=List[SavedJobResponse])
def list_saved_jobs(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List jobs bookmarked by the authenticated user."""
    rows = (
        db.query(SavedJob)
        .options(joinedload(SavedJob.job).joinedload(Job.job_skills).joinedload(JobSkill.skill))
        .filter(SavedJob.user_id == current_user.id)
        .order_by(SavedJob.created_at.desc(), SavedJob.id.desc())
        .all()
    )
    saved_ids = {row.job_id for row in rows}
    return [
        SavedJobResponse(
            id=row.id,
            job_id=row.job_id,
            notes=row.notes,
            created_at=row.created_at,
            job=serialize_job(row.job, saved_ids),
        )
        for row in rows
        if row.job is not None
    ]


@router.post("/save", response_model=SavedJobResponse, status_code=status.HTTP_201_CREATED)
def save_job(
    payload: SaveJobRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Save or update a bookmark for a sample job role."""
    ensure_jobs_seeded(db)
    job = (
        db.query(Job)
        .options(joinedload(Job.job_skills).joinedload(JobSkill.skill))
        .filter(Job.id == payload.job_id)
        .first()
    )
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")

    saved = (
        db.query(SavedJob)
        .filter(SavedJob.user_id == current_user.id, SavedJob.job_id == payload.job_id)
        .first()
    )
    if saved:
        saved.notes = payload.notes
    else:
        saved = SavedJob(
            user_id=current_user.id,
            job_id=payload.job_id,
            notes=payload.notes,
        )
        db.add(saved)

    db.commit()
    db.refresh(saved)
    return SavedJobResponse(
        id=saved.id,
        job_id=saved.job_id,
        notes=saved.notes,
        created_at=saved.created_at,
        job=serialize_job(job, {job.id}),
    )


@router.delete("/save/{job_id}")
def unsave_job(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Remove a saved job bookmark for the authenticated user."""
    saved = (
        db.query(SavedJob)
        .filter(SavedJob.user_id == current_user.id, SavedJob.job_id == job_id)
        .first()
    )
    if not saved:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Saved job not found.")

    db.delete(saved)
    db.commit()
    return {"message": "Saved job removed.", "job_id": job_id}


@router.get("/{job_id}", response_model=JobResponse)
def get_job_detail(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return full details and skill requirements for a single sample job."""
    ensure_jobs_seeded(db)
    job = (
        db.query(Job)
        .options(joinedload(Job.job_skills).joinedload(JobSkill.skill))
        .filter(Job.id == job_id)
        .first()
    )
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")

    is_saved = (
        db.query(SavedJob.id)
        .filter(SavedJob.user_id == current_user.id, SavedJob.job_id == job.id)
        .first()
        is not None
    )
    return serialize_job(job, {job.id} if is_saved else set())
