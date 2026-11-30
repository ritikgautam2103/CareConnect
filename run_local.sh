#!/usr/bin/env bash
set -e

if [ ! -d ".venv" ]; then
  python3 -m venv .venv
fi

# Offline-safe dependency check: skip network pip install if already installed
if ! .venv/bin/python -c "import fastapi, uvicorn, pydantic" 2>/dev/null; then
  if [ -d "offline_packages" ]; then
    echo "Installing packages from offline_packages/ (no internet required)..."
    .venv/bin/pip install --no-index --find-links=offline_packages -r backend/requirements.txt
  else
    echo "Installing dependencies into .venv..."
    .venv/bin/pip install -q -r backend/requirements.txt
  fi
fi

echo "=================================================="
echo " CareConnect Localhost Server (Offline-Ready)"
echo " Open: http://localhost:8000"
echo " Docs: http://localhost:8000/docs"
echo "=================================================="
.venv/bin/uvicorn backend.main:app --host 127.0.0.1 --port 8000
