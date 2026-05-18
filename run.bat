@echo off
setlocal EnableDelayedExpansion
title HydroSmart - Water Delivery System

cd /d "%~dp0"
echo.
echo ========================================
echo   HydroSmart - Starting Application
echo ========================================
echo.

REM Check Python
where python >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH.
    echo Please install Python 3.10+ from https://www.python.org/downloads/
    echo Make sure to check "Add Python to PATH" during installation.
    pause
    exit /b 1
)

for /f "tokens=*" %%i in ('python --version 2^>^&1') do set PYVER=%%i
echo [OK] Found !PYVER!

REM Create virtual environment if missing
if not exist "venv\Scripts\activate.bat" (
    echo [INFO] Creating virtual environment...
    python -m venv venv
    if errorlevel 1 (
        echo [ERROR] Failed to create virtual environment.
        pause
        exit /b 1
    )
    echo [OK] Virtual environment created.
)

REM Activate venv
call venv\Scripts\activate.bat
if errorlevel 1 (
    echo [ERROR] Failed to activate virtual environment.
    pause
    exit /b 1
)
echo [OK] Virtual environment activated.

REM Upgrade pip and install dependencies
echo [INFO] Installing / updating dependencies...
python -m pip install --upgrade pip --quiet
pip install -r requirements.txt --quiet
if errorlevel 1 (
    echo [ERROR] Failed to install requirements.
    pause
    exit /b 1
)
echo [OK] Dependencies installed.

REM Create .env from example if missing
if not exist ".env" (
    if exist ".env.example" (
        copy .env.example .env >nul
        echo [OK] Created .env from .env.example
    )
)

REM Run migrations
echo [INFO] Running database migrations...
python manage.py migrate --noinput
if errorlevel 1 (
    echo [ERROR] Migration failed.
    pause
    exit /b 1
)
echo [OK] Database ready.

REM Collect static files
echo [INFO] Collecting static files...
python manage.py collectstatic --noinput --clear >nul 2>&1

echo.
echo ========================================
echo   Server starting at http://127.0.0.1:8000
echo   Press Ctrl+C to stop the server
echo ========================================
echo.

REM Open browser after short delay
start "" cmd /c "timeout /t 2 /nobreak >nul && start http://127.0.0.1:8000/"

REM Run development server
python manage.py runserver 127.0.0.1:8000

pause
