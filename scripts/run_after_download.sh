#!/bin/zsh
# Re-run verification, matching and the quality report (idempotent; safe to run while downloading).
set -e
ROOT="${0:A:h:h}"
cd "$ROOT"
.venv/bin/python -I scripts/03_verify_archives.py
.venv/bin/python -I scripts/04_build_dataset.py
.venv/bin/python -I scripts/06_quality_report.py
.venv/bin/python -I scripts/07_final_report.py
