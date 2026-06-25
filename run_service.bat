@echo off
REM Run the FastAPI AI service for testing
echo Starting AI Service...

REM 1. Check if Python is in PATH
SET PYTHON_CMD=python
python --version >nul 2>&1
IF %ERRORLEVEL% EQU 0 GOTO START_SERVER

REM 2. Search common installation directories since PATH failed
echo Python not found in PATH, searching default installation folders...
FOR /D %%D IN ("%LOCALAPPDATA%\Programs\Python\Python*") DO (
    IF EXIST "%%D\python.exe" (
        SET PYTHON_CMD="%%D\python.exe"
        echo Found Python at: %%D\python.exe
        GOTO START_SERVER
    )
)

IF EXIST "C:\Python312\python.exe" SET PYTHON_CMD="C:\Python312\python.exe" & GOTO START_SERVER
IF EXIST "C:\Python311\python.exe" SET PYTHON_CMD="C:\Python311\python.exe" & GOTO START_SERVER
IF EXIST "C:\Python310\python.exe" SET PYTHON_CMD="C:\Python310\python.exe" & GOTO START_SERVER

echo.
echo [ERROR] Python is definitely not installed or could not be found.
echo To fix this:
echo 1. Go to https://www.python.org/downloads/
echo 2. Download the latest Python installer.
echo 3. IMPORTANT: When running the installer, make sure to check the box:
echo    "Add Python to PATH" at the bottom of the installation screen.
echo.
pause
exit /b 1

:START_SERVER
REM Navigate into the AI service directory where app.py and requirements live
cd ai-service

REM Install required packages automatically
echo Checking and installing dependencies...
%PYTHON_CMD% -m pip install -r requirements.txt

REM Set default port if not set
IF "%FASTAPI_PORT%"=="" SET FASTAPI_PORT=8000

REM Start the FastAPI app with uvicorn
echo Starting server on port %FASTAPI_PORT% using %PYTHON_CMD%...
%PYTHON_CMD% -m uvicorn app:app --host 0.0.0.0 --port %FASTAPI_PORT% --reload

pause
