"""Backend service orchestrating semantic matching, recommendations, and skill gap analysis."""

from typing import Any, Dict, List, Set

from sqlalchemy.orm import Session, joinedload

from app.config import get_settings
from app.database.seed import ensure_jobs_seeded
from app.models.job import Job, JobMatch, JobSkill, SavedJob
from app.models.resume import Resume
from app.models.roadmap import AnalysisHistory
from app.models.skill import UserSkill
from app.models.user import User
from app.services.skill_service import extract_and_persist_resume_skills
from ml.matcher import (
    ScoringWeights,
    encode_texts,
    score_candidate_against_job,
)


def _get_candidate_context(db: Session, user: User, resume: Resume) -> Dict[str, Any]:
    """Gather candidate skills, education, projects, and experience for matching."""
    user_skills = (
        db.query(UserSkill)
        .options(joinedload(UserSkill.skill))
        .filter(UserSkill.user_id == user.id, UserSkill.resume_id == resume.id)
        .all()
    )
    if not user_skills:
        extract_and_persist_resume_skills(
            db=db,
            user_id=user.id,
            resume=resume,
            record_history=False,
        )
        user_skills = (
            db.query(UserSkill)
            .options(joinedload(UserSkill.skill))
            .filter(UserSkill.user_id == user.id, UserSkill.resume_id == resume.id)
            .all()
        )

    parsed = dict(resume.parsed_data or {})
    skill_names: Set[str] = {
        us.skill.name for us in user_skills if us.skill is not None
    }
    for s in parsed.get("technical_skills", []) + parsed.get("soft_skills", []):
        if s:
            skill_names.add(s)

    education_items: List[str] = list(parsed.get("education") or [])
    if user.education_summary:
        education_items.append(user.education_summary)

    experience_items: List[str] = list(parsed.get("experience") or [])
    project_items: List[str] = list(parsed.get("projects") or [])
    exp_years = max(
        float(parsed.get("estimated_experience_years") or 0.0),
        float(user.experience_years or 0.0),
    )

    resume_text = resume.cleaned_text or resume.raw_text or ""
    if skill_names:
        resume_text = f"Skills: {', '.join(sorted(skill_names))}.\n{resume_text}"

    return {
        "resume_text": resume_text,
        "skill_names": skill_names,
        "education": education_items,
        "experience": experience_items,
        "projects": project_items,
        "experience_years": exp_years,
    }


def _job_skill_dicts(job: Job) -> List[Dict[str, Any]]:
    return [
        {
            "skill_id": js.skill.id,
            "name": js.skill.name,
            "category": js.skill.category,
            "importance": js.importance,
            "weight": js.weight,
        }
        for js in job.job_skills
        if js.skill is not None
    ]


def build_suggested_improvements(
    missing_important: List[str],
    missing_optional: List[str],
    score_result: Dict[str, Any],
    job: Job,
) -> List[str]:
    """Generate actionable, deterministic improvement recommendations."""
    suggestions: List[str] = []
    if missing_important:
        top_missing = ", ".join(missing_important[:5])
        suggestions.append(
            f"Prioritize core required skills for {job.title}: {top_missing}."
        )
    if missing_optional:
        opt_str = ", ".join(missing_optional[:4])
        suggestions.append(
            f"Strengthen competitiveness with optional skills: {opt_str}."
        )
    if score_result["semantic_similarity_score"] < 55.0:
        suggestions.append(
            f"Tailor your resume summary and project descriptions using domain terminology relevant to {job.title}."
        )
    if score_result["experience_score"] < 70.0:
        suggestions.append(
            f"Add measurable project outcomes or internship deliverables aligned with {job.experience_requirement}."
        )
    if not suggestions:
        suggestions.append(
            f"Strong alignment for {job.title}. Highlight quantified impact in your top projects."
        )
    return suggestions


def match_resume_to_job(
    db: Session,
    user: User,
    resume: Resume,
    job: Job,
    weights: ScoringWeights | None = None,
    record_history: bool = True,
) -> Dict[str, Any]:
    """Score a resume against a single job and persist the JobMatch result."""
    settings = get_settings()
    cand = _get_candidate_context(db, user, resume)
    job_skills = _job_skill_dicts(job)

    score_result = score_candidate_against_job(
        resume_text=cand["resume_text"],
        candidate_skills=cand["skill_names"],
        candidate_education=cand["education"],
        candidate_experience=cand["experience"],
        candidate_projects=cand["projects"],
        candidate_experience_years=cand["experience_years"],
        job_title=job.title,
        job_description=job.description,
        job_education_requirement=job.education_requirement,
        job_min_experience_years=job.min_experience_years,
        job_skills=job_skills,
        weights=weights,
        model_name=settings.EMBEDDING_MODEL,
    )

    match_row = JobMatch(
        user_id=user.id,
        resume_id=resume.id,
        job_id=job.id,
        overall_score=score_result["overall_score"],
        skill_coverage_score=score_result["skill_coverage_score"],
        semantic_similarity_score=score_result["semantic_similarity_score"],
        education_score=score_result["education_score"],
        experience_score=score_result["experience_score"],
        matched_skills=score_result["matched_skills"],
        missing_skills=score_result["missing_skills"],
        score_disclaimer=score_result["score_disclaimer"],
    )
    db.add(match_row)

    if record_history:
        db.add(
            AnalysisHistory(
                user_id=user.id,
                resume_id=resume.id,
                job_id=job.id,
                analysis_type="job_match",
                summary=f"Matched {resume.original_filename} against {job.title} ({score_result['overall_score']}%).",
                score=score_result["overall_score"],
                metadata_json={"weights": score_result["weights_used"]},
            )
        )

    db.commit()
    db.refresh(match_row)

    suggestions = build_suggested_improvements(
        score_result["missing_important_skills"],
        score_result["missing_optional_skills"],
        score_result,
        job,
    )

    return {
        "match_id": match_row.id,
        "resume_id": resume.id,
        "job_id": job.id,
        "job_title": job.title,
        "company": job.company,
        **score_result,
        "suggested_improvements": suggestions,
        "created_at": match_row.created_at,
    }


def recommend_jobs_for_resume(
    db: Session,
    user: User,
    resume: Resume,
    top_k: int = 10,
    weights: ScoringWeights | None = None,
) -> List[Dict[str, Any]]:
    """Rank all sample jobs against a resume using batch SentenceTransformer embeddings."""
    ensure_jobs_seeded(db)
    settings = get_settings()
    cand = _get_candidate_context(db, user, resume)

    jobs = (
        db.query(Job)
        .options(joinedload(Job.job_skills).joinedload(JobSkill.skill))
        .order_by(Job.id.asc())
        .all()
    )
    saved_ids = {
        sj.job_id
        for sj in db.query(SavedJob.job_id).filter(SavedJob.user_id == user.id).all()
    }

    job_texts = []
    job_skills_map: Dict[int, List[Dict[str, Any]]] = {}
    for job in jobs:
        j_skills = _job_skill_dicts(job)
        job_skills_map[job.id] = j_skills
        skill_text = ", ".join(s["name"] for s in j_skills)
        job_texts.append(f"{job.title}. {job.description} Required skills: {skill_text}")

    # Batch encode resume + all jobs together for efficiency
    embeddings = encode_texts(
        [cand["resume_text"], *job_texts],
        model_name=settings.EMBEDDING_MODEL,
    )
    resume_emb = embeddings[0]
    job_embs = embeddings[1:]

    results: List[Dict[str, Any]] = []
    for idx, job in enumerate(jobs):
        j_skills = job_skills_map[job.id]
        score_result = score_candidate_against_job(
            resume_text=cand["resume_text"],
            candidate_skills=cand["skill_names"],
            candidate_education=cand["education"],
            candidate_experience=cand["experience"],
            candidate_projects=cand["projects"],
            candidate_experience_years=cand["experience_years"],
            job_title=job.title,
            job_description=job.description,
            job_education_requirement=job.education_requirement,
            job_min_experience_years=job.min_experience_years,
            job_skills=j_skills,
            weights=weights,
            model_name=settings.EMBEDDING_MODEL,
            resume_embedding=resume_emb,
            job_embedding=job_embs[idx],
        )

        match_row = JobMatch(
            user_id=user.id,
            resume_id=resume.id,
            job_id=job.id,
            overall_score=score_result["overall_score"],
            skill_coverage_score=score_result["skill_coverage_score"],
            semantic_similarity_score=score_result["semantic_similarity_score"],
            education_score=score_result["education_score"],
            experience_score=score_result["experience_score"],
            matched_skills=score_result["matched_skills"],
            missing_skills=score_result["missing_skills"],
            score_disclaimer=score_result["score_disclaimer"],
        )
        db.add(match_row)

        results.append(
            {
                "job": job,
                "is_saved": job.id in saved_ids,
                **score_result,
                "suggested_improvements": build_suggested_improvements(
                    score_result["missing_important_skills"],
                    score_result["missing_optional_skills"],
                    score_result,
                    job,
                ),
            }
        )

    results.sort(key=lambda r: (r["overall_score"], r["skill_coverage_score"]), reverse=True)
    top_results = results[: max(1, min(top_k, len(results)))]

    if top_results:
        best = top_results[0]
        db.add(
            AnalysisHistory(
                user_id=user.id,
                resume_id=resume.id,
                job_id=best["job"].id,
                analysis_type="job_recommendation",
                summary=(
                    f"Recommended {len(top_results)} roles for {resume.original_filename}; "
                    f"top role: {best['job'].title} ({best['overall_score']}%)."
                ),
                score=best["overall_score"],
                metadata_json={"top_role": best["job"].title, "top_k": len(top_results)},
            )
        )

    db.commit()
    return top_results


def analyze_skill_gaps(
    db: Session,
    user: User,
    resume: Resume,
    job: Job,
) -> Dict[str, Any]:
    """Compute detailed skill gap diagnostics between a resume and a target job."""
    cand = _get_candidate_context(db, user, resume)
    cand_lower = {s.lower() for s in cand["skill_names"]}
    job_skills = _job_skill_dicts(job)

    matching_skills: List[Dict[str, Any]] = []
    missing_skills: List[Dict[str, Any]] = []
    important_skills: List[Dict[str, Any]] = []
    optional_skills: List[Dict[str, Any]] = []
    category_stats: Dict[str, Dict[str, int]] = {}

    for js in job_skills:
        cat = js["category"]
        if cat not in category_stats:
            category_stats[cat] = {"required": 0, "matched": 0}
        category_stats[cat]["required"] += 1

        is_matched = js["name"].lower() in cand_lower
        entry = {
            "skill_id": js["skill_id"],
            "name": js["name"],
            "category": cat,
            "importance": js["importance"],
            "matched": is_matched,
        }

        if is_matched:
            category_stats[cat]["matched"] += 1
            matching_skills.append(entry)
        else:
            missing_skills.append(entry)

        if js["importance"] == "important":
            important_skills.append(entry)
        else:
            optional_skills.append(entry)

    match_eval = match_resume_to_job(
        db=db,
        user=user,
        resume=resume,
        job=job,
        record_history=False,
    )

    db.add(
        AnalysisHistory(
            user_id=user.id,
            resume_id=resume.id,
            job_id=job.id,
            analysis_type="gap_analysis",
            summary=(
                f"Skill gap analysis for {job.title}: "
                f"{len(matching_skills)} matched, {len(missing_skills)} missing."
            ),
            score=match_eval["overall_score"],
            metadata_json={
                "matched_count": len(matching_skills),
                "missing_count": len(missing_skills),
            },
        )
    )
    db.commit()

    category_coverage = [
        {
            "category": cat,
            "required": vals["required"],
            "matched": vals["matched"],
            "coverage_pct": round((vals["matched"] / vals["required"]) * 100.0, 1)
            if vals["required"]
            else 0.0,
        }
        for cat, vals in sorted(category_stats.items())
    ]

    return {
        "resume_id": resume.id,
        "job_id": job.id,
        "job_title": job.title,
        "company": job.company,
        "overall_score": match_eval["overall_score"],
        "skill_coverage_score": match_eval["skill_coverage_score"],
        "semantic_similarity_score": match_eval["semantic_similarity_score"],
        "education_score": match_eval["education_score"],
        "experience_score": match_eval["experience_score"],
        "score_disclaimer": match_eval["score_disclaimer"],
        "matching_skills": matching_skills,
        "missing_skills": missing_skills,
        "important_skills": important_skills,
        "optional_skills": optional_skills,
        "category_coverage": category_coverage,
        "suggested_improvements": match_eval["suggested_improvements"],
    }
