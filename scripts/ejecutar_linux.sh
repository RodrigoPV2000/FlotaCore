#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
./scripts/compilar_linux.sh
python3 frontend/app.py
