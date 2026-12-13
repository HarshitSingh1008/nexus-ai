@echo off
REM NEXUS AI v4.0 — Silent Launcher (uses pythonw.exe by default so no console flashes)
setlocal EnableDelayedExpansion
cd /d "%~dp0"

set "PYW_CMD="
set "PY_CMD="
if exist "venv\Scripts\pythonw.exe" set "PYW_CMD=venv\Scripts\pythonw.exe"
if exist "venv\Scripts\python.exe" set "PY_CMD=venv\Scripts\python.exe"
if not defined PY_CMD (
    where pythonw >nul 2>&1 && set "PYW_CMD=pythonw"
    where python >nul 2>&1 && set "PY_CMD=python"
)

set "CONSOL_MODE=0"
if /I "%~1"=="--console" (
    set "CONSOL_MODE=1"
    shift
)

if exist "dist\NexusAI\NexusAI.exe" (
    if "%CONSOL_MODE%"=="0" (
        start "" /B "dist\NexusAI\NexusAI.exe" %*
        exit /b 0
    ) else (
        "dist\NexusAI\NexusAI.exe" %*
        exit /b %errorlevel%
    )
)

if "%CONSOL_MODE%"=="1" if defined PY_CMD (
    "%PY_CMD%" main.py --ui-mode web %*
    exit /b %errorlevel%
)

if defined PYW_CMD (
    start "" /B "%PYW_CMD%" -m nexus_ui.tray_launcher %*
    exit /b 0
)

if defined PY_CMD (
    start "" /B "%PY_CMD%" main.py --ui-mode web %*
    exit /b 0
)

echo ERROR: Neither Python/venv nor dist\NexusAI\NexusAI.exe was found.
pause
exit /b 1
