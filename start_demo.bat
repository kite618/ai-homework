@echo off
cd /d %~dp0
echo Starting KG-MHQA demo on http://127.0.0.1:8000 ...
start /b python app\server.py --port 8000
timeout /t 3 /nobreak >nul
start "" "http://127.0.0.1:8000"
echo.
echo Demo is running. Close this window to stop the server.
pause >nul
