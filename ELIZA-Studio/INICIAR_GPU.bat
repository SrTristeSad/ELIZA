@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONUNBUFFERED=1"
if not exist ".venv-dml\Scripts\python.exe" goto missing
".venv-dml\Scripts\python.exe" -u iniciar.py %*
set "RESULT=%ERRORLEVEL%"
echo Codigo: %RESULT% - consulte studio-startup.log
pause
exit /b %RESULT%
:missing
echo Execute INSTALAR_GPU.bat primeiro.
pause
exit /b 1
