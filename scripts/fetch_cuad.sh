#!/usr/bin/env bash
# Fetch CUAD v1 into data/raw/. Run from the repo root.
# The GitHub data.zip only holds SQuAD-style JSON (no PDFs, no master_clauses.csv),
# so the full release with PDFs comes from Zenodo, as linked in the CUAD README.
set -euo pipefail

mkdir -p data/raw/zenodo
curl -fsSL -o data/raw/data.zip https://github.com/TheAtticusProject/cuad/raw/main/data.zip
curl -fsSL -o data/raw/zenodo/CUAD_v1.zip "https://zenodo.org/records/4595826/files/CUAD_v1.zip?download=1"
unzip -q -o data/raw/zenodo/CUAD_v1.zip -d data/raw/zenodo
