#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ASSETS_DIR="${ROOT_DIR}/docs/assets"

mkdir -p \
  "${ASSETS_DIR}/pcb" \
  "${ASSETS_DIR}/pdfs" \
  "${ASSETS_DIR}/cutout/svg" \
  "${ASSETS_DIR}/cutout/pdfs" \
  "${ASSETS_DIR}/cutout/laser_stencils" \
  "${ASSETS_DIR}/firmware"

# 1. KiCad 3D PCB renders
cp -f "${ROOT_DIR}/Hardware/aity-xmas-tree-2026/images/aity-xmas-tree-2026-3D_Top.png" "${ASSETS_DIR}/pcb/"
cp -f "${ROOT_DIR}/Hardware/aity-xmas-tree-2026/images/aity-xmas-tree-2026-3D_Bottom.png" "${ASSETS_DIR}/pcb/"

# 2. Printable CircuitPython A4 handbooks, leaflets, cheatsheets & planner
cp -f "${ROOT_DIR}/circuitpython/docs/handbook_a4.pdf" "${ASSETS_DIR}/pdfs/"
cp -f "${ROOT_DIR}/circuitpython/docs/handbook_pro_a4.pdf" "${ASSETS_DIR}/pdfs/"
cp -f "${ROOT_DIR}/circuitpython/docs/leaflet_a4.pdf" "${ASSETS_DIR}/pdfs/"
cp -f "${ROOT_DIR}/circuitpython/docs/leaflet_pro_a4.pdf" "${ASSETS_DIR}/pdfs/"
cp -f "${ROOT_DIR}/circuitpython/docs/leaflet_booklet_a4.pdf" "${ASSETS_DIR}/pdfs/"
cp -f "${ROOT_DIR}/circuitpython/docs/leaflet_pro_booklet_a4.pdf" "${ASSETS_DIR}/pdfs/"
cp -f "${ROOT_DIR}/circuitpython/docs/cheatsheet_a4.pdf" "${ASSETS_DIR}/pdfs/"
cp -f "${ROOT_DIR}/circuitpython/docs/cheatsheet_colors_a4.pdf" "${ASSETS_DIR}/pdfs/"
cp -f "${ROOT_DIR}/circuitpython/docs/animation_planner_a4.pdf" "${ASSETS_DIR}/pdfs/"
cp -f "${ROOT_DIR}/circuitpython/docs/soldering_guide_a4.pdf" "${ASSETS_DIR}/pdfs/"

# 3. Cutout patterns: ornament SVGs, A4 cutout PDFs, and 1:1 laser stencils
cp -f "${ROOT_DIR}/cutout_patterns/svg/"*.svg "${ASSETS_DIR}/cutout/svg/"
cp -f "${ROOT_DIR}/cutout_patterns/tree_cutout_a4_"*.pdf "${ASSETS_DIR}/cutout/pdfs/"
cp -rf "${ROOT_DIR}/cutout_patterns/laser_stencils/"* "${ASSETS_DIR}/cutout/laser_stencils/"

# 4. Latest patched CircuitPython firmwares from GitHub Releases (same-origin for browser fetch/WebSerial)
ASSETS_DIR="${ASSETS_DIR}" python3 - <<'PY'
import json
import os
import re
import sys
import urllib.request

assets_dir = os.environ["ASSETS_DIR"]
fw_dir = os.path.join(assets_dir, "firmware")
repo = os.environ.get("GITHUB_REPOSITORY", "chatelao/aity-xmas-2026")
token = os.environ.get("GITHUB_TOKEN", "")
require_fw = os.environ.get("REQUIRE_RELEASE_FIRMWARE", "0") == "1"

headers = {
    "Accept": "application/vnd.github+json",
    "User-Agent": "aity-xmas-2026-pages-prep",
}
if token:
    headers["Authorization"] = f"Bearer {token}"

api_url = f"https://api.github.com/repos/{repo}/releases/latest"
try:
    req = urllib.request.Request(api_url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        release = json.loads(resp.read().decode("utf-8"))
except Exception as exc:
    msg = f"Warning: could not fetch latest release metadata from {api_url}: {exc}"
    if require_fw:
        print(msg, file=sys.stderr)
        sys.exit(1)
    print(msg, file=sys.stderr)
    sys.exit(0)

tag = release.get("tag_name", "")
targets = {
    "xiao_rp2040": ("adafruit-circuitpython-seeeduino_xiao_rp2040-", ".uf2"),
    "xiao_esp32c6": ("adafruit-circuitpython-seeed_xiao_esp32c6-", ".bin"),
}
manifest = {"tagName": tag}

for mcu_id, (prefix, ext) in targets.items():
    pat = re.compile(rf"^{re.escape(prefix)}.*-patched(?:-[a-zA-Z0-9._-]+)?{re.escape(ext)}$")
    matches = [a for a in release.get("assets", []) if pat.match(a.get("name", ""))]
    matches.sort(key=lambda a: (0 if f"-patched-{tag}{ext}" in a.get("name", "") else 1, a.get("name", "")))
    if not matches:
        print(f"Warning: no patched asset found for {mcu_id} in release {tag}", file=sys.stderr)
        continue
    asset = matches[0]
    name = asset["name"]
    dl_url = asset["browser_download_url"]
    dest = os.path.join(fw_dir, name)
    try:
        dl_req = urllib.request.Request(dl_url, headers={"User-Agent": "aity-xmas-2026-pages-prep"})
        with urllib.request.urlopen(dl_req, timeout=60) as resp, open(dest, "wb") as out:
            out.write(resp.read())
        manifest[mcu_id] = {
            "fileName": name,
            "localPath": f"assets/firmware/{name}",
            "size": os.path.getsize(dest),
        }
        print(f"Staged release {tag} firmware for {mcu_id}: {name}")
    except Exception as exc:
        msg = f"Warning: failed to download {dl_url}: {exc}"
        if require_fw:
            print(msg, file=sys.stderr)
            sys.exit(1)
        print(msg, file=sys.stderr)

if len(manifest) > 1:
    with open(os.path.join(fw_dir, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
        f.write("\n")
PY

ROOT_DIR="${ROOT_DIR}" ASSETS_DIR="${ASSETS_DIR}" python3 - <<'PY'
import datetime
import json
import os
import subprocess

root_dir = os.environ["ROOT_DIR"]
assets_dir = os.environ["ASSETS_DIR"]

def git_out(*args):
    try:
        return subprocess.check_output(["git", "-C", root_dir, *args], stderr=subprocess.DEVNULL, text=True).strip()
    except Exception:
        return ""

firmware_tag = ""
manifest_path = os.path.join(assets_dir, "firmware", "manifest.json")
if os.path.isfile(manifest_path):
    try:
        with open(manifest_path, "r", encoding="utf-8") as f:
            firmware_tag = json.load(f).get("tagName", "")
    except Exception:
        pass

build_info = {
    "gitDescribe": git_out("describe", "--tags", "--always"),
    "gitSha": git_out("rev-parse", "--short", "HEAD"),
    "firmwareTag": firmware_tag,
    "builtAt": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
}
with open(os.path.join(assets_dir, "build_info.json"), "w", encoding="utf-8") as f:
    json.dump(build_info, f, indent=2)
    f.write("\n")
print("Wrote build_info.json:", json.dumps(build_info))
PY

echo "Staged GitHub Pages assets into ${ASSETS_DIR}"
