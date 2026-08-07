@echo off
REM Optional helper to REMOVE the weekly schedule (not used while automation is enabled).
REM To re-enable automation later, run: install-weekly-task.bat
echo This helper can delete the weekly task if you ever want it OFF again.
echo.
echo To DELETE the weekly task now:
echo   schtasks /Delete /TN "TalesOfaYoungInvestor_WeeklyDigest" /F
echo.
echo To INSTALL it again:
echo   scripts\install-weekly-task.bat
echo.
exit /b 0
