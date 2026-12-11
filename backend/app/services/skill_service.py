"""Database service for skill catalog syncing and resume skill persistence."""

from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.models.resume import Resume
from app.models.roadmap import AnalysisHistory
from app.models.skill import Skill, UserSkill
from ml.skill_extractor import extract_skills, load_skill_taxonomy


def sync_skills_catalog(db: Session) -> Dict[str, Skill]:
    """Ensure all canonical skills from datasets/skills.csv exist in the skills table."""
    existing_rows = db.query(Skill).all()
    by_norm: Dict[str, Skill] = {s.normalized_name: s for s in existing_rows}

    created_any = False
    for entry in load_skill_taxonomy():
        if entry.normalized_name not in by_norm:
            skill_obj = Skill(
                name=entry.name,
                normalized_name=entry.normalized_name,
                category=entry.category,
                description=entry.description,
            )
            db.add(skill_obj)
            by_norm[entry.normalized_name] = skill_obj
            created_any = True

    if created_any:
        db.commit()
        for obj in by_norm.values():
            db.refresh(obj)

    return by_norm


def extract_and_persist_resume_skills(
    db: Session,
    user_id: int,
    resume: Resume,
    override_text: str | None = None,
    record_history: bool = True,
) -> Dict[str, Any]:
    """Run NLP skill extraction on a resume and persist UserSkill rows."""
    catalog = sync_skills_catalog(db)
    source_text = override_text if override_text is not None else (resume.cleaned_text or resume.raw_text)
    extraction = extract_skills(source_text)

    # Replace previous NLP-extracted skills for this resume while keeping any manual entries
    (
        db.query(UserSkill)
        .filter(
            UserSkill.user_id == user_id,
            UserSkill.resume_id == resume.id,
            UserSkill.source == "nlp_extraction",
        )
        .delete(synchronize_session=False)
    )
    db.flush()

    existing_manual = {
        us.skill_id
        for us in db.query(UserSkill)
        .filter(UserSkill.user_id == user_id, UserSkill.resume_id == resume.id)
        .all()
    }

    persisted: List[Dict[str, Any]] = []
    for item in extraction["skills"]:
        skill_obj = catalog.get(item["normalized_name"])
        if not skill_obj:
            continue
        if skill_obj.id not in existing_manual:
            db.add(
                UserSkill(
                    user_id=user_id,
                    resume_id=resume.id,
                    skill_id=skill_obj.id,
                    proficiency_level="detected",
                    confidence=float(item["confidence"]),
                    source="nlp_extraction",
                )
            )
        persisted.append(
            {
                "id": skill_obj.id,
                "name": skill_obj.name,
                "normalized_name": skill_obj.normalized_name,
                "category": skill_obj.category,
                "confidence": float(item["confidence"]),
            }
        )

    parsed_copy = dict(resume.parsed_data or {})
    parsed_copy["technical_skills"] = extraction["technical_skills"]
    parsed_copy["soft_skills"] = extraction["soft_skills"]
    resume.parsed_data = parsed_copy
    db.add(resume)

    if record_history:
        db.add(
            AnalysisHistory(
                user_id=user_id,
                resume_id=resume.id,
                analysis_type="skill_extraction",
                summary=(
                    f"Extracted {extraction['total_detected']} skills from "
                    f"{resume.original_filename}."
                ),
                metadata_json={
                    "total_skills": extraction["total_detected"],
                    "categories": {
                        k: len(v) for k, v in extraction["by_category"].items() if v
                    },
                },
            )
        )

    db.commit()
    db.refresh(resume)

    return {
        "resume_id": resume.id,
        "skills": persisted,
        "by_category": extraction["by_category"],
        "technical_skills": extraction["technical_skills"],
        "soft_skills": extraction["soft_skills"],
        "total_detected": extraction["total_detected"],
    }
