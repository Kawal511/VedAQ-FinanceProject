@echo off
REM Quick setup script for Windows

echo Setting up Quantitative Trading Database...

REM Check Docker
docker --version >nul 2>&1
if errorlevel 1 (
    echo Docker is not installed. Please install Docker Desktop first.
    exit /b 1
)

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo Python is not installed.
    exit /b 1
)

echo Prerequisites check passed

REM Create virtual environment
echo Creating virtual environment...
python -m venv .venv
call .venv\Scripts\activate.bat

REM Install dependencies
echo Installing Python dependencies...
pip install -r requirements.txt

REM Start Docker containers
echo Starting Docker containers...
docker-compose up -d

REM Wait for database
echo Waiting for database to be ready...
timeout /t 10 /nobreak >nul

REM Initialize schema
echo Initializing database schema...
docker exec -i timescaledb psql -U postgres -d quant_db < quant_db_schema.sql

echo.
echo Setup complete!
echo.
echo Next steps:
echo 1. Activate virtual environment: .venv\Scripts\activate
echo 2. Ingest data: python scripts\ingest_equity_data.py
echo 3. Calculate features: python scripts\calculate_features.py
echo.
echo Database connection:
echo   - Host: localhost
echo   - Port: 5432
echo   - Database: quant_db
echo   - User: postgres
echo   - Password: postgres
echo.
echo pgAdmin URL: http://localhost:5050
echo   - Email: admin@example.com
echo   - Password: admin_password_2026

pause
