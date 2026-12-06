@echo off
setlocal DisableDelayedExpansion
title ELIZA Studio - Inicializacao
cd /d "%~dp0"
if errorlevel 1 goto directory_error
set "PYTHONUTF8=1"
set "PYTHONUNBUFFERED=1"
echo ==========================================
echo ELIZA Studio 0.6.1
echo ==========================================
echo Pasta: "%CD%"
echo.
if not exist "iniciar.py" goto missing_files
if not exist "studio\visual\server.py" goto missing_files
if not exist "studio\visual\web\index.html" goto missing_files
if exist ".venv\Scripts\python.exe" goto try_venv
goto try_launcher
:try_venv
".venv\Scripts\python.exe" -c "import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)" >nul 2>&1
if errorlevel 1 goto try_launcher
set "PY=.venv\Scripts\python.exe"
set "PYARGS="
goto launch
:try_launcher
where py.exe >nul 2>&1
if errorlevel 1 goto try_python
py.exe -3 -c "import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)" >nul 2>&1
if errorlevel 1 goto try_python
set "PY=py.exe"
set "PYARGS=-3"
goto launch
:try_python
where python.exe >nul 2>&1
if errorlevel 1 goto try_python3
python.exe -c "import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)" >nul 2>&1
if errorlevel 1 goto try_python3
set "PY=python.exe"
set "PYARGS="
goto launch
:try_python3
where python3.exe >nul 2>&1
if errorlevel 1 goto missing_python
python3.exe -c "import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)" >nul 2>&1
if errorlevel 1 goto missing_python
set "PY=python3.exe"
set "PYARGS="
:launch
echo Python encontrado: %PY% %PYARGS%
"%PY%" %PYARGS% -u "iniciar.py" %*
set "RESULT=%ERRORLEVEL%"
echo.
echo Studio encerrado. Codigo: %RESULT%
echo Log: "%CD%\studio-startup.log"
goto finish
:missing_files
echo ERRO: arquivos do Studio ausentes. Extraia o ZIP inteiro antes de iniciar.
echo ERRO: arquivos do Studio ausentes.>>"studio-startup.log"
set "RESULT=2"
goto finish
:missing_python
echo ERRO: Python 3.10 ou superior nao encontrado ou nao funcional.
echo Instale em https://www.python.org/downloads/ e marque Add Python to PATH.
echo ERRO: Python 3.10 ou superior nao encontrado ou nao funcional.>>"studio-startup.log"
set "RESULT=3"
goto finish
:directory_error
echo ERRO: nao foi possivel abrir a pasta do Studio.
set "RESULT=4"
:finish
echo.
if /i "%ELIZA_STUDIO_NO_PAUSE%"=="1" exit /b %RESULT%
echo Pressione uma tecla para fechar esta janela.
pause >nul
exit /b %RESULT%
