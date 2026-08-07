@echo off
setlocal
cd /d "%~dp0.."
echo.
echo Running autonomous weekly digest update...
echo Folder: %CD%
echo.
python scripts\update_weekly_digests.py
set ERR=%ERRORLEVEL%
echo.
if %ERR% neq 0 (
  echo FAILED with exit code %ERR%
  exit /b %ERR%
)
echo SUCCESS
exit /b 0
