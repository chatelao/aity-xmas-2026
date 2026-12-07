#!/usr/bin/env python3
"""
Generate circuitpython/docs/soldering_guide_a4.pdf — 4-page German A4 soldering guide
for customers with partially assembled PCBs (front LEDs factory-soldered; customer
solders the 2 tactile buttons SW102/SW101 and the Seeed Studio XIAO on the back,
recommended 5 pins only: 5V, GND, D10, D5, D6, with urgent warning against mounting
the XIAO with USB-C facing downward).

Requires:
  - Pillow (`PIL`)
  - `google-chrome` / `chromium` (headless `--print-to-pdf`)
"""

from __future__ import annotations

import base64
import html
from io import BytesIO
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT_PDF = HERE / "docs" / "soldering_guide_a4.pdf"
PCB_OUTLINE_JS = ROOT / "docs" / "pcb_outline.js"

# Tree bounding box in docs/pcb_outline.js (viewBox 0 0 75.41 105.60)
VB_W = 75.41
VB_H = 105.60

# Exact KiCad B.Cu positions converted to back-view (mirror X: bx = 75.41 - (wx - 94.5038), by = wy - 20.2345)
XIAO_CX, XIAO_CY = 38.54, 77.87
XIAO_W, XIAO_H = 17.50, 21.00
SW102_CX, SW102_CY = 19.71, 71.84  # Top button -> D5
SW101_CX, SW101_CY = 19.44, 79.69  # Bottom button -> D6
LS101_CX, LS101_CY = 26.54, 60.82  # Optional buzzer (unpopulated)

# XIAO 14 pins in back-view (star UP, USB-C UP)
LEFT_PINS = [
    ("D0", False, "Buzzer (opt.)"),
    ("D1", False, "TP101"),
    ("D2", False, "TP103"),
    ("D3", False, "Config / TP104"),
    ("D4", False, "TP105"),
    ("D5", True, "Taster A oben (SW102)"),
    ("D6", True, "Taster B unten (SW101)"),
]
RIGHT_PINS = [
    ("5V", True, "+5 V LEDs (VDD)"),
    ("GND", True, "Masse (LEDs/Taster)"),
    ("3V3", False, "frei (NC)"),
    ("D10", True, "LED-Daten (DIN)"),
    ("D9", False, "TP102"),
    ("D8", False, "TP107"),
    ("D7", False, "TP109"),
]
PIN_Y_START = 70.25
PIN_PITCH = 2.54
LEFT_PIN_X = 30.04
RIGHT_PIN_X = 47.04


def esc(text: str) -> str:
    return html.escape(text, quote=True)


def pcb_data_uri(path: Path) -> str:
    im = Image.open(path)
    w, h = im.size
    if w > h:
        crop_w = int(h * 0.78)
        left = max(0, (w - crop_w) // 2)
        im = im.crop((left, 0, min(w, left + crop_w), h))
    buf = BytesIO()
    im.save(buf, format="PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def load_back_outer_polygon() -> list[tuple[float, float]]:
    """Extract clean outer PCB outline from docs/pcb_outline.js and mirror horizontally for back view."""
    txt = PCB_OUTLINE_JS.read_text(encoding="utf-8")
    m = re.search(r"XMAS_PCB_OUTLINE\s*=\s*(\{.*\});?", txt, re.S)
    if not m:
        raise RuntimeError(f"Konnte XMAS_PCB_OUTLINE in {PCB_OUTLINE_JS} nicht finden.")
    data = json.loads(m.group(1))
    pts = [(float(x), float(y)) for x, y in re.findall(r"([0-9.]+)\s+([0-9.]+)", data["edgePath"])]
    raw_outer = pts[0:120] + pts[305:376]

    poly = raw_outer
    changed = True
    while changed:
        changed = False
        out: list[tuple[float, float]] = []
        for p in poly:
            if out and math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) < 0.05:
                changed = True
                continue
            if len(out) >= 2 and math.hypot(p[0] - out[-2][0], p[1] - out[-2][1]) < 0.05:
                out.pop()
                changed = True
                continue
            out.append(p)
        poly = out

    return [(VB_W - x, y) for x, y in poly]


def poly_path(poly: list[tuple[float, float]], scale: float = 1.0, tx: float = 0.0, ty: float = 0.0) -> str:
    parts = [f"M {poly[0][0] * scale + tx:.2f} {poly[0][1] * scale + ty:.2f}"]
    for x, y in poly[1:]:
        parts.append(f"L {x * scale + tx:.2f} {y * scale + ty:.2f}")
    parts.append("Z")
    return " ".join(parts)


def svg_buttons_detail() -> str:
    """Page 2: Detailed diagram of SW102 (top) and SW101 (bottom) button orientation & solder pads."""
    s = 1.65
    ox, oy = -4.5, -86.5  # bx=19.7 -> 28.0, bx=30.04 -> 45.1, by=60.8 -> 13.8, by=88.4 -> 59.4

    def mx(bx: float) -> float:
        return bx * s + ox

    def my(by: float) -> float:
        return by * s + oy

    sw2_x, sw2_y = mx(SW102_CX), my(SW102_CY)
    sw1_x, sw1_y = mx(SW101_CX), my(SW101_CY)
    ls_x, ls_y = mx(LS101_CX), my(LS101_CY)
    xiao_x0, xiao_y0 = mx(XIAO_CX - XIAO_W / 2), my(XIAO_CY - XIAO_H / 2)

    def draw_tact_footprint(cx: float, cy: float, label: str, sig: str) -> str:
        bw, bh = 5.1 * s, 5.1 * s
        px_off, py_off = 3.0 * s, 1.875 * s
        pw, ph = 1.3 * s, 0.9 * s
        return f"""
        <rect x="{cx - px_off - pw/2:.2f}" y="{cy - py_off - ph/2:.2f}" width="{pw:.2f}" height="{ph:.2f}" rx="0.6" fill="#EAB308" stroke="#A16207" stroke-width="0.35"/>
        <rect x="{cx + px_off - pw/2:.2f}" y="{cy - py_off - ph/2:.2f}" width="{pw:.2f}" height="{ph:.2f}" rx="0.6" fill="#EAB308" stroke="#A16207" stroke-width="0.35"/>
        <rect x="{cx - px_off - pw/2:.2f}" y="{cy + py_off - ph/2:.2f}" width="{pw:.2f}" height="{ph:.2f}" rx="0.6" fill="#EAB308" stroke="#A16207" stroke-width="0.35"/>
        <rect x="{cx + px_off - pw/2:.2f}" y="{cy + py_off - ph/2:.2f}" width="{pw:.2f}" height="{ph:.2f}" rx="0.6" fill="#EAB308" stroke="#A16207" stroke-width="0.35"/>
        <rect x="{cx - px_off - 0.5:.2f}" y="{cy - py_off - 0.5:.2f}" width="2.0" height="1.0" rx="0.2" fill="#CBD5E1" stroke="#475569" stroke-width="0.25"/>
        <rect x="{cx + px_off - 1.5:.2f}" y="{cy - py_off - 0.5:.2f}" width="2.0" height="1.0" rx="0.2" fill="#CBD5E1" stroke="#475569" stroke-width="0.25"/>
        <rect x="{cx - px_off - 0.5:.2f}" y="{cy + py_off - 0.5:.2f}" width="2.0" height="1.0" rx="0.2" fill="#CBD5E1" stroke="#475569" stroke-width="0.25"/>
        <rect x="{cx + px_off - 1.5:.2f}" y="{cy + py_off - 0.5:.2f}" width="2.0" height="1.0" rx="0.2" fill="#CBD5E1" stroke="#475569" stroke-width="0.25"/>
        <rect x="{cx - bw/2:.2f}" y="{cy - bh/2:.2f}" width="{bw:.2f}" height="{bh:.2f}" rx="1.1" fill="#F8FAFC" stroke="#FFFFFF" stroke-width="0.45"/>
        <circle cx="{cx:.2f}" cy="{cy:.2f}" r="{1.45*s:.2f}" fill="#334155" stroke="#94A3B8" stroke-width="0.35"/>
        <text x="{cx - bw/2 - 2.2:.2f}" y="{cy - 0.6:.2f}" text-anchor="end" font-size="2.6" font-weight="bold" fill="#FDE047">{label}</text>
        <text x="{cx - bw/2 - 2.2:.2f}" y="{cy + 2.5:.2f}" text-anchor="end" font-size="2.2" fill="#E2E8F0">{sig}</text>
        """

    d5_y = my(PIN_Y_START + 5 * PIN_PITCH)
    d6_y = my(PIN_Y_START + 6 * PIN_PITCH)
    xiao_pad_x = mx(LEFT_PIN_X)

    return f"""<svg viewBox="0 0 134 69" xmlns="http://www.w3.org/2000/svg" style="width:100%;height:auto;display:block;font-family:'DejaVu Sans',Arial,sans-serif;">
  <!-- Linkes Feld: Zoom Platine Rückseite (B.Cu) -->
  <rect x="0.5" y="0.5" width="76.5" height="68" rx="3" fill="#3B2F28" stroke="#94A3B8" stroke-width="0.5"/>
  <text x="4" y="5.8" font-size="2.75" font-weight="bold" fill="#F3D28A">Rückseite (Zoom links · Stern ist oben)</text>

  <!-- Optionaler Buzzer LS101 (leer lassen) -->
  <g opacity="0.58">
    <rect x="{ls_x - 7.0:.2f}" y="{ls_y - 7.0:.2f}" width="14.0" height="14.0" rx="1" fill="none" stroke="#FFFFFF" stroke-width="0.4" stroke-dasharray="1.5 1"/>
    <rect x="{ls_x - 7.4:.2f}" y="{ls_y - 7.4:.2f}" width="3.6" height="3.6" fill="#CBD5E1"/>
    <rect x="{ls_x + 3.8:.2f}" y="{ls_y - 7.4:.2f}" width="3.6" height="3.6" fill="#CBD5E1"/>
    <rect x="{ls_x - 7.4:.2f}" y="{ls_y + 3.8:.2f}" width="3.6" height="3.6" fill="#CBD5E1"/>
    <rect x="{ls_x + 3.8:.2f}" y="{ls_y + 3.8:.2f}" width="3.6" height="3.6" fill="#CBD5E1"/>
    <text x="{ls_x + 9.5:.2f}" y="{ls_y + 0.8:.2f}" font-size="2.2" fill="#CBD5E1">Buzzer-Feld (leer)</text>
  </g>

  <!-- Leiterbahn-Hinweise zu XIAO D5 & D6 -->
  <path d="M {sw2_x + 3.0*s:.2f} {sw2_y - 1.875*s:.2f} L {xiao_pad_x - 3:.2f} {d5_y:.2f} L {xiao_pad_x:.2f} {d5_y:.2f}" fill="none" stroke="#86EFAC" stroke-width="0.7" stroke-dasharray="1.4 0.9"/>
  <path d="M {sw1_x + 3.0*s:.2f} {sw1_y - 1.875*s:.2f} L {xiao_pad_x - 3:.2f} {d6_y:.2f} L {xiao_pad_x:.2f} {d6_y:.2f}" fill="none" stroke="#86EFAC" stroke-width="0.7" stroke-dasharray="1.4 0.9"/>

  <!-- XIAO Umriss (noch unbestückt) -->
  <rect x="{xiao_x0:.2f}" y="{xiao_y0:.2f}" width="28" height="{XIAO_H*s:.2f}" rx="2" fill="none" stroke="#FFFFFF" stroke-width="0.55" stroke-dasharray="2 1.2"/>
  <text x="{xiao_x0 + 3:.2f}" y="{xiao_y0 + 5.0:.2f}" font-size="2.3" font-weight="bold" fill="#E2E8F0">XIAO-Platz</text>
  <text x="{xiao_x0 + 3:.2f}" y="{xiao_y0 + 8.2:.2f}" font-size="2.05" fill="#CBD5E1">(erst nach den</text>
  <text x="{xiao_x0 + 3:.2f}" y="{xiao_y0 + 11.0:.2f}" font-size="2.05" fill="#CBD5E1">Tastern löten!)</text>

  <!-- D5 / D6 Pads am XIAO links -->
  <rect x="{xiao_pad_x - 2.3:.2f}" y="{d5_y - 1.4:.2f}" width="4.6" height="2.8" rx="1" fill="#EAB308" stroke="#16A34A" stroke-width="0.5"/>
  <text x="{xiao_pad_x + 3.6:.2f}" y="{d5_y + 0.85:.2f}" font-size="2.4" font-weight="bold" fill="#86EFAC">D5</text>
  <rect x="{xiao_pad_x - 2.3:.2f}" y="{d6_y - 1.4:.2f}" width="4.6" height="2.8" rx="1" fill="#EAB308" stroke="#16A34A" stroke-width="0.5"/>
  <text x="{xiao_pad_x + 3.6:.2f}" y="{d6_y + 0.85:.2f}" font-size="2.4" font-weight="bold" fill="#86EFAC">D6</text>

  <!-- Die zwei Taster -->
  {draw_tact_footprint(sw2_x, sw2_y, "SW102", "Taster A (D5)")}
  {draw_tact_footprint(sw1_x, sw1_y, "SW101", "Taster B (D6)")}

  <!-- Hinweis unten links (sauber unterhalb von XIAO-Platz) -->
  <text x="38.5" y="65.6" text-anchor="middle" font-size="2.25" fill="#F8FAFC">4 Beinchen zeigen nach <tspan font-weight="bold" fill="#FDE047">LINKS &amp; RECHTS</tspan></text>

  <!-- Rechtes Feld oben: RICHTIG -->
  <rect x="79.5" y="0.5" width="54" height="32.5" rx="2.5" fill="#F0FDF4" stroke="#16A34A" stroke-width="0.7"/>
  <text x="82.5" y="6" font-size="2.9" font-weight="bold" fill="#15803D">✓ RICHTIG</text>
  <text x="82.5" y="9.6" font-size="2.2" fill="#166534">Beinchen waagerecht (links/rechts)</text>
  <g transform="translate(91.5, 21.5)">
    <rect x="-7.8" y="-4.8" width="3.4" height="2.1" rx="0.5" fill="#EAB308"/>
    <rect x="4.4" y="-4.8" width="3.4" height="2.1" rx="0.5" fill="#EAB308"/>
    <rect x="-7.8" y="2.7" width="3.4" height="2.1" rx="0.5" fill="#EAB308"/>
    <rect x="4.4" y="2.7" width="3.4" height="2.1" rx="0.5" fill="#EAB308"/>
    <rect x="-7.2" y="-4.4" width="2.7" height="1.3" fill="#94A3B8"/>
    <rect x="4.5" y="-4.4" width="2.7" height="1.3" fill="#94A3B8"/>
    <rect x="-7.2" y="3.1" width="2.7" height="1.3" fill="#94A3B8"/>
    <rect x="4.5" y="3.1" width="2.7" height="1.3" fill="#94A3B8"/>
    <rect x="-5.0" y="-5.0" width="10.0" height="10.0" rx="1.3" fill="#FFFFFF" stroke="#475569" stroke-width="0.5"/>
    <circle cx="0" cy="0" r="2.7" fill="#1E293B"/>
    <text x="10.5" y="-0.8" font-size="2.25" font-weight="bold" fill="#15803D">180° drehen</text>
    <text x="10.5" y="2.4" font-size="2.25" fill="#15803D">ist egal!</text>
  </g>

  <!-- Rechtes Feld unten: FALSCH -->
  <rect x="79.5" y="36" width="54" height="32.5" rx="2.5" fill="#FEF2F2" stroke="#DC2626" stroke-width="0.7"/>
  <text x="82.5" y="41.5" font-size="2.9" font-weight="bold" fill="#B91C1C">✗ FALSCH (90° gedreht)</text>
  <text x="82.5" y="45.1" font-size="2.2" fill="#991B1B">Beinchen oben/unten: passt nicht!</text>
  <g transform="translate(91.5, 57)">
    <rect x="-7.8" y="-4.8" width="3.4" height="2.1" rx="0.5" fill="#EAB308"/>
    <rect x="4.4" y="-4.8" width="3.4" height="2.1" rx="0.5" fill="#EAB308"/>
    <rect x="-7.8" y="2.7" width="3.4" height="2.1" rx="0.5" fill="#EAB308"/>
    <rect x="4.4" y="2.7" width="3.4" height="2.1" rx="0.5" fill="#EAB308"/>
    <rect x="-4.5" y="-7.2" width="1.3" height="2.7" fill="#DC2626"/>
    <rect x="3.2" y="-7.2" width="1.3" height="2.7" fill="#DC2626"/>
    <rect x="-4.5" y="4.5" width="1.3" height="2.7" fill="#DC2626"/>
    <rect x="3.2" y="4.5" width="1.3" height="2.7" fill="#DC2626"/>
    <rect x="-5.0" y="-5.0" width="10.0" height="10.0" rx="1.3" fill="#FFFFFF" stroke="#DC2626" stroke-width="0.6"/>
    <circle cx="0" cy="0" r="2.7" fill="#475569"/>
    <line x1="-5.6" y1="-5.6" x2="5.6" y2="5.6" stroke="#DC2626" stroke-width="1.3" stroke-linecap="round"/>
    <line x1="5.6" y1="-5.6" x2="-5.6" y2="5.6" stroke="#DC2626" stroke-width="1.3" stroke-linecap="round"/>
    <text x="10.5" y="-0.8" font-size="2.2" font-weight="bold" fill="#B91C1C">Schließt</text>
    <text x="10.5" y="2.4" font-size="2.2" font-weight="bold" fill="#B91C1C">dauerhaft kurz!</text>
  </g>
</svg>"""


def svg_xiao_orientation_warning(back_poly: list[tuple[float, float]]) -> str:
    """Page 2: Big 3-panel visual comparison warning against USB-C facing down or module upside-down."""
    s = 0.49  # Tree 69.4*0.49=34.0 wide, 99.6*0.49=48.8 tall -> fits cleanly in y=9.5..60
    tree_path = poly_path(back_poly, scale=s, tx=0.0, ty=0.0)

    def xiao_box_at_tree(usb_down: bool) -> str:
        x = (XIAO_CX - XIAO_W / 2) * s
        y = (XIAO_CY - XIAO_H / 2) * s
        w = XIAO_W * s
        h = XIAO_H * s
        usb_w = 4.4
        usb_h = 2.3
        usb_x = x + (w - usb_w) / 2
        if not usb_down:
            usb_y = y - 1.2
            col = "#16A34A"
            arrow = (
                f'<line x1="{x + w/2:.2f}" y1="{y - 2.0:.2f}" x2="{x + w/2:.2f}" y2="{y - 10.5:.2f}" stroke="#16A34A" stroke-width="1.5" stroke-linecap="round"/>'
                f'<polygon points="{x + w/2:.2f},{y - 12.5:.2f} {x + w/2 - 2.0:.2f},{y - 8.6:.2f} {x + w/2 + 2.0:.2f},{y - 8.6:.2f}" fill="#16A34A"/>'
                f'<rect x="{x + w/2 - 13.5:.2f}" y="{y - 18.8:.2f}" width="27" height="5.2" rx="1.2" fill="#16A34A"/>'
                f'<text x="{x + w/2:.2f}" y="{y - 15.2:.2f}" text-anchor="middle" font-size="2.65" font-weight="bold" fill="#FFFFFF">USB-C OBEN!</text>'
            )
            badge = ""
        else:
            usb_y = y + h - 1.1
            col = "#DC2626"
            arrow = (
                f'<line x1="{x + w/2:.2f}" y1="{y + h + 1.8:.2f}" x2="{x + w/2:.2f}" y2="{y + h + 7.2:.2f}" stroke="#DC2626" stroke-width="1.5" stroke-linecap="round"/>'
                f'<polygon points="{x + w/2:.2f},{y + h + 9.4:.2f} {x + w/2 - 2.0:.2f},{y + h + 5.8:.2f} {x + w/2 + 2.0:.2f},{y + h + 5.8:.2f}" fill="#DC2626"/>'
                f'<rect x="{x + w/2 - 18.5:.2f}" y="{y - 17.0:.2f}" width="37" height="5.2" rx="1.2" fill="#DC2626"/>'
                f'<text x="{x + w/2:.2f}" y="{y - 13.4:.2f}" text-anchor="middle" font-size="2.55" font-weight="bold" fill="#FFFFFF">USB-C UNTEN = DEFEKT!</text>'
            )
            badge = (
                f'<line x1="{x - 1.4:.2f}" y1="{y - 1.4:.2f}" x2="{x + w + 1.4:.2f}" y2="{y + h + 1.4:.2f}" stroke="#EF4444" stroke-width="2.0" stroke-linecap="round"/>'
                f'<line x1="{x + w + 1.4:.2f}" y1="{y - 1.4:.2f}" x2="{x - 1.4:.2f}" y2="{y + h + 1.4:.2f}" stroke="#EF4444" stroke-width="2.0" stroke-linecap="round"/>'
            )

        silk_notch = f'<path d="M {x-0.4:.2f} {y-0.4:.2f} H {x+w/2-2.4:.2f} V {y-1.6:.2f} H {x+w/2+2.4:.2f} V {y-0.4:.2f} H {x+w+0.4:.2f} V {y+h+0.4:.2f} H {x-0.4:.2f} Z" fill="none" stroke="#FFFFFF" stroke-width="0.4" stroke-dasharray="1.1 0.7"/>'

        b1x, b1y = SW102_CX * s, SW102_CY * s
        b2x, b2y = SW101_CX * s, SW101_CY * s
        btns = (
            f'<rect x="{b1x-1.4:.2f}" y="{b1y-1.4:.2f}" width="2.8" height="2.8" rx="0.4" fill="#F1F5F9" stroke="#94A3B8" stroke-width="0.25"/>'
            f'<circle cx="{b1x:.2f}" cy="{b1y:.2f}" r="0.8" fill="#334155"/>'
            f'<rect x="{b2x-1.4:.2f}" y="{b2y-1.4:.2f}" width="2.8" height="2.8" rx="0.4" fill="#F1F5F9" stroke="#94A3B8" stroke-width="0.25"/>'
            f'<circle cx="{b2x:.2f}" cy="{b2y:.2f}" r="0.8" fill="#334155"/>'
        )

        shield_y = y + 3.8 if not usb_down else y + 1.6
        xiao_body = (
            f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="1.0" fill="#0F172A" stroke="{col}" stroke-width="0.8"/>'
            f'<rect x="{x+1.5:.2f}" y="{shield_y:.2f}" width="{w-3.0:.2f}" height="4.5" rx="0.4" fill="#94A3B8"/>'
            f'<rect x="{usb_x:.2f}" y="{usb_y:.2f}" width="{usb_w:.2f}" height="{usb_h:.2f}" rx="0.5" fill="#E2E8F0" stroke="#334155" stroke-width="0.4"/>'
            f'<text x="{usb_x + usb_w/2:.2f}" y="{usb_y + 1.65:.2f}" text-anchor="middle" font-size="1.45" font-weight="bold" fill="#0F172A">USB</text>'
        )
        return btns + silk_notch + xiao_body + badge + arrow

    return f"""<svg viewBox="0 0 182 73" xmlns="http://www.w3.org/2000/svg" style="width:100%;height:auto;display:block;font-family:'DejaVu Sans',Arial,sans-serif;">
  <!-- PANEL 1: RICHTIG -->
  <rect x="0.5" y="0.5" width="58" height="72" rx="3" fill="#F0FDF4" stroke="#16A34A" stroke-width="0.9"/>
  <rect x="0.5" y="0.5" width="58" height="8.5" rx="3" fill="#15803D"/>
  <rect x="0.5" y="5" width="58" height="4" fill="#15803D"/>
  <text x="29.5" y="6.2" text-anchor="middle" font-size="3.2" font-weight="bold" fill="#FFFFFF">✓ 1. RICHTIG</text>

  <g transform="translate(11.0, 9.5)">
    <path d="{tree_path}" fill="#3B2F28" stroke="#1E293B" stroke-width="0.45"/>
    {xiao_box_at_tree(usb_down=False)}
  </g>
  <text x="29.5" y="64.0" text-anchor="middle" font-size="2.45" font-weight="bold" fill="#14532D">USB-C zeigt NACH OBEN</text>
  <text x="29.5" y="67.2" text-anchor="middle" font-size="2.15" fill="#166534">Richtung Sternspitze (in die</text>
  <text x="29.5" y="70.1" text-anchor="middle" font-size="2.15" fill="#166534">weiße Druck-Ausbuchtung).</text>

  <!-- PANEL 2: FALSCH - USB-C NACH UNTEN -->
  <rect x="62" y="0.5" width="58" height="72" rx="3" fill="#FEF2F2" stroke="#DC2626" stroke-width="0.9"/>
  <rect x="62" y="0.5" width="58" height="8.5" rx="3" fill="#B91C1C"/>
  <rect x="62" y="5" width="58" height="4" fill="#B91C1C"/>
  <text x="91" y="6.2" text-anchor="middle" font-size="3.1" font-weight="bold" fill="#FFFFFF">✗ 2. FALSCH: 180° VERDREHT</text>

  <g transform="translate(72.5, 9.5)">
    <path d="{tree_path}" fill="#3B2F28" stroke="#1E293B" stroke-width="0.45"/>
    {xiao_box_at_tree(usb_down=True)}
  </g>
  <text x="91" y="64.0" text-anchor="middle" font-size="2.45" font-weight="bold" fill="#991B1B">NIEMALS USB-C nach unten!</text>
  <text x="91" y="67.2" text-anchor="middle" font-size="2.15" fill="#7F1D1D">5V &amp; GND landen auf Taster-Pins</text>
  <text x="91" y="70.1" text-anchor="middle" font-size="2.15" font-weight="bold" fill="#991B1B">→ Kurzschluss / Modul-Tod!</text>

  <!-- PANEL 3: FALSCH - KOPFÜBER -->
  <rect x="123.5" y="0.5" width="58" height="72" rx="3" fill="#FEF2F2" stroke="#DC2626" stroke-width="0.9"/>
  <rect x="123.5" y="0.5" width="58" height="8.5" rx="3" fill="#B91C1C"/>
  <rect x="123.5" y="5" width="58" height="4" fill="#B91C1C"/>
  <text x="152.5" y="6.2" text-anchor="middle" font-size="3.1" font-weight="bold" fill="#FFFFFF">✗ 3. FALSCH: KOPFÜBER</text>

  <text x="152.5" y="14.2" text-anchor="middle" font-size="2.35" font-weight="bold" fill="#15803D">✓ SO muss es im Profil aussehen:</text>
  <rect x="131" y="27.0" width="43" height="3.0" rx="0.5" fill="#3B2F28" stroke="#1E293B" stroke-width="0.35"/>
  <text x="152.5" y="29.2" text-anchor="middle" font-size="1.95" fill="#FDE047">Baum-Platine (Rückseite oben)</text>
  <rect x="138" y="24.3" width="29" height="2.4" rx="0.4" fill="#0F172A"/>
  <rect x="147.5" y="19.2" width="10" height="5.1" rx="0.8" fill="#CBD5E1" stroke="#334155" stroke-width="0.4"/>
  <text x="152.5" y="22.5" text-anchor="middle" font-size="2.0" font-weight="bold" fill="#0F172A">USB-C</text>
  <rect x="140" y="22.5" width="5" height="1.8" fill="#94A3B8"/>
  <text x="152.5" y="17.2" text-anchor="middle" font-size="2.0" fill="#15803D">Bauteile &amp; Pin-Namen schauen nach OBEN!</text>

  <line x1="128" y1="34.5" x2="177" y2="34.5" stroke="#FECACA" stroke-width="0.5" stroke-dasharray="1.5 1"/>

  <text x="152.5" y="39.5" text-anchor="middle" font-size="2.35" font-weight="bold" fill="#B91C1C">✗ NICHT kopfüber auflegen:</text>
  <rect x="131" y="54.8" width="43" height="3.0" rx="0.5" fill="#3B2F28" stroke="#1E293B" stroke-width="0.35"/>
  <rect x="147.5" y="49.4" width="10" height="5.1" rx="0.8" fill="#CBD5E1" stroke="#DC2626" stroke-width="0.5"/>
  <text x="152.5" y="52.7" text-anchor="middle" font-size="2.0" font-weight="bold" fill="#B91C1C">USB-C</text>
  <rect x="138" y="47.0" width="29" height="2.4" rx="0.4" fill="#0F172A"/>
  <line x1="142" y1="43" x2="163" y2="56" stroke="#DC2626" stroke-width="1.9" stroke-linecap="round"/>
  <line x1="163" y1="43" x2="142" y2="56" stroke="#DC2626" stroke-width="1.9" stroke-linecap="round"/>

  <text x="152.5" y="64.0" text-anchor="middle" font-size="2.45" font-weight="bold" fill="#991B1B">USB-C &amp; Chip nie nach unten!</text>
  <text x="152.5" y="67.2" text-anchor="middle" font-size="2.15" fill="#7F1D1D">Flache XIAO-Unterseite liegt</text>
  <text x="152.5" y="70.1" text-anchor="middle" font-size="2.15" fill="#7F1D1D">plan auf — keine Stiftleisten!</text>
</svg>"""


def svg_five_pin_map(back_poly: list[tuple[float, float]]) -> str:
    """Page 3: Large, true-to-PCB zoomed solder map highlighting the 5 recommended pins."""
    # viewBox="0 0 180 82": clean space on left (x=2..30), PCB zoom (x=31..109, y=9.5..74.5), right labels (x=110..178)
    s = 1.72
    tx = 31.0 - 11.0 * s  # bx=11 -> 31, bx=19.7 -> 46.0, bx=30.04 -> 63.7, bx=38.54 -> 78.4, bx=47.04 -> 93.0
    ty = 11.0 - 57.5 * s  # by=57.5 -> 11, by=66.17 -> 25.9, by=70.25 -> 32.9, by=85.49 -> 59.1, by=88.37 -> 64.1

    def mx(bx: float) -> float:
        return bx * s + tx

    def my(by: float) -> float:
        return by * s + ty

    tree_path = poly_path(back_poly, scale=s, tx=tx, ty=ty)

    ux = mx(XIAO_CX - XIAO_W / 2)
    uy = my(XIAO_CY - XIAO_H / 2)
    uw = XIAO_W * s
    uh = XIAO_H * s
    ucx = mx(XIAO_CX)

    sw2x, sw2y = mx(SW102_CX), my(SW102_CY)
    sw1x, sw1y = mx(SW101_CX), my(SW101_CY)
    lsx, lsy = mx(LS101_CX), my(LS101_CY)

    step_badge = {
        "5V": "1",
        "D6": "2",
        "D5": "3",
        "D10": "4",
        "GND": "5",
    }

    pads_svg: list[str] = []

    # Left column pads (D0..D6)
    lpx = mx(LEFT_PIN_X)
    for idx, (pname, rec, desc) in enumerate(LEFT_PINS):
        py = my(PIN_Y_START + idx * PIN_PITCH)
        if rec:
            bnum = step_badge[pname]
            pads_svg.append(
                f'<rect x="{lpx - 2.7:.2f}" y="{py - 1.6:.2f}" width="5.4" height="3.2" rx="1.2" fill="#FACC15" stroke="#15803D" stroke-width="0.75"/>'
                f'<circle cx="{lpx - 2.2:.2f}" cy="{py:.2f}" r="0.9" fill="#16A34A"/>'
                f'<line x1="{lpx - 2.9:.2f}" y1="{py:.2f}" x2="{lpx - 6.8:.2f}" y2="{py:.2f}" stroke="#4ADE80" stroke-width="0.7"/>'
                f'<circle cx="{lpx - 9.2:.2f}" cy="{py:.2f}" r="2.1" fill="#16A34A"/>'
                f'<text x="{lpx - 9.2:.2f}" y="{py + 0.75:.2f}" text-anchor="middle" font-size="2.45" font-weight="bold" fill="#FFFFFF">{bnum}</text>'
                f'<text x="{lpx + 3.2:.2f}" y="{py + 0.8:.2f}" font-size="2.15" font-weight="bold" fill="#FDE047">{esc(pname)}</text>'
            )
        else:
            pads_svg.append(
                f'<rect x="{lpx - 2.5:.2f}" y="{py - 1.45:.2f}" width="5.0" height="2.9" rx="1.1" fill="#64748B" fill-opacity="0.42" stroke="#94A3B8" stroke-width="0.35" stroke-dasharray="1.0 0.6"/>'
                f'<text x="{lpx + 3.2:.2f}" y="{py + 0.75:.2f}" font-size="1.85" fill="#94A3B8">{esc(pname)}</text>'
            )

    # Right column pads (5V, GND, 3V3, D10, D9, D8, D7)
    rpx = mx(RIGHT_PIN_X)
    for idx, (pname, rec, desc) in enumerate(RIGHT_PINS):
        py = my(PIN_Y_START + idx * PIN_PITCH)
        if rec:
            bnum = step_badge[pname]
            pads_svg.append(
                f'<rect x="{rpx - 2.7:.2f}" y="{py - 1.6:.2f}" width="5.4" height="3.2" rx="1.2" fill="#FACC15" stroke="#15803D" stroke-width="0.75"/>'
                f'<circle cx="{rpx + 2.2:.2f}" cy="{py:.2f}" r="0.9" fill="#16A34A"/>'
                f'<line x1="{rpx + 2.9:.2f}" y1="{py:.2f}" x2="{111.5:.2f}" y2="{py:.2f}" stroke="#16A34A" stroke-width="0.7"/>'
                f'<circle cx="114.2" cy="{py:.2f}" r="2.1" fill="#16A34A"/>'
                f'<text x="114.2" y="{py + 0.75:.2f}" text-anchor="middle" font-size="2.45" font-weight="bold" fill="#FFFFFF">{bnum}</text>'
                f'<text x="117.5" y="{py + 0.85:.2f}" font-size="2.6" font-weight="bold" fill="#14532D">{esc(pname)}</text>'
                f'<text x="125.0" y="{py + 0.8:.2f}" font-size="2.2" fill="#334155">({esc(desc)})</text>'
                f'<text x="{rpx - 3.2:.2f}" y="{py + 0.8:.2f}" text-anchor="end" font-size="2.15" font-weight="bold" fill="#FDE047">{esc(pname)}</text>'
            )
        else:
            pads_svg.append(
                f'<rect x="{rpx - 2.5:.2f}" y="{py - 1.45:.2f}" width="5.0" height="2.9" rx="1.1" fill="#64748B" fill-opacity="0.42" stroke="#94A3B8" stroke-width="0.35" stroke-dasharray="1.0 0.6"/>'
                f'<text x="{rpx - 3.2:.2f}" y="{py + 0.75:.2f}" text-anchor="end" font-size="1.85" fill="#94A3B8">{esc(pname)}</text>'
                f'<text x="112.0" y="{py + 0.75:.2f}" font-size="2.05" fill="#64748B">{esc(pname)} · frei lassen</text>'
            )

    y_5v = my(PIN_Y_START + 0 * PIN_PITCH)
    y_gnd = my(PIN_Y_START + 1 * PIN_PITCH)
    y_mid_pwr = (y_5v + y_gnd) / 2.0

    y_d5 = my(PIN_Y_START + 5 * PIN_PITCH)
    y_d6 = my(PIN_Y_START + 6 * PIN_PITCH)

    def draw_soldered_btn(cx: float, cy: float) -> str:
        bw, bh = 5.1 * s, 5.1 * s
        pxo, pyo = 3.0 * s, 1.875 * s
        return (
            f'<rect x="{cx - pxo - 1.2:.2f}" y="{cy - pyo - 0.85:.2f}" width="2.4" height="1.7" rx="0.35" fill="#CBD5E1" stroke="#475569" stroke-width="0.3"/>'
            f'<rect x="{cx + pxo - 1.2:.2f}" y="{cy - pyo - 0.85:.2f}" width="2.4" height="1.7" rx="0.35" fill="#CBD5E1" stroke="#475569" stroke-width="0.3"/>'
            f'<rect x="{cx - pxo - 1.2:.2f}" y="{cy + pyo - 0.85:.2f}" width="2.4" height="1.7" rx="0.35" fill="#CBD5E1" stroke="#475569" stroke-width="0.3"/>'
            f'<rect x="{cx + pxo - 1.2:.2f}" y="{cy + pyo - 0.85:.2f}" width="2.4" height="1.7" rx="0.35" fill="#CBD5E1" stroke="#475569" stroke-width="0.3"/>'
            f'<rect x="{cx - bw/2:.2f}" y="{cy - bh/2:.2f}" width="{bw:.2f}" height="{bh:.2f}" rx="1.1" fill="#F8FAFC" stroke="#475569" stroke-width="0.45"/>'
            f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{1.45*s:.2f}" fill="#334155"/>'
        )

    return f"""<svg viewBox="0 0 180 82" xmlns="http://www.w3.org/2000/svg" style="width:100%;height:auto;display:block;font-family:'DejaVu Sans',Arial,sans-serif;">
  <defs>
    <clipPath id="board-zoom-clip">
      <rect x="30" y="9.5" width="79" height="65" rx="3.2"/>
    </clipPath>
  </defs>

  <!-- Hintergrundkarte -->
  <rect x="0.5" y="0.5" width="179" height="81" rx="3" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="0.6"/>

  <!-- Gezoomter Baum-Ausschnitt (Rückseite, Stern OBEN) -->
  <rect x="30" y="9.5" width="79" height="65" rx="3.2" fill="#E2E8F0" stroke="#94A3B8" stroke-width="0.5"/>
  <g clip-path="url(#board-zoom-clip)">
    <path d="{tree_path}" fill="#3B2F28" stroke="#1E293B" stroke-width="0.55"/>
  </g>

  <!-- Richtungshinweise oben / unten -->
  <rect x="26" y="1.8" width="90" height="5.8" rx="1.5" fill="#15803D"/>
  <text x="71" y="5.7" text-anchor="middle" font-size="2.65" font-weight="bold" fill="#FFFFFF">↑ USB-C-Buchse zeigt NACH OBEN (Sternspitze) ↑</text>
  <text x="69.5" y="79.2" text-anchor="middle" font-size="2.35" font-weight="bold" fill="#475569">↓ Unten = Baumstamm ↓</text>

  <!-- Optionaler Buzzer LS101 (grau / leer) -->
  <g opacity="0.55">
    <rect x="{lsx - 7.5:.2f}" y="{lsy - 7.5:.2f}" width="15" height="15" rx="1" fill="none" stroke="#FFFFFF" stroke-width="0.35" stroke-dasharray="1.4 0.9"/>
    <rect x="{lsx - 7.7:.2f}" y="{lsy - 7.7:.2f}" width="3.8" height="3.8" fill="#CBD5E1"/>
    <rect x="{lsx + 3.9:.2f}" y="{lsy - 7.7:.2f}" width="3.8" height="3.8" fill="#CBD5E1"/>
    <rect x="{lsx - 7.7:.2f}" y="{lsy + 3.9:.2f}" width="3.8" height="3.8" fill="#CBD5E1"/>
    <rect x="{lsx + 3.9:.2f}" y="{lsy + 3.9:.2f}" width="3.8" height="3.8" fill="#CBD5E1"/>
    <text x="{lsx:.2f}" y="{lsy + 0.7:.2f}" text-anchor="middle" font-size="1.95" fill="#F8FAFC">LS101 (leer)</text>
  </g>

  <!-- Verbindungen Taster -> XIAO D5 / D6 -->
  <path d="M {sw2x + 3.0*s:.2f} {sw2y - 1.875*s:.2f} L {lpx - 4.5:.2f} {y_d5:.2f} L {lpx - 2.7:.2f} {y_d5:.2f}" fill="none" stroke="#86EFAC" stroke-width="0.75" stroke-dasharray="1.4 0.8"/>
  <path d="M {sw1x + 3.0*s:.2f} {sw1y - 1.875*s:.2f} L {lpx - 4.5:.2f} {y_d6:.2f} L {lpx - 2.7:.2f} {y_d6:.2f}" fill="none" stroke="#86EFAC" stroke-width="0.75" stroke-dasharray="1.4 0.8"/>

  <!-- Die zwei Taster (links) -->
  {draw_soldered_btn(sw2x, sw2y)}
  {draw_soldered_btn(sw1x, sw1y)}

  <!-- Saubere Taster-Labels ganz links außerhalb des dunklen Baum-Bereichs -->
  <line x1="27.5" y1="{sw2y:.2f}" x2="{sw2x - 5.2:.2f}" y2="{sw2y:.2f}" stroke="#15803D" stroke-width="0.55"/>
  <text x="26.2" y="{sw2y - 0.6:.2f}" text-anchor="end" font-size="2.45" font-weight="bold" fill="#0F172A">SW102 (oben)</text>
  <text x="26.2" y="{sw2y + 2.3:.2f}" text-anchor="end" font-size="2.1" fill="#15803D">Taster A → (3) D5</text>

  <line x1="27.5" y1="{sw1y:.2f}" x2="{sw1x - 5.2:.2f}" y2="{sw1y:.2f}" stroke="#15803D" stroke-width="0.55"/>
  <text x="26.2" y="{sw1y - 0.6:.2f}" text-anchor="end" font-size="2.45" font-weight="bold" fill="#0F172A">SW101 (unten)</text>
  <text x="26.2" y="{sw1y + 2.3:.2f}" text-anchor="end" font-size="2.1" fill="#15803D">Taster B → (2) D6</text>

  <!-- Weiße Bestückungsdruck-Kontur mit USB-C-Ausbuchtung OBEN -->
  <path d="M {ux - 0.7:.2f} {uy - 0.7:.2f} H {ucx - 6.3:.2f} V {uy - 2.8:.2f} H {ucx + 6.3:.2f} V {uy - 0.7:.2f} H {ux + uw + 0.7:.2f} V {uy + uh + 0.7:.2f} H {ux - 0.7:.2f} Z" fill="none" stroke="#FFFFFF" stroke-width="0.65"/>

  <!-- XIAO Modul (flach auf Platine, USB-C OBEN) -->
  <rect x="{ux:.2f}" y="{uy:.2f}" width="{uw:.2f}" height="{uh:.2f}" rx="1.8" fill="#111827" stroke="#F3D28A" stroke-width="0.65"/>
  <!-- USB-C Buchse ragt OBEN heraus -->
  <rect x="{ucx - 7.6:.2f}" y="{uy - 3.0:.2f}" width="15.2" height="8.6" rx="1.2" fill="#CBD5E1" stroke="#334155" stroke-width="0.55"/>
  <text x="{ucx:.2f}" y="{uy + 2.3:.2f}" text-anchor="middle" font-size="2.7" font-weight="bold" fill="#0F172A">USB-C</text>

  <!-- Innen-Hinweis auf XIAO (schmal genug, sodass D0–D6 & 5V–D7 Abstand haben) -->
  <rect x="{ucx - 6.8:.2f}" y="{uy + 10.6:.2f}" width="13.6" height="8.2" rx="0.9" fill="#334155" stroke="#64748B" stroke-width="0.35"/>
  <text x="{ucx:.2f}" y="{uy + 14.0:.2f}" text-anchor="middle" font-size="1.8" font-weight="bold" fill="#F8FAFC">Seeed XIAO</text>
  <text x="{ucx:.2f}" y="{uy + 16.9:.2f}" text-anchor="middle" font-size="1.6" fill="#CBD5E1">RP2040 / C6</text>

  <!-- Hinweis: Unterseiten-Pads nicht verzinnen -->
  <rect x="{ucx - 7.2:.2f}" y="{uy + 22.0:.2f}" width="14.4" height="7.0" rx="0.9" fill="#FEF3C7" fill-opacity="0.16" stroke="#FDE047" stroke-width="0.35" stroke-dasharray="1.0 0.6"/>
  <text x="{ucx:.2f}" y="{uy + 24.9:.2f}" text-anchor="middle" font-size="1.55" font-weight="bold" fill="#FDE047">Goldpads</text>
  <text x="{ucx:.2f}" y="{uy + 27.3:.2f}" text-anchor="middle" font-size="1.5" fill="#FEF08A">frei lassen!</text>

  <!-- Alle 14 Pads + Callouts -->
  {"".join(pads_svg)}

  <!-- Warnmarkierung sauber RECHTS neben 5V & GND Labels (keine Überlappung!) -->
  <path d="M 150.0 {y_5v:.2f} H 152.8 V {y_gnd:.2f} H 150.0" fill="none" stroke="#DC2626" stroke-width="0.7"/>
  <rect x="154.0" y="{y_mid_pwr - 4.0:.2f}" width="23.5" height="8.0" rx="1.1" fill="#FEF2F2" stroke="#DC2626" stroke-width="0.55"/>
  <text x="165.75" y="{y_mid_pwr - 0.7:.2f}" text-anchor="middle" font-size="2.1" font-weight="bold" fill="#B91C1C">! KEINE Brücke</text>
  <text x="165.75" y="{y_mid_pwr + 2.3:.2f}" text-anchor="middle" font-size="2.0" font-weight="bold" fill="#991B1B">5V ↔ GND</text>

  <!-- Legende ganz links oben -->
  <text x="3.0" y="13.5" font-size="2.3" font-weight="bold" fill="#15803D">Links: nur D5 &amp; D6</text>
  <text x="3.0" y="16.8" font-size="2.05" fill="#475569">(D0–D4 frei lassen)</text>
  <text x="3.0" y="21.6" font-size="2.05" fill="#1E293B">(2) D6 ganz unten</text>
  <text x="3.0" y="24.6" font-size="2.05" fill="#1E293B">(3) D5 darüber</text>

  <!-- Legende ganz links unten -->
  <rect x="2.8" y="65.2" width="24.5" height="9.0" rx="1.2" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="0.4"/>
  <circle cx="5.8" cy="68.2" r="1.4" fill="#16A34A"/>
  <text x="8.5" y="69.0" font-size="2.0" font-weight="bold" fill="#14532D">5 Pins löten (1–5)</text>
  <rect x="4.5" y="71.2" width="2.8" height="1.6" rx="0.5" fill="#94A3B8"/>
  <text x="8.5" y="72.6" font-size="2.0" fill="#64748B">9 Pins frei lassen</text>
</svg>"""


def svg_solder_fillet() -> str:
    """Page 3: Cross-section diagram showing proper concave fillet vs poor joint vs solder bridge."""
    return """<svg viewBox="0 0 180 30" xmlns="http://www.w3.org/2000/svg" style="width:100%;height:auto;display:block;font-family:'DejaVu Sans',Arial,sans-serif;">
  <!-- 1. RICHTIG: Hohlkehle -->
  <rect x="0.5" y="0.5" width="58" height="29" rx="2.5" fill="#F0FDF4" stroke="#16A34A" stroke-width="0.65"/>
  <text x="3.5" y="5.5" font-size="2.9" font-weight="bold" fill="#15803D">✓ Perfekte Lötstelle</text>
  <rect x="5" y="19.5" width="48" height="4.0" rx="0.5" fill="#3B2F28"/>
  <rect x="9" y="18.3" width="22" height="1.2" fill="#EAB308"/>
  <rect x="18" y="12.2" width="32" height="6.1" rx="0.5" fill="#0F172A"/>
  <rect x="17.5" y="12.2" width="2.1" height="6.1" fill="#EAB308"/>
  <path d="M 10.5 18.3 Q 16.5 17.5 18.0 12.6 L 18.0 18.3 Z" fill="#94A3B8" stroke="#475569" stroke-width="0.4"/>
  <polygon points="8.5,7.2 12.8,8.1 15.8,15.2 14.2,15.8" fill="#64748B" stroke="#1E293B" stroke-width="0.4"/>
  <text x="29.5" y="27.2" text-anchor="middle" font-size="2.2" fill="#166534">Pad &amp; Rand gleichzeitig 2 s wärmen</text>

  <!-- 2. SCHLECHT: Zu wenig Zinn -->
  <rect x="61" y="0.5" width="58" height="29" rx="2.5" fill="#FFFBEB" stroke="#D97706" stroke-width="0.65"/>
  <text x="64" y="5.5" font-size="2.9" font-weight="bold" fill="#B45309">! Zu wenig / Kalte Stelle</text>
  <rect x="65.5" y="19.5" width="48" height="4.0" rx="0.5" fill="#3B2F28"/>
  <rect x="69.5" y="18.3" width="22" height="1.2" fill="#EAB308"/>
  <rect x="78.5" y="12.2" width="32" height="6.1" rx="0.5" fill="#0F172A"/>
  <rect x="78.0" y="12.2" width="2.1" height="6.1" fill="#EAB308"/>
  <circle cx="77.5" cy="13.8" r="2.0" fill="#94A3B8" stroke="#D97706" stroke-width="0.5"/>
  <text x="90" y="27.2" text-anchor="middle" font-size="2.2" fill="#92400E">Kugel ohne Kontakt → kurz nachlöten</text>

  <!-- 3. FALSCH: Lötbrücke -->
  <rect x="121.5" y="0.5" width="58" height="29" rx="2.5" fill="#FEF2F2" stroke="#DC2626" stroke-width="0.65"/>
  <text x="124.5" y="5.5" font-size="2.9" font-weight="bold" fill="#B91C1C">✗ Lötbrücke (5V ↔ GND)</text>
  <rect x="131" y="9.2" width="15" height="5.0" rx="1.2" fill="#EAB308"/>
  <rect x="131" y="16.8" width="15" height="5.0" rx="1.2" fill="#EAB308"/>
  <text x="128.5" y="12.7" text-anchor="end" font-size="2.4" font-weight="bold" fill="#B91C1C">5V</text>
  <text x="128.5" y="20.3" text-anchor="end" font-size="2.4" font-weight="bold" fill="#B91C1C">GND</text>
  <path d="M 135 10.6 C 139 12.6, 141 18.6, 136 20.6 C 133 18.6, 133 12.6, 135 10.6 Z" fill="#94A3B8" stroke="#DC2626" stroke-width="0.65"/>
  <text x="149" y="13.2" font-size="2.15" font-weight="bold" fill="#991B1B">Gefährlich!</text>
  <text x="149" y="16.3" font-size="2.0" fill="#7F1D1D">Mit heißer Spitze</text>
  <text x="149" y="19.1" font-size="2.0" fill="#7F1D1D">oder Entlötlitze</text>
  <text x="149" y="21.9" font-size="2.0" fill="#7F1D1D">sofort trennen!</text>
  <text x="150.5" y="27.2" text-anchor="middle" font-size="2.2" font-weight="bold" fill="#B91C1C">Vor dem Einstecken immer prüfen!</text>
</svg>"""


def icon_svg(kind: str) -> str:
    icons = {
        "flash": (
            '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
            '<polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/>'
            '</svg>'
        ),
        "book": (
            '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
            '<path d="M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H20v20H6.5a2.5 2.5 0 0 1 0-5H20"/>'
            '</svg>'
        ),
        "cpu": (
            '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
            '<rect x="4" y="4" width="16" height="16" rx="2"/>'
            '<rect x="9" y="9" width="6" height="6"/>'
            '<path d="M9 1v3M15 1v3M9 20v3M15 20v3M20 9h3M20 14h3M1 9h3M1 14h3"/>'
            '</svg>'
        ),
        "sparkles": (
            '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
            '<path d="M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9L12 3z"/>'
            '<path d="M5 19l.8 2.2L8 22l-2.2.8L5 25l-.8-2.2L2 22l2.2-.8L5 19z" transform="translate(13,-14) scale(0.7)"/>'
            '</svg>'
        ),
    }
    return icons[kind]


def build_html() -> str:
    top_img = pcb_data_uri(ROOT / "Hardware" / "aity-xmas-tree-2026" / "images" / "aity-xmas-tree-2026-3D_Top.png")
    bot_img = pcb_data_uri(ROOT / "Hardware" / "aity-xmas-tree-2026" / "images" / "aity-xmas-tree-2026-3D_Bottom.png")
    back_poly = load_back_outer_polygon()

    buttons_svg = svg_buttons_detail()
    orientation_svg = svg_xiao_orientation_warning(back_poly)
    five_pin_svg = svg_five_pin_map(back_poly)
    fillet_svg = svg_solder_fillet()

    return f"""<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="UTF-8"/>
<title>AITY Weihnachtsbaum 2026 — Selbstlötanleitung (Taster &amp; XIAO)</title>
<style>
  @page {{ size: A4 portrait; margin: 0; }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; padding: 0;
    font-family: "DejaVu Sans", Arial, sans-serif;
    font-size: 9.2pt;
    line-height: 1.36;
    color: #1E293B;
    background: #FFFFFF;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }}
  code {{
    font-family: "DejaVu Sans Mono", monospace;
    background: #F1F5F9; color: #0F172A;
    padding: 0.25mm 1.1mm; border-radius: 0.8mm; font-size: 8.3pt;
  }}
  a {{ color: #1B4332; text-decoration: none; }}
  a.ext-link {{
    color: #166534; text-decoration: underline;
    text-decoration-color: #2EA043; font-weight: 700;
  }}

  .page {{
    width: 210mm; height: 297mm;
    padding: 13.5mm 14mm 12mm 14mm;
    position: relative; overflow: hidden;
    page-break-after: always; break-after: page;
  }}
  .page:last-child {{ page-break-after: auto; break-after: auto; }}

  .hdr {{
    position: absolute; top: 5mm; left: 14mm; right: 14mm; height: 6.5mm;
    border-bottom: 0.4mm solid #CBD5E1;
    display: flex; justify-content: space-between; align-items: center;
    font-size: 7.9pt; color: #475569;
  }}
  .hdr strong {{ color: #1B4332; }}
  .ftr {{
    position: absolute; bottom: 5mm; left: 14mm; right: 14mm; height: 5.5mm;
    border-top: 0.3mm solid #E2E8F0;
    display: flex; justify-content: space-between; align-items: center;
    font-size: 7.7pt; color: #64748B;
  }}

  /* Cover */
  .cover {{ padding: 0; background: #FFFFFF; }}
  .cover-band {{
    background: #1B4332; color: #FFFFFF;
    padding: 8.5mm 14mm 7mm 14mm;
    border-bottom: 2mm solid #D4A853;
  }}
  .cover-head-row {{
    display: flex; justify-content: space-between; align-items: flex-start; gap: 4mm;
  }}
  .kicker {{ color: #F3D28A; font-size: 7.8pt; font-weight: 700; letter-spacing: 0.35pt; margin-bottom: 1.5mm; }}
  .cover-band h1 {{ margin: 0 0 2mm 0; font-size: 20.5pt; line-height: 1.15; }}
  .cover-band p {{ margin: 0; font-size: 9.6pt; color: #E2E8F0; }}
  .badge-5pin {{
    flex-shrink: 0;
    background: rgba(255, 255, 255, 0.12);
    border: 0.45mm solid #F3D28A;
    border-radius: 2mm;
    padding: 1.8mm 3mm;
    text-align: center;
    color: #F3D28A;
  }}
  .badge-5pin strong {{ display: block; font-size: 11.2pt; color: #FFFFFF; line-height: 1.1; }}
  .badge-5pin span {{ font-size: 7pt; font-weight: 700; letter-spacing: 0.15pt; }}

  .cover-body {{ padding: 4.5mm 14mm 0 14mm; }}
  .renders {{ display: grid; grid-template-columns: 1fr 1fr; gap: 4.5mm; margin-bottom: 3.8mm; }}
  .render-card {{
    border: 0.4mm solid #CBD5E1; border-radius: 2.5mm;
    padding: 2.5mm 3mm; text-align: center; background: #F8FAFC;
  }}
  .render-card-work {{ border-color: #D4A853; border-width: 0.55mm; }}
  .render-card img {{ max-width: 100%; height: 55mm; object-fit: contain; }}
  .render-cap {{ font-size: 8.6pt; font-weight: 700; color: #1B4332; margin-top: 1.2mm; }}
  .render-sub {{ font-size: 7.5pt; color: #475569; margin-top: 0.6mm; line-height: 1.28; }}

  h2 {{
    margin: 0 0 1.8mm 0; font-size: 13.8pt; color: #1B4332;
    border-left: 1.7mm solid #D4A853; padding-left: 3mm;
  }}
  h3 {{ margin: 2mm 0 1.3mm 0; font-size: 10.2pt; color: #0F172A; }}
  p {{ margin: 0 0 1.8mm 0; }}
  .lead {{ font-size: 9.1pt; color: #334155; margin-bottom: 2.5mm; }}

  .grid-2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 4mm; }}
  .card {{
    border: 0.4mm solid #CBD5E1; border-radius: 2.2mm;
    padding: 2.6mm 3.2mm; background: #FFFFFF;
  }}
  .card-gold {{ border-top: 1.3mm solid #D4A853; }}
  .card-green {{ border-top: 1.3mm solid #16A34A; }}
  .card-blue {{ border-top: 1.3mm solid #2563EB; }}
  .card h4 {{ margin: 0 0 1.2mm 0; font-size: 9.7pt; color: #1B4332; }}
  .card ul, .card ol {{ margin: 0; padding-left: 4.2mm; font-size: 8.3pt; }}
  .card li {{ margin-bottom: 0.8mm; }}

  .steps-4 {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 2.8mm; margin-top: 3.4mm; }}
  .step-box {{
    border: 0.4mm solid #CBD5E1; border-top: 1.3mm solid #D4A853;
    border-radius: 2mm; padding: 2.2mm 2.5mm; background: #FFFFFF;
  }}
  .step-box-warn {{ border-top-color: #DC2626; background: #FEF2F2; border-color: #FCA5A5; }}
  .step-n {{ font-size: 7.3pt; font-weight: 700; color: #1B4332; margin-bottom: 0.6mm; }}
  .step-box-warn .step-n {{ color: #B91C1C; }}
  .step-box h4 {{ margin: 0 0 0.8mm 0; font-size: 9pt; color: #0F172A; }}
  .step-box p {{ margin: 0; font-size: 7.8pt; color: #334155; line-height: 1.28; }}

  .danger-banner {{
    margin-top: 3.4mm;
    background: #FEF2F2;
    border: 0.6mm solid #DC2626;
    border-left: 2.4mm solid #B91C1C;
    border-radius: 2.2mm;
    padding: 2.5mm 3.5mm;
    color: #7F1D1D;
  }}
  .danger-banner .danger-title {{
    font-size: 9.8pt; font-weight: 700; color: #B91C1C;
    margin-bottom: 0.8mm;
  }}
  .danger-banner p {{ margin: 0; font-size: 8.4pt; line-height: 1.32; }}

  .callout {{
    border-radius: 2mm; padding: 2mm 3mm; font-size: 8.2pt; margin-top: 2mm;
  }}
  .callout-info {{ background: #EFF6FF; border: 0.35mm solid #BFDBFE; border-left: 1.4mm solid #2563EB; color: #1E3A8A; }}

  .split-btn {{ display: grid; grid-template-columns: 1.28fr 1fr; gap: 3.5mm; align-items: stretch; }}
  .step-list {{ margin: 0; padding-left: 4.2mm; font-size: 8.1pt; }}
  .step-list li {{ margin-bottom: 0.9mm; }}

  .warn-panel {{
    margin-top: 2.8mm;
    border: 0.65mm solid #DC2626;
    border-radius: 2.5mm;
    overflow: hidden;
    background: #FFFFFF;
  }}
  .warn-panel-head {{
    background: #B91C1C; color: #FFFFFF;
    padding: 2mm 3.5mm;
    font-size: 9.7pt; font-weight: 700;
    display: flex; justify-content: space-between; align-items: center; gap: 3mm;
  }}
  .warn-panel-head span.sub {{ font-size: 7.6pt; font-weight: 700; color: #FEE2E2; white-space: nowrap; flex-shrink: 0; }}
  .warn-panel-body {{ padding: 2.4mm 3mm 2.6mm 3mm; }}

  .checklist {{
    display: grid; grid-template-columns: 1fr 1fr; gap: 1.3mm 3.5mm;
    margin-top: 2mm;
    background: #F8FAFC; border: 0.35mm solid #CBD5E1; border-radius: 1.8mm;
    padding: 2mm 2.8mm; font-size: 7.8pt; line-height: 1.3;
  }}
  .chk-item {{ display: flex; align-items: flex-start; gap: 1.6mm; }}
  .chk-box {{
    display: inline-block; width: 3.1mm; height: 3.1mm; flex-shrink: 0;
    border: 0.4mm solid #1B4332; border-radius: 0.5mm; background: #FFFFFF;
    margin-top: 0.3mm;
  }}

  table {{ width: 100%; border-collapse: collapse; font-size: 8.0pt; }}
  th {{
    background: #1B4332; color: #FFFFFF; text-align: left;
    padding: 1.3mm 2mm; font-size: 7.9pt;
  }}
  td {{ border-bottom: 0.3mm solid #E2E8F0; padding: 1.25mm 2mm; vertical-align: top; }}
  tr:nth-child(even) td {{ background: #F8FAFC; }}

  .pin-pill {{
    display: inline-block; background: #FEF3C7; color: #92400E;
    border: 0.3mm solid #F59E0B; border-radius: 0.9mm;
    font-family: "DejaVu Sans Mono", monospace; font-weight: 700;
    padding: 0.15mm 1.2mm; font-size: 7.9pt;
  }}
  .ord-badge {{
    display: inline-flex; align-items: center; justify-content: center;
    width: 4mm; height: 4mm; border-radius: 50%;
    background: #16A34A; color: #FFFFFF; font-weight: 700; font-size: 7.4pt;
  }}

  .link-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 2.8mm; margin-top: 1.8mm; }}
  .link-card {{
    display: flex; align-items: center; gap: 2.5mm;
    border: 0.4mm solid #CBD5E1; border-left: 1.2mm solid #1B4332;
    border-radius: 2mm; padding: 1.9mm 2.5mm; background: #FFFFFF;
  }}
  .link-ico {{
    width: 7.6mm; height: 7.6mm; flex-shrink: 0;
    border-radius: 1.5mm; background: #F0FDF4; border: 0.3mm solid #86EFAC;
    display: flex; align-items: center; justify-content: center; color: #1B4332;
  }}
  .link-ico svg {{ width: 4.3mm; height: 4.3mm; display: block; }}
  .link-title {{ font-size: 8.5pt; font-weight: 700; color: #1B4332; line-height: 1.18; }}
  .link-sub {{ font-size: 7.2pt; color: #475569; margin-top: 0.3mm; line-height: 1.22; }}
  .link-url {{ font-family: "DejaVu Sans Mono", monospace; font-size: 6.6pt; color: #166534; margin-top: 0.35mm; word-break: break-all; }}

  .legal-box {{
    margin-top: 2.5mm;
    background: #F8FAFC; border: 0.35mm solid #CBD5E1; border-radius: 1.8mm;
    padding: 2mm 3mm; font-size: 7.5pt; color: #475569; line-height: 1.3;
  }}
</style>
</head>
<body>

<!-- ==================== SEITE 1: ÜBERBLICK & VORBEREITUNG ==================== -->
<div class="page cover">
  <div class="cover-band">
    <div class="cover-head-row">
      <div>
        <div class="kicker">AITY WEIHNACHTSBAUM 2026 · SELBSTLÖTANLEITUNG (BAUSATZ)</div>
        <h1>Taster &amp; XIAO selbst auflöten</h1>
        <p>Für teilbestückte Platinen (Vorderseite ab Werk gelötet) · Standard (XIAO RP2040) &amp; Pro (XIAO ESP32-C6)</p>
      </div>
      <div class="badge-5pin">
        <strong>Nur 5 Pins</strong>
        <span>5V · GND · D10<br/>D5 · D6</span>
      </div>
    </div>
  </div>

  <div class="cover-body">
    <div class="renders">
      <div class="render-card">
        <img src="{top_img}" alt="Vorderseite der Weihnachtsbaum-Platine (bereits gelötet)"/>
        <div class="render-cap">Vorderseite — bereits fertig gelötet ✓</div>
        <div class="render-sub">60× Mini-RGB-LEDs &amp; Kondensatoren sind ab Werk bestückt. Beim Löten auf weiche, hitzebeständige Unterlage legen!</div>
      </div>
      <div class="render-card render-card-work">
        <img src="{bot_img}" alt="Rückseite der Weihnachtsbaum-Platine (dein Arbeitsbereich)"/>
        <div class="render-cap">Rückseite — hier lötest du (Taster &amp; XIAO)</div>
        <div class="render-sub">Links: 2 Taster (<code>SW102</code>, <code>SW101</code>) · Mitte: XIAO mit <strong>USB-C nach OBEN!</strong><br/><em>(Auf der Roh-Platine sind die Taster-Felder noch leere Goldpads.)</em></div>
      </div>
    </div>

    <div class="grid-2">
      <div class="card card-gold">
        <h4>Das brauchst du (Teile &amp; Werkzeug)</h4>
        <ul>
          <li><strong>Bausatz-Teile:</strong> Teilbestückte Baum-Platine, <strong>2× SMD-Taster</strong> (<code>TS-1187A</code>), <strong>1× Seeed Studio XIAO</strong> (<code>RP2040</code> oder <code>ESP32-C6</code>, <strong>ohne</strong> Stiftleisten).</li>
          <li><strong>Lötkolben:</strong> Feine Spitze (ca. 1–2 mm), Temperatur <strong>320–350 °C</strong>.</li>
          <li><strong>Lötzinn:</strong> Dünnes Elektronik-Lötzinn (Ø 0,5–0,8 mm mit Flussmittelkern).</li>
          <li><strong>Pinzette &amp; Unterlage:</strong> Spitze Pinzette, hitzebeständige Silikonmatte oder Pappe zum Schutz der LEDs auf der Vorderseite.</li>
          <li><strong>Empfohlen:</strong> Lupe &amp; Multimeter (Durchgangsprüfer für <code>5V</code> ↔ <code>GND</code>), optional Entlötlitze.</li>
        </ul>
      </div>
      <div class="card card-green">
        <h4>Warum nur 5 Pins am XIAO löten?</h4>
        <ul>
          <li><strong>100 % Funktion:</strong> <code>5V</code>, <code>GND</code>, <code>D10</code> (60 LEDs), <code>D5</code> (Taster A) und <code>D6</code> (Taster B) steuern den kompletten Baum!</li>
          <li><strong>Schneller &amp; sicherer:</strong> Die übrigen 9 Kontakte sind im Standard-Aufbau unbelegt (<code>D0</code> ist nur für einen optionalen Buzzer gedacht).</li>
          <li><strong>Weniger Hitze &amp; kein Risiko:</strong> Kaum Gefahr von Lötbrücken, durch die Eck-Verteilung sitzt der XIAO trotzdem bombenfest — und bleibt bei Bedarf leicht entlötbar (z. B. Upgrade auf Pro).</li>
        </ul>
      </div>
    </div>

    <div class="steps-4">
      <div class="step-box">
        <div class="step-n">SCHRITT 1</div>
        <h4>2 Taster löten</h4>
        <p>Immer <strong>zuerst</strong> <code>SW102</code> (oben) und <code>SW101</code> (unten) auflöten, solange rechts noch Platz ist.</p>
      </div>
      <div class="step-box step-box-warn">
        <div class="step-n">SCHRITT 2 · STOPP!</div>
        <h4>Lage prüfen</h4>
        <p><strong>USB-C zeigt nach OBEN</strong> zur Sternspitze und die flache Unterseite liegt plan auf der Platine.</p>
      </div>
      <div class="step-box">
        <div class="step-n">SCHRITT 3</div>
        <h4>5 XIAO-Pins löten</h4>
        <p>Nur <code>5V</code>, <code>D6</code>, <code>D5</code>, <code>D10</code> und <code>GND</code> an den Außenrändern löten (restliche Pins frei lassen).</p>
      </div>
      <div class="step-box">
        <div class="step-n">SCHRITT 4</div>
        <h4>Prüfen &amp; leuchten</h4>
        <p>Kurzschluss-Check zwischen <code>5V</code> und <code>GND</code>, USB-C von oben einstecken und staunen!</p>
      </div>
    </div>

    <div class="danger-banner">
      <div class="danger-title">⚠ WICHTIGSTER HINWEIS VORAB: XIAO NIEMALS MIT USB-C NACH UNTEN AUFLÖTEN!</div>
      <p>Man vermutet das USB-Kabel intuitiv unten am Stamm — das ist <strong>FALSCH</strong>! Auf dieser Platine sitzt der XIAO bewusst mit der <strong>USB-C-Buchse nach OBEN (zur Sternspitze)</strong>, damit das Kabel verdeckt nach hinten oben weggeführt wird. Falsch herum gelötet führt <strong>sofort zum Kurzschluss / Defekt</strong>! Siehe große Warn-Grafik auf Seite 2.</p>
    </div>
  </div>

  <div class="ftr">
    <span>AITY Weihnachtsbaum 2026 · Selbstlötanleitung</span>
    <span>Zeitbedarf: ca. 15–20 Min. · <strong>Seite 1 / 4</strong></span>
  </div>
</div>

<!-- ==================== SEITE 2: TASTER LÖTEN & XIAO-WARNUNG ==================== -->
<div class="page">
  <div class="hdr">
    <span><strong>AITY WEIHNACHTSBAUM 2026</strong> · Selbstlötanleitung</span>
    <span>Schritt 1: Taster &amp; XIAO-Ausrichtung</span>
  </div>

  <h2>Schritt 1: Erst die zwei Taster auflöten (<code>SW102</code> &amp; <code>SW101</code>)</h2>
  <p class="lead">Lege den Baum mit den <strong>LEDs nach unten</strong> auf eine weiche Unterlage (Sternspitze zeigt nach oben). Löte beide SMD-Taster <strong>unbedingt vor dem XIAO</strong> auf — danach wäre rechts kaum noch Platz für die Lötspitze!</p>

  <div class="split-btn">
    <div>
      {buttons_svg}
    </div>
    <div class="card card-gold" style="padding:2.3mm 2.8mm;">
      <h4 style="margin-bottom:1.0mm;">So lötest du beide Taster sauber auf</h4>
      <ol class="step-list">
        <li><strong>Ausrichtung prüfen:</strong> Die 4 Metallbeinchen zeigen waagerecht nach <strong>links &amp; rechts</strong> (180° drehen egal, <strong>nie um 90°</strong>!).</li>
        <li><strong>Ein Pad vorverzinnen:</strong> Kleiner Punkt Lötzinn auf eines der 4 Goldpads von <code>SW102</code> (oberer Taster).</li>
        <li><strong>Mit Pinzette fixieren:</strong> Taster mittig auflegen, verzinntes Pad 1–2 s wärmen und flach andrücken. Kurz ruhig halten!</li>
        <li><strong>Restliche 3 Beinchen löten:</strong> Planlage prüfen und die übrigen 3 Kontakte kurz löten (1–2 s, Kunststoff nicht schmelzen).</li>
        <li><strong>Wiederholen &amp; Klicken:</strong> Genauso für <code>SW101</code> (unten). Beide müssen sauber klicken; keine Zinnbrücke!</li>
      </ol>
      <div class="callout callout-info" style="margin-top:1.4mm;padding:1.5mm 2.2mm;font-size:7.6pt;">
        Quadratisches 4-Pad-Feld <code>LS101</code> darüber (optionaler Buzzer) einfach <strong>leer lassen</strong>.
      </div>
    </div>
  </div>

  <!-- GROSSE ROTE WARNSEKTION -->
  <div class="warn-panel">
    <div class="warn-panel-head">
      <span>⚠ STOPP! XIAO: RICHTIGE EINBAULAGE PRÜFEN!</span>
      <span class="sub">HÄUFIGSTER FEHLER · NICHT UMKEHRBAR</span>
    </div>
    <div class="warn-panel-body">
      <p style="font-size:8.4pt;color:#7F1D1D;margin-bottom:2mm;line-height:1.32;">
        <strong>Warum ist das so kritisch?</strong> Ein flach aufgelöteter XIAO lässt sich ohne Heißluftstation kaum wieder entfernen, ohne die Kupferpads abzureißen. Und bei um 180° verdrehtem Einbau liegen <strong>5 V und GND direkt auf den Signalleitungen</strong> — beim Anstecken oder Tastendruck wird der Baustein zerstört!
      </p>
      {orientation_svg}
      <div class="checklist">
        <div class="chk-item"><span class="chk-box"></span><span><strong>1. Rückseite oben:</strong> Du siehst die braun-schwarze Rückseite, der Stern zeigt <strong>nach oben</strong>, die Taster liegen links.</span></div>
        <div class="chk-item"><span class="chk-box"></span><span><strong>2. USB-C nach OBEN:</strong> Die silberne USB-C-Buchse zeigt zur <strong>Sternspitze</strong> und passt in die weiße Druck-Ausbuchtung.</span></div>
        <div class="chk-item"><span class="chk-box"></span><span><strong>3. Bauteile zu dir:</strong> USB-C-Buchse, Blechdeckel/Chip, Mini-Taster (<code>B</code>/<code>R</code>) und Pin-Namen schauen <strong>nach oben zu dir</strong>.</span></div>
        <div class="chk-item"><span class="chk-box"></span><span><strong>4. Pin-Gegenprobe:</strong> Oben rechts am XIAO steht <code>5V</code>, darunter <code>GND</code>, Mitte rechts <code>D10</code>; unten links stehen <code>D5</code> &amp; <code>D6</code>.</span></div>
      </div>
    </div>
  </div>

  <div class="ftr">
    <span>Taster zuerst · XIAO immer mit USB-C nach OBEN</span>
    <span>AITY Weihnachtsbaum 2026 · <strong>Seite 2 / 4</strong></span>
  </div>
</div>

<!-- ==================== SEITE 3: DIE 5 EMPFOHLENEN PINS ==================== -->
<div class="page">
  <div class="hdr">
    <span><strong>AITY WEIHNACHTSBAUM 2026</strong> · Selbstlötanleitung</span>
    <span>Schritt 2: XIAO an den 5 Pins auflöten</span>
  </div>

  <h2>Schritt 2: XIAO auflöten — genau diese 5 Pins verbinden</h2>
  <p class="lead">Lege deinen XIAO (Standard <code>RP2040</code> oder Pro <code>ESP32-C6</code>) flach ohne Stiftleisten auf die Platine — <strong>USB-C nach OBEN</strong>. Löte ausschließlich die <strong>5 markierten Kontakte (①–⑤)</strong>:</p>

  <div style="margin-bottom:2.2mm;">
    {five_pin_svg}
  </div>

  <table style="margin-bottom:2.2mm;">
    <thead>
      <tr>
        <th style="width:9%;">Schritt</th>
        <th style="width:10%;">Pin</th>
        <th style="width:31%;">Position (Rückseite, Stern oben)</th>
        <th style="width:28%;">Funktion auf dem Baum</th>
        <th style="width:22%;">Besonderer Hinweis</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><span class="ord-badge">1</span></td>
        <td><span class="pin-pill">5V</span></td>
        <td><strong>Ganz oben rechts</strong> (1. Pad)</td>
        <td>+5 V Stromversorgung für alle 60 LEDs</td>
        <td>Zuerst heften, am Ende nachlöten!</td>
      </tr>
      <tr>
        <td><span class="ord-badge">2</span></td>
        <td><span class="pin-pill">D6</span></td>
        <td><strong>Ganz unten links</strong> (7. Pad)</td>
        <td>Unterer Taster <code>SW101</code> (Taster B)</td>
        <td>Diagonal zu <code>5V</code> → richtet XIAO aus.</td>
      </tr>
      <tr>
        <td><span class="ord-badge">3</span></td>
        <td><span class="pin-pill">D5</span></td>
        <td><strong>2. von unten links</strong> (6. Pad)</td>
        <td>Oberer Taster <code>SW102</code> (Taster A)</td>
        <td>Keine Brücke zum Nachbar-Pin <code>D6</code>!</td>
      </tr>
      <tr>
        <td><span class="ord-badge">4</span></td>
        <td><span class="pin-pill">D10</span></td>
        <td><strong>Mitte rechts</strong> (4. Pad von oben)</td>
        <td>Datenleitung <code>DIN</code> für alle 60 LEDs</td>
        <td>Zwischen <code>3V3</code> und <code>D9</code> sauber löten.</td>
      </tr>
      <tr>
        <td><span class="ord-badge">5</span></td>
        <td><span class="pin-pill">GND</span></td>
        <td><strong>2. von oben rechts</strong> (unter <code>5V</code>)</td>
        <td>Gemeinsame Masse (LEDs &amp; Taster)</td>
        <td><strong style="color:#B91C1C;">WICHTIG: Keine Brücke zu <code>5V</code>!</strong></td>
      </tr>
    </tbody>
  </table>

  <div class="grid-2" style="margin-bottom:2.2mm;">
    <div class="card card-green" style="padding:2.2mm 2.8mm;">
      <h4 style="margin-bottom:0.9mm;">Schritt-für-Schritt am XIAO</h4>
      <ol class="step-list" style="font-size:7.9pt;line-height:1.3;">
        <li><strong>Pro-Tipp vorab:</strong> XIAO noch lose kurz per USB-C am PC testen/flashen — danach <strong>Kabel unbedingt wieder abziehen</strong>!</li>
        <li><strong>Pad ① (<code>5V</code>) vorverzinnen:</strong> Kleiner Zinnpunkt auf das rechte oberste Goldpad der Baum-Platine.</li>
        <li><strong>Auflegen &amp; Check:</strong> XIAO mit <strong>USB-C nach oben</strong> auflegen. Sanft andrücken, Pad ① (<code>5V</code>) schmelzen, 2 s halten.</li>
        <li><strong>Planlage prüfen:</strong> Sitzt der XIAO mittig über allen 14 Pads und absolut flach? Falls schief: Pad ① erneut wärmen &amp; korrigieren.</li>
        <li><strong>Diagonal sichern &amp; fertig:</strong> ② <code>D6</code>, ③ <code>D5</code>, ④ <code>D10</code> und vorsichtig ⑤ <code>GND</code> löten. Zuletzt ① <code>5V</code> kurz nachlöten.</li>
      </ol>
    </div>
    <div class="card card-blue" style="padding:2.2mm 2.8mm;">
      <h4 style="margin-bottom:0.9mm;">Wichtige Sicherheits- &amp; Löthinweise</h4>
      <ul style="font-size:7.9pt;line-height:1.3;">
        <li><strong>Unterseite frei lassen:</strong> Die kleinen runden/quadratischen Goldpads <em>unterhalb</em> des XIAO auf der Platine <strong>nicht verzinnen</strong> — sonst kippt das Modul hoch!</li>
        <li><strong>Die übrigen 9 Randpins (<code>D0</code>–<code>D4</code>, <code>3V3</code>, <code>D7</code>–<code>D9</code>) frei lassen:</strong> Spart Zeit, schont das Modul und vermeidet unnötige Brücken.</li>
        <li><strong>Richtig löten (Hohlkehle):</strong> Lötspitze schräg ansetzen, sodass sie gleichzeitig <strong>Platinen-Pad</strong> und <strong>halbrunde Kerbe am XIAO-Rand</strong> wärmt (2–3 s, wenig Zinn).</li>
        <li><strong>Sparsam bei <code>5V</code> &amp; <code>GND</code>:</strong> Beide liegen direkt nebeneinander — wenig Zinn nehmen, Spalt kontrollieren!</li>
      </ul>
    </div>
  </div>

  <div>
    {fillet_svg}
  </div>

  <div class="ftr">
    <span>Empfehlung: Nur 5V, GND, D10, D5 und D6 löten</span>
    <span>AITY Weihnachtsbaum 2026 · <strong>Seite 3 / 4</strong></span>
  </div>
</div>

<!-- ==================== SEITE 4: PRÜFUNG, INBETRIEBNAHME & FEHLERSUCHE ==================== -->
<div class="page">
  <div class="hdr">
    <span><strong>AITY WEIHNACHTSBAUM 2026</strong> · Selbstlötanleitung</span>
    <span>Schritt 3: Prüfung, Start &amp; Fehlersuche</span>
  </div>

  <h2>Schritt 3: Sichtprüfung vor dem ersten Einschalten</h2>
  <p class="lead" style="margin-bottom:2mm;">Nimm dir vor dem ersten Einstecken 60 Sekunden Zeit für diese 5 Kontrollen — sie schützen deinen XIAO zuverlässig:</p>

  <div class="checklist" style="margin-top:0;margin-bottom:2.6mm;grid-template-columns:1fr;gap:1.1mm;padding:2.1mm 3mm;font-size:8.0pt;">
    <div class="chk-item"><span class="chk-box"></span><span><strong>Ausrichtung &amp; Planlage:</strong> USB-C-Buchse zeigt nach <strong>OBEN</strong> (Sternspitze), Bauteile schauen nach oben, XIAO liegt plan auf.</span></div>
    <div class="chk-item"><span class="chk-box"></span><span><strong>Kurzschluss-Check <code>5V</code> ↔ <code>GND</code>:</strong> Mit Lupe (oder Multimeter-Piepser) prüfen, dass zwischen <code>5V</code> und <code>GND</code> <strong>keine Lötbrücke</strong> sitzt!</span></div>
    <div class="chk-item"><span class="chk-box"></span><span><strong>Taster-Check <code>D5</code> &amp; <code>D6</code>:</strong> Keine Zinnbrücke zwischen <code>D5</code> und <code>D6</code> sowie zwischen den oberen &amp; unteren Beinchen von <code>SW102</code> / <code>SW101</code>.</span></div>
    <div class="chk-item"><span class="chk-box"></span><span><strong>Saubere Lötstellen:</strong> Alle 5 XIAO-Pins (<code>5V</code>, <code>GND</code>, <code>D10</code>, <code>D5</code>, <code>D6</code>) und alle 8 Taster-Beinchen glänzen sauber; keine losen Zinnkügelchen.</span></div>
    <div class="chk-item"><span class="chk-box"></span><span><strong>Vorderseite unversehrt:</strong> Alle 60 LEDs auf der Schauseite sitzen unbeschädigt auf ihren Pads.</span></div>
  </div>

  <div class="grid-2" style="margin-bottom:2.5mm;">
    <div class="card card-green" style="padding:2.3mm 2.9mm;">
      <h4>Erster Test &amp; Bedienung (<code>.99.</code>-Firmware)</h4>
      <ul style="font-size:8.1pt;line-height:1.3;">
        <li><strong>Einstecken:</strong> USB-C-Kabel <strong>von oben</strong> einstecken (5V-Netzteil, Powerbank oder PC).</li>
        <li><strong>Not-Aus-Regel:</strong> Bleibt alles dunkel oder wird der XIAO warm → <strong>SOFORT ausstecken</strong> und auf Kurzschluss prüfen!</li>
        <li><strong>Leuchten &amp; Taster testen:</strong> Mit vorinstallierter <code>.99.</code>-Firmware starten sofort alle 60 LEDs:
          <br/>• <strong>Oberer Taster (<code>SW102</code> / <code>D5</code>):</strong> Klick = Modus zurück (<code>-1</code>)
          <br/>• <strong>Unterer Taster (<code>SW101</code> / <code>D6</code>):</strong> Klick = Nächster Modus (<code>+1</code>)
          <br/>• <strong>Halten (&ge; 0,55 s):</strong> Farbpalette · <strong>2× Klick:</strong> Tempo
        </li>
      </ul>
    </div>
    <div class="card card-gold" style="padding:2.3mm 2.9mm;">
      <h4>Fabrikneuer / leerer XIAO? Software in 2 Klicks!</h4>
      <ul style="font-size:8.1pt;line-height:1.3;">
        <li>Ein fabrikneuer XIAO hat noch keine Baum-Firmware und blinkt evtl. nur an seiner eigenen Status-LED.</li>
        <li><strong>Zero-Install im Browser (Chrome / Edge):</strong> Öffne <a class="ext-link" href="https://chatelao.github.io/aity-xmas-2026/#quickstart">chatelao.github.io/aity-xmas-2026/#quickstart</a> und spiele die komplette <strong><code>.99.</code>-Firmware</strong> in 2 Klicks auf (Standard <code>RP2040</code> per <code>.UF2</code> oder Pro <code>ESP32-C6</code> per Web-Flasher).</li>
        <li><strong>Hardware-Tester (<code>code.test.py</code>):</strong> Färbt alle 60 LEDs zyklisch in Rot/Grün/Blau/Weiß und zeigt auf der XIAO-LED, ob <code>D5</code> (Grün) &amp; <code>D6</code> (Rot) schalten.</li>
      </ul>
    </div>
  </div>

  <h3 style="margin-top:0.5mm;">Fehlersuche auf einen Blick</h3>
  <table style="margin-bottom:2.4mm;font-size:7.85pt;">
    <thead>
      <tr>
        <th style="width:26%;">Symptom</th>
        <th style="width:33%;">Wahrscheinliche Ursache</th>
        <th style="width:41%;">Schnelle Lösung</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>Nichts leuchtet / XIAO wird heiß</strong></td>
        <td>Kurzschluss zwischen <code>5V</code> und <code>GND</code> oder falscher Einbau</td>
        <td><strong style="color:#B91C1C;">Sofort ausstecken!</strong> Spalt zwischen <code>5V</code> &amp; <code>GND</code> mit Entlötlitze säubern; USB-C-Richtung (oben!) prüfen.</td>
      </tr>
      <tr>
        <td><strong>XIAO leuchtet, 60 Baum-LEDs dunkel</strong></td>
        <td>Kalte Lötstelle an <code>5V</code>, <code>GND</code> oder <code>D10</code>; oder Firmware fehlt</td>
        <td>Pins <code>5V</code>, <code>GND</code>, <code>D10</code> kurz nachlöten; falls XIAO neu war, <code>.99.</code>-Firmware über Projektseite flashen.</td>
      </tr>
      <tr>
        <td><strong>Ein Taster reagiert nicht</strong></td>
        <td>Kalte Stelle an <code>D5</code> (<code>SW102</code>) / <code>D6</code> (<code>SW101</code>) oder Taster-Beinchen</td>
        <td>Betroffenen Pin (<code>D5</code> oben bzw. <code>D6</code> unten) sowie alle 4 Beinchen des Tasters 1–2 s nachlöten.</td>
      </tr>
      <tr>
        <td><strong>Modi schalten wie von selbst / hängt</strong></td>
        <td>Taster um 90° verdreht oder Lötbrücke an Taster / <code>D5</code>–<code>D6</code></td>
        <td>Taster-Ausrichtung (Beinchen links/rechts!) prüfen und Zwischenräume von Flussmittel/Zinnresten befreien.</td>
      </tr>
      <tr>
        <td><strong>Nur wenige LEDs leuchten / flackern</strong></td>
        <td>Schwaches USB-Kabel/Netzteil oder falsche Helligkeit im Testskript</td>
        <td>Anderes USB-C-Kabel/5V-Netzteil testen und Lötstelle an <code>D10</code> sowie <code>5V</code>/<code>GND</code> prüfen.</td>
      </tr>
    </tbody>
  </table>

  <h3 style="margin-top:0;">Weiterführende Anleitungen &amp; Tools online</h3>
  <div class="link-grid">
    <a class="link-card" href="https://chatelao.github.io/aity-xmas-2026/#quickstart">
      <div class="link-ico">{icon_svg("flash")}</div>
      <div>
        <div class="link-title">Web-Flasher &amp; Projektseite</div>
        <div class="link-sub">Firmware .99. &amp; CircuitPython direkt im Browser aufspielen</div>
        <div class="link-url">chatelao.github.io/aity-xmas-2026/#quickstart</div>
      </div>
    </a>
    <a class="link-card" href="https://chatelao.github.io/aity-xmas-2026/u">
      <div class="link-ico">{icon_svg("sparkles")}</div>
      <div>
        <div class="link-title">Live-Simulator (.99.-Modi)</div>
        <div class="link-sub">Alle 13 Lichtshows, 10 Paletten &amp; Taster D5/D6 online testen</div>
        <div class="link-url">chatelao.github.io/aity-xmas-2026/u</div>
      </div>
    </a>
    <a class="link-card" href="https://chatelao.github.io/aity-xmas-2026/h">
      <div class="link-ico">{icon_svg("book")}</div>
      <div>
        <div class="link-title">16-Seiten-Handbuch Standard (RP2040)</div>
        <div class="link-sub">Bedienung, MakeCode, Mu-Editor &amp; Kids-Programmierkurs</div>
        <div class="link-url">chatelao.github.io/aity-xmas-2026/h</div>
      </div>
    </a>
    <a class="link-card" href="https://chatelao.github.io/aity-xmas-2026/hp">
      <div class="link-ico">{icon_svg("cpu")}</div>
      <div>
        <div class="link-title">16-Seiten-Handbuch Pro (ESP32-C6)</div>
        <div class="link-sub">Bedienung, Web Serial / WLAN, Thonny IDE &amp; Kids-Kurs</div>
        <div class="link-url">chatelao.github.io/aity-xmas-2026/hp</div>
      </div>
    </a>
  </div>

  <div class="legal-box">
    <strong>Lötsicherheit &amp; Hinweise:</strong> Lötspitze erreicht über 320 °C (Verbrennungsgefahr) — Lötkolben immer im Ständer ablegen, nur in gut gelüfteten Räumen löten, danach Hände waschen; Kinder nur unter Aufsicht Erwachsener löten lassen. Nur an geprüfter 5V-USB-Quelle betreiben · Lizenz: <strong>CC-BY-NC-4.0</strong> · <strong>AITY Weihnachtsbaum 2026 (Bern)</strong>.
  </div>

  <div class="ftr">
    <span>Projektseite: <a class="ext-link" href="https://chatelao.github.io/aity-xmas-2026/">chatelao.github.io/aity-xmas-2026/</a></span>
    <span><strong>Seite 4 / 4</strong></span>
  </div>
</div>

</body>
</html>
"""


def render_pdf(chrome: str, out_pdf: Path) -> None:
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    html_text = build_html()
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_html = Path(tmpdir) / "soldering_guide.html"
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
    render_pdf(chrome, OUT_PDF)


if __name__ == "__main__":
    main()
