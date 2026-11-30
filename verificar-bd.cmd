@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Ejecuta primero python -m scripts.iniciar --solo-preparar
  pause
  exit /b 1
)
.venv\Scripts\python.exe -m scripts.verificar_bd --preparar
pause
