@echo off
cd /d "%~dp0"
set "PYTHONPATH=%~dp0.packages"
set "PY=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
if not exist "%PY%" set "PY=python"
"%PY%" -c "import fastapi,uvicorn" 2>nul
if errorlevel 1 "%PY%" -m pip install --target .packages -r requirements.txt
echo Open http://127.0.0.1:8000
"%PY%" -m uvicorn src.api.main:app --host 127.0.0.1 --port 8000
pause
