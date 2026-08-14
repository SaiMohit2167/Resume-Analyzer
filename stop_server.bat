@echo off
REM ============================================================
REM  stop_server.bat — Stop the background Smart Resume Analyzer
REM ============================================================
cd /d "%~dp0"

if not exist server.pid (
    echo No server PID file found. The server may not be running.
    exit /b 0
)

for /f %%i in (server.pid) do (
    taskkill /PID %%i /F >NUL 2>&1
    if not errorlevel 1 (
        echo Server stopped (PID %%i).
    ) else (
        echo Server process not found (PID %%i). It may already be stopped.
    )
)

del server.pid >NUL 2>&1
echo.
pause