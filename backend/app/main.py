"""FastAPI application entry point for AI Career Copilot."""

from contextlib import asynccontextmanager
import sys
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

# Ensure project root is importable for the shared /ml package
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.config import get_settings
from app.database.connection import check_db_connection, get_db
from app.routes.analysis import router as analysis_router
from app.routes.auth import router as auth_router
from app.routes.dashboard import router as dashboard_router
from app.routes.jobs import router as jobs_router
from app.routes.resume import router as resume_router
from app.routes.roadmap import router as roadmap_router

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize required runtime directories and validate production security on startup."""
    _ = settings.resolved_upload_dir
    _ = settings.jwt_secret
    yield


_enable_docs = settings.DEBUG or settings.APP_ENV.lower() != "production"

app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="Intelligent Resume Analyzer, Skill Gap Diagnostics, and Job Recommendation Platform",
    docs_url="/docs" if _enable_docs else None,
    redoc_url="/redoc" if _enable_docs else None,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(resume_router)
app.include_router(analysis_router)
app.include_router(jobs_router)
app.include_router(roadmap_router)
app.include_router(dashboard_router)


@app.get("/", tags=["System"])
def read_root():
    """Root API metadata endpoint."""
    return {
        "application": settings.APP_NAME,
        "status": "running",
        "environment": settings.APP_ENV,
        "docs": "/docs",
    }


@app.get("/health", tags=["System"])
def health_check(db: Session = Depends(get_db)):
    """Verify API and database connectivity."""
    try:
        db_status = check_db_connection(db)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Database health check failed: {exc}",
        ) from exc

    return {
        "status": "healthy",
        "database": db_status,
    }
