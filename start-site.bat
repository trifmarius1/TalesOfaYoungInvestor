@echo off
setlocal EnableExtensions
REM Always serve the folder that contains this .bat file (the website).
REM Use "%~dp0." so a trailing backslash does not break quoting on Windows.

set "SITE_DIR=%~dp0."
cd /d "%SITE_DIR%"

if not exist "%SITE_DIR%\index.html" (
  echo ERROR: index.html not found.
  echo Folder: %SITE_DIR%
  pause
  exit /b 1
)

echo.
echo  ============================================
echo   Tales of a Young Investor
echo  ============================================
echo.
echo  Serving folder:
echo      %CD%
echo.
echo  Open in your browser (http only, not https):
echo.
echo      http://127.0.0.1:8080/index.html
echo.
echo  Or:
echo      http://127.0.0.1:8080/
echo.
echo  If you see 404 or wrong folders:
echo   1) Close ALL other python / server windows
echo   2) Run this start-site.bat again
echo.
echo  Press Ctrl+C to stop.
echo  ============================================
echo.

python -m http.server 8080 --bind 127.0.0.1 --directory "%SITE_DIR%"
if errorlevel 1 (
  echo.
  echo Retrying with a simpler command...
  cd /d "%SITE_DIR%"
  python -m http.server 8080 --bind 127.0.0.1
)
if errorlevel 1 (
  echo.
  echo Python failed. Install Python and ensure it is on PATH.
  pause
)
