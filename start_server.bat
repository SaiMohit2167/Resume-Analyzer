@echo off
REM ============================================================
REM  start_server.bat — Launch Smart Resume Analyzer in background
REM  Runs the production server (Waitress) detached from this
REM  console, so it keeps running after you close the terminal.
REM ============================================================
cd /d "%~dp0"

REM Check if already running
if exist server.pid (
    for /f %%i in (server.pid) do (
        tasklist /FI "PID eq %%i" 2>NUL | findstr /I "pythonw.exe" >NUL
        if not errorlevel 1 (
            echo Server is already running (PID %%i).
            echo Open http://localhost:5000 in your browser.
            exit /b 0
        )
    )
)

REM Launch the server detached using pythonw (no console window)
powershell -NoProfile -Command "$p = Start-Process -FilePath 'pythonw.exe' -ArgumentList 'run_server.py' -WorkingDirectory '%~dp0' -WindowStyle Hidden -PassThru; $p.Id | Out-File -FilePath 'server.pid' -Encoding ascii"

echo Smart Resume Analyzer started in the background.
echo It will keep running even after you close this window.
echo.
echo   Open:  http://localhost:5000
echo   Stop:  run stop_server.bat
echo.
pause