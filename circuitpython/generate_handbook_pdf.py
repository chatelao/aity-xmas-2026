#!/usr/bin/env python3
"""
Generate:
  - circuitpython/docs/handbook_a4.pdf     (Weihnachtsbaum — RP2040, ohne Pro/Standard-Hinweise)
  - circuitpython/docs/handbook_pro_a4.pdf (Weihnachtsbaum Pro — ESP32-C6)

Beide sind 16-seitige A4-Selbstlern-Handbücher (Bedienungsanleitung & Kids-Programmierkurs).

Dynamische Quellen:
  - circuitpython/code.99-unified.py         (13 Modi, 9 Geschwindigkeitsstufen)
  - circuitpython/lib/tannenbaum_palettes.py (RGB-Farben & 10 Paletten)
  - circuitpython/tannenbaum_leds.svg          (60-LED-Vektorkarte)
  - kicad/images/aity-xmas-tree-2026-3D_Top.png & 3D_Bottom.png

Voraussetzungen:
  - Python `segno` (`pip install segno`)
  - `google-chrome` (headless `--print-to-pdf`)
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
OUT_STD_PDF = HERE / "docs" / "handbook_a4.pdf"
OUT_PRO_PDF = HERE / "docs" / "handbook_pro_a4.pdf"

sys.path.insert(0, str(HERE / "lib"))
import tannenbaum_palettes as tp  # noqa: E402


# ---------------------------------------------------------------------------
# Online-URLs & QR-Verzeichnisse
# ---------------------------------------------------------------------------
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
    "examples": "https://github.com/chatelao/aity-xmas-2026/tree/main/circuitpython",
    "libs": "https://github.com/chatelao/aity-xmas-2026/tree/main/circuitpython/lib",
    "cs_code": "https://github.com/chatelao/aity-xmas-2026/blob/main/circuitpython/docs/cheatsheet_a4.pdf",
    "cs_colors": "https://github.com/chatelao/aity-xmas-2026/blob/main/circuitpython/docs/cheatsheet_colors_a4.pdf",
    "planner": "https://github.com/chatelao/aity-xmas-2026/blob/main/circuitpython/docs/animation_planner_a4.pdf",
}


def get_qr_directory(is_pro: bool) -> list[tuple[str, str, str, str]]:
    items = [
        ("Live-Simulator (.99.-Modus)", "Alle 13 Modi & 10 Paletten direkt im Browser testen", URLS["sim_unified"], "Anleitung"),
        ("Projektseite & Web-Flasher", "Übersicht, Firmware-Flasher & ZIP-Downloads", URLS["landing"], "Start"),
        ("Browser-Simulator (Alle Codes)", "Python-Skripte ganz ohne Hardware ausprobieren", URLS["simulator"], "Zero-Install"),
        ("CircuitPython Web-Editor", "code.py per Serial/WLAN bearbeiten" if is_pro else "code.py direkt per USB-Ordner bearbeiten", URLS["web_editor"], "Zero-Install"),
        ("MakeCode / Blockly-Editor", "Visuelles Programmieren mit Blöcken (christmas-tree)", URLS["makecode"], "Blöcke"),
    ]
    if is_pro:
        items.extend([
            ("Thonny IDE (ESP32-C6)", "Desktop-IDE mit integriertem Geräte-Dateiexplorer", URLS["thonny"], "IDE"),
            ("Setup & Wiederherstellung", "WebSerial ESPTool & Web Workflow (ESP32-C6)", URLS["howto_pro"], "Setup"),
        ])
    else:
        items.extend([
            ("Mu-Editor (RP2040)", "Kinderfreundliche Desktop-IDE mit CircuitPython-Modus", URLS["mu"], "IDE"),
            ("Setup & Wiederherstellung", "UF2-Bootloader & Werks-Firmware .99. (RP2040)", URLS["howto_std"], "Setup"),
        ])
    items.extend([
        ("Alle Python-Beispiele (0–99)", "Kompletter Quellcode zu allen Lernstufen", URLS["examples"], "Code"),
        ("Baum-Bibliotheken (lib/)", "API-Doku zu tannenbaum_layout & palettes", URLS["libs"], "Code"),
        ("Python- & Libs-Spickzettel", "2-seitiges A4-Cheatsheet zu Syntax & Segmenten", URLS["cs_code"], "PDF"),
        ("Farben- & Paletten-Spickzettel", "2-seitiger A4-Guide zu allen 27 Farben & 10 Paletten", URLS["cs_colors"], "PDF"),
        ("Animations-Planer (Vorlage)", "3-seitige A4-Papiervorlage zum Skizzieren eigener Shows", URLS["planner"], "PDF"),
    ])
    return items


# ---------------------------------------------------------------------------
# Hilfsfunktionen
# ---------------------------------------------------------------------------
def esc(text: str) -> str:
    return html.escape(text, quote=True)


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


def qr_svg(url: str, size_mm: float = 22.0) -> str:
    qr = segno.make(url, error="m")
    svg = qr.svg_inline(omitsize=True, border=1, dark="#0D1117", light="#FFFFFF")
    return f'<div class="qr-box" style="width:{size_mm}mm;height:{size_mm}mm;">{svg}</div>'


def qr_card(title: str, subtitle: str, url: str, short_label: str, badge: str = "", size_mm: float = 22.0) -> str:
    badge_html = f'<span class="qr-badge">{esc(badge)}</span>' if badge else ""
    return f"""
    <a class="qr-card" href="{esc(url)}">
      {qr_svg(url, size_mm)}
      <div class="qr-meta">
        <div class="qr-title">{esc(title)} {badge_html}</div>
        <div class="qr-sub">{esc(subtitle)}</div>
        <div class="qr-url">{esc(short_label)}</div>
      </div>
    </a>
    """


def img_data_uri(path: Path) -> str:
    raw = path.read_bytes()
    b64 = base64.b64encode(raw).decode("ascii")
    ext = path.suffix.lower().lstrip(".")
    mime = "image/png" if ext == "png" else "image/svg+xml"
    return f"data:{mime};base64,{b64}"


def pcb_data_uri(path: Path) -> str:
    from io import BytesIO
    from PIL import Image

    im = Image.open(path)
    w, h = im.size
    if w > h:
        # Trim excess left/right gradient margin (tree spans ~508..1540 of 2048px)
        crop_w = int(h * 0.78)
        left = max(0, (w - crop_w) // 2)
        im = im.crop((left, 0, min(w, left + crop_w), h))
    buf = BytesIO()
    im.save(buf, format="PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def load_unified_metadata() -> tuple[list[str], list[float]]:
    src = (HERE / "code.99-unified.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    modes: list[str] = []
    speeds: list[float] = []
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if name == "MODE_NAMES":
                modes = list(ast.literal_eval(node.value))
            elif name == "SPEED_FACTORS":
                speeds = list(ast.literal_eval(node.value))
    return modes, speeds


def rgb_hex(rgb: tuple[int, int, int]) -> str:
    return f"#{rgb[0]:02X}{rgb[1]:02X}{rgb[2]:02X}"


def page_chrome(page_num: int, total_pages: int, section: str, is_pro: bool, badge: str = "") -> tuple[str, str]:
    title_brand = "AITY Weihnachtsbaum 2026 Pro" if is_pro else "AITY Weihnachtsbaum 2026"
    hw_footer = "Seeed XIAO ESP32-C6 (Pro)" if is_pro else "Seeed XIAO RP2040"
    badge_html = f'<span class="hdr-badge">{esc(badge)}</span>' if badge else ""
    header = f"""
    <div class="page-hdr">
      <div class="hdr-left"><strong>{title_brand}</strong> · Handbuch &amp; Kids-Programmierkurs</div>
      <div class="hdr-right">{badge_html}<span class="hdr-sec">{esc(section)}</span></div>
    </div>
    """
    footer = f"""
    <div class="page-ftr">
      <div>{hw_footer} · Vorinstallierte <code>.99.</code>-Firmware (CC-BY-NC-4.0)</div>
      <div class="ftr-pg">Seite {page_num} / {total_pages}</div>
    </div>
    """
    return header, footer


# ---------------------------------------------------------------------------
# HTML-Generator (16 Seiten je Edition)
# ---------------------------------------------------------------------------
def build_html(edition: str) -> str:
    is_pro = edition == "pro"
    modes, speeds = load_unified_metadata()
    top_img = pcb_data_uri(ROOT / "Hardware" / "aity-xmas-tree-2026" / "images" / "aity-xmas-tree-2026-3D_Top.png")
    bot_img = pcb_data_uri(ROOT / "Hardware" / "aity-xmas-tree-2026" / "images" / "aity-xmas-tree-2026-3D_Bottom.png")
    leds_svg_uri = img_data_uri(HERE / "tannenbaum_leds.svg")

    total_pages = 16
    pages: list[str] = []

    brand_title = "AITY WEIHNACHTSBAUM 2026 PRO" if is_pro else "AITY WEIHNACHTSBAUM 2026"
    doc_title = "AITY Weihnachtsbaum 2026 Pro — Handbuch & Kids-Programmierkurs" if is_pro else "AITY Weihnachtsbaum 2026 — Handbuch & Kids-Programmierkurs"
    ide_name = "Thonny IDE" if is_pro else "Mu-Editor"
    model_pill = (
        '<div class="pill pill-pro"><strong>PRO-EDITION</strong> · Seeed Studio XIAO ESP32-C6 (WLAN + Web Serial)</div>'
        if is_pro
        else '<div class="pill pill-std"><strong>DEIN BAUM</strong> · Seeed Studio XIAO RP2040 (USB-Laufwerk <code>CIRCUITPY</code>)</div>'
    )

    # ---- SEITE 1: TITELSEITE ----
    pages.append(f"""
    <div class="page cover-page">
      <div class="cover-top-band">
        <div class="cover-head-row">
          <div class="cover-head-left">
            <div class="cover-kicker">{brand_title} · SELBSTLERN-HANDBUCH</div>
            <h1>Bedienungsanleitung &amp;<br/>Kids-Programmierkurs</h1>
          </div>
          {protocol_badges_html(is_pro)}
        </div>
        <p class="cover-sub">Vom ersten Leuchten in 10 Sekunden mit der vorinstallierten <code>.99.</code>-Software bis zu deinen eigenen Lichtshows mit CircuitPython &amp; Blockly.</p>
      </div>

      <div class="cover-hero">
        <div class="cover-renders">
          <div class="render-card">
            <img src="{top_img}" alt="Vorderseite PCB"/>
            <div class="render-cap">Vorderseite: 60 LEDs &amp; 9 goldene Touch-Kugeln</div>
          </div>
          <div class="render-card">
            <img src="{bot_img}" alt="Rückseite PCB"/>
            <div class="render-cap">Rückseite: XIAO-Chip &amp; USB-C (oben!)</div>
          </div>
        </div>
      </div>

      <div class="cover-tracks">
        <div class="track-box track-user">
          <div class="track-num">TEIL I · SEITEN 2–5</div>
          <h3>Bedienungsanleitung (<code>.99.</code>)</h3>
          <p>Einstecken und sofort loslegen: Alle <strong>13 Lichtshows</strong>, <strong>10 Farbpaletten</strong> und <strong>9 Tempostufen</strong> mit zwei Tasten steuern – und live im Simulator testen.</p>
        </div>
        <div class="track-box track-code">
          <div class="track-num">TEIL II · SEITEN 6–15</div>
          <h3>Kids-Programmierkurs</h3>
          <p>Zero-Install im Browser, <strong>{ide_name}</strong>, MakeCode-Blöcke, Schritt-für-Schritt-<em>Hello-World</em>, RGB-Farben, Paletten &amp; Baum-Bibliotheken.</p>
        </div>
      </div>

      <div class="cover-bottom">
        <div class="model-pills-single">
          {model_pill}
        </div>
        <div class="cover-qr-row">
          {qr_card(".99. im Live-Simulator testen", "Ohne Hardware — D5/D6 direkt im Browser klicken!", URLS["sim_unified"], "chatelao.github.io/aity-xmas-2026/simulator.html#unified", "DIREKT .99.", 20)}
          {qr_card("Alle Tools & Codes online", "Auf Seite 16 findest du alle QR-Codes gesammelt.", URLS["landing"], "chatelao.github.io/aity-xmas-2026/", "STARTSEITE", 20)}
        </div>
      </div>
    </div>
    """)

    # ---- SEITE 2: HARDWARE-KARTE ----
    hw_badge = "XIAO ESP32-C6" if is_pro else "XIAO RP2040"
    h, f = page_chrome(2, total_pages, "Hardware-Übersicht", is_pro, hw_badge)
    if is_pro:
        hw_callout = """
        <div class="callout callout-info" style="margin-top:4mm;">
          <strong>Gut zu wissen (Pro · XIAO ESP32-C6):</strong>
          Dein Baum hat eingebautes <strong>WLAN</strong> und erscheint deshalb am PC <em>nicht</em> als USB-Stick (<code>CIRCUITPY</code>). Stattdessen programmierst du ihn ganz bequem über <strong>USB Serial</strong> (z. B. mit <strong>Thonny</strong> oder <code>code.circuitpython.org</code>) oder kabellos über <strong>WLAN</strong>!
        </div>
        """
    else:
        hw_callout = """
        <div class="callout callout-info" style="margin-top:4mm;">
          <strong>Kinderleichter USB-Anschluss (XIAO RP2040):</strong>
          Sobald du deinen Baum per USB-C-Datenkabel am Computer ansteckst, erscheint er automatisch wie ein USB-Stick mit dem Namen <code>CIRCUITPY</code>. Darauf liegt deine Programmdatei <code>code.py</code>!
        </div>
        """

    pages.append(f"""
    <div class="page">
      {h}
      <h2>Dein Weihnachtsbaum: Hardware-Karte &amp; Sicherheit</h2>
      <p class="lead">Auf deiner 60-LED-Platine arbeitet ein <strong>Seeed Studio {hw_badge}</strong> mit vorinstalliertem <code>code.99-unified.py</code> als <code>code.py</code>.</p>

      <div class="grid-2">
        <div class="card">
          <h3>Vorderseite (60 LEDs + Touch-Kugeln)</h3>
          <div class="center-img"><img src="{leds_svg_uri}" style="height:82mm;" alt="60 LED Karte"/></div>
          <ul class="compact-list">
            <li><strong>LEDs 0–49:</strong> 3 Tannenzweige + Stamm (von unten nach oben).</li>
            <li><strong>LEDs 50–59:</strong> 10-LED-Stern an der Spitze (5 innen + 5 außen).</li>
            <li><strong>Goldene Kugeln (<code>TP101–TP109</code>):</strong> Echte Test- &amp; Touch-Pads!</li>
          </ul>
        </div>

        <div class="card">
          <h3>Rückseite &amp; Pin-Belegung</h3>
          <div class="center-img"><img src="{bot_img}" style="height:56mm;" alt="Rückseite PCB"/></div>
          <table class="mini-tbl">
            <tr><th>Pin</th><th>Bauteil</th><th>Aufgabe</th></tr>
            <tr><td><code>D10</code></td><td>60× NeoPixel LEDs</td><td>Zeigt alle Farben &amp; Animationen</td></tr>
            <tr><td><code>D5</code></td><td>Taster A (<code>TP108</code>)</td><td>Zurück / Vorheriges / Langsamer</td></tr>
            <tr><td><code>D6</code></td><td>Taster B (<code>TP106</code>)</td><td>Vorwärts / Nächstes / Schneller</td></tr>
            <tr><td><code>D3</code></td><td>Konfigurations-Pin</td><td>Erkennt automatisch PCB vs. Holz-Edition</td></tr>
          </table>
          <div class="callout callout-warn" style="margin-top:3mm;">
            <strong>USB-C zeigt nach OBEN!</strong> Stecke das USB-C-Kabel auf der Rückseite von oben in das XIAO-Modul. Zum Programmieren brauchst du ein <strong>Datenkabel</strong> (kein reines Ladekabel).
          </div>
        </div>
      </div>

      {hw_callout}

      <div class="safety-strip">
        <strong>Sicherheit:</strong> Nur an einer geprüften <code>5V</code>-USB-Quelle oder Powerbank betreiben · Vor Feuchtigkeit schützen · Nicht für Kinder unter 3 Jahren.
      </div>
      {f}
    </div>
    """)

    # ---- SEITE 3: TEIL I — BEDIENUNG DER .99.-SOFTWARE ----
    h, f = page_chrome(3, total_pages, "Teil I · Bedienung", is_pro, ".99. FIRMWARE")
    pages.append(f"""
    <div class="page">
      {h}
      <h2>Teil I: So bedienst du die <code>.99.</code>-Software</h2>
      <p class="lead">Dein Baum ist sofort einsatzbereit! Stecke ihn an eine <code>5V</code>-USB-C-Stromquelle (Netzteil, Powerbank oder Computer) und steuere ihn über die zwei Tasten <strong>D5</strong> (links) und <strong>D6</strong> (rechts).</p>

      <h3>1. Tasten-Gesten (<code>D5</code> &amp; <code>D6</code>)</h3>
      <table class="data-tbl">
        <thead>
          <tr><th>Geste</th><th>So drückst du</th><th><code>D5</code> (Links · TP108)</th><th><code>D6</code> (Rechts · TP106)</th></tr>
        </thead>
        <tbody>
          <tr>
            <td><strong>Einzelklick</strong> (1× kurz)</td>
            <td>Kurz antippen &amp; loslassen (&lt; 0,35 s)</td>
            <td>Vorheriger Modus (<code>-1</code>)</td>
            <td>Nächster Modus (<code>+1</code>)</td>
          </tr>
          <tr>
            <td><strong>Langer Klick</strong> (gedrückt halten)</td>
            <td>Mind. 0,55 s halten (wiederholt alle 0,25 s)</td>
            <td>Vorherige Palette (<code>-1</code>)</td>
            <td>Nächste Palette (<code>+1</code>)</td>
          </tr>
          <tr>
            <td><strong>Doppelklick</strong> (2× schnell)</td>
            <td>Zwei schnelle Klicks innerhalb 0,35 s</td>
            <td>Langsamer (<code>-1</code> Stufe)</td>
            <td>Schneller (<code>+1</code> Stufe)</td>
          </tr>
        </tbody>
      </table>

      <div class="grid-2" style="margin-top:4mm;">
        <div class="card">
          <h3>2. Automatisches Speichern</h3>
          <p>Nach jeder Änderung von <strong>Modus</strong>, <strong>Palette</strong> oder <strong>Tempo</strong> wartet der Baum <code>0,8 s</code> und speichert deine Auswahl dauerhaft im Flash-Speicher (<code>microcontroller.nvm</code>).</p>
          <p>Ziehst du den Stecker ab, startet der Baum beim nächsten Einschalten genau mit deiner Lieblings-Show!</p>
        </div>
        <div class="card">
          <h3>3. Bonus: Steuerung per Tastatur</h3>
          <p>Hängt der Baum am PC und eine serielle Konsole ist offen (z. B. in <code>code.circuitpython.org</code> oder {ide_name}), kannst du ihn auch per Tastatur steuern:</p>
          <ul class="compact-list">
            <li><code>+</code> / <code>-</code> → Nächster / Vorheriger Modus</li>
            <li><code>→</code> / <code>←</code> → Nächste / Vorherige Palette</li>
            <li><code>↑</code> / <code>↓</code> → Schneller / Langsamer</li>
          </ul>
        </div>
      </div>

      <h3>4. Neun Geschwindigkeitsstufen</h3>
      <div class="speed-bar">
        {"".join(f'<div class="speed-chip{" speed-def" if s == 1.0 else ""}"><span>{i}</span><strong>{s}×</strong></div>' for i, s in enumerate(speeds))}
      </div>
      <p class="muted" style="margin-top:2mm;">Standard-Tempo ist Stufe <code>4</code> (<code>1.0×</code>). Doppelklick auf <code>D5</code> bremst bis <code>0.25×</code> ab, Doppelklick auf <code>D6</code> beschleunigt bis <code>4.0×</code>!</p>

      <div class="callout callout-gold" style="margin-top:4mm;">
        <strong>Direkt online ausprobieren!</strong> Scanne den QR-Code auf Seite 4 oder öffne <code>simulator.html#unified</code>, um alle Gesten mit virtuellen <code>D5</code>/<code>D6</code>-Tasten zu testen.
      </div>
      {f}
    </div>
    """)

    # ---- SEITE 4: TEIL I — MODI 0-7 + SIMULATOR-QR ----
    h, f = page_chrome(4, total_pages, "Teil I · Modi 0–7", is_pro, ".99. FIRMWARE")
    mode_descs = {
        0: ("Sanft funkelnde Sterne mit warm-goldenem Stern an der Spitze", "Ja (0–9)"),
        1: ("Statisches 6-LED-Farbmuster aus der aktiven Palette", "Ja (0–9)"),
        2: ("Flüssiges Lauflicht mit langsam verblassendem Kometenschweif", "Ja (0–9)"),
        3: ("Beleuchtet alle 6 virtuellen Baumzonen nacheinander", "Ja (0–9)"),
        4: ("Radiale Wellenexplosionen aus 4 KiCad-Epizentren", "Ja (0–9)"),
        5: ("2D-Interferenz-Plasmawellen über X- und Y-Koordinaten", "Ja (0–9)"),
        6: ("Rotierender Polar-Wirbelsturm rund um die Baum-Mitte", "Ja (0–9)"),
        7: ("Leuchtender Puls fällt von der Sternspitze bis zur Basis", "Ja (0–9)"),
    }
    rows_p4 = ""
    for i in range(8):
        name = modes[i] if i < len(modes) else f"{i}: Modus {i}"
        desc, pal_react = mode_descs[i]
        rows_p4 += f"<tr><td><strong>{esc(name)}</strong></td><td>{esc(desc)}</td><td><span class='badge-green'>{esc(pal_react)}</span></td></tr>"

    pages.append(f"""
    <div class="page">
      {h}
      <h2>Alle 13 Lichtmodi &amp; Live-Simulator</h2>
      <p class="lead">Tippe kurz auf <code>D6</code> (vor) oder <code>D5</code> (zurück), um durch alle 13 Shows zu schalten. Die Modi <code>0–7</code> passen sich automatisch an deine gewählte <strong>Farbpalette</strong> an!</p>

      <table class="data-tbl">
        <thead><tr><th>Modus (0–7)</th><th>Leuchteffekt</th><th>Nutzt Palette?</th></tr></thead>
        <tbody>{rows_p4}</tbody>
      </table>

      <div class="sim-feature-box">
        <div class="sim-feature-text">
          <h3>Live-Online-Simulator — Direkt in den <code>.99.</code>-Modus!</h3>
          <p>Du möchtest alle Effekte am großen Bildschirm anschauen oder einen Blick in den echten Python-Code hinter <code>.99.</code> werfen, ohne Hardware anzustecken?</p>
          <ul>
            <li>Führt echtes CircuitPython direkt im Browser aus (Pyodide)</li>
            <li>Klickbare virtuelle <strong>D5</strong>- und <strong>D6</strong>-Tasten (Klick, Halten, Doppelklick!)</li>
            <li>Code live bearbeiten und LEDs sofort reagieren sehen</li>
          </ul>
          <p class="url-mono"><strong>Direkt-Link:</strong> <a href="{esc(URLS['sim_unified'])}">{esc(URLS['sim_unified'])}</a></p>
        </div>
        <div>
          {qr_card(".99.-Simulator öffnen", "Direktlink zu #unified", URLS["sim_unified"], "simulator.html#unified", "LIVE-SIM", 26)}
        </div>
      </div>
      {f}
    </div>
    """)

    # ---- SEITE 5: TEIL I — FESTLICHE MODI (8-12) & 10 PALETTEN ----
    h, f = page_chrome(5, total_pages, "Teil I · Modi 8–12 & Paletten", is_pro, ".99. FIRMWARE")
    festive_descs = {
        8: "Zündet 4 Kerzenzonen nacheinander mit flackernder Flamme + weißem Stern an",
        9: "Goldener Schlitten zieht über den tiefblauen Nachthimmel mit Silberglocken",
        10: "Atmender goldener Stern sendet einen leuchtenden Lichtkegel über den Baum",
        11: "Warmes Kaminfeuer unten, glitzerndes Gletschereis im oberen Teil",
        12: "Ruhiger Atemrhythmus (4 s ein, 1 s halten, 6 s aus) mit weichem Gamma-Fade",
    }
    rows_p5 = ""
    for i in range(8, 13):
        name = modes[i] if i < len(modes) else f"{i}: Modus {i}"
        desc = festive_descs[i]
        rows_p5 += f"<tr><td><strong>{esc(name)}</strong></td><td>{esc(desc)}</td><td><span class='badge-gold'>Story-Farben</span></td></tr>"

    pal_rows = ""
    for idx, (pname, pal) in enumerate(zip(tp.PALETTE_NAMES, tp.PALETTES)):
        swatches = "".join(f'<span class="sw" style="background:{rgb_hex(c)};"></span>' for c in pal)
        pal_rows += f"<tr><td><code>{idx}</code></td><td><strong>{esc(pname)}</strong></td><td><div class='sw-row'>{swatches}</div></td></tr>"

    pages.append(f"""
    <div class="page">
      {h}
      <h2>Weihnachts-Story-Modi (8–12) &amp; 10 Farbpaletten</h2>
      <p class="lead">Die Modi <code>8–12</code> erzählen eigene Weihnachtsgeschichten mit festen Farben. Für die Modi <code>0–7</code> wählst du per langem Druck auf <code>D5</code> / <code>D6</code> eine dieser <strong>10 TwinkleFOX-Paletten</strong>:</p>

      <table class="data-tbl">
        <thead><tr><th>Modus (8–12)</th><th>Geschichte &amp; Effekt</th><th>Farben</th></tr></thead>
        <tbody>{rows_p5}</tbody>
      </table>

      <h3 style="margin-top:4mm;">Die 10 eingebauten Farbpaletten (<code>D5</code> / <code>D6</code> gedrückt halten)</h3>
      <table class="pal-tbl">
        <thead><tr><th>Nr.</th><th>Paletten-Name</th><th>16-Farben-Streifen</th></tr></thead>
        <tbody>{pal_rows}</tbody>
      </table>
      {f}
    </div>
    """)

    # ---- SEITE 6: TEIL II — SETUP-FAHRPLAN & SICHERHEITSNETZ ----
    h, f = page_chrome(6, total_pages, "Teil II · Einstieg", is_pro, "KIDS-KURS")
    ide_badge = '<span class="badge-pro">PRO</span>' if is_pro else ''
    pages.append(f"""
    <div class="page">
      {h}
      <h2>Teil II: Willkommen beim eigenen Programmieren!</h2>
      <p class="lead">Bereit für deine eigenen Lichtshows? Bevor du die erste Zeile Code schreibst, merke dir diese goldene Regel: <strong>Du kannst deinen Baum nicht kaputtmachen!</strong></p>

      <div class="callout callout-green">
        <h3>Sicherheitsnetz: <code>.99.</code> sichern &amp; jederzeit zurückholen</h3>
        <ul class="compact-list">
          <li><strong>Schritt 1 (Backup):</strong> Benenne vor dem Ändern <code>code.py</code> in <code>code.99.py</code> um (oder speichere eine Kopie am PC). Der Ordner <code>/lib/</code> bleibt auf dem Baum und hilft auch deinen eigenen Skripten!</li>
          <li><strong>Schritt 2 (Zurücksetzen):</strong> Möchtest du die 13 Original-Shows zurück? Benenne <code>code.99.py</code> wieder in <code>code.py</code> um – oder flashe <code>.99.</code> in Sekunden über die Projektseite neu.</li>
        </ul>
      </div>

      <h3>Wähle deinen Programmier-Weg</h3>
      <div class="grid-3">
        <div class="card card-accent-gold">
          <div class="track-num">WEG A · SEITE 7</div>
          <h4>Zero-Install (Browser)</h4>
          <p><strong>Ideal für:</strong> Schul-PCs, Chromebooks oder den Sofort-Start in 10 Sekunden.</p>
          <p><strong>Tools:</strong><br/>• <a class="ext-link" href="{esc(URLS['simulator'])}">Online-Simulator ↗</a><br/>• <a class="ext-link" href="{esc(URLS['web_editor'])}"><code>code.circuitpython.org</code> ↗</a></p>
        </div>
        <div class="card card-accent-green">
          <div class="track-num">WEG B · SEITE 8</div>
          <h4>Desktop-IDE (Offline)</h4>
          <p><strong>Ideal für:</strong> Zuhause &amp; Schritt-für-Schritt-Lernen ohne Internet.</p>
          <p><strong>Tool:</strong><br/>• {ide_badge} <a class="ext-link" href="{esc(URLS['thonny'] if is_pro else URLS['mu'])}"><strong>{ide_name}</strong> ↗</a></p>
        </div>
        <div class="card card-accent-blue">
          <div class="track-num">WEG C · SEITE 9</div>
          <h4>Blöcke (MakeCode)</h4>
          <p><strong>Ideal für:</strong> Jüngere Kids &amp; Micro:bit-Fans.</p>
          <p><strong>Tools:</strong><br/>• <a class="ext-link" href="{esc(URLS['makecode'])}"><code>pxt-maker/#editor</code> ↗</a><br/>• Bunte Drag-&amp;-Drop-Blöcke</p>
        </div>
      </div>

      <h3 style="margin-top:4mm;">Kurze Entscheidungshilfe</h3>
      <table class="data-tbl">
        <thead><tr><th>Deine Situation</th><th>Empfohlener Weg</th><th>Siehe</th></tr></thead>
        <tbody>
          <tr><td>Ich habe gerade keinen Baum angesteckt</td><td><a class="ext-link" href="{esc(URLS['simulator'])}">Browser-Simulator (Pyodide) ↗</a></td><td>Seite 7</td></tr>
          <tr><td>Ich darf auf diesem PC nichts installieren</td><td><a class="ext-link" href="{esc(URLS['web_editor'])}"><code>code.circuitpython.org</code> ↗</a> in Chrome/Edge</td><td>Seite 7</td></tr>
          <tr><td>Ich möchte ein festes Programm auf meinem PC nutzen</td><td><a class="ext-link" href="{esc(URLS['thonny'] if is_pro else URLS['mu'])}"><strong>{ide_name}</strong> ↗</a> (kostenlos für Win/Mac/Linux)</td><td>Seite 8</td></tr>
          <tr><td>Ich klicke lieber Blöcke zusammen statt zu tippen</td><td><a class="ext-link" href="{esc(URLS['makecode'])}">MakeCode Blockly (<code>pxt-maker</code>) ↗</a></td><td>Seite 9</td></tr>
        </tbody>
      </table>
      {f}
    </div>
    """)

    # ---- SEITE 7: WEG A — ZERO-INSTALL (BROWSER) ----
    h, f = page_chrome(7, total_pages, "Weg A · Zero-Install", is_pro, "NUR BROWSER")
    if is_pro:
        connect_card = """
        <div class="card card-pro" style="margin-top:4mm;">
          <div class="badge-pro">PRO-EDITION · XIAO ESP32-C6</div>
          <h3 style="margin-top:2mm;">Mit <code>code.circuitpython.org</code> verbinden (Web Serial oder WLAN)</h3>
          <div class="grid-2" style="margin-top:2mm;">
            <div>
              <h4>Variante 1: Direkt per USB-C (Web Serial)</h4>
              <ol class="step-list">
                <li>Stecke deinen Pro-Baum per USB-C-Datenkabel an.</li>
                <li>Öffne <code>code.circuitpython.org</code> in Chrome oder Edge.</li>
                <li>Klicke <strong>Connect → Web Serial</strong> und wähle den Port <em>USB JTAG/serial debug unit</em>.</li>
                <li>Öffne <code>code.py</code>, ändere den Code und klicke <strong>Save + Run</strong>!</li>
              </ol>
            </div>
            <div>
              <h4>Variante 2: Kabellos per WLAN (Web Workflow)</h4>
              <ol class="step-list">
                <li>Lege einmal im Ordner <code>/</code> die Datei <code>settings.toml</code> an (mit <code>CIRCUITPY_WIFI_SSID</code>, <code>CIRCUITPY_WIFI_PASSWORD</code> und <code>CIRCUITPY_WEB_API_PASSWORD</code>).</li>
                <li>Drücke Reset – der Baum verbindet sich mit deinem WLAN.</li>
                <li>Klicke in <code>code.circuitpython.org</code> auf <strong>Connect → WiFi</strong> und gib <code>circuitpython.local</code> ein!</li>
              </ol>
            </div>
          </div>
        </div>
        """
    else:
        connect_card = """
        <div class="card card-std" style="margin-top:4mm;">
          <h3 style="margin-top:0;">Mit <code>code.circuitpython.org</code> verbinden (USB-Ordner)</h3>
          <ol class="step-list">
            <li>Stecke deinen Weihnachtsbaum per USB-C-Datenkabel an den Computer an (das Laufwerk <code>CIRCUITPY</code> erscheint).</li>
            <li>Öffne <code>code.circuitpython.org</code> in Google Chrome, Microsoft Edge, Opera oder Firefox 151+.</li>
            <li>Klicke oben links auf <strong>Connect → USB / USB-Ordner wählen</strong>.</li>
            <li>Wähle das Laufwerk <code>CIRCUITPY</code> aus und erlaube dem Browser den Lese- und Schreibzugriff.</li>
            <li>Öffne <code>code.py</code>, ändere deinen Code und klicke <strong>Save + Run</strong> — der Baum startet sofort neu!</li>
          </ol>
        </div>
        """

    pages.append(f"""
    <div class="page">
      {h}
      <h2>Weg A: Zero-Install (100 % direkt im Browser)</h2>
      <p class="lead">Keine Installation, kein Admin-Passwort! Mit Chrome, Edge, Opera oder Firefox 151+ programmierst du direkt im Browser.</p>

      <div class="grid-2">
        <div class="card">
          <h3>Option 1: Online-Simulator (ohne Hardware)</h3>
          <ol class="step-list">
            <li>Öffne den Simulator im Browser.</li>
            <li>Wähle oben ein Beispiel (starte mit <code>ex1</code> oder <code>default</code>).</li>
            <li>Ändere links den Python-Code und klicke auf <strong>Run</strong> – der virtuelle 60-LED-Baum leuchtet sofort!</li>
          </ol>
          {qr_card("Browser-Simulator", "Überall Python üben", URLS["simulator"], "simulator.html", "OHNE USB", 19)}
        </div>

        <div class="card">
          <h3>Option 2: <code>code.circuitpython.org</code></h3>
          <p>Bearbeite <code>code.py</code> direkt auf deinem echten Baum in Chrome oder Edge:</p>
          {qr_card("CircuitPython Web-Editor", "Offizielle Browser-IDE", URLS["web_editor"], "code.circuitpython.org", "WEB-IDE", 19)}
        </div>
      </div>

      {connect_card}

      <div class="callout callout-info" style="margin-top:4mm;">
        <strong>Warum startet der Baum bei <code>Save + Run</code> neu?</strong> CircuitPython überwacht die Datei <code>code.py</code>. Sobald du speicherst, startet der Chip blitzschnell neu und führt dein Programm in weniger als 1 Sekunde aus!
      </div>
      {f}
    </div>
    """)

    # ---- SEITE 8: WEG B — DESKTOP-IDE (MU ODER THONNY) ----
    if is_pro:
        h, f = page_chrome(8, total_pages, "Weg B · Thonny IDE", is_pro, "PRO-IDE")
        pages.append(f"""
        <div class="page">
          {h}
          <h2>Weg B: Manuelle IDE-Installation — Thonny IDE</h2>
          <p class="lead">Für das Programmieren zuhause (auch ohne Internet) empfehlen wir für das <strong>Pro-Modell (ESP32-C6)</strong> die kostenlose <strong>Thonny IDE</strong>.</p>

          <div class="card card-pro">
            <div class="badge-pro">PRO-EDITION · XIAO ESP32-C6</div>
            <h3 style="margin-top:2mm;">Warum Thonny? Der eingebaute Geräte-Explorer!</h3>
            <p>Weil der ESP32-C6 keinen <code>CIRCUITPY</code>-USB-Stick anzeigt, spricht Thonny direkt über USB Serial mit deinem Baum und zeigt dir alle Dateien wie in einem normalen Ordner an.</p>
          </div>

          <div class="grid-2" style="margin-top:4mm;">
            <div class="card">
              <h3>Schritt-für-Schritt-Einrichtung</h3>
              <ol class="step-list">
                <li>Lade Thonny kostenlos auf <strong>thonny.org</strong> herunter (Windows, macOS, Linux) und installiere es.</li>
                <li>Stecke deinen Pro-Baum per <strong>USB-C-Datenkabel</strong> an den PC an.</li>
                <li>Öffne in Thonny <strong>Werkzeuge → Optionen → Interpreter</strong>.</li>
                <li>Wähle als Interpreter <strong>CircuitPython (generisch)</strong> und den Port deines XIAO ESP32-C6.</li>
                <li>Aktiviere im Menü <strong>Ansicht → Dateien</strong>: Oben siehst du deinen PC, unten das <em>CircuitPython-Gerät</em>.</li>
                <li>Klicke unten doppelt auf <code>code.py</code>, ändere den Code und drücke <strong>Strg+S</strong> (Mac: <strong>Cmd+S</strong>)!</li>
              </ol>
            </div>
            <div class="card">
              <h3>Nützliche Tipps in Thonny</h3>
              <ul class="compact-list">
                <li><strong>Serielle Konsole (Shell):</strong> Unten im Fenster siehst du alle <code>print()</code>-Ausgaben und Fehlermeldungen.</li>
                <li><strong>Soft-Reset:</strong> Klicke in die Shell und drücke <strong>Strg+D</strong>, um dein Skript jederzeit neu zu starten.</li>
                <li><strong>Bibliotheken hochladen:</strong> Rechtsklick auf eine Datei im oberen PC-Fenster → <strong>Hochladen nach /lib</strong>.</li>
                <li><strong>Backup anlegen:</strong> Rechtsklick auf <code>code.py</code> unten → <strong>Herunterladen nach…</strong> sichert dein Original auf dem PC.</li>
              </ul>
              <div style="margin-top:3mm;">
                {qr_card("Thonny IDE herunterladen", "Empfohlen für Pro (ESP32-C6)", URLS["thonny"], "thonny.org", "PRO-IDE", 21)}
              </div>
            </div>
          </div>

          <div class="callout callout-warn" style="margin-top:4mm;">
            <strong>Kein Port sichtbar?</strong> Prüfe, ob du ein echtes <strong>USB-C-Datenkabel</strong> verwendest (manche Ladekabel haben keine Datenleitungen) und ob der Stecker oben am XIAO fest sitzt.
          </div>
          {f}
        </div>
        """)
    else:
        h, f = page_chrome(8, total_pages, "Weg B · Mu-Editor", is_pro, "DESKTOP-IDE")
        pages.append(f"""
        <div class="page">
          {h}
          <h2>Weg B: Manuelle IDE-Installation — Mu-Editor</h2>
          <p class="lead">Für das Programmieren zuhause (auch ohne Internet) empfehlen wir den kostenlosen <strong>Mu-Editor</strong> – speziell gemacht für Kinder und Einsteiger.</p>

          <div class="card card-std">
            <h3 style="margin-top:0;">Warum Mu-Editor? Große Buttons &amp; Sofort-Erkennung!</h3>
            <p>Mu erkennt dein USB-Laufwerk <code>CIRCUITPY</code> automatisch, prüft deinen Code auf Tippfehler und öffnet mit einem Klick die Serielle Konsole für <code>print()</code>-Ausgaben.</p>
          </div>

          <div class="grid-2" style="margin-top:4mm;">
            <div class="card">
              <h3>Schritt-für-Schritt-Einrichtung</h3>
              <ol class="step-list">
                <li>Lade Mu kostenlos auf <strong>codewith.mu</strong> herunter (Windows, macOS, Linux) und installiere ihn.</li>
                <li>Stecke deinen Baum per <strong>USB-C-Datenkabel</strong> an den PC an (das Laufwerk <code>CIRCUITPY</code> erscheint).</li>
                <li>Öffne Mu, klicke ganz links auf <strong>Modus</strong> und wähle <strong>CircuitPython</strong>.</li>
                <li>Klicke auf <strong>Laden</strong> und öffne <code>code.py</code> auf dem Laufwerk <code>CIRCUITPY</code>.</li>
                <li>Klicke auf <strong>Seriell</strong>, um unten das Konsolenfenster einzublenden.</li>
                <li>Bearbeite deinen Code und klicke auf <strong>Speichern</strong> – der Baum startet sofort neu!</li>
              </ol>
            </div>
            <div class="card">
              <h3>Die wichtigsten Mu-Buttons</h3>
              <ul class="compact-list">
                <li><strong>Laden / Speichern:</strong> Öffnet und speichert direkt auf deinem Baum (<code>CIRCUITPY</code>).</li>
                <li><strong>Seriell:</strong> Zeigt deine <code>print()</code>-Nachrichten und verrät dir bei Fehlern die genaue Zeilennummer.</li>
                <li><strong>Prüfen (Check):</strong> Kontrolliert deinen Code schon vor dem Speichern auf Schreibfehler.</li>
                <li><strong>Neustart in Konsole:</strong> Klicke in das Seriell-Fenster und drücke <strong>Strg+D</strong>.</li>
              </ul>
              <div style="margin-top:3mm;">
                {qr_card("Mu-Editor herunterladen", "Kostenlos für Win, Mac & Linux", URLS["mu"], "codewith.mu", "IDE", 21)}
              </div>
            </div>
          </div>

          <div class="callout callout-warn" style="margin-top:4mm;">
            <strong>Laufwerk <code>CIRCUITPY</code> erscheint nicht?</strong> Prüfe, ob du ein echtes <strong>USB-C-Datenkabel</strong> verwendest (reine Ladekabel übertragen keine Daten) und der Stecker fest sitzt.
          </div>
          {f}
        </div>
        """)

    # ---- SEITE 9: WEG C — BLOCKLY / MAKECODE ----
    h, f = page_chrome(9, total_pages, "Weg C · Blockly MakeCode", is_pro, "BLÖCKE")
    board_hint = "Seeed XIAO ESP32-C6" if is_pro else "Seeed XIAO RP2040"
    pages.append(f"""
    <div class="page">
      {h}
      <h2>Weg C: Visuelles Programmieren mit MakeCode</h2>
      <p class="lead">Du kennst schon <strong>BBC micro:bit</strong> oder Scratch? In unserer angepassten <strong>pxt-maker</strong>-Umgebung programmierst du den Weihnachtsbaum mit bunten Blöcken!</p>

      <div class="sim-feature-box">
        <div class="sim-feature-text">
          <h3>MakeCode Blockly-Editor öffnen</h3>
          <p>Der Editor enthält bereits die passende Board-Unterstützung und die Erweiterung <code>christmas-tree</code> mit fertigen Blöcken für LEDs und Farben.</p>
          <p class="url-mono"><strong>Editor-URL:</strong> <a href="{esc(URLS['makecode'])}">{esc(URLS['makecode'])}</a></p>
        </div>
        <div>
          {qr_card("MakeCode Blockly-Editor", "Direkt zu #editor", URLS["makecode"], "chatelao.github.io/pxt-maker/#editor", "BLOCKLY", 25)}
        </div>
      </div>

      <h3 style="margin-top:4mm;">In 3 einfachen Schritten starten</h3>
      <div class="grid-3">
        <div class="card">
          <div class="step-num">SCHRITT 1</div>
          <h4>Neues Projekt</h4>
          <p>Öffne <code>chatelao.github.io/pxt-maker/#editor</code>, klicke <strong>Neues Projekt</strong> und wähle das Board <strong>{board_hint}</strong>.</p>
        </div>
        <div class="card">
          <div class="step-num">SCHRITT 2</div>
          <h4>Erweiterung wählen</h4>
          <p>Öffne <strong>Erweiterungen</strong> und füge <code>christmas-tree</code> hinzu – schon erscheinen die Baum-Blöcke!</p>
        </div>
        <div class="card">
          <div class="step-num">SCHRITT 3</div>
          <h4>Klicken &amp; Übertragen</h4>
          <p>Stecke Blöcke zusammen (oder wechsle zu TypeScript), teste im Simulator und lade das Programm auf deinen Baum.</p>
        </div>
      </div>

      <div class="callout callout-warn" style="margin-top:4mm;">
        <strong>Wichtiger Hinweis — Zurück zu CircuitPython <code>.99.</code>:</strong><br/>
        Wenn du ein MakeCode-Programm auf den Baum lädst, ersetzt es vorübergehend CircuitPython (<code>code.py</code> und <code>.99.</code>). Möchtest du später wieder CircuitPython nutzen? Öffne einfach die <strong>Setup- &amp; Wiederherstellungs-Anleitung</strong> (QR-Code auf Seite 16) und flashe CircuitPython in unter 60 Sekunden neu.
      </div>
      {f}
    </div>
    """)

    # ---- SEITE 10: KURS 1 — HELLO WORLD (SCHRITT 1 & 2) ----
    h, f = page_chrome(10, total_pages, "Kurs 1 · Hello World", is_pro, "CIRCUITPYTHON")
    pages.append(f"""
    <div class="page">
      {h}
      <h2>Kurs 1: „Hello World“ mit CircuitPython (Teil 1)</h2>
      <p class="lead">Jetzt schreibst du dein allererstes Python-Programm! Arbeite die Schritte der Reihe nach durch – in {ide_name}, in <code>code.circuitpython.org</code> oder im Browser-Simulator.</p>

      <div class="lesson-box">
        <div class="lesson-hdr"><span class="step-pill">SCHRITT 1</span> <strong>Text-„Hello World“ — Mit dem Computer sprechen</strong></div>
        <pre class="code-blk">print("Hallo Weihnachtsbaum!")
print("Bereite LEDs vor:", 60)</pre>
        <div class="lesson-meta">
          <div><strong>Was passiert?</strong> Öffne die <strong>Serielle Konsole</strong>. Nach jedem Speichern von <code>code.py</code> erscheint dort deine Nachricht!</div>
          <div><strong>Experiment:</strong> Schreibe deinen eigenen Namen zwischen die Anführungszeichen <code>"..."</code>.</div>
        </div>
      </div>

      <div class="lesson-box" style="margin-top:4mm;">
        <div class="lesson-hdr"><span class="step-pill">SCHRITT 2</span> <strong>Licht-„Hello World“ — 1 rote LED einschalten (<code>code.0-one-LED.py</code>)</strong></div>
        <pre class="code-blk">import time
from tannenbaum_layout import init_pixels

pixels = init_pixels(brightness=0.2)

pixels[0] = (255, 0, 0)  # LED 0 = Kräftiges Rot (R, G, B)
pixels.show()            # Farben an die LEDs senden!

while True:
    time.sleep(1)        # Programm wach halten</pre>
        <div class="lesson-meta">
          <div><strong>Zeile für Zeile:</strong>
            <ul>
              <li><code>pixels[0] = (255, 0, 0)</code> — Computer zählen ab <strong>0</strong>! LED <code>0</code> sitzt ganz unten rechts am Zweig.</li>
              <li><code>pixels.show()</code> — Wie hinter dem Vorhang malen und dann den Vorhang öffnen. Ohne <code>show()</code> bleibt alles dunkel!</li>
              <li><code>while True:</code> — Hält das Programm am Laufen, damit die LED an bleibt.</li>
            </ul>
          </div>
          <div><strong>Mini-Aufgaben:</strong>
            <br/>1. Ändere <code>0</code> auf <code>55</code> – damit leuchtet die <strong>oberste Sternspitze</strong>!
            <br/>2. Ändere <code>(255, 0, 0)</code> zu <code>(0, 255, 0)</code> für Grün.
          </div>
        </div>
        <div class="stuck-fix"><strong>Klappt nicht?</strong> Alles bleibt dunkel? Prüfe, ob <code>pixels.show()</code> dasteht und ob <code>/lib/neopixel.mpy</code> + <code>/lib/tannenbaum_layout.py</code> auf dem Baum liegen.</div>
      </div>
      {f}
    </div>
    """)

    # ---- SEITE 11: KURS 1 — HELLO WORLD (SCHRITT 3 & 4) ----
    h, f = page_chrome(11, total_pages, "Kurs 1 · Schleifen & Taster", is_pro, "CIRCUITPYTHON")
    pages.append(f"""
    <div class="page">
      {h}
      <h2>Kurs 1: „Hello World“ mit CircuitPython (Teil 2)</h2>
      <p class="lead">Jetzt bringen wir Bewegung ins Spiel: Zuerst wandert das Licht mit einer Schleife automatisch, danach steuerst <strong>du</strong> es mit den Tastern <code>D5</code> und <code>D6</code>!</p>

      <div class="lesson-box">
        <div class="lesson-hdr"><span class="step-pill">SCHRITT 3</span> <strong>Wanderndes Licht — Schleifen &amp; Animation (<code>code.1-one-LED-auto.py</code>)</strong></div>
        <pre class="code-blk">import time
from tannenbaum_layout import NUM_PIXELS, init_pixels

pixels = init_pixels(brightness=0.2)

while True:
    for i in range(NUM_PIXELS):   # Zähle i von 0 bis 59
        pixels.fill((0, 0, 0))    # Zuerst alle LEDs ausschalten
        pixels[i] = (255, 0, 0)   # LED i rot einschalten
        pixels.show()
        time.sleep(0.05)          # 50 Millisekunden warten</pre>
        <div class="lesson-meta">
          <div><strong>Was passiert?</strong> Ein roter Punkt klettert vom untersten Zweig bis hoch in den Stern – und startet immer wieder neu!</div>
          <div><strong>Wichtig:</strong> Die Einrückung (4 Leerzeichen) zeigt Python, welche Befehle zur <code>for</code>-Schleife gehören.</div>
        </div>
      </div>

      <div class="lesson-box" style="margin-top:4mm;">
        <div class="lesson-hdr"><span class="step-pill">SCHRITT 4</span> <strong>Interaktiv — Mit Tastern D5 &amp; D6 steuern (<code>code.2-one-LED-taster.py</code>)</strong></div>
        <pre class="code-blk">import time
from tannenbaum_layout import NUM_PIXELS, init_pixels, init_buttons

pixels = init_pixels(brightness=0.2)
btn_d5, btn_d6 = init_buttons()
pos = 0

while True:
    if btn_d5.pressed():                  # Wurde Taster D5 gedrückt?
        pos = (pos + 1) % NUM_PIXELS      # Einen Schritt vor (59 -> 0)
    if btn_d6.pressed():                  # Wurde Taster D6 gedrückt?
        pos = (pos - 1) % NUM_PIXELS      # Einen Schritt zurück
    pixels.fill((0, 0, 0))
    pixels[pos] = (255, 180, 0)           # Warmes Goldgelb
    pixels.show()
    time.sleep(0.02)</pre>
        <div class="lesson-meta">
          <div><strong>So arbeiten die Taster:</strong> <code>D5</code> &amp; <code>D6</code> verbinden beim Drücken gegen Masse (<code>GND</code>, „Aktiv-Low“). <code>btn_d5.pressed()</code> entprellt automatisch!</div>
          <div><strong>Aufgabe:</strong> Ändere <code>(255, 180, 0)</code> auf deine Lieblingsfarbe oder springe bei <code>D5</code> um <code>+5</code>!</div>
        </div>
      </div>
      {f}
    </div>
    """)

    # ---- SEITE 12: KURS 2 — FARBKONZEPTE & EINE PALETTE ----
    h, f = page_chrome(12, total_pages, "Kurs 2 · Farben & Palette", is_pro, "CIRCUITPYTHON")
    retro_swatches = "".join(
        f'<div class="pal-cell"><div class="pal-chip" style="background:{rgb_hex(c)};"></div><span>{i}</span></div>'
        for i, c in enumerate(tp.PAL_RETRO_C9)
    )
    pages.append(f"""
    <div class="page">
      {h}
      <h2>Kurs 2: Farbkonzepte &amp; deine erste Farbpalette</h2>
      <p class="lead">In jeder LED stecken <strong>3 winzige Taschenlampen</strong>: <strong>R</strong>ot, <strong>G</strong>rün und <strong>B</strong>lau. Mischst du ihre Helligkeit von <code>0</code> (aus) bis <code>255</code> (voll an), entstehen über 16 Millionen Farben!</p>

      <div class="color-grid">
        <div class="c-swatch"><div class="c-box" style="background:#FF0000;"></div><strong>Rot</strong><code>(255, 0, 0)</code></div>
        <div class="c-swatch"><div class="c-box" style="background:#00FF00;"></div><strong>Grün</strong><code>(0, 255, 0)</code></div>
        <div class="c-swatch"><div class="c-box" style="background:#0000FF;"></div><strong>Blau</strong><code>(0, 0, 255)</code></div>
        <div class="c-swatch"><div class="c-box" style="background:#FFFF00;"></div><strong>Gelb</strong><code>(255, 255, 0)</code></div>
        <div class="c-swatch"><div class="c-box" style="background:#00FFFF;"></div><strong>Cyan</strong><code>(0, 255, 255)</code></div>
        <div class="c-swatch"><div class="c-box" style="background:#FF00FF;"></div><strong>Magenta</strong><code>(255, 0, 255)</code></div>
        <div class="c-swatch"><div class="c-box" style="background:#FFFFFF;border:1px solid #CBD5E1;"></div><strong>Weiß</strong><code>(255, 255, 255)</code></div>
        <div class="c-swatch"><div class="c-box" style="background:#000000;"></div><strong>Schwarz (Aus)</strong><code>(0, 0, 0)</code></div>
      </div>

      <div class="callout callout-info" style="margin-top:3mm;">
        <strong>Augenschutz &amp; natürliche Farben:</strong> Verwende in <code>init_pixels()</code> immer <code>brightness=0.2</code> bis <code>0.35</code>. Das schont die Augen, spart USB-Strom und aktiviert automatisch <strong>CIE L* Gamma + Weißabgleich</strong> für weiche Übergänge!
      </div>

      <h3 style="margin-top:4mm;">Was ist eine Farbpalette? Beispiel: <code>PAL_RETRO_C9</code></h3>
      <p>Statt jede RGB-Zahl einzeln einzutippen, ist eine <strong>Palette</strong> ein Malkasten mit <strong>16 aufeinander abgestimmten Farben</strong>. Hier siehst du <code>PAL_RETRO_C9</code> (klassische Retro-Christbaumkerzen):</p>
      <div class="pal-strip">{retro_swatches}</div>

      <div class="lesson-box" style="margin-top:3mm;">
        <div class="lesson-hdr"><span class="step-pill">TESTE ES</span> <strong>Weicher Farbverlauf über alle 60 LEDs mit 1 Palette</strong></div>
        <pre class="code-blk">from tannenbaum_layout import init_pixels, NUM_PIXELS
from tannenbaum_palettes import PAL_RETRO_C9, color_from_palette

pixels = init_pixels(brightness=0.25)

for i in range(NUM_PIXELS):
    # LED 0..59 auf Paletten-Index 0..255 abbilden (mit weichem Übergang!)
    pixels[i] = color_from_palette(PAL_RETRO_C9, i * 255 // 59)
pixels.show()</pre>
        <div class="lesson-meta">
          <div><strong>Tausche aus:</strong> Ersetze <code>PAL_RETRO_C9</code> durch <code>PAL_HOLLY</code>, <code>PAL_ICE</code> oder <code>PAL_RAINBOW</code>!</div>
          <div><strong>Noch mehr Farben:</strong> Scanne den QR-Code für alle <strong>27 benannten Farben</strong> &amp; <strong>10 Paletten</strong>.</div>
        </div>
      </div>

      <div style="margin-top:3mm;">
        {qr_card("Farben- & Paletten-Spickzettel (A4-PDF)", "Alle 27 benannten RGB-Farben, HSV-Regenbogen & 10 TwinkleFOX-Paletten", URLS["cs_colors"], "cheatsheet_colors_a4.pdf", "PDF", 18)}
      </div>
      {f}
    </div>
    """)

    # ---- SEITE 13: KURS 3 — BIBLIOTHEKEN NUTZEN (TEIL 1: LAYOUT) ----
    h, f = page_chrome(13, total_pages, "Kurs 3 · Bibliotheken", is_pro, "LIB/-WERKZEUGKASTEN")
    pages.append(f"""
    <div class="page">
      {h}
      <h2>Kurs 3: Die Baum-Bibliotheken nutzen (<code>/lib/</code>)</h2>
      <p class="lead">Im Ordner <code>/lib/</code> liegen drei Hilfsdateien. Du musst das Rad nicht neu erfinden – hole dir ihre Superkräfte einfach mit <code>import</code>!</p>

      <div class="grid-3">
        <div class="card">
          <h4>1. <code>neopixel.mpy</code></h4>
          <p>Der LED-Treiber im Hintergrund. Wird von <code>init_pixels()</code> automatisch geladen.</p>
        </div>
        <div class="card">
          <h4>2. <code>tannenbaum_layout.py</code></h4>
          <p>Kennt jede LED-Position: <strong>Segmente</strong>, <strong>Stern</strong>, <strong>X/Y-mm</strong>, <strong>Polarwinkel</strong> &amp; <strong>Taster</strong>.</p>
        </div>
        <div class="card">
          <h4>3. <code>tannenbaum_palettes.py</code></h4>
          <p>27 Farbnamen, 10 Paletten, <code>color_from_palette()</code> &amp; <code>render_twinkle_tree()</code>.</p>
        </div>
      </div>

      <h3 style="margin-top:4mm;">Superkraft A: Virtuelle Segmente (Zonen in 1 Zeile einfärben!)</h3>
      <p>Im Stern (<code>LED 50–59</code>) wechseln sich innere und äußere Spitzen ab. <strong>Virtuelle Segmente</strong> trennen den Baum sauber in 6 logische Bereiche:</p>
      <pre class="code-blk">from tannenbaum_layout import (
    init_pixels, set_pixels, fill_vseg,
    VSEG_BOUGH_LOW, VSEG_BOUGH_MID, VSEG_BOUGH_HIGH,
    VSEG_STEM, VSEG_STAR_INNER, VSEG_STAR_OUTER,
)

pixels = init_pixels(brightness=0.25)
set_pixels(pixels)

fill_vseg(VSEG_BOUGH_LOW,  (0, 120, 20))    # Dunkelgrüner unterer Zweig
fill_vseg(VSEG_BOUGH_MID,  (0, 170, 30))    # Mittelgrüner mittlerer Zweig
fill_vseg(VSEG_BOUGH_HIGH, (0, 220, 40))    # Hellgrüner oberer Zweig
fill_vseg(VSEG_STEM,       (120, 60, 10))   # Brauner Stamm
fill_vseg(VSEG_STAR_INNER, (255, 180, 0))   # Goldener innerer Stern
fill_vseg(VSEG_STAR_OUTER, (255, 255, 200)) # Strahlend weiße Sternspitzen
pixels.show()</pre>

      <h3 style="margin-top:3mm;">Superkraft B: 2D-Höhenverlauf (<code>NORM_COORDS</code>)</h3>
      <pre class="code-blk">from tannenbaum_layout import init_pixels, NUM_PIXELS, NORM_COORDS

pixels = init_pixels(brightness=0.25)
for i in range(NUM_PIXELS):
    nx, ny = NORM_COORDS[i]                 # ny = 0.0 (unten) bis 1.0 (Sternspitze)
    pixels[i] = (int(255 * ny), 80, int(255 * (1 - ny)))
pixels.show()</pre>
      {f}
    </div>
    """)

    # ---- SEITE 14: KURS 3 — TWINKLE & BEISPIEL-LEITER ----
    h, f = page_chrome(14, total_pages, "Kurs 3 · Twinkle & Beispiele", is_pro, "LIB/-WERKZEUGKASTEN")
    pages.append(f"""
    <div class="page">
      {h}
      <h2>Kurs 3: Sofort-TwinkleFOX &amp; Beispiel-Leiter</h2>
      <p class="lead">Du willst ein professionelles Funkeln in nur 6 Zeilen Python? Importiere <code>render_twinkle_tree</code> aus <code>tannenbaum_palettes</code>!</p>

      <div class="lesson-box">
        <div class="lesson-hdr"><span class="step-pill">MAGIE</span> <strong>Ganzer Baum im TwinkleFOX-Look mit Gold-Stern</strong></div>
        <pre class="code-blk">import time
from tannenbaum_layout import init_pixels
from tannenbaum_palettes import render_twinkle_tree, PAL_HOLLY, PAL_FAIRY_LIGHT

pixels = init_pixels(brightness=0.3)

while True:
    ms = int(time.monotonic() * 1000)
    render_twinkle_tree(pixels, ms, PAL_HOLLY, star_palette=PAL_FAIRY_LIGHT, speed=4, density=5)
    pixels.show()
    time.sleep(0.015)</pre>
        <div class="lesson-meta">
          <div><strong>Parameter:</strong> <code>speed</code> = <code>0</code> (ruhig) bis <code>8</code> (schnell) · <code>density</code> = <code>0</code> (wenige) bis <code>8</code> (alle LEDs).</div>
          <div><strong>Auch in <code>tannenbaum_layout</code>:</strong> <code>hsv_to_rgb_gamma(h, s, v)</code> für Regenbögen, <code>build_distance_lut(CENTER_STAR)</code> für Wellen!</div>
        </div>
      </div>

      <h3 style="margin-top:4mm;">Deine Selbstlern-Leiter (<code>code.0</code> bis <code>code.99</code>)</h3>
      <table class="mini-tbl">
        <tr><th>Skript</th><th>Was du lernst</th><th>Im Simulator</th></tr>
        <tr><td><code>code.0-one-LED.py</code></td><td>1 LED mit <code>init_pixels()</code> einschalten</td><td>In Editor kopieren</td></tr>
        <tr><td><code>code.1-one-LED-auto.py</code></td><td>Zeitgeber &amp; automatisch wandernder Punkt</td><td><code>#default</code></td></tr>
        <tr><td><code>code.2-one-LED-taster.py</code></td><td>Taster <code>D5</code> &amp; <code>D6</code> abfragen</td><td>In Editor kopieren</td></tr>
        <tr><td><code>code.4-sechs-LED.py</code></td><td>Grund- &amp; Mischfarben anzeigen</td><td><code>#ex1</code></td></tr>
        <tr><td><code>code.5-lauflicht.py</code></td><td>Lauflicht mit verblassendem Schweif</td><td><code>#ex2</code></td></tr>
        <tr><td><code>code.6-segmente.py</code></td><td>6 virtuelle Segmente &amp; Stern</td><td><code>#ex3</code></td></tr>
        <tr><td><code>code.7-koordinaten.py</code></td><td>Radiale Wellenexplosionen (<code>DIST_LUT</code>)</td><td><code>#ex4</code></td></tr>
        <tr><td><code>code.8-maximal.py</code></td><td>2D-Plasma, Polar-Wirbel &amp; Gravitation</td><td><code>#ex5</code></td></tr>
        <tr><td><code>code.99-unified.py</code></td><td>Alle 13 Modi + NVM-Speicher + Gesten</td><td><code>#unified</code></td></tr>
      </table>

      <div class="grid-2" style="margin-top:3mm;">
        {qr_card("Alle Beispiele auf GitHub", "code.0 bis code.99 online ansehen", URLS["examples"], "github.com/.../circuitpython", "CODE", 18)}
        {qr_card("Python- & Libs-Spickzettel", "2-seitiges A4-Nachschlagewerk", URLS["cs_code"], "cheatsheet_a4.pdf", "PDF", 18)}
      </div>
      {f}
    </div>
    """)

    # ---- SEITE 15: FEHLERSUCHE & SELBSTHILFE ----
    h, f = page_chrome(15, total_pages, "Fehlersuche & FAQ", is_pro, "SELBSTHILFE")
    if is_pro:
        drive_row = """
          <tr>
            <td><strong>Kein <code>CIRCUITPY</code>-Laufwerk beim Anstecken</strong></td>
            <td>Völlig normal! Der ESP32-C6 hat keinen USB-Stick-Modus</td>
            <td>Nutze <strong>Thonny IDE</strong> (Seite 8) oder <code>code.circuitpython.org</code> per <strong>Web Serial</strong> (Seite 7).</td>
          </tr>
        """
        restore_qr = qr_card("Pro (ESP32-C6) Wiederherstellung", "WebSerial ESPTool & Werks-.99.-ZIP", URLS["howto_pro"], "HOWTO_ESP32-C6.md", "SETUP", 19)
    else:
        drive_row = """
          <tr>
            <td><strong><code>CIRCUITPY</code>-Laufwerk erscheint nicht</strong></td>
            <td>Board im Bootloader (<code>RPI-RP2</code>) oder Ladekabel</td>
            <td>Prüfe das USB-C-Datenkabel oder installiere CircuitPython über den Setup-Guide (unten).</td>
          </tr>
        """
        restore_qr = qr_card("Setup & Wiederherstellung", "UF2-Bootloader & Werks-.99.-ZIP", URLS["howto_std"], "HOWTO_RP2040.md", "SETUP", 19)

    pages.append(f"""
    <div class="page">
      {h}
      <h2>Fehlersuche &amp; Selbsthilfe-Checkliste</h2>
      <p class="lead">Klappt etwas noch nicht wie gewünscht? In dieser Tabelle findest du für 99 % aller Fälle in weniger als einer Minute die Lösung!</p>

      <table class="data-tbl">
        <thead><tr><th>Problem</th><th>Häufigste Ursache</th><th>Schnelle Lösung</th></tr></thead>
        <tbody>
          <tr>
            <td><strong>Gar nichts leuchtet</strong></td>
            <td>USB-Stecker steckt nicht richtig oder Port liefert keinen Strom</td>
            <td>USB-C fest <strong>von oben</strong> in das XIAO-Modul auf der Rückseite stecken. Anderen USB-Port oder Powerbank testen.</td>
          </tr>
          <tr>
            <td><strong>Baum leuchtet, aber PC erkennt ihn nicht</strong></td>
            <td>Du nutzt ein reines <em>Ladekabel</em> (ohne Datenleitungen)</td>
            <td>Wechsle auf ein <strong>USB-C-Datenkabel</strong> (wie zum Übertragen von Handy-Fotos).</td>
          </tr>
          {drive_row}
          <tr>
            <td><strong><code>ImportError: no module named 'neopixel'</code></strong></td>
            <td>Eine Bibliotheksdatei fehlt im Ordner <code>/lib/</code></td>
            <td>Kopiere <code>neopixel.mpy</code>, <code>tannenbaum_layout.py</code> und <code>tannenbaum_palettes.py</code> in <code>/lib/</code>.</td>
          </tr>
          <tr>
            <td><strong>LEDs bleiben nach meinem Code dunkel</strong></td>
            <td><code>pixels.show()</code> vergessen oder kein <code>while True:</code> am Ende</td>
            <td>Nach dem Farben-Setzen <code>pixels.show()</code> aufrufen und mit <code>while True: time.sleep(1)</code> beenden.</td>
          </tr>
          <tr>
            <td><strong>SyntaxError / IndentationError</strong></td>
            <td>Doppelpunkt <code>:</code>, Anführungszeichen <code>"</code> oder Einrückung fehlt</td>
            <td>Lies die Zeilennummer in der Seriellen Konsole ({ide_name}) und prüfe 4-Leerzeichen-Einrückung.</td>
          </tr>
          <tr>
            <td><strong>Ich will die originale <code>.99.</code>-Show zurück!</strong></td>
            <td><code>code.py</code> wurde überschrieben oder MakeCode geflasht</td>
            <td>Backup <code>code.99.py</code> wieder in <code>code.py</code> umbenennen oder über den Setup-Guide (unten) neu flashen.</td>
          </tr>
        </tbody>
      </table>

      <div class="callout callout-green" style="margin-top:4mm;">
        <strong>Goldene Entwickler-Regel:</strong> Wenn dein Baum sich komisch verhält, öffne die <strong>Serielle Konsole</strong> (in {ide_name} oder <code>code.circuitpython.org</code>) und drücke <strong>Strg+D</strong>. CircuitPython verrät dir sofort die exakte Fehlerzeile!
      </div>

      <div class="grid-2" style="margin-top:4mm;">
        {restore_qr}
        {qr_card("Live-Simulator (.99.-Modus)", "Gegenprobe: So verhält sich das Original", URLS["sim_unified"], "simulator.html#unified", "LIVE-SIM", 19)}
      </div>
      {f}
    </div>
    """)

    # ---- SEITE 16: GESAMT-QR-VERZEICHNIS ----
    h, f = page_chrome(16, total_pages, "Alle Tools & Codes · QR-Verzeichnis", is_pro, "QR-POSTER")
    qr_grid_html = "".join(
        qr_card(title, sub, url, url.replace("https://", ""), badge, 18.0)
        for title, sub, url, badge in get_qr_directory(is_pro)
    )
    pages.append(f"""
    <div class="page">
      {h}
      <h2>Alle Tools &amp; Codes online — QR-Verzeichnis</h2>
      <p class="lead">Einfach mit der Smartphone-/Tablet-Kamera scannen oder direkt im PDF anklicken, um jedes Tool, jeden Simulator, deine IDE und alle Codes zu öffnen.</p>
      <div class="qr-master-grid">
        {qr_grid_html}
      </div>
      {f}
    </div>
    """)

    # -----------------------------------------------------------------------
    # CSS + Dokument-Zusammenbau
    # -----------------------------------------------------------------------
    return f"""<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="UTF-8"/>
<title>{esc(doc_title)}</title>
<style>
  @page {{
    size: A4 portrait;
    margin: 0;
  }}
  * {{
    box-sizing: border-box;
  }}
  body {{
    margin: 0;
    padding: 0;
    font-family: "DejaVu Sans", Arial, sans-serif;
    font-size: 9.1pt;
    line-height: 1.40;
    color: #1E293B;
    background: #FFFFFF;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }}
  code, pre {{
    font-family: "DejaVu Sans Mono", monospace;
  }}
  code {{
    background: #F1F5F9;
    color: #0F172A;
    padding: 0.4mm 1.2mm;
    border-radius: 1mm;
    font-size: 8.1pt;
  }}
  a {{
    color: #1B4332;
    text-decoration: none;
  }}
  a.ext-link {{
    color: #166534;
    text-decoration: underline;
    text-decoration-color: #2EA043;
    font-weight: 600;
  }}

  .page {{
    width: 210mm;
    height: 297mm;
    padding: 16mm 14mm 14mm 14mm;
    position: relative;
    overflow: hidden;
    page-break-after: always;
    break-after: page;
  }}
  .page:last-child {{
    page-break-after: auto;
    break-after: auto;
  }}

  /* Kopf- & Fußzeile */
  .page-hdr {{
    position: absolute;
    top: 6mm;
    left: 14mm;
    right: 14mm;
    height: 7mm;
    border-bottom: 0.4mm solid #CBD5E1;
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 7.8pt;
    color: #475569;
  }}
  .hdr-badge {{
    background: #1B4332;
    color: #F3D28A;
    font-weight: 700;
    padding: 0.5mm 2mm;
    border-radius: 1mm;
    font-size: 7pt;
    margin-right: 2mm;
  }}
  .hdr-sec {{
    font-weight: 700;
    color: #1B4332;
  }}
  .page-ftr {{
    position: absolute;
    bottom: 6mm;
    left: 14mm;
    right: 14mm;
    height: 6mm;
    border-top: 0.3mm solid #E2E8F0;
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 7.3pt;
    color: #64748B;
  }}
  .ftr-pg {{
    font-weight: 700;
    color: #1B4332;
  }}

  /* Typografie */
  h2 {{
    margin: 0 0 2mm 0;
    font-size: 14.2pt;
    color: #1B4332;
    border-left: 1.5mm solid #D4A853;
    padding-left: 3mm;
  }}
  h3 {{
    margin: 2.5mm 0 1.5mm 0;
    font-size: 10.3pt;
    color: #0F172A;
  }}
  h4 {{
    margin: 0 0 1.5mm 0;
    font-size: 9.6pt;
    color: #1B4332;
  }}
  p {{
    margin: 0 0 2mm 0;
  }}
  .lead {{
    font-size: 9.4pt;
    color: #334155;
    margin-bottom: 3.5mm;
  }}
  .muted {{
    font-size: 8.2pt;
    color: #64748B;
  }}
  .url-mono {{
    font-size: 7.8pt;
    word-break: break-all;
  }}

  /* Titelseite */
  .cover-page {{
    padding: 0;
    background: linear-gradient(180deg, #FFFFFF 0%, #F8FAFC 100%);
  }}
  .cover-top-band {{
    background: #1B4332;
    color: #FFFFFF;
    padding: 12mm 15mm 10mm 15mm;
    border-bottom: 2mm solid #D4A853;
  }}
  .cover-head-row {{
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 4mm;
  }}
  .cover-head-left {{
    flex: 1;
    min-width: 0;
  }}
  .proto-badges {{
    flex-shrink: 0;
    display: flex;
    gap: 1.5mm;
    align-items: center;
  }}
  .proto-badge {{
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    min-width: 10.4mm;
    padding: 1.2mm 1.2mm 1mm 1.2mm;
    border-radius: 1.6mm;
    background: rgba(255, 255, 255, 0.10);
    border: 0.3mm solid rgba(243, 210, 138, 0.48);
    color: #FFFFFF;
  }}
  .proto-badge svg {{
    width: 5mm;
    height: 5mm;
    display: block;
    color: #F3D28A;
  }}
  .proto-badge span {{
    font-size: 5.8pt;
    font-weight: 700;
    letter-spacing: 0.15pt;
    margin-top: 0.6mm;
    line-height: 1;
    color: #F8FAFC;
  }}
  .cover-kicker {{
    color: #F3D28A;
    font-size: 8pt;
    font-weight: 700;
    letter-spacing: 0.35pt;
    margin-bottom: 2mm;
  }}
  .cover-top-band h1 {{
    margin: 0 0 3mm 0;
    font-size: 22.5pt;
    line-height: 1.15;
    color: #FFFFFF;
  }}
  .cover-sub {{
    margin: 0;
    font-size: 10.3pt;
    color: #E2E8F0;
    max-width: 168mm;
  }}
  .cover-sub code {{
    background: rgba(255,255,255,0.16);
    color: #F3D28A;
  }}
  .cover-hero {{
    padding: 6mm 14mm 3mm 14mm;
  }}
  .cover-renders {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 5mm;
  }}
  .render-card {{
    border: 0.4mm solid #CBD5E1;
    border-radius: 3mm;
    background: #FFFFFF;
    padding: 3mm;
    text-align: center;
  }}
  .render-card img {{
    max-width: 100%;
    height: 76mm;
    object-fit: contain;
  }}
  .render-cap {{
    font-size: 8pt;
    font-weight: 700;
    color: #475569;
    margin-top: 1.5mm;
  }}
  .cover-tracks {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 5mm;
    padding: 3mm 14mm;
  }}
  .track-box {{
    border-radius: 3mm;
    padding: 4mm;
    border: 0.4mm solid #CBD5E1;
    background: #FFFFFF;
  }}
  .track-user {{ border-top: 1.5mm solid #D4A853; }}
  .track-code {{ border-top: 1.5mm solid #2EA043; }}
  .track-num {{
    font-size: 7.5pt;
    font-weight: 700;
    color: #1B4332;
    margin-bottom: 1mm;
  }}
  .cover-bottom {{
    position: absolute;
    bottom: 9mm;
    left: 14mm;
    right: 14mm;
  }}
  .model-pills-single {{
    margin-bottom: 3.5mm;
  }}
  .pill {{
    padding: 2.4mm 3.5mm;
    border-radius: 2mm;
    font-size: 8.3pt;
    text-align: center;
  }}
  .pill-std {{ background: #EFF6FF; border: 0.3mm solid #93C5FD; color: #1E3A8A; }}
  .pill-pro {{ background: #F0FDF4; border: 0.3mm solid #86EFAC; color: #14532D; }}
  .cover-qr-row {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 4mm;
  }}

  /* Raster & Karten */
  .grid-2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 4.5mm; }}
  .grid-3 {{ display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 3.5mm; }}
  .card {{
    border: 0.35mm solid #CBD5E1;
    border-radius: 2.5mm;
    padding: 3.5mm;
    background: #FFFFFF;
  }}
  .card-std {{ border-top: 1.3mm solid #2563EB; }}
  .card-pro {{ border-top: 1.3mm solid #16A34A; }}
  .card-accent-gold {{ border-top: 1.3mm solid #D4A853; }}
  .card-accent-green {{ border-top: 1.3mm solid #2EA043; }}
  .card-accent-blue {{ border-top: 1.3mm solid #2563EB; }}
  .center-img {{ text-align: center; margin: 1.5mm 0 2mm 0; }}
  .step-num {{ font-size: 7.5pt; font-weight: 700; color: #D4A853; margin-bottom: 1mm; }}

  .badge-std, .badge-pro, .badge-green, .badge-gold {{
    display: inline-block;
    font-size: 7pt;
    font-weight: 700;
    padding: 0.4mm 1.8mm;
    border-radius: 1mm;
  }}
  .badge-std {{ background: #DBEAFE; color: #1E40AF; }}
  .badge-pro {{ background: #DCFCE7; color: #166534; }}
  .badge-green {{ background: #DCFCE7; color: #166534; }}
  .badge-gold {{ background: #FEF3C7; color: #92400E; }}

  /* Listen & Tabellen */
  .compact-list, .step-list {{
    margin: 1mm 0 0 0;
    padding-left: 4.5mm;
  }}
  .compact-list li, .step-list li {{
    margin-bottom: 1.4mm;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 8.2pt;
  }}
  .data-tbl th, .mini-tbl th, .pal-tbl th {{
    background: #1B4332;
    color: #FFFFFF;
    text-align: left;
    padding: 1.6mm 2.2mm;
    font-size: 7.9pt;
  }}
  .data-tbl td, .mini-tbl td, .pal-tbl td {{
    border-bottom: 0.25mm solid #E2E8F0;
    padding: 1.45mm 2.2mm;
    vertical-align: top;
  }}
  .data-tbl tr:nth-child(even) td {{ background: #F8FAFC; }}
  .mini-tbl td, .mini-tbl th {{ padding: 1.2mm 1.8mm; font-size: 7.8pt; }}
  .pal-tbl td, .pal-tbl th {{ padding: 1.2mm 1.8mm; font-size: 7.9pt; }}

  /* Hinweisboxen */
  .callout {{
    border-radius: 2mm;
    padding: 2.8mm 3.5mm;
    font-size: 8.4pt;
  }}
  .callout-info {{ background: #EFF6FF; border-left: 1.2mm solid #2563EB; }}
  .callout-warn {{ background: #FFFBEB; border-left: 1.2mm solid #D97706; }}
  .callout-green {{ background: #F0FDF4; border-left: 1.2mm solid #16A34A; }}
  .callout-gold {{ background: #FEFCE8; border-left: 1.2mm solid #D4A853; }}

  .safety-strip {{
    position: absolute;
    bottom: 14mm;
    left: 14mm;
    right: 14mm;
    background: #F1F5F9;
    border-radius: 1.5mm;
    padding: 1.8mm 3mm;
    font-size: 7.7pt;
    text-align: center;
    color: #475569;
  }}

  /* Tempo & Paletten */
  .speed-bar {{
    display: grid;
    grid-template-columns: repeat(9, 1fr);
    gap: 2mm;
    margin-top: 2mm;
  }}
  .speed-chip {{
    border: 0.3mm solid #CBD5E1;
    border-radius: 1.5mm;
    text-align: center;
    padding: 1.5mm 1mm;
    background: #F8FAFC;
  }}
  .speed-chip span {{ display: block; font-size: 7pt; color: #64748B; }}
  .speed-chip strong {{ font-size: 9pt; color: #0F172A; }}
  .speed-def {{ background: #DCFCE7; border-color: #16A34A; }}

  .sw-row {{ display: flex; gap: 0.7mm; }}
  .sw {{
    display: inline-block;
    width: 5.5mm;
    height: 4.2mm;
    border-radius: 0.6mm;
    border: 0.2mm solid rgba(0,0,0,0.2);
  }}

  .pal-strip {{
    display: grid;
    grid-template-columns: repeat(16, 1fr);
    gap: 1.2mm;
    margin: 2mm 0;
  }}
  .pal-cell {{ text-align: center; font-size: 7pt; color: #475569; }}
  .pal-chip {{
    height: 8mm;
    border-radius: 1mm;
    border: 0.25mm solid rgba(0,0,0,0.25);
    margin-bottom: 0.5mm;
  }}

  .color-grid {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 2.5mm;
  }}
  .c-swatch {{
    border: 0.3mm solid #CBD5E1;
    border-radius: 1.8mm;
    padding: 2mm;
    text-align: center;
  }}
  .c-box {{
    height: 8mm;
    border-radius: 1mm;
    margin-bottom: 1mm;
  }}
  .c-swatch strong {{ display: block; font-size: 8.2pt; }}

  /* Code & Lektionen */
  .lesson-box {{
    border: 0.4mm solid #CBD5E1;
    border-radius: 2.5mm;
    padding: 3mm 3.5mm;
    background: #FFFFFF;
  }}
  .lesson-hdr {{
    margin-bottom: 2mm;
    font-size: 9.4pt;
  }}
  .step-pill {{
    background: #1B4332;
    color: #F3D28A;
    font-size: 7.2pt;
    font-weight: 700;
    padding: 0.5mm 2mm;
    border-radius: 1mm;
    margin-right: 1.5mm;
  }}
  .code-blk {{
    background: #0D1117;
    color: #E6EDF3;
    padding: 2.5mm 3mm;
    border-radius: 1.8mm;
    font-size: 7.7pt;
    line-height: 1.38;
    margin: 0 0 2mm 0;
    white-space: pre-wrap;
  }}
  .lesson-meta {{
    display: grid;
    grid-template-columns: 1.2fr 1fr;
    gap: 3mm;
    font-size: 8pt;
  }}
  .lesson-meta ul {{ margin: 0.5mm 0 0 0; padding-left: 4mm; }}
  .stuck-fix {{
    margin-top: 2mm;
    background: #FEF2F2;
    border-left: 1mm solid #DC2626;
    padding: 1.5mm 2.5mm;
    font-size: 7.8pt;
    border-radius: 1mm;
  }}

  /* Simulator-Box */
  .sim-feature-box {{
    margin-top: 4mm;
    border: 0.5mm solid #1B4332;
    border-radius: 3mm;
    padding: 3.5mm 4mm;
    background: #F0FDF4;
    display: grid;
    grid-template-columns: 1.35fr 1fr;
    gap: 4mm;
    align-items: center;
  }}
  .sim-feature-box h3 {{ margin-top: 0; color: #1B4332; }}
  .sim-feature-box ul {{ margin: 1mm 0 2mm 0; padding-left: 4.5mm; font-size: 8.2pt; }}

  /* QR-Karten */
  .qr-card {{
    display: flex;
    align-items: center;
    gap: 2.8mm;
    border: 0.35mm solid #CBD5E1;
    border-radius: 2mm;
    padding: 2mm;
    background: #FFFFFF;
    color: #0F172A;
  }}
  .qr-box {{
    flex-shrink: 0;
    border: 0.25mm solid #E2E8F0;
    border-radius: 1mm;
    padding: 0.8mm;
    background: #FFFFFF;
  }}
  .qr-box svg {{
    width: 100%;
    height: 100%;
    display: block;
  }}
  .qr-meta {{ min-width: 0; }}
  .qr-title {{ font-size: 8pt; font-weight: 700; color: #1B4332; line-height: 1.2; }}
  .qr-badge {{
    background: #FEF3C7;
    color: #92400E;
    font-size: 6.3pt;
    padding: 0.2mm 1.2mm;
    border-radius: 0.8mm;
    vertical-align: middle;
  }}
  .qr-sub {{ font-size: 7.1pt; color: #475569; margin-top: 0.5mm; line-height: 1.25; }}
  .qr-url {{ font-family: "DejaVu Sans Mono", monospace; font-size: 6.3pt; color: #64748B; margin-top: 0.6mm; word-break: break-all; }}

  .qr-master-grid {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 3mm;
  }}
</style>
</head>
<body>
{"".join(pages)}
</body>
</html>
"""


def render_pdf(chrome: str, edition: str, out_pdf: Path) -> None:
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    html_text = build_html(edition)
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_html = Path(tmpdir) / f"handbook_{edition}.html"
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
        raise RuntimeError("google-chrome / chromium wird zum Erzeugen der Handbücher benötigt")

    render_pdf(chrome, "standard", OUT_STD_PDF)
    render_pdf(chrome, "pro", OUT_PRO_PDF)


if __name__ == "__main__":
    main()
