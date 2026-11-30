#!/usr/bin/env bash
set -e

echo "Downloading offline Python wheel packages into offline_packages/..."
mkdir -p offline_packages
python3 -m pip download -d offline_packages -r backend/requirements.txt

if [ ! -d ".venv" ]; then
  python3 -m venv .venv
fi
.venv/bin/pip install --no-index --find-links=offline_packages -r backend/requirements.txt

echo "Offline setup complete! You can now disconnect from the internet and run: bash run_local.sh"
