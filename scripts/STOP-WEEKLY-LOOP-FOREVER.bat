@echo off
setlocal
REM One-click permanent stop for Tales of a Young Investor weekly loop.
REM Safe to run anytime; does not need AI.

echo Stopping any Tales/YoungInvestor weekly scheduled tasks...
schtasks /Delete /TN "TalesOfaYoungInvestor_WeeklyDigest" /F >nul 2>&1
schtasks /Delete /TN "TalesOfaYoungInvestor_Weekly" /F >nul 2>&1
schtasks /Delete /TN "YoungInvestor_WeeklyDigest" /F >nul 2>&1
schtasks /Delete /TN "YoungInvestor_Weekly" /F >nul 2>&1
schtasks /Delete /TN "TalesOfaYoungInvestor" /F >nul 2>&1

cd /d "%~dp0"
echo DISABLED permanently by site owner request.> WEEKLY_LOOP_DISABLED.flag
echo Do not create Windows Task Scheduler jobs.>> WEEKLY_LOOP_DISABLED.flag
echo Do not run weekly digest automation.>> WEEKLY_LOOP_DISABLED.flag

echo.
echo DONE.
echo - Scheduled tasks for weekly digests: removed (if they existed)
echo - Kill-switch flag written: scripts\WEEKLY_LOOP_DISABLED.flag
echo - run-weekly-update.bat and update_weekly_digests.py will refuse to run
echo.
exit /b 0
