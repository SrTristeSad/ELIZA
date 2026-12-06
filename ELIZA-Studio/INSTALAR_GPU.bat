@echo off
setlocal
cd /d "%~dp0"
echo Ambiente separado DirectML - Python 3.12 x64
py -3.12 -m venv .venv-dml
if errorlevel 1 goto fail
".venv-dml\Scripts\python.exe" -m pip install "numpy<2" torch-directml
if errorlevel 1 goto fail
".venv-dml\Scripts\python.exe" -m studio.train hardware
if errorlevel 1 goto fail
echo Execute INICIAR_GPU.bat e selecione a placa integrada em Detectar GPUs.
pause
exit /b 0
:fail
echo Falha. Verifique Python 3.12 x64, driver DirectX 12 e conexao.
pause
exit /b 1
