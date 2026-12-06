@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>&1
if not errorlevel 1 goto launcher
where python >nul 2>&1
if errorlevel 1 (
  echo Instale Python 3.10 ou superior: https://www.python.org/downloads/
  pause
  exit /b 1
)
python -m studio.visual.server %*
goto done
:launcher
py -3 -m studio.visual.server %*
:done
set "RESULT=%ERRORLEVEL%"
if not "%RESULT%"=="0" (
  echo O Studio nao iniciou. Confira o erro acima.
  pause
)
exit /b %RESULT%
