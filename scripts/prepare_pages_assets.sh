#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ASSETS_DIR="${ROOT_DIR}/docs/assets"

mkdir -p \
  "${ASSETS_DIR}/pcb" \
  "${ASSETS_DIR}/pdfs" \
  "${ASSETS_DIR}/cutout/svg" \
  "${ASSETS_DIR}/cutout/pdfs" \
  "${ASSETS_DIR}/cutout/laser_stencils"

# 1. KiCad 3D PCB renders
cp -f "${ROOT_DIR}/kicad/images/aity-xmas-tree-2026-3D_Top.png" "${ASSETS_DIR}/pcb/"
cp -f "${ROOT_DIR}/kicad/images/aity-xmas-tree-2026-3D_Bottom.png" "${ASSETS_DIR}/pcb/"

# 2. Printable CircuitPython A4 handbooks, leaflets, cheatsheets & planner
cp -f "${ROOT_DIR}/circuitpython/docs/handbook_a4.pdf" "${ASSETS_DIR}/pdfs/"
cp -f "${ROOT_DIR}/circuitpython/docs/handbook_pro_a4.pdf" "${ASSETS_DIR}/pdfs/"
cp -f "${ROOT_DIR}/circuitpython/docs/leaflet_a4.pdf" "${ASSETS_DIR}/pdfs/"
cp -f "${ROOT_DIR}/circuitpython/docs/leaflet_pro_a4.pdf" "${ASSETS_DIR}/pdfs/"
cp -f "${ROOT_DIR}/circuitpython/docs/cheatsheet_a4.pdf" "${ASSETS_DIR}/pdfs/"
cp -f "${ROOT_DIR}/circuitpython/docs/cheatsheet_colors_a4.pdf" "${ASSETS_DIR}/pdfs/"
cp -f "${ROOT_DIR}/circuitpython/docs/animation_planner_a4.pdf" "${ASSETS_DIR}/pdfs/"

# 3. Cutout patterns: ornament SVGs, A4 cutout PDFs, and 1:1 laser stencils
cp -f "${ROOT_DIR}/cutout_patterns/svg/"*.svg "${ASSETS_DIR}/cutout/svg/"
cp -f "${ROOT_DIR}/cutout_patterns/tree_cutout_a4_"*.pdf "${ASSETS_DIR}/cutout/pdfs/"
cp -rf "${ROOT_DIR}/cutout_patterns/laser_stencils/"* "${ASSETS_DIR}/cutout/laser_stencils/"

echo "Staged GitHub Pages assets into ${ASSETS_DIR}"
