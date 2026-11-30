#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ "$(uname)" == "Darwin" ]]; then
  g++ -std=c++17 -Wall -Wextra -fPIC -dynamiclib -o libflota.dylib engine/flota.cpp engine/repositorio.cpp bridge/flota_api.cpp
else
  g++ -std=c++17 -Wall -Wextra -fPIC -shared -o libflota.so engine/flota.cpp engine/repositorio.cpp bridge/flota_api.cpp
fi
echo "Compilacion correcta. Ejecuta: python3 frontend/app.py"
