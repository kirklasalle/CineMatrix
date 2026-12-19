@echo off
title CineMatrix Pre-Vis Studio - Local Production Server
echo ===============================================================================
echo   CINEMATRIX AI DIRECTOR PRE-VISUALIZATION STUDIO (LOCAL PRODUCTION MODE)
echo ===============================================================================
echo.
echo [1/3] Verifying Python backend environment...
cd backend
python -c "import fastapi, uvicorn; print('FastAPI/Uvicorn runtime verified.')"

echo.
echo [2/3] Checking SQLite database...
if not exist "database\storyboard.db" (
    echo Initializing database\storyboard.db...
)

echo.
echo [3/3] Launching CineMatrix on 127.0.0.1:8000 (this machine only)...
echo Access locally: http://127.0.0.1:8000
echo The API has no authentication and is intentionally not exposed to the network.
echo.
python -m uvicorn main:app --host 127.0.0.1 --port 8000 --workers 1
pause
