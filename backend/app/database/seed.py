"""Idempotent database seeder for canonical skills and curated sample jobs."""

import csv
from pathlib import Path
import sys
from typing import Dict

from sqlalchemy.orm import Session

from app.config import PROJECT_ROOT

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.database.connection import Base, SessionLocal, engine
from app.models.job import Job, JobSkill
from app.services.skill_service import sync_skills_catalog

JOBS_CSV_PATH = PROJECT_ROOT / "datasets" / "jobs.csv"
JOB_SKILLS_CSV_PATH = PROJECT_ROOT / "datasets" / "job_skills.csv"


def seed_database(db: Session) -> Dict[str, int]:
    """Seed skills, sample jobs, and job_skills idempotently from /datasets CSVs."""
    skills_by_norm = sync_skills_catalog(db)
    skills_by_name = {s.name.lower(): s for s in skills_by_norm.values()}

    existing_jobs = {(j.title, j.company): j for j in db.query(Job).all()}
    csv_id_to_job: Dict[int, Job] = {}
    jobs_created = 0

    with JOBS_CSV_PATH.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            csv_id = int(row["id"])
            title = row["title"].strip()
            company = row["company"].strip()
            key = (title, company)

            if key in existing_jobs:
                job_obj = existing_jobs[key]
            else:
                job_obj = Job(
                    title=title,
                    company=company,
                    location=row["location"].strip(),
                    description=row["description"].strip(),
                    education_requirement=row["education_requirement"].strip(),
                    experience_requirement=row["experience_requirement"].strip(),
                    min_experience_years=float(row.get("min_experience_years") or 0.0),
                    is_sample=str(row.get("is_sample", "true")).lower() == "true",
                )
                db.add(job_obj)
                db.flush()
                existing_jobs[key] = job_obj
                jobs_created += 1

            csv_id_to_job[csv_id] = job_obj

    existing_job_skills = {
        (js.job_id, js.skill_id) for js in db.query(JobSkill).all()
    }
    job_skills_created = 0

    with JOB_SKILLS_CSV_PATH.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            csv_job_id = int(row["job_id"])
            skill_name = row["skill_name"].strip().lower()
            job_obj = csv_id_to_job.get(csv_job_id)
            skill_obj = skills_by_name.get(skill_name)
            if not job_obj or not skill_obj:
                continue

            pair = (job_obj.id, skill_obj.id)
            if pair not in existing_job_skills:
                db.add(
                    JobSkill(
                        job_id=job_obj.id,
                        skill_id=skill_obj.id,
                        importance=row["importance"].strip().lower(),
                        weight=float(row.get("weight") or 1.0),
                    )
                )
                existing_job_skills.add(pair)
                job_skills_created += 1

    db.commit()
    return {
        "total_skills": len(skills_by_norm),
        "jobs_created": jobs_created,
        "total_jobs": len(existing_jobs),
        "job_skills_created": job_skills_created,
    }


def ensure_jobs_seeded(db: Session) -> None:
    """Seed sample jobs automatically if the jobs table is empty."""
    if db.query(Job.id).first() is None:
        seed_database(db)


if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as session:
        summary = seed_database(session)
        print("Database seeded:", summary)
