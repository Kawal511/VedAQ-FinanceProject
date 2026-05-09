@echo off
REM Start VEDAQ API Server
echo Starting VEDAQ API Server...
cd /d "%~dp0"
uvicorn scripts.api_server:app --host 0.0.0.0 --port 8000
