@echo off
if not exist .venv (
    python -m venv .venv
)
call .venv\Scripts\activate.bat

REM Offline-safe check: skip pip install if packages are already installed in .venv
python -c "import fastapi, uvicorn, pydantic" >nul 2>&1
if errorlevel 1 (
    if exist offline_packages (
        echo Installing packages from offline_packages\ ^(no internet required^)...
        pip install --no-index --find-links=offline_packages -r backend\requirements.txt
    ) else (
        echo Installing dependencies into .venv...
        pip install -q -r backend\requirements.txt
    )
)

echo ==================================================
echo  CareConnect Localhost Server ^(Offline-Ready^)
echo  Open: http://localhost:8000
echo  Docs: http://localhost:8000/docs
echo ==================================================
uvicorn backend.main:app --host 127.0.0.1 --port 8000
pause
