@echo off
REM NEXUS AI v4.0 — Startup Script
REM Uses venv Python (or packaged NexusAI.exe) and supports native or Docker Ollama.

setlocal EnableDelayedExpansion
cd /d "%~dp0"

echo ============================================================
echo  NEXUS AI v4.0 — Startup Script
echo ============================================================
echo.

REM Pick Python interpreter or packaged exe
set "PY_CMD="
if exist "venv\Scripts\python.exe" (
    set "PY_CMD=venv\Scripts\python.exe"
) else (
    where python >nul 2>&1
    if not errorlevel 1 (
        set "PY_CMD=python"
    )
)

REM Optional: start Ollama Docker container only if Docker is already running
docker ps >nul 2>&1
if not errorlevel 1 (
    echo Docker detected — checking Ollama container...
    docker ps | find "ollama" >nul 2>&1
    if errorlevel 1 (
        docker start ollama >nul 2>&1
        if errorlevel 1 (
            docker run -d --name ollama -p 11434:11434 -v ollama:/root/.ollama ollama/ollama:latest >nul 2>&1
        )
        timeout /t 3 /nobreak >nul
    )
) else (
    echo Docker not running — NEXUS will use native Ollama or Groq fallback.
)

REM Load .env.ollama only if present
if exist ".env.ollama" (
    for /f "tokens=*" %%A in ('type .env.ollama ^| findstr /v "^#" ^| findstr "="') do set "%%A"
)

if defined PY_CMD (
    echo Launching NEXUS AI via %PY_CMD%...
    "%PY_CMD%" main.py %*
) else if exist "dist\NexusAI\NexusAI.exe" (
    echo Launching packaged dist\NexusAI\NexusAI.exe...
    "dist\NexusAI\NexusAI.exe" %*
) else (
    echo ERROR: Neither Python/venv nor dist\NexusAI\NexusAI.exe was found.
    pause
    exit /b 1
)

if errorlevel 1 (
    echo.
    echo NEXUS AI exited with error code %errorlevel%.
    pause
)
