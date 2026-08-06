@echo off
setlocal
REM Install a Windows Task Scheduler job that runs the digest updater every Monday 09:00.
REM Run this bat once (as your normal user is enough for a user-level task).

cd /d "%~dp0.."
set "ROOT=%CD%"
set "TASK_NAME=TalesOfaYoungInvestor_WeeklyDigest"
set "SCRIPT=%ROOT%\scripts\run-weekly-update.bat"

if not exist "%SCRIPT%" (
  echo ERROR: missing %SCRIPT%
  pause
  exit /b 1
)

echo Creating scheduled task: %TASK_NAME%
echo Will run every Monday at 09:00 local time:
echo   %SCRIPT%
echo.

schtasks /Create /F /TN "%TASK_NAME%" /SC WEEKLY /D MON /ST 09:00 /TR "\"%SCRIPT%\"" /RL LIMITED
if errorlevel 1 (
  echo.
  echo Could not create task. Try running Command Prompt as Administrator, or create the task manually in Task Scheduler.
  pause
  exit /b 1
)

echo.
echo Task installed.
echo To run now for a test:
echo   schtasks /Run /TN "%TASK_NAME%"
echo To remove later:
echo   schtasks /Delete /TN "%TASK_NAME%" /F
echo.
pause
