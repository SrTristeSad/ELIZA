@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>&1
if not errorlevel 1 goto launcher
where python >nul 2>&1
if errorlevel 1 (
  echo Instale Python 3.10 ou superior.
  pause
  exit /b 1
)
python -m unittest discover -s studio/tests -p "test_*.py" -v
goto result
:launcher
py -3 -m unittest discover -s studio/tests -p "test_*.py" -v
:result
set "RESULT=%ERRORLEVEL%"
pause
exit /b %RESULT%
