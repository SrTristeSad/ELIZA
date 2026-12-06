@echo off
setlocal
cd /d "%~dp0"
where node >nul 2>&1
if errorlevel 1 (
  echo Instale Node.js 22 ou superior: https://nodejs.org/
  pause
  exit /b 1
)
node -e "process.exit(Number(process.versions.node.split('.')[0]) >= 22 ? 0 : 1)"
if errorlevel 1 (
  echo Atualize o Node.js para a versao 22 ou superior.
  pause
  exit /b 1
)
echo === Testes Node.js, incluindo servidor real isolado ===
node --test
if errorlevel 1 goto fail
echo === Estatisticas do corpus ===
node tools/corpus/corpus-cli.js stats
if errorlevel 1 goto fail
where py >nul 2>&1
if not errorlevel 1 (
  py -3 -m unittest discover -s tools/translation -p "test_*.py" -v
  if errorlevel 1 goto fail
  goto done
)
where python >nul 2>&1
if not errorlevel 1 (
  python -m unittest discover -s tools/translation -p "test_*.py" -v
  if errorlevel 1 goto fail
  goto done
)
echo Python ausente: testes opcionais da traducao ignorados.
:done
echo Verificacao concluida. Execute INICIAR.bat.
pause
exit /b 0
:fail
echo Falha na verificacao. Copie a mensagem acima para diagnostico.
pause
exit /b 1
