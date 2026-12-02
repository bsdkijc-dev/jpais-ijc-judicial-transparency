#!/usr/bin/env bash
set -euo pipefail

python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
python3 scripts/initialise_db.py
echo "Setup complete. Activate with: source .venv/bin/activate"
