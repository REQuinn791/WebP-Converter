#!/bin/bash
set -e
cd "$(dirname "$0")"
python3 -m venv .build-venv
source .build-venv/bin/activate
python -m pip install -r requirements.txt 'pyinstaller>=6,<7'
python build.py
open dist
