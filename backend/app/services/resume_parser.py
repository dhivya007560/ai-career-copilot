"""Resume upload validation, safe storage, and PDF/DOCX text extraction."""

from pathlib import Path
import uuid
import zipfile

import docx
import pymupdf as fitz  # PyMuPDF
from fastapi import HTTPException, UploadFile, status

from app.config import Settings

ALLOWED_EXTENSIONS = {".pdf", ".docx"}
ALLOWED_MIME_TYPES = {
    ".pdf": {"application/pdf", "application/x-pdf", "application/octet-stream"},
    ".docx": {
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/zip",
        "application/octet-stream",
    },
}


def validate_magic_bytes(file_bytes: bytes, ext: str) -> bool:
    """Verify file magic header matches the declared extension."""
    if ext == ".pdf":
        return file_bytes.lstrip().startswith(b"%PDF-")
    if ext == ".docx":
        if not file_bytes.startswith(b"PK\x03\x04"):
            return False
        try:
            from io import BytesIO

            with zipfile.ZipFile(BytesIO(file_bytes)) as zf:
                return "word/document.xml" in zf.namelist()
        except zipfile.BadZipFile:
            return False
    return False


async def validate_and_read_resume(upload_file: UploadFile, settings: Settings) -> tuple[str, str, bytes]:
    """Validate file extension, MIME type, size, and magic bytes."""
    original_name = Path(upload_file.filename or "").name
    if not original_name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file must have a valid filename.",
        )

    ext = Path(original_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file format. Only PDF and DOCX resumes are allowed.",
        )

    content_type = (upload_file.content_type or "application/octet-stream").lower().split(";")[0].strip()
    if content_type not in ALLOWED_MIME_TYPES[ext]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid MIME type '{content_type}' for {ext} file.",
        )

    file_bytes = await upload_file.read()
    if not file_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )

    if len(file_bytes) > settings.max_upload_size_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=f"File exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB} MB.",
        )

    if not validate_magic_bytes(file_bytes, ext):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File contents do not match a valid {ext.upper()} document.",
        )

    return original_name, ext.lstrip("."), file_bytes


def save_resume_file(user_id: int, ext: str, file_bytes: bytes, settings: Settings) -> tuple[str, Path]:
    """Persist uploaded file safely using a UUID filename inside UPLOAD_DIR."""
    upload_dir = settings.resolved_upload_dir
    stored_filename = f"user_{user_id}_{uuid.uuid4().hex}.{ext}"
    dest_path = (upload_dir / stored_filename).resolve()
    if dest_path.parent != upload_dir:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid storage destination.",
        )
    dest_path.write_bytes(file_bytes)
    return stored_filename, dest_path


def delete_resume_file(file_path_str: str, settings: Settings) -> None:
    """Safely remove a stored resume file from UPLOAD_DIR if it exists."""
    upload_dir = settings.resolved_upload_dir
    candidate = Path(file_path_str).resolve()
    try:
        candidate.relative_to(upload_dir)
    except ValueError:
        return
    if candidate.is_file():
        candidate.unlink()


def extract_text_from_pdf(file_path: Path) -> str:
    """Extract text page-by-page from a PDF file using PyMuPDF."""
    text_parts: list[str] = []
    with fitz.open(file_path) as doc:
        for page in doc:
            page_text = page.get_text("text")
            if page_text:
                text_parts.append(page_text)
    return "\n".join(text_parts).strip()


def extract_text_from_docx(file_path: Path) -> str:
    """Extract paragraph and table text from a DOCX file using python-docx."""
    document = docx.Document(file_path)
    parts: list[str] = []

    for para in document.paragraphs:
        if para.text and para.text.strip():
            parts.append(para.text.strip())

    for table in document.tables:
        for row in table.rows:
            row_cells = [cell.text.strip() for cell in row.cells if cell.text and cell.text.strip()]
            if row_cells:
                parts.append(" | ".join(row_cells))

    return "\n".join(parts).strip()


def extract_resume_text(file_path: Path, file_type: str) -> str:
    """Dispatch text extraction based on validated file type."""
    if file_type == "pdf":
        text = extract_text_from_pdf(file_path)
    elif file_type == "docx":
        text = extract_text_from_docx(file_path)
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported resume file type.",
        )

    if not text.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="No readable text could be extracted from the uploaded resume.",
        )
    return text
