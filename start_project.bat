@echo off
setlocal enabledelayedexpansion

echo ==================================================
echo   AI Career Copilot - Windows Startup Script
echo ==================================================

cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo [ERROR] Python virtual environment not found at .venv\Scripts\python.exe
    echo Please create it first: python -m venv .venv ^&^& .venv\Scripts\pip install -r backend\requirements.txt
    pause
    exit /b 1
)

if not exist ".env" (
    echo [INFO] Creating .env from .env.example...
    copy ".env.example" ".env" >nul
)

echo [1/4] Applying Alembic database migrations...
pushd backend
..\.venv\Scripts\alembic.exe upgrade head
if errorlevel 1 (
    popd
    echo [ERROR] Alembic migration failed. Check DATABASE_URL in .env.
    pause
    exit /b 1
)

echo [2/4] Seeding canonical skills and sample job database...
..\.venv\Scripts\python.exe -m app.database.seed
popd

echo [3/4] Starting FastAPI backend on http://localhost:8000 ...
start "AI Career Copilot - Backend" cmd /k "cd /d "%~dp0backend" && ..\.venv\Scripts\uvicorn.exe app.main:app --reload --host 127.0.0.1 --port 8000"

echo [4/4] Starting React Vite frontend on http://localhost:5173 ...
start "AI Career Copilot - Frontend" cmd /k "cd /d "%~dp0frontend" && npm run dev"

echo.
echo Both services are starting in separate windows:
echo   Frontend UI : http://localhost:5173
echo   Backend API : http://localhost:8000
echo   API Docs    : http://localhost:8000/docs
echo.
endlocal
