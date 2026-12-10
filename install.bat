@echo off
setlocal
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
  echo [X] Python 3.8+ not found. Install Python and add it to PATH.
  pause
  exit /b 1
)
python install.py %*
set RC=%ERRORLEVEL%
if not "%RC%"=="0" echo [X] Install failed. See messages above.
echo.
pause
exit /b %RC%
