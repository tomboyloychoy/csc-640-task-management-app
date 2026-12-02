@echo off
setlocal
cd /d "%~dp0"

set "PYTHON=python"
where py >nul 2>nul
if not errorlevel 1 (
    py -3.12 --version >nul 2>nul
    if not errorlevel 1 set "PYTHON=py -3.12"
)

%PYTHON% -c "import sys; raise SystemExit(0 if sys.version_info[:2] == (3, 12) else 1)" >nul 2>nul
if errorlevel 1 (
    echo ERROR: Python 3.12 is required. Install Python 3.12 and make it available on PATH.
    goto failed
)

if not exist ".venv\Scripts\python.exe" (
    echo Creating the Python 3.12 virtual environment...
    %PYTHON% -m venv .venv
    if errorlevel 1 goto failed
)

".venv\Scripts\python.exe" -c "import sys; raise SystemExit(0 if sys.version_info[:2] == (3, 12) else 1)" >nul 2>nul
if errorlevel 1 (
    echo ERROR: The existing .venv does not use Python 3.12. Recreate it using the README instructions.
    goto failed
)

echo Checking runtime dependencies...
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto failed

if not exist ".env" (
    if not exist ".env.example" (
        echo ERROR: .env.example is missing.
        goto failed
    )
    copy ".env.example" ".env" >nul
    if errorlevel 1 goto failed
    echo Created .env from .env.example. Review its settings before using the app beyond local development.
)

echo Starting Tamana at http://127.0.0.1:8000
".venv\Scripts\python.exe" -m uvicorn app.main:app --reload --env-file .env
exit /b %errorlevel%

:failed
echo Tamana could not start. See the error above.
pause
exit /b 1
