@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>&1
if not errorlevel 1 (
  if "%~1"=="" (py -3 -m studio.pipeline --help) else (py -3 -m studio.pipeline %*)
  exit /b
)
where python >nul 2>&1
if errorlevel 1 (
  echo Instale Python 3.10 ou superior.
  pause
  exit /b 1
)
if "%~1"=="" (python -m studio.pipeline --help) else (python -m studio.pipeline %*)
exit /b %ERRORLEVEL%
