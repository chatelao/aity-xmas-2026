#!/usr/bin/env python3
"""
Generate 4-page A4 sales leaflets and 2-page A4 landscape booklet versions
ready for duplex printing & folding (A4 Querformat -> A5 Broschüre):
  - circuitpython/docs/leaflet_a4.pdf             (RP2040 — 4 Seiten A4 Hochformat)
  - circuitpython/docs/leaflet_pro_a4.pdf         (Pro · XIAO ESP32-C6 — 4 Seiten A4 Hochformat)
  - circuitpython/docs/leaflet_booklet_a4.pdf     (RP2040 — 2 Seiten A4 Querformat, Duplexdruck kurze Kante)
  - circuitpython/docs/leaflet_pro_booklet_a4.pdf (Pro · XIAO ESP32-C6 — 2 Seiten A4 Querformat, Duplexdruck kurze Kante)

Reuses live metadata from:
  - circuitpython/code.99-unified.py
  - circuitpython/lib/tannenbaum_palettes.py
  - kicad/images/aity-xmas-tree-2026-3D_Top.png & 3D_Bottom.png
"""

from __future__ import annotations

import ast
import base64
import html
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import segno

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT_STD_PDF = HERE / "docs" / "leaflet_a4.pdf"
OUT_PRO_PDF = HERE / "docs" / "leaflet_pro_a4.pdf"
OUT_STD_BOOKLET_PDF = HERE / "docs" / "leaflet_booklet_a4.pdf"
OUT_PRO_BOOKLET_PDF = HERE / "docs" / "leaflet_pro_booklet_a4.pdf"

sys.path.insert(0, str(HERE / "lib"))
import tannenbaum_palettes as tp  # noqa: E402

URLS = {
    "sim_unified": "https://chatelao.github.io/aity-xmas-2026/simulator.html#unified",
    "landing": "https://chatelao.github.io/aity-xmas-2026/",
    "simulator": "https://chatelao.github.io/aity-xmas-2026/simulator.html",
    "web_editor": "https://code.circuitpython.org/",
    "makecode": "https://chatelao.github.io/pxt-maker/#editor",
    "mu": "https://codewith.mu/",
    "thonny": "https://thonny.org/",
    "howto_std": "https://github.com/chatelao/aity-xmas-2026/blob/main/HOWTO_RP2040.md",
    "howto_pro": "https://github.com/chatelao/aity-xmas-2026/blob/main/HOWTO_ESP32-C6.md",
    "handbook_std": "https://chatelao.github.io/aity-xmas-2026/assets/pdfs/handbook_a4.pdf",
    "handbook_pro": "https://chatelao.github.io/aity-xmas-2026/assets/pdfs/handbook_pro_a4.pdf",
}

# Minimized QR URLs: uppercase alphanumeric where domain/path allow (V1 21x21 / V2 25x25),
# and short GH-Pages redirects (docs/*.html -> V3 29x29 at ECC L) where repo prefix is lowercase.
URLS_QR = {
    "sim_unified": "https://chatelao.github.io/aity-xmas-2026/u",
    "simulator": "https://chatelao.github.io/aity-xmas-2026/simulator",
    "web_editor": "HTTPS://CODE.CIRCUITPYTHON.ORG/",
    "makecode": "https://chatelao.github.io/pxt-maker/#editor",
    "mu": "HTTPS://CODEWITH.MU/",
    "thonny": "HTTPS://THONNY.ORG/",
    "howto_std": "https://chatelao.github.io/aity-xmas-2026/rp",
    "howto_pro": "https://chatelao.github.io/aity-xmas-2026/c6",
    "handbook_std": "https://chatelao.github.io/aity-xmas-2026/h",
    "handbook_pro": "https://chatelao.github.io/aity-xmas-2026/hp",
}


def esc(text: str) -> str:
    return html.escape(text, quote=True)


def qr_svg(url: str, size_mm: float = 23.0, error: str = "l") -> str:
    qr = segno.make(url, error=error, micro=False)
    svg = qr.svg_inline(omitsize=True, border=1, dark="#0D1117", light="#FFFFFF")
    return f'<div class="qr-box" style="width:{size_mm}mm;height:{size_mm}mm;">{svg}</div>'


def qr_card(
    title: str,
    sub: str,
    url: str,
    short_url: str,
    badge: str = "",
    size_mm: float = 23.0,
    qr_url: str | None = None,
) -> str:
    badge_html = f'<span class="qr-badge">{esc(badge)}</span>' if badge else ""
    return f"""
    <a class="qr-card" href="{esc(url)}">
      {qr_svg(qr_url or url, size_mm)}
      <div class="qr-meta">
        <div class="qr-title">{esc(title)} {badge_html}</div>
        <div class="qr-sub">{esc(sub)}</div>
        <div class="qr-url">{esc(short_url)}</div>
      </div>
    </a>
    """


def pcb_data_uri(path: Path) -> str:
    from io import BytesIO
    from PIL import Image

    im = Image.open(path)
    w, h = im.size
    if w > h:
        crop_w = int(h * 0.78)
        left = max(0, (w - crop_w) // 2)
        im = im.crop((left, 0, min(w, left + crop_w), h))
    buf = BytesIO()
    im.save(buf, format="PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def rgb_hex(rgb: tuple[int, int, int]) -> str:
    return f"#{rgb[0]:02X}{rgb[1]:02X}{rgb[2]:02X}"


def load_unified_modes() -> list[str]:
    src = (HERE / "code.99-unified.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            if node.targets[0].id == "MODE_NAMES":
                return list(ast.literal_eval(node.value))
    return []


PROTOCOL_ICONS: dict[str, tuple[str, str]] = {
    "usb": (
        "USB",
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">'
        '<circle cx="12" cy="19.5" r="2.2" fill="currentColor" stroke="none"/>'
        '<line x1="12" y1="17.3" x2="12" y2="4.5"/>'
        '<polygon points="12,2.2 9.4,6 14.6,6" fill="currentColor" stroke="none"/>'
        '<path d="M12 14.5 L6.8 11.2 L6.8 8.3"/>'
        '<rect x="5.1" y="5.5" width="3.4" height="3.4" rx="0.5" fill="currentColor" stroke="none"/>'
        '<path d="M12 12.2 L17.2 9.2 L17.2 7.2"/>'
        '<circle cx="17.2" cy="5.8" r="1.7" fill="currentColor" stroke="none"/>'
        "</svg>",
    ),
    "wifi": (
        "Wi-Fi",
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M2.8 9.2a13.2 13.2 0 0 1 18.4 0"/>'
        '<path d="M6.2 12.8a8.4 8.4 0 0 1 11.6 0"/>'
        '<path d="M9.6 16.4a3.6 3.6 0 0 1 4.8 0"/>'
        '<circle cx="12" cy="19.6" r="1.5" fill="currentColor" stroke="none"/>'
        "</svg>",
    ),
    "thread": (
        "Thread",
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
        '<circle cx="12" cy="4.5" r="2.1" fill="currentColor" stroke="none"/>'
        '<circle cx="5.2" cy="17.5" r="2.1" fill="currentColor" stroke="none"/>'
        '<circle cx="18.8" cy="17.5" r="2.1" fill="currentColor" stroke="none"/>'
        '<circle cx="12" cy="13" r="2.3" fill="currentColor" stroke="none"/>'
        '<line x1="12" y1="6.6" x2="12" y2="10.7"/>'
        '<line x1="7" y1="16.4" x2="10.1" y2="14.2"/>'
        '<line x1="17" y1="16.4" x2="13.9" y2="14.2"/>'
        '<path d="M10.2 5.6 A8 8 0 0 0 4.6 15.5"/>'
        '<path d="M13.8 5.6 A8 8 0 0 1 19.4 15.5"/>'
        '<line x1="7.3" y1="18.2" x2="16.7" y2="18.2"/>'
        "</svg>",
    ),
    "zigbee": (
        "Zigbee",
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M6.2 6.2 A8.5 8.5 0 0 1 19.8 11.2"/>'
        '<path d="M17.8 17.8 A8.5 8.5 0 0 1 4.2 12.8"/>'
        '<polyline points="6.5,7.2 16.5,7.2 7.5,16.8 17.5,16.8" stroke-width="2.2"/>'
        "</svg>",
    ),
    "bluetooth": (
        "Bluetooth",
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">'
        '<polyline points="7,7 17,16.5 12,21 12,3 17,7.5 7,17"/>'
        "</svg>",
    ),
}


def protocol_badges_html(is_pro: bool) -> str:
    keys = ("usb", "wifi", "thread", "zigbee", "bluetooth") if is_pro else ("usb",)
    items = []
    for k in keys:
        label, svg = PROTOCOL_ICONS[k]
        items.append(
            f'<div class="proto-badge" title="{esc(label)}">'
            f"{svg}<span>{esc(label)}</span>"
            f"</div>"
        )
    return f'<div class="proto-badges">{"".join(items)}</div>'


def build_html(edition: str, booklet: bool = False) -> str:
    is_pro = edition == "pro"
    modes = load_unified_modes()
    top_img = pcb_data_uri(ROOT / "Hardware" / "aity-xmas-tree-2026" / "images" / "aity-xmas-tree-2026-3D_Top.png")
    bot_img = pcb_data_uri(ROOT / "Hardware" / "aity-xmas-tree-2026" / "images" / "aity-xmas-tree-2026-3D_Bottom.png")

    brand = "AITY WEIHNACHTSBAUM 2026 PRO" if is_pro else "AITY WEIHNACHTSBAUM 2026"
    chip_label = "Seeed XIAO ESP32-C6 (WLAN + Web Serial)" if is_pro else "Seeed XIAO RP2040 (USB-Laufwerk CIRCUITPY)"
    ide_name = "Thonny IDE" if is_pro else "Mu-Editor"
    ide_url = URLS["thonny"] if is_pro else URLS["mu"]
    ide_qr_url = URLS_QR["thonny"] if is_pro else URLS_QR["mu"]
    ide_short = "thonny.org" if is_pro else "codewith.mu"
    handbook_url = URLS["handbook_pro"] if is_pro else URLS["handbook_std"]
    handbook_qr_url = URLS_QR["handbook_pro"] if is_pro else URLS_QR["handbook_std"]
    howto_url = URLS["howto_pro"] if is_pro else URLS["howto_std"]
    howto_qr_url = URLS_QR["howto_pro"] if is_pro else URLS_QR["howto_std"]
    howto_short = "HOWTO_ESP32-C6.md" if is_pro else "HOWTO_RP2040.md"

    modes_col1 = "".join(f"<li>{esc(m)}</li>" for m in modes[:7])
    modes_col2 = "".join(f"<li>{esc(m)}</li>" for m in modes[7:])

    pal_items = ""
    for idx, (pname, pal) in enumerate(zip(tp.PALETTE_NAMES, tp.PALETTES)):
        sw = "".join(f'<span class="sw" style="background:{rgb_hex(c)};"></span>' for c in pal[::2])
        pal_items += f'<div class="pal-item"><div class="pal-lbl"><strong>{idx}</strong> {esc(pname)}</div><div class="sw-row">{sw}</div></div>'

    if is_pro:
        conn_hint = "<strong>Pro-Hinweis (ESP32-C6):</strong> Kein USB-Stick-Laufwerk nötig — programmiere per <strong>Web Serial / WLAN</strong> (<code>code.circuitpython.org</code>) oder <strong>Thonny IDE</strong> (<em>Ansicht → Dateien</em>)."
        qr_ide = qr_card("Thonny IDE (ESP32-C6)", "Desktop-IDE mit Geräte-Explorer", ide_url, ide_short, "IDE", 22, ide_qr_url)
        qr_howto = qr_card("Setup & Reset (ESP32-C6)", "WebSerial ESPTool & .99.-Restore", howto_url, howto_short, "SETUP", 22, howto_qr_url)
    else:
        conn_hint = "<strong>USB-Plug-&amp;-Play (RP2040):</strong> Am PC erscheint das Laufwerk <code>CIRCUITPY</code>. Ändere <code>code.py</code> im <strong>Mu-Editor</strong> oder direkt im Browser auf <code>code.circuitpython.org</code>."
        qr_ide = qr_card("Mu-Editor (RP2040)", "Kinderfreundliche Desktop-IDE", ide_url, ide_short, "IDE", 22, ide_qr_url)
        qr_howto = qr_card("Setup & Reset (RP2040)", "UF2-Bootloader & .99.-Restore", howto_url, howto_short, "SETUP", 22, howto_qr_url)

    page_size = "A4 landscape" if booklet else "A4 portrait"
    title_suffix = "Broschüre (Druck & Falten)" if booklet else "Faltblatt"

    head_html = f"""<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="UTF-8"/>
<title>{esc(brand)} — {title_suffix}</title>
<style>
  @page {{ size: {page_size}; margin: 0; }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; padding: 0;
    font-family: "DejaVu Sans", Arial, sans-serif;
    font-size: 10.2pt;
    line-height: 1.42;
    color: #1E293B;
    background: #FFFFFF;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }}
  code, pre {{ font-family: "DejaVu Sans Mono", monospace; }}
  code {{
    background: #F1F5F9; color: #0F172A;
    padding: 0.4mm 1.3mm; border-radius: 1mm; font-size: 9pt;
  }}
  a {{ color: #1B4332; text-decoration: none; }}
  a.ext-link {{
    color: #166534; text-decoration: underline;
    text-decoration-color: #2EA043; font-weight: 700;
  }}

  .page {{
    width: 210mm; height: 297mm;
    padding: 15mm 15mm 14mm 15mm;
    position: relative; overflow: hidden;
    page-break-after: always; break-after: page;
  }}
  .page:last-child {{ page-break-after: auto; break-after: auto; }}

  .hdr {{
    position: absolute; top: 6mm; left: 15mm; right: 15mm; height: 7mm;
    border-bottom: 0.4mm solid #CBD5E1;
    display: flex; justify-content: space-between; align-items: center;
    font-size: 8.2pt; color: #475569;
  }}
  .hdr strong {{ color: #1B4332; }}
  .ftr {{
    position: absolute; bottom: 6mm; left: 15mm; right: 15mm; height: 6mm;
    border-top: 0.3mm solid #E2E8F0;
    display: flex; justify-content: space-between; align-items: center;
    font-size: 7.8pt; color: #64748B;
  }}

  /* Cover */
  .cover {{ padding: 0; background: #FFFFFF; }}
  .cover-band {{
    background: #1B4332; color: #FFFFFF;
    padding: 12mm 15mm 10mm 15mm;
    border-bottom: 2.2mm solid #D4A853;
  }}
  .cover-head-row {{
    display: flex; justify-content: space-between; align-items: flex-start; gap: 4mm;
  }}
  .cover-head-left {{ flex: 1; min-width: 0; }}
  .proto-badges {{
    flex-shrink: 0;
    display: flex; gap: 1.5mm; align-items: center;
  }}
  .proto-badge {{
    display: flex; flex-direction: column; align-items: center; justify-content: center;
    min-width: 10.4mm; padding: 1.2mm 1.2mm 1mm 1.2mm;
    border-radius: 1.6mm;
    background: rgba(255, 255, 255, 0.10);
    border: 0.3mm solid rgba(243, 210, 138, 0.48);
    color: #FFFFFF;
  }}
  .proto-badge svg {{ width: 5mm; height: 5mm; display: block; color: #F3D28A; }}
  .proto-badge span {{
    font-size: 5.8pt; font-weight: 700; letter-spacing: 0.15pt;
    margin-top: 0.6mm; line-height: 1; color: #F8FAFC;
  }}
  .kicker {{ color: #F3D28A; font-size: 8.2pt; font-weight: 700; letter-spacing: 0.35pt; margin-bottom: 2mm; }}
  .cover-band h1 {{ margin: 0 0 3mm 0; font-size: 24pt; line-height: 1.15; }}
  .cover-band p {{ margin: 0; font-size: 11pt; color: #E2E8F0; }}

  .cover-body {{ padding: 7mm 15mm 0 15mm; }}
  .renders {{ display: grid; grid-template-columns: 1fr 1fr; gap: 6mm; margin-bottom: 6mm; }}
  .render-card {{
    border: 0.4mm solid #CBD5E1; border-radius: 3mm;
    padding: 3.5mm; text-align: center; background: #F8FAFC;
  }}
  .render-card img {{ max-width: 100%; height: 74mm; object-fit: contain; }}
  .render-cap {{ font-size: 8.8pt; font-weight: 700; color: #334155; margin-top: 2mm; }}

  .steps-3 {{ display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 4.5mm; margin-bottom: 6mm; }}
  .step-box {{
    border: 0.4mm solid #CBD5E1; border-top: 1.6mm solid #D4A853;
    border-radius: 2.5mm; padding: 3.5mm; background: #FFFFFF;
  }}
  .step-n {{ font-size: 8.2pt; font-weight: 700; color: #1B4332; margin-bottom: 1mm; }}
  .step-box h3 {{ margin: 0 0 1.5mm 0; font-size: 11pt; color: #0F172A; }}
  .step-box p {{ margin: 0; font-size: 9.2pt; color: #334155; }}

  .cover-foot {{
    position: absolute; bottom: 10mm; left: 15mm; right: 15mm;
    display: grid; grid-template-columns: 1.15fr 1fr; gap: 5mm; align-items: center;
  }}
  .hw-pill {{
    background: #F0FDF4; border: 0.4mm solid #86EFAC; border-radius: 2.5mm;
    padding: 3.5mm 4mm; font-size: 9.2pt; color: #14532D;
  }}

  h2 {{
    margin: 0 0 2.5mm 0; font-size: 16pt; color: #1B4332;
    border-left: 1.8mm solid #D4A853; padding-left: 3.5mm;
  }}
  h3 {{ margin: 3.5mm 0 2mm 0; font-size: 11.5pt; color: #0F172A; }}
  p {{ margin: 0 0 2.5mm 0; }}
  .lead {{ font-size: 10.2pt; color: #334155; margin-bottom: 4mm; }}

  table {{ width: 100%; border-collapse: collapse; font-size: 9.4pt; }}
  th {{
    background: #1B4332; color: #FFFFFF; text-align: left;
    padding: 2mm 2.8mm; font-size: 9pt;
  }}
  td {{ border-bottom: 0.3mm solid #E2E8F0; padding: 2mm 2.8mm; vertical-align: top; }}
  tr:nth-child(even) td {{ background: #F8FAFC; }}

  .grid-2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 5mm; }}
  .grid-3 {{ display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 4mm; }}
  .card {{
    border: 0.4mm solid #CBD5E1; border-radius: 2.5mm;
    padding: 3.8mm; background: #FFFFFF;
  }}
  .card-gold {{ border-top: 1.5mm solid #D4A853; }}
  .card-green {{ border-top: 1.5mm solid #2EA043; }}
  .card-blue {{ border-top: 1.5mm solid #2563EB; }}
  .card h4 {{ margin: 0 0 1.5mm 0; font-size: 10.8pt; color: #1B4332; }}
  .card p {{ margin: 0 0 1.5mm 0; font-size: 9.2pt; }}
  .card-split {{
    display: flex; justify-content: space-between; align-items: stretch; gap: 2.2mm;
    padding: 3.2mm;
  }}
  .card-text {{ flex: 1; min-width: 0; }}
  .card-qrs {{
    flex-shrink: 0;
    display: flex; flex-direction: column; justify-content: center; align-items: center; gap: 1.4mm;
  }}
  .card-qr-link {{
    display: flex; flex-direction: column; align-items: center; text-decoration: none;
  }}
  .card-qr-lbl {{
    font-size: 5.8pt; line-height: 1.1; color: #475569; margin-top: 0.5mm; font-weight: 700;
  }}

  .modes-cols {{ display: grid; grid-template-columns: 1fr 1fr; gap: 5mm; }}
  .modes-list {{ margin: 0; padding-left: 5mm; font-size: 9.2pt; }}
  .modes-list li {{ margin-bottom: 0.8mm; }}

  .pal-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 2mm 5mm; margin-top: 2mm; }}
  .pal-item {{ display: flex; justify-content: space-between; align-items: center; border-bottom: 0.2mm solid #E2E8F0; padding-bottom: 1mm; }}
  .pal-lbl {{ font-size: 8.6pt; }}
  .sw-row {{ display: flex; gap: 0.8mm; }}
  .sw {{ display: inline-block; width: 4.5mm; height: 4mm; border-radius: 0.6mm; border: 0.2mm solid rgba(0,0,0,0.2); }}

  .callout {{
    border-radius: 2.5mm; padding: 3.2mm 4mm; font-size: 9.4pt; margin-top: 4mm;
  }}
  .callout-info {{ background: #EFF6FF; border-left: 1.4mm solid #2563EB; }}
  .callout-green {{ background: #F0FDF4; border-left: 1.4mm solid #16A34A; }}
  .callout-warn {{ background: #FFFBEB; border-left: 1.4mm solid #D97706; }}

  .code-blk {{
    background: #0D1117; color: #E6EDF3;
    padding: 3.5mm 4mm; border-radius: 2.2mm;
    font-size: 8.8pt; line-height: 1.42; margin: 2mm 0;
    white-space: pre-wrap;
  }}

  .qr-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 4mm; margin-top: 3mm; }}
  .qr-card {{
    display: flex; align-items: center; gap: 3.2mm;
    border: 0.4mm solid #CBD5E1; border-radius: 2.5mm;
    padding: 2.5mm; background: #FFFFFF; color: #0F172A;
  }}
  .qr-box {{
    flex-shrink: 0; border: 0.25mm solid #E2E8F0;
    border-radius: 1.2mm; padding: 0.9mm; background: #FFFFFF;
  }}
  .qr-box svg {{ width: 100%; height: 100%; display: block; }}
  .qr-meta {{ min-width: 0; }}
  .qr-title {{ font-size: 9.2pt; font-weight: 700; color: #1B4332; line-height: 1.2; }}
  .qr-badge {{
    background: #FEF3C7; color: #92400E; font-size: 6.8pt;
    padding: 0.3mm 1.4mm; border-radius: 0.8mm; vertical-align: middle;
  }}
  .qr-sub {{ font-size: 7.8pt; color: #475569; margin-top: 0.8mm; line-height: 1.25; }}
  .qr-url {{ font-family: "DejaVu Sans Mono", monospace; font-size: 6.8pt; color: #64748B; margin-top: 0.8mm; word-break: break-all; }}

  .legal-box {{
    position: absolute; bottom: 14mm; left: 15mm; right: 15mm;
    background: #F8FAFC; border: 0.3mm solid #CBD5E1; border-radius: 2mm;
    padding: 3mm 4mm; font-size: 8.2pt; color: #475569;
  }}

  /* Booklet imposition (A4 landscape: 2x A5 side-by-side) */
  .sheet {{
    width: 297mm; height: 210mm;
    display: flex;
    position: relative; overflow: hidden;
    page-break-after: always; break-after: page;
  }}
  .sheet:last-child {{ page-break-after: auto; break-after: auto; }}
  .slot {{
    width: 148.5mm; height: 210mm;
    position: relative; overflow: hidden;
  }}
  .scale-wrap {{
    width: 210mm; height: 297mm;
    transform: scale(0.70707);
    transform-origin: top left;
  }}
  .scale-wrap .page {{
    page-break-after: auto; break-after: auto;
  }}
  .fold-mark-top, .fold-mark-bot {{
    position: absolute; left: 148.5mm; width: 0; height: 3.5mm;
    border-left: 0.25mm dashed #94A3B8;
    z-index: 10; pointer-events: none;
  }}
  .fold-mark-top {{ top: 0; }}
  .fold-mark-bot {{ bottom: 0; }}
</style>
</head>"""

    page1 = f"""<!-- SEITE 1: VORDERSEITE / TITELSEITE -->
<div class="page cover">
  <div class="cover-band">
    <div class="cover-head-row">
      <div class="cover-head-left">
        <div class="kicker">{esc(brand)} · SCHNELLSTART-FALTBLATT</div>
        <h1>Dein programmierbarer<br/>Weihnachtsbaum</h1>
      </div>
      {protocol_badges_html(is_pro)}
    </div>
    <p>60 funkelnde NeoPixel-LEDs · 13 Lichtshows vorinstalliert (<code>.99.</code>) · Kinderleicht selbst programmierbar</p>
  </div>
  <div class="cover-body">
    <div class="renders">
      <div class="render-card">
        <img src="{top_img}" alt="Vorderseite"/>
        <div class="render-cap">Vorderseite: 60 LEDs &amp; 9 Touch-Kugeln</div>
      </div>
      <div class="render-card">
        <img src="{bot_img}" alt="Rückseite"/>
        <div class="render-cap">Rückseite: XIAO-Chip &amp; USB-C (oben!)</div>
      </div>
    </div>

    <div class="steps-3">
      <div class="step-box">
        <div class="step-n">SCHRITT 1</div>
        <h3>Aufstellen</h3>
        <p>Baum in den Standfuß stecken oder mit dem Clip am Sternhals aufhängen.</p>
      </div>
      <div class="step-box">
        <div class="step-n">SCHRITT 2</div>
        <h3>Einstecken (5 V)</h3>
        <p>USB-C-Kabel auf der Rückseite <strong>von oben</strong> einstecken (Netzteil, Powerbank oder PC).</p>
      </div>
      <div class="step-box">
        <div class="step-n">SCHRITT 3</div>
        <h3>Steuern &amp; Staunen</h3>
        <p>Mit den Tastern <strong>D5</strong> (links) und <strong>D6</strong> (rechts) sofort 13 Shows &amp; 10 Paletten wählen!</p>
      </div>
    </div>
  </div>
  <div class="cover-foot">
    <div class="hw-pill">
      <strong>Hardware:</strong> {esc(chip_label)}<br/>
      <strong>Software:</strong> Vorinstallierte <code>.99.</code>-Firmware (speichert automatisch)<br/>
      <strong>Sicherheit:</strong> Nur an 5V-USB betreiben · Vor Nässe schützen · Ab 3 Jahren
    </div>
    {qr_card("Live-Simulator (.99.)", "Alle 13 Shows im Browser testen", URLS["sim_unified"], "simulator.html#unified", "LIVE", 21, URLS_QR["sim_unified"])}
  </div>
</div>"""

    page2 = f"""<!-- SEITE 2: INNENSEITE LINKS — BEDIENUNG DER .99.-SOFTWARE -->
<div class="page">
  <div class="hdr">
    <span><strong>{esc(brand)}</strong> · Faltblatt</span>
    <span>Innenseite 1 · Bedienung (<code>.99.</code>)</span>
  </div>
  <h2>So steuerst du deinen Baum (<code>.99.</code>)</h2>
  <p class="lead">Alle 13 Animationen, 10 Farbpaletten und 9 Tempostufen sind fertig vorinstalliert. Jede Auswahl wird nach <code>0,8 s</code> automatisch gespeichert!</p>

  <table>
    <thead><tr><th>Tasten-Geste</th><th><code>D5</code> (Links · TP108)</th><th><code>D6</code> (Rechts · TP106)</th></tr></thead>
    <tbody>
      <tr><td><strong>Einzelklick</strong> (kurz)</td><td>Vorheriger Modus (<code>-1</code>)</td><td>Nächster Modus (<code>+1</code>)</td></tr>
      <tr><td><strong>Langer Klick</strong> (≥ 0,55 s halten)</td><td>Vorherige Farbpalette (<code>-1</code>)</td><td>Nächste Farbpalette (<code>+1</code>)</td></tr>
      <tr><td><strong>Doppelklick</strong> (2× schnell)</td><td>Langsamer (<code>0.25× … 4.0×</code>)</td><td>Schneller (<code>0.25× … 4.0×</code>)</td></tr>
    </tbody>
  </table>

  <h3>Alle 13 eingebauten Lichtmodi</h3>
  <div class="modes-cols">
    <ol class="modes-list" start="0" style="list-style:none;padding-left:0;">{modes_col1}</ol>
    <ol class="modes-list" start="7" style="list-style:none;padding-left:0;">{modes_col2}</ol>
  </div>
  <p style="font-size:8.6pt;color:#64748B;margin-top:1.5mm;">Modi <code>0–7</code> nutzen die aktive Farbpalette; Modi <code>8–12</code> sind feste Weihnachtsgeschichten.</p>

  <h3>Die 10 Farbpaletten (<code>D5</code> / <code>D6</code> gedrückt halten)</h3>
  <div class="pal-grid">{pal_items}</div>

  <div class="callout callout-info">
    <strong>Pro-Tipp am Computer:</strong> Ist eine serielle Konsole offen, steuerst du den Baum auch mit der Tastatur: <code>+</code>/<code>-</code> (Modus), <code>→</code>/<code>←</code> (Palette), <code>↑</code>/<code>↓</code> (Tempo).
  </div>
  <div class="ftr">
    <span>Vorinstallierte <code>.99.</code>-Firmware · Automatisches Speichern (NVM)</span>
    <span><strong>Seite 2 / 4</strong></span>
  </div>
</div>"""

    page3 = f"""<!-- SEITE 3: INNENSEITE RECHTS — SELBER PROGRAMMIEREN -->
<div class="page">
  <div class="hdr">
    <span><strong>{esc(brand)}</strong> · Faltblatt</span>
    <span>Innenseite 2 · Selber Coden</span>
  </div>
  <h2>Eigene Lichtshows programmieren</h2>
  <p class="lead">Du kannst deinen Baum nicht kaputtmachen! Sichere vor dem Start einfach <code>code.py</code> als <code>code.99.py</code> – und wähle deinen Lieblingsweg:</p>

  <div class="grid-3">
    <div class="card card-gold card-split">
      <div class="card-text">
        <h4>1. Zero-Install</h4>
        <p>Direkt in Chrome/Edge ohne Download:</p>
        <p>• <a class="ext-link" href="{esc(URLS['simulator'])}">Simulator ↗</a><br/>• <a class="ext-link" href="{esc(URLS['web_editor'])}">Web-Editor ↗</a></p>
      </div>
      <div class="card-qrs">
        <a class="card-qr-link" href="{esc(URLS['simulator'])}" title="Simulator">
          {qr_svg(URLS_QR["simulator"], 11.5)}
          <span class="card-qr-lbl">Simulator</span>
        </a>
        <a class="card-qr-link" href="{esc(URLS['web_editor'])}" title="Web-Editor">
          {qr_svg(URLS_QR["web_editor"], 11.5)}
          <span class="card-qr-lbl">Web-Editor</span>
        </a>
      </div>
    </div>
    <div class="card card-green card-split">
      <div class="card-text">
        <h4>2. Desktop-IDE</h4>
        <p>Für Zuhause &amp; offline:</p>
        <p>• <a class="ext-link" href="{esc(ide_url)}">{esc(ide_name)} ↗</a><br/>(Win / Mac / Linux)</p>
      </div>
      <div class="card-qrs">
        <a class="card-qr-link" href="{esc(ide_url)}" title="{esc(ide_name)}">
          {qr_svg(ide_qr_url, 15.0)}
          <span class="card-qr-lbl">{esc(ide_name)}</span>
        </a>
      </div>
    </div>
    <div class="card card-blue card-split">
      <div class="card-text">
        <h4>3. Blöcke</h4>
        <p>Wie BBC micro:bit mit Blöcken:</p>
        <p>• <a class="ext-link" href="{esc(URLS['makecode'])}">MakeCode ↗</a><br/>(<code>christmas-tree</code>)</p>
      </div>
      <div class="card-qrs">
        <a class="card-qr-link" href="{esc(URLS['makecode'])}" title="MakeCode">
          {qr_svg(URLS_QR["makecode"], 15.0)}
          <span class="card-qr-lbl">MakeCode</span>
        </a>
      </div>
    </div>
  </div>

  <h3>Dein erstes „Hello World“ in CircuitPython</h3>
  <pre class="code-blk">import time
from tannenbaum_layout import init_pixels

pixels = init_pixels(brightness=0.2)
pixels[0] = (255, 0, 0)   # LED 0 = Rot (R, G, B von 0..255)
pixels.show()             # Farben an die LEDs senden!

while True:
    time.sleep(1)</pre>
  <p style="font-size:9pt;"><strong>Experiment:</strong> Ersetze <code>0</code> durch <code>55</code> (oberste Sternspitze!) oder nutze <code>render_twinkle_tree()</code> aus <code>tannenbaum_palettes</code>.</p>

  <div class="callout callout-green">
    {conn_hint}
  </div>

  <div class="callout callout-warn" style="margin-top:3mm;">
    <strong>Ausführliches 16-Seiten-Handbuch:</strong> Alle Schritt-für-Schritt-Tutorials (Hello World, Farben, Paletten, Bibliotheken &amp; Fehlersuche) findest du im kompletten PDF auf Seite 4!
  </div>
  <div class="ftr">
    <span>Bibliotheken auf dem Baum: <code>/lib/neopixel.mpy</code>, <code>tannenbaum_layout.py</code>, <code>tannenbaum_palettes.py</code></span>
    <span><strong>Seite 3 / 4</strong></span>
  </div>
</div>"""

    page4 = f"""<!-- SEITE 4: RÜCKSEITE — ALLE QR-CODES & HARDWARE-INFOS -->
<div class="page">
  <div class="hdr">
    <span><strong>{esc(brand)}</strong> · Faltblatt</span>
    <span>Rückseite · QR-Codes &amp; Links</span>
  </div>
  <h2>Alle Tools, Handbücher &amp; Codes online</h2>
  <p class="lead">Einfach mit der Smartphone-Kamera scannen oder direkt im digitalen PDF anklicken:</p>

  <div class="qr-grid">
    {qr_card("16-Seiten-Handbuch (PDF)", "Kompletter Kids-Kurs & Bedienungsanleitung", handbook_url, handbook_url.replace("https://", ""), "HANDBUCH", 22, handbook_qr_url)}
    {qr_card("Live-Simulator (.99.)", "Alle 13 Modi direkt im Browser testen", URLS["sim_unified"], "chatelao.github.io/aity-xmas-2026/simulator.html#unified", "SIMULATOR", 22, URLS_QR["sim_unified"])}
    {qr_card("CircuitPython Web-Editor", "Zero-Install direkt in Chrome / Edge", URLS["web_editor"], "code.circuitpython.org", "ZERO-INSTALL", 22, URLS_QR["web_editor"])}
    {qr_ide}
    {qr_card("MakeCode Blockly-Editor", "Visuelles Programmieren mit Blöcken", URLS["makecode"], "chatelao.github.io/pxt-maker/#editor", "BLÖCKE", 22, URLS_QR["makecode"])}
    {qr_howto}
  </div>

  <h3 style="margin-top:5mm;">Hardware-Kurzreferenz</h3>
  <table>
    <tr><th>Pin</th><th>Funktion</th><th>Pin</th><th>Funktion</th></tr>
    <tr><td><code>D10</code></td><td>60× NeoPixel RGB-LEDs</td><td><code>D3</code></td><td>PCB vs. Holz Edition (GND = Holz)</td></tr>
    <tr><td><code>D5</code></td><td>Taster A (TP108 · Links)</td><td><code>TP101–109</code></td><td>9 goldene Touch-/Test-Kugeln</td></tr>
    <tr><td><code>D6</code></td><td>Taster B (TP106 · Rechts)</td><td><code>USB-C</code></td><td>5 V Versorgung &amp; Daten (oben!)</td></tr>
  </table>

  <div class="legal-box">
    <strong>AITY Weihnachtsbaum 2026</strong> · Entwickelt für die Micro:bit-Workshops &amp; Maker in Bern · Lizenz: <strong>CC-BY-NC-4.0</strong>.<br/>
    <strong>Hinweise:</strong> Nur an geprüfter 5V-USB-Quelle betreiben. Elektronik am Lebensende fachgerecht entsorgen (SENS / SWICO / WEEE, nicht in den Hausmüll).
  </div>
  <div class="ftr">
    <span>Projektseite: <a class="ext-link" href="{esc(URLS['landing'])}">chatelao.github.io/aity-xmas-2026/</a></span>
    <span><strong>Seite 4 / 4</strong></span>
  </div>
</div>"""

    if not booklet:
        body_html = "\n".join([page1, page2, page3, page4])
    else:
        def wrap_slot(page_html: str) -> str:
            return f'<div class="slot"><div class="scale-wrap">{page_html}</div></div>'

        sheet1 = (
            '<div class="sheet">'
            '<div class="fold-mark-top"></div><div class="fold-mark-bot"></div>'
            f"{wrap_slot(page4)}{wrap_slot(page1)}"
            "</div>"
        )
        sheet2 = (
            '<div class="sheet">'
            '<div class="fold-mark-top"></div><div class="fold-mark-bot"></div>'
            f"{wrap_slot(page2)}{wrap_slot(page3)}"
            "</div>"
        )
        body_html = f"{sheet1}\n{sheet2}"

    return f"{head_html}\n<body>\n{body_html}\n</body>\n</html>\n"


def render_pdf(chrome: str, edition: str, out_pdf: Path, booklet: bool = False) -> None:
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    html_text = build_html(edition, booklet=booklet)
    suffix = "_booklet" if booklet else ""
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_html = Path(tmpdir) / f"leaflet_{edition}{suffix}.html"
        tmp_html.write_text(html_text, encoding="utf-8")
        cmd = [
            chrome,
            "--headless",
            "--no-sandbox",
            "--disable-gpu",
            "--no-pdf-header-footer",
            f"--print-to-pdf={out_pdf}",
            tmp_html.as_uri(),
        ]
        subprocess.run(cmd, check=True)
    print(f"Generated {out_pdf} ({out_pdf.stat().st_size:,} bytes)")


def main() -> None:
    chrome = shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")
    if not chrome:
        raise RuntimeError("google-chrome / chromium wird benötigt")
    render_pdf(chrome, "standard", OUT_STD_PDF, booklet=False)
    render_pdf(chrome, "pro", OUT_PRO_PDF, booklet=False)
    render_pdf(chrome, "standard", OUT_STD_BOOKLET_PDF, booklet=True)
    render_pdf(chrome, "pro", OUT_PRO_BOOKLET_PDF, booklet=True)


if __name__ == "__main__":
    main()
