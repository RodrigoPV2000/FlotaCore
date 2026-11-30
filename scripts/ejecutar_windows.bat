@echo off
setlocal
cd /d "%~dp0.."
if not exist flota.dll (
  call scripts\compilar_windows.bat
  if errorlevel 1 exit /b 1
)
py -3 frontend\app.py
if errorlevel 1 (
  echo ERROR al ejecutar. Verifica Python 3 y Tkinter.
  pause
)
endlocal
