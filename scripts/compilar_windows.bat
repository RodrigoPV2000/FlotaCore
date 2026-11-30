@echo off
setlocal
cd /d "%~dp0.."
where g++ >nul 2>&1
if errorlevel 1 (
  echo ERROR: g++ no esta instalado o no esta en PATH.
  echo Instala MSYS2 MinGW-w64 y abre una terminal con g++ disponible.
  pause
  exit /b 1
)
g++ -std=c++17 -Wall -Wextra -shared -DFLOTA_EXPORTS -o flota.dll engine\flota.cpp engine\repositorio.cpp bridge\flota_api.cpp -static-libgcc -static-libstdc++
if errorlevel 1 (
  echo ERROR: no se pudo compilar la biblioteca.
  pause
  exit /b 1
)
echo Biblioteca flota.dll creada correctamente.
endlocal
