@echo off
cd /d "%~dp0"
echo Stopping any old AI Studio server on port 5000...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :5000 ^| findstr LISTENING') do taskkill /F /PID %%a >nul 2>&1
call venv\Scripts\activate
python app.py
pause
