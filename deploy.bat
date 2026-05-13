@echo off
title Deploy StudyBuddy to XAMPP
color 0B

echo ============================================
echo   Deploying StudyBuddy to XAMPP
echo ============================================
echo.

set "SOURCE=%~dp0"
set "DEST=C:\xampp\htdocs\studybuddy"

:: Remove trailing backslash from SOURCE
if "%SOURCE:~-1%"=="\" set "SOURCE=%SOURCE:~0,-1%"

echo Source: %SOURCE%
echo Destination: %DEST%
echo.

:: Create destination if it doesn't exist
if not exist "%DEST%" mkdir "%DEST%"

:: Clean up old structure if it exists in destination
if exist "%DEST%\html" (
    echo Cleaning up old /html/ structure...
    rmdir "%DEST%\html" /S /Q
)

:: Copy files (exclude dev files)
echo Copying files...
xcopy "%SOURCE%\*.html" "%DEST%\" /Y /Q
xcopy "%SOURCE%\css" "%DEST%\css\" /E /Y /Q /I
xcopy "%SOURCE%\js" "%DEST%\js\" /E /Y /Q /I
xcopy "%SOURCE%\assets" "%DEST%\assets\" /E /Y /Q /I
xcopy "%SOURCE%\php\auth" "%DEST%\php\auth\" /E /Y /Q /I
xcopy "%SOURCE%\php\api" "%DEST%\php\api\" /E /Y /Q /I
xcopy "%SOURCE%\php\config" "%DEST%\php\config\" /E /Y /Q /I
xcopy "%SOURCE%\php\setup" "%DEST%\php\setup\" /E /Y /Q /I

:: Create uploads directory
if not exist "%DEST%\uploads" mkdir "%DEST%\uploads"

echo.
echo ============================================
echo   Deployment complete!
echo ============================================
echo.
echo Next steps:
echo   1. Start XAMPP (Apache + MySQL)
echo   2. Open: http://localhost/studybuddy/php/setup/install.php
echo   3. Click "Install Database"
echo   4. Open: http://localhost/studybuddy/
echo.
pause
