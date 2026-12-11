"""Dashboard KPI statistics and career analytics API routes."""

from collections import defaultdict
from datetime import datetime, timezone
from typing import Dict, List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session, joinedload

from app.database.connection import get_db
from app.models.job import JobMatch, SavedJob
from app.models.resume import Resume
from app.models.roadmap import AnalysisHistory, LearningProgress, LearningRoadmap
from app.models.skill import UserSkill
from app.models.user import User
from app.schemas.analysis import AnalysisHistoryItem
from app.schemas.dashboard import (
    ActivityTrendPoint,
    DashboardAnalyticsResponse,
    DashboardStatsResponse,
    JobScoreChartPoint,
    RecommendedRoleSummary,
    SkillCategoryCount,
    SkillRoadmapProgressPoint,
)
from app.utils.dependencies import get_current_user
from ml.skill_extractor import SKILL_CATEGORIES

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


def _build_dashboard_stats(db: Session, user: User) -> DashboardStatsResponse:
    total_resumes = db.query(Resume).filter(Resume.user_id == user.id).count()
    saved_jobs_count = db.query(SavedJob).filter(SavedJob.user_id == user.id).count()
    roadmaps_count = db.query(LearningRoadmap).filter(LearningRoadmap.user_id == user.id).count()

    user_skills = (
        db.query(UserSkill)
        .options(joinedload(UserSkill.skill))
        .filter(UserSkill.user_id == user.id)
        .all()
    )
    distinct_skill_ids = {us.skill_id for us in user_skills}

    matches = (
        db.query(JobMatch)
        .options(joinedload(JobMatch.job))
        .filter(JobMatch.user_id == user.id)
        .order_by(JobMatch.created_at.desc(), JobMatch.id.desc())
        .all()
    )
    avg_score = (
        round(sum(m.overall_score for m in matches) / len(matches), 2)
        if matches
        else 0.0
    )

    best_by_job: Dict[int, JobMatch] = {}
    for m in matches:
        existing = best_by_job.get(m.job_id)
        if existing is None or m.overall_score > existing.overall_score:
            best_by_job[m.job_id] = m

    recommended_roles = [
        RecommendedRoleSummary(
            job_id=m.job_id,
            job_title=m.job.title if m.job else f"Job #{m.job_id}",
            company=m.job.company if m.job else "Sample Role",
            best_score=m.overall_score,
            matched_count=len(m.matched_skills or []),
            missing_count=len(m.missing_skills or []),
        )
        for m in sorted(best_by_job.values(), key=lambda x: x.overall_score, reverse=True)[:5]
    ]

    progress_rows = (
        db.query(LearningProgress)
        .filter(LearningProgress.user_id == user.id)
        .all()
    )
    total_steps = len(progress_rows)
    completed_steps = sum(1 for p in progress_rows if p.is_completed)
    roadmap_completion_pct = (
        round((completed_steps / total_steps) * 100.0, 1) if total_steps > 0 else 0.0
    )

    history_rows = (
        db.query(AnalysisHistory)
        .filter(AnalysisHistory.user_id == user.id)
        .order_by(AnalysisHistory.created_at.desc(), AnalysisHistory.id.desc())
        .limit(10)
        .all()
    )

    return DashboardStatsResponse(
        total_resumes_analyzed=total_resumes,
        average_match_score=avg_score,
        total_skills_detected=len(distinct_skill_ids),
        saved_jobs_count=saved_jobs_count,
        roadmaps_count=roadmaps_count,
        roadmap_completion_pct=roadmap_completion_pct,
        recommended_roles=recommended_roles,
        recent_history=[AnalysisHistoryItem.model_validate(h) for h in history_rows],
    )


@router.get("/stats", response_model=DashboardStatsResponse)
def get_dashboard_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return user-scoped KPI metrics computed from PostgreSQL/SQLAlchemy records."""
    return _build_dashboard_stats(db, current_user)


@router.get("/analytics", response_model=DashboardAnalyticsResponse)
def get_dashboard_analytics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return chart-ready career analytics derived from user database records."""
    stats = _build_dashboard_stats(db, current_user)

    # 1. Distinct skills grouped across all 8 taxonomy categories
    user_skills = (
        db.query(UserSkill)
        .options(joinedload(UserSkill.skill))
        .filter(UserSkill.user_id == current_user.id)
        .all()
    )
    seen_skill_ids = set()
    cat_counts: Dict[str, int] = {cat: 0 for cat in SKILL_CATEGORIES}
    for us in user_skills:
        if us.skill is None or us.skill_id in seen_skill_ids:
            continue
        seen_skill_ids.add(us.skill_id)
        cat_counts[us.skill.category] = cat_counts.get(us.skill.category, 0) + 1

    skills_by_category = [
        SkillCategoryCount(category=cat, count=cat_counts[cat])
        for cat in SKILL_CATEGORIES
    ]

    # 2. Latest match score per job for comparison bar/radar charts
    matches = (
        db.query(JobMatch)
        .options(joinedload(JobMatch.job))
        .filter(JobMatch.user_id == current_user.id)
        .order_by(JobMatch.created_at.desc(), JobMatch.id.desc())
        .all()
    )
    latest_by_job: Dict[int, JobMatch] = {}
    for m in matches:
        if m.job_id not in latest_by_job:
            latest_by_job[m.job_id] = m

    match_score_distribution = [
        JobScoreChartPoint(
            job_id=m.job_id,
            job_title=m.job.title if m.job else f"Job #{m.job_id}",
            overall_score=m.overall_score,
            skill_coverage_score=m.skill_coverage_score,
            semantic_similarity_score=m.semantic_similarity_score,
            education_score=m.education_score,
            experience_score=m.experience_score,
        )
        for m in sorted(latest_by_job.values(), key=lambda x: x.overall_score, reverse=True)[:10]
    ]

    # 3. Learning progress grouped by skill
    progress_rows = (
        db.query(LearningProgress)
        .filter(LearningProgress.user_id == current_user.id)
        .all()
    )
    skill_progress_acc: Dict[str, List[bool]] = defaultdict(list)
    for row in progress_rows:
        skill_progress_acc[row.skill_name].append(row.is_completed)

    roadmap_progress_by_skill = [
        SkillRoadmapProgressPoint(
            skill_name=skill_name,
            total_steps=len(flags),
            completed_steps=sum(1 for f in flags if f),
            completion_pct=round((sum(1 for f in flags if f) / len(flags)) * 100.0, 1),
        )
        for skill_name, flags in sorted(skill_progress_acc.items())
    ]

    # 4. Daily activity trend
    history_rows = (
        db.query(AnalysisHistory)
        .filter(AnalysisHistory.user_id == current_user.id)
        .order_by(AnalysisHistory.created_at.asc())
        .all()
    )
    daily_buckets: Dict[str, Dict[str, List[float]]] = defaultdict(lambda: {"count": 0, "scores": []})
    for h in history_rows:
        day = h.created_at.strftime("%Y-%m-%d")
        daily_buckets[day]["count"] += 1
        if h.score is not None:
            daily_buckets[day]["scores"].append(float(h.score))

    analysis_activity = [
        ActivityTrendPoint(
            date=day,
            analyses_count=info["count"],
            avg_score=round(sum(info["scores"]) / len(info["scores"]), 2)
            if info["scores"]
            else None,
        )
        for day, info in sorted(daily_buckets.items())
    ]

    return DashboardAnalyticsResponse(
        stats=stats,
        skills_by_category=skills_by_category,
        match_score_distribution=match_score_distribution,
        roadmap_progress_by_skill=roadmap_progress_by_skill,
        analysis_activity=analysis_activity,
        last_updated=datetime.now(timezone.utc),
        metadata={"total_match_evaluations": len(matches)},
    )
