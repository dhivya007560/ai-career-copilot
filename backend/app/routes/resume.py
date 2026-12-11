"""Resume upload, listing, detail, verification update, and secure deletion routes."""

from typing import List

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.database.connection import get_db
from app.models.resume import Resume
from app.models.roadmap import AnalysisHistory
from app.models.user import User
from app.schemas.resume import (
    ResumeDeleteResponse,
    ResumeDetailResponse,
    ResumeSummaryResponse,
    ResumeUpdateRequest,
)
from app.services.resume_parser import (
    delete_resume_file,
    extract_resume_text,
    save_resume_file,
    validate_and_read_resume,
)
from app.services.skill_service import extract_and_persist_resume_skills
from app.utils.dependencies import get_current_user
from ml.preprocessing import clean_resume_text, parse_resume_sections

router = APIRouter(prefix="/resume", tags=["Resume"])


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


@router.post("/upload", response_model=ResumeDetailResponse, status_code=status.HTTP_201_CREATED)
async def upload_resume(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    """Upload a PDF or DOCX resume, extract text, and parse structured sections."""
    original_name, file_type, file_bytes = await validate_and_read_resume(file, settings)
    stored_filename, stored_path = save_resume_file(
        user_id=current_user.id,
        ext=file_type,
        file_bytes=file_bytes,
        settings=settings,
    )

    try:
        raw_text = extract_resume_text(stored_path, file_type)
    except HTTPException:
        delete_resume_file(str(stored_path), settings)
        raise
    except Exception as exc:
        delete_resume_file(str(stored_path), settings)
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Failed to parse {file_type.upper()} document: {exc}",
        ) from exc

    cleaned_text = clean_resume_text(raw_text)
    parsed_data = parse_resume_sections(cleaned_text)

    resume = Resume(
        user_id=current_user.id,
        original_filename=original_name,
        stored_filename=stored_filename,
        file_path=str(stored_path),
        file_type=file_type,
        file_size_bytes=len(file_bytes),
        raw_text=raw_text,
        cleaned_text=cleaned_text,
        parsed_data=parsed_data,
    )
    db.add(resume)
    db.flush()

    history = AnalysisHistory(
        user_id=current_user.id,
        resume_id=resume.id,
        analysis_type="resume_upload",
        summary=f"Uploaded and parsed {original_name} ({file_type.upper()}).",
        metadata_json={"file_type": file_type, "file_size_bytes": len(file_bytes)},
    )
    db.add(history)
    db.commit()
    db.refresh(resume)

    extract_and_persist_resume_skills(
        db=db,
        user_id=current_user.id,
        resume=resume,
        record_history=False,
    )

    return ResumeDetailResponse.model_validate(resume)


@router.get("/list", response_model=List[ResumeSummaryResponse])
def list_resumes(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List all resumes owned by the authenticated user."""
    resumes = (
        db.query(Resume)
        .filter(Resume.user_id == current_user.id)
        .order_by(Resume.created_at.desc(), Resume.id.desc())
        .all()
    )
    return [ResumeSummaryResponse.model_validate(r) for r in resumes]


@router.get("/{resume_id}", response_model=ResumeDetailResponse)
def get_resume(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Retrieve a single resume owned by the authenticated user."""
    resume = _get_owned_resume(db, resume_id, current_user.id)
    return ResumeDetailResponse.model_validate(resume)


@router.put("/{resume_id}", response_model=ResumeDetailResponse)
def update_parsed_resume(
    resume_id: int,
    payload: ResumeUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Allow the user to verify and correct extracted resume information."""
    resume = _get_owned_resume(db, resume_id, current_user.id)
    updated_data = dict(resume.parsed_data or {})

    for field, value in payload.model_dump(exclude_unset=True).items():
        updated_data[field] = value

    resume.parsed_data = updated_data
    db.add(resume)
    db.commit()
    db.refresh(resume)
    return ResumeDetailResponse.model_validate(resume)


@router.delete("/{resume_id}", response_model=ResumeDeleteResponse)
def delete_resume(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    """Securely delete a resume record and its stored file on disk."""
    resume = _get_owned_resume(db, resume_id, current_user.id)
    file_path = resume.file_path
    db.delete(resume)
    db.commit()
    delete_resume_file(file_path, settings)

    return ResumeDeleteResponse(
        message="Resume deleted successfully.",
        deleted_resume_id=resume_id,
    )
