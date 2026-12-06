@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>&1
if errorlevel 1 (
  echo Use Python 3.10 ou superior: python research/hybrid/pipeline.py --help
  pause
  exit /b 1
)
py -3 research/hybrid/pipeline.py %*
exit /b %ERRORLEVEL%
