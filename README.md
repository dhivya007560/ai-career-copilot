# AI Career Copilot — Intelligent Resume Analyzer & Job Recommendation Platform

An AI-powered career guidance, resume intelligence, and campus-placement platform built with **React, Vite, Tailwind CSS, Recharts, FastAPI, SQLAlchemy, Alembic, PostgreSQL (with SQLite local fallback), spaCy, and Sentence Transformers (`all-MiniLM-L6-v2`)**.

> **Transparency & Methodology Notes:**
> - **Compatibility Scores** are AI-assisted alignment estimates combining skill coverage, semantic similarity, education relevance, and experience relevance — **not hiring probabilities**.
> - **Sample Jobs** in `datasets/jobs.csv` are **curated benchmark role descriptions** for skill gap diagnostics — **not live job vacancies**.

---

## 1. Project Overview & Key Features

AI Career Copilot helps college students and early-career job seekers evaluate their resumes against industry roles, quantify skill gaps, and follow structured learning roadmaps:

1. **JWT Authentication & Strict User Isolation:** Secure registration/login (`bcrypt` hashing + HS256 JWT tokens) ensuring each user only accesses their own private resumes, matches, roadmaps, and analytics.
2. **Resume Upload & Verification:** Upload `.pdf` (`PyMuPDF`) and `.docx` (`python-docx`) resumes with extension, MIME type, magic-byte, and 5 MB size validation. Extracts contact info, summary, education, projects, experience, and certifications for interactive user verification and editing.
3. **NLP Skill Extraction:** `spaCy` (`en_core_web_sm`) `PhraseMatcher`, lemmatization, boundary-safe symbolic matching (`C++`, `C#`, `Node.js`, `CI/CD`), and synonym normalization across **8 categories**: Programming Languages, Data Science, Machine Learning, Deep Learning, Web Development, Database, Cloud Computing, and Soft Skills.
4. **Semantic Job Matching & Recommendations:** Uses `all-MiniLM-L6-v2` 384-dimensional embeddings and cosine similarity alongside configurable weighted scoring:
   - Required Skill Coverage: **50%**
   - Semantic Similarity: **30%**
   - Education Relevance: **10%**
   - Experience Relevance: **10%**
5. **Skill Gap Diagnostics:** Compares candidate skills against role requirements to highlight matching, missing, important, and optional skills with radar charts and improvement suggestions.
6. **Personalized Learning Roadmaps:** Generates ordered learning steps with curated official resource links and persistent step completion tracking.
7. **Career Analytics Dashboard:** Live Recharts visualizations (`BarChart`, `RadarChart`, `AreaChart`) and KPIs computed directly from database records.

---

## 2. Technology Stack

| Layer | Technologies |
|---|---|
| **Frontend** | React 18, Vite 5, Tailwind CSS 3, React Router DOM 6, Axios, Recharts 2, Lucide React |
| **Backend** | Python 3.11, FastAPI, Uvicorn, Pydantic v2, Pydantic Settings, SQLAlchemy 2, Alembic |
| **AI / ML** | spaCy (`en_core_web_sm`), Sentence Transformers (`all-MiniLM-L6-v2`), PyTorch, Scikit-learn, NumPy, Pandas |
| **Resume Parsing** | PyMuPDF (`pymupdf`), `python-docx` |
| **Database** | PostgreSQL (Primary Production, `psycopg2-binary`), SQLite (Local Development/Pytest Fallback) |
| **Security** | `bcrypt` password hashing, `python-jose` JWT, CORS middleware, magic-byte upload validation |
| **Testing** | Pytest, HTTPX, Vitest, React Testing Library, Playwright (Edge E2E) |

---

## 3. Architecture

```mermaid
flowchart LR
  UI["React + Vite + Tailwind + Recharts (12 Pages)"] -->|Axios + JWT Bearer| API["FastAPI REST API"]
  API --> Auth["JWT Auth & User Isolation"]
  API --> Parser["PyMuPDF / python-docx + Preprocessing"]
  API --> ML["ML Pipeline (/ml)"]
  ML --> SpaCy["spaCy Skill Extractor (8 Categories)"]
  ML --> MiniLM["all-MiniLM-L6-v2 + Cosine Similarity"]
  API --> ORM["SQLAlchemy 2 + Alembic"]
  ORM --> DB[("PostgreSQL (Primary) / SQLite (Local Fallback)")]
```

### Folder Structure
```text
AI CAREER COPILOT/
├── frontend/                 # React + Vite + Tailwind + Recharts UI + vercel.json
├── backend/
│   ├── alembic/              # Portable PostgreSQL & SQLite schema migrations
│   ├── app/
│   │   ├── database/         # Connection engine & idempotent CSV seeder
│   │   ├── models/           # 11 SQLAlchemy ORM tables
│   │   ├── routes/           # Auth, Resume, Analysis, Jobs, Roadmap, Dashboard
│   │   ├── schemas/          # Pydantic request/response schemas
│   │   ├── services/         # Resume parser, skill, matching, roadmap services
│   │   └── utils/            # Security & auth dependencies
│   ├── tests/                # Pytest test suite
│   └── requirements.txt
├── ml/                       # preprocessing.py, skill_extractor.py, matcher.py, evaluation.py
├── datasets/                 # skills.csv, jobs.csv, job_skills.csv, skill_eval.json
├── docs/                     # architecture.md & UI screenshots
├── .env.example              # Environment template (placeholders only)
├── .gitignore
├── render.yaml               # Render backend + PostgreSQL blueprint
└── start_project.bat         # Windows startup script
```

### Database Schema (11 Tables)
`users`, `resumes`, `skills`, `user_skills`, `jobs`, `job_skills`, `job_matches`, `saved_jobs`, `learning_roadmaps`, `learning_progress`, `analysis_history`.

---

## 4. Screenshots

### Landing Page
![Landing Page](docs/screenshots/landing.png)

### Career Dashboard
![Dashboard](docs/screenshots/dashboard.png)

### Resume Analyzer & Verification
![Resume Analyzer](docs/screenshots/resume_analyzer.png)

### Job Recommendations & Scoring Breakdown
![Job Recommendations](docs/screenshots/job_recommendations.png)

### Career Analytics (Recharts)
![Career Analytics](docs/screenshots/career_analytics.png)

---

## 5. Installation & Running Locally on Windows

### Prerequisites
- Python 3.11+
- Node.js 20+ & npm
- Optional for local PostgreSQL mode: PostgreSQL 16/17/18

### Step 1: Clone & Backend Setup
```powershell
cd "E:\PROJECT\AI CAREER COPILOT"
python -m venv .venv
.\.venv\Scripts\pip.exe install -r backend\requirements.txt
.\.venv\Scripts\python.exe -m spacy download en_core_web_sm
copy .env.example .env
```

Generate a strong JWT secret and update `JWT_SECRET_KEY` in `.env`:
```powershell
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(32))"
```

### Step 2: Database Setup (PostgreSQL Production vs. SQLite Fallback)
- **SQLite Local Fallback (default in `.env.example`):**
  ```env
  DATABASE_URL=sqlite:///./ai_career_copilot.db
  ```
- **PostgreSQL Production Setup:**
  1. Create database `ai_career_copilot` in PostgreSQL:
     ```sql
     CREATE DATABASE ai_career_copilot;
     ```
  2. Set `DATABASE_URL` in `.env`:
     ```env
     DATABASE_URL=postgresql+psycopg2://<db_user>:<db_password>@localhost:5432/ai_career_copilot
     ```
     *(Both `postgres://` and `postgresql://` URLs are automatically normalized to `postgresql+psycopg2://`.)*

### Step 3: Migrate & Seed Database
```powershell
cd "E:\PROJECT\AI CAREER COPILOT\backend"
..\.venv\Scripts\alembic.exe upgrade head
..\.venv\Scripts\python.exe -m app.database.seed
```

### Step 4: Run Backend & Frontend
- **Quick Start (Windows):** Run `start_project.bat` from `E:\PROJECT\AI CAREER COPILOT`.
- **Manual Start:**
  - **Terminal 1 (FastAPI Backend):**
    ```powershell
    cd "E:\PROJECT\AI CAREER COPILOT\backend"
    ..\.venv\Scripts\uvicorn.exe app.main:app --reload --host 127.0.0.1 --port 8000
    ```
  - **Terminal 2 (React Frontend):**
    ```powershell
    cd "E:\PROJECT\AI CAREER COPILOT\frontend"
    npm install
    npm run dev
    ```
- **Access in Browser:**
  - Frontend UI: `http://localhost:5173`
  - Swagger Docs (when `DEBUG=true`): `http://127.0.0.1:8000/docs`

---

## 6. Security Controls

- **JWT Secret Enforcement:** In `APP_ENV=production`, startup validation (`backend/app/config.py` + `lifespan` in `main.py`) rejects empty, placeholder (`change_this*`, `replace_with*`), or short (`< 32` chars) `JWT_SECRET_KEY` values.
- **Password Security:** `bcrypt` salted hashing; plaintext passwords are never stored or returned.
- **CORS Hardening:** `CORS_ORIGINS` strips trailing slashes and ignores wildcard `*` in `production` mode when `allow_credentials=True`.
- **Upload Protection:** Enforces `.pdf`/`.docx` extensions, MIME allowlist, magic-byte inspection (`%PDF-` / DOCX `word/document.xml`), 5 MB max size, UUID-randomized filenames inside `UPLOAD_DIR`, and path-containment checks on deletion.
- **Production API Docs:** `/docs` and `/redoc` are disabled automatically when `APP_ENV=production` and `DEBUG=false`.

---

## 7. API Documentation

Protected endpoints require `Authorization: Bearer <access_token>`.

| Category | Method & Endpoint | Purpose |
|---|---|---|
| System | `GET /`, `GET /health` | Service metadata & DB health check |
| Auth | `POST /auth/register`, `POST /auth/login` | Register or login and receive JWT |
| Auth | `GET /auth/me`, `PUT /auth/me` | View or update candidate profile |
| Resume | `POST /resume/upload` | Upload PDF/DOCX (`multipart/form-data`, key `file`) |
| Resume | `GET /resume/list`, `GET /resume/{id}`, `PUT /resume/{id}`, `DELETE /resume/{id}` | List, view, verify/correct fields, or delete |
| Analysis | `POST /analyze/skills` | Extract & categorize skills from `resume_id` or `text` |
| Analysis | `POST /analyze/match` | Compute weighted score between `resume_id` and `job_id` |
| Analysis | `GET /analyze/gaps?resume_id=1&job_id=1` | Skill gap breakdown & improvement tips |
| Analysis | `GET /analyze/history` | User's chronological analysis log |
| Jobs | `GET /jobs?q=...`, `GET /jobs/{id}` | List/filter sample jobs & view requirements |
| Jobs | `POST /jobs/recommend` | Rank sample roles via `all-MiniLM-L6-v2` + weights |
| Jobs | `POST /jobs/save`, `DELETE /jobs/save/{job_id}`, `GET /jobs/saved` | Bookmark and list saved roles |
| Roadmap | `POST /roadmap/generate`, `GET /roadmap`, `PATCH /roadmap/progress` | Generate roadmaps & toggle topic completion |
| Dashboard | `GET /dashboard/stats`, `GET /dashboard/analytics` | Real DB KPIs & Recharts chart datasets |

---

## 8. Testing & Model Evaluation

```powershell
# 1. Backend Pytest suite (18 tests)
cd "E:\PROJECT\AI CAREER COPILOT"
.\.venv\Scripts\pytest.exe backend/tests/ -v

# 2. Frontend Vitest & production build
cd "E:\PROJECT\AI CAREER COPILOT\frontend"
npm test
npm run build

# 3. NLP skill extraction evaluation (Precision / Recall / F1)
cd "E:\PROJECT\AI CAREER COPILOT"
.\.venv\Scripts\python.exe -c "import json; from ml.evaluation import evaluate_skill_extraction; print(json.dumps(evaluate_skill_extraction(), indent=2))"
```

---

## 9. Production Deployment Guide (Vercel + Render + PostgreSQL)

### Part A: Backend & PostgreSQL on Render (`render.yaml`)
1. Push this repository to GitHub (verify `.env`, `*.db`, `.venv/`, `backend/uploads/*`, and `frontend/node_modules/` are ignored).
2. In Render, create a **Blueprint** from your GitHub repo using `render.yaml`. Both `ai-career-copilot-api` (`web`) and `ai-career-copilot-db` (`PostgreSQL`) are configured with `plan: free` *(note: Render may still request billing verification depending on workspace or account requirements)*:
   - **Build Command:** `pip install -r backend/requirements.txt && python -m spacy download en_core_web_sm`
   - **Start Command:** `cd backend && alembic upgrade head && python -m app.database.seed && uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - **Health Check Path:** `/health`
3. When prompted for `CORS_ORIGINS`, enter your Vercel frontend URL (without a trailing slash, e.g. `https://your-app.vercel.app`). `JWT_SECRET_KEY` and `DATABASE_URL` are auto-configured by `render.yaml`, alongside `OMP_NUM_THREADS=1`, `MKL_NUM_THREADS=1`, and `TOKENIZERS_PARALLELISM=false` to keep PyTorch/HuggingFace memory usage minimal.
4. **Render Free-Tier Limitations:**
   - **512 MB RAM / ~0.1 CPU Limit (Web Service):** Free web services have 512 MB RAM. Because this backend uses `spaCy`, `PyTorch`, and `all-MiniLM-L6-v2` (loaded lazily on match/recommendation requests), peak RAM usage can approach the 512 MB ceiling under concurrent traffic.
   - **Inactivity Spin-Down & Cold Starts:** Free web services sleep after **15 minutes** of inactivity; the next request experiences a **~50–60 second cold start** while the container and ML models reload (750 free instance hours/month per workspace).
   - **Temporary / Ephemeral File Storage:** Render does **not** allow persistent disks on `plan: free` services. Uploaded PDF/DOCX files stored in `backend/uploads/` are temporary and lost on restart or redeploy *(extracted text, `parsed_data`, skills, matches, roadmaps, and history remain persisted in PostgreSQL)*. For persistent original file storage, upgrade to a paid plan with a Render Persistent Disk (`/var/data/uploads`) or use S3/Cloudflare R2.
   - **30-Day PostgreSQL Expiration:** Newly created Render Free PostgreSQL databases **expire after 30 days** (with a 14-day grace period before deletion unless upgraded), are limited to **1 GB storage**, **256 MB RAM**, **1 free database per workspace**, and include **no automated backups**.

### Part B: Frontend on Vercel (`frontend/vercel.json`)
1. Import the GitHub repository in Vercel and set **Root Directory** to `frontend`.
2. Build settings:
   - **Framework Preset:** Vite
   - **Build Command:** `npm run build`
   - **Output Directory:** `dist`
3. Add Environment Variable in Vercel:
   - `VITE_API_BASE_URL=https://<your-render-backend>.onrender.com`
4. `frontend/vercel.json` automatically rewrites client routes (`/(.*)` → `/index.html`). After Vercel deploys, copy your Vercel URL into `CORS_ORIGINS` on Render (no trailing slash).

---

## 10. Verification Status

- **Verified Locally:** Auth, PDF/DOCX parsing & security checks, spaCy skill extraction (Micro F1 `0.9815`), `all-MiniLM-L6-v2` embeddings & weighted recommendations, skill gap diagnostics, learning roadmaps, DB-backed dashboard analytics, offline PostgreSQL Alembic DDL (`alembic upgrade head --sql`), 18/18 Pytest tests, 3/3 Vitest tests, Vite production build, and 18/18 live Edge browser checks across all 12 pages (desktop + mobile `390×844`).
- **Pending Live Verification:** Live PostgreSQL server execution (PostgreSQL is not installed on this local Windows machine) and live cloud deployment on Render/Vercel.
