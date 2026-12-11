# AI Career Copilot — System Architecture

## 1. High-Level Overview
AI Career Copilot is a full-stack intelligent resume analysis, job matching, skill gap diagnostics, and learning roadmap platform built for college students and job seekers preparing for campus placements.

```
[React + Vite + Tailwind + Recharts]
                 │  REST API (Axios + JWT Bearer)
                 ▼
[FastAPI Backend (Pydantic + SQLAlchemy + Alembic)]
        ├── Auth & User Isolation (JWT + bcrypt)
        ├── Resume Ingestion (PyMuPDF + python-docx)
        ├── ML Pipeline (/ml)
        │     ├── preprocessing.py (text cleaning & section parsing)
        │     ├── skill_extractor.py (spaCy + normalized taxonomy)
        │     ├── matcher.py (all-MiniLM-L6-v2 + cosine similarity + weighted scoring)
        │     └── evaluation.py (Precision/Recall/F1, Precision@5/Recall@5)
        └── Persistence (PostgreSQL via SQLAlchemy)
```

## 2. Compatibility Scoring Model
All compatibility scores are transparent, reproducible estimates (not hiring probabilities):
- **Required Skill Coverage (50%)**: Weighted proportion of required (and preferred) job skills matched by extracted candidate skills.
- **Semantic Similarity (30%)**: Cosine similarity between `all-MiniLM-L6-v2` embeddings of candidate resume text and job description, scaled to 0–100.
- **Education Relevance (10%)**: Alignment between candidate degree/field and job education requirements (0–100).
- **Experience Relevance (10%)**: Alignment between candidate projects/internships/experience and job experience requirements (0–100).

## 3. Core Database Schema (11 Tables)
- `users`, `resumes`, `skills`, `user_skills`, `jobs`, `job_skills`, `job_matches`, `saved_jobs`, `learning_roadmaps`, `learning_progress`, `analysis_history`
