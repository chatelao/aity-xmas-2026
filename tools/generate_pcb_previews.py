#!/usr/bin/env python3
"""Generate 2-page vector SVG->PDF previews for KiCad PCBs under Hardware/*/."""

import argparse
import html
import math
import re
import shutil
from collections import Counter
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent


def find_top_level_blocks(text: str, tag: str) -> list[str]:
    blocks = []
    pat = re.compile(r"(?m)^\t\(" + re.escape(tag) + r"(?=[\s\)])")
    idx = 0
    while True:
        m = pat.search(text, idx)
        if not m:
            break
        start = m.start() + 1
        depth = 0
        i = start
        in_str = False
        while i < len(text):
            ch = text[i]
            if ch == '"' and (i == 0 or text[i - 1] != "\\"):
                in_str = not in_str
            elif not in_str:
                if ch == "(":
                    depth += 1
                elif ch == ")":
                    depth -= 1
                    if depth == 0:
                        end = i + 1
                        blocks.append(text[start:end])
                        idx = end
                        break
            i += 1
        else:
            break
    return blocks


def find_nested_blocks(text: str, tag: str) -> list[str]:
    blocks = []
    pat = re.compile(r"\(" + re.escape(tag) + r"(?=[\s\)])")
    idx = 0
    while True:
        m = pat.search(text, idx)
        if not m:
            break
        start = m.start()
        depth = 0
        i = start
        in_str = False
        while i < len(text):
            ch = text[i]
            if ch == '"' and (i == 0 or text[i - 1] != "\\"):
                in_str = not in_str
            elif not in_str:
                if ch == "(":
                    depth += 1
                elif ch == ")":
                    depth -= 1
                    if depth == 0:
                        end = i + 1
                        blocks.append(text[start:end])
                        idx = end
                        break
            i += 1
        else:
            break
    return blocks


def local_to_world(lx: float, ly: float, fx: float, fy: float, rot_deg: float) -> tuple[float, float]:
    rad = math.radians(rot_deg)
    c, s = math.cos(rad), math.sin(rad)
    wx = fx + lx * c + ly * s
    wy = fy - lx * s + ly * c
    return wx, wy


def parse_pcb(pcb_path: Path):
    txt = pcb_path.read_text(encoding="utf-8")

    edge_polys = []
    polys = {"F.Cu": [], "F.Mask": [], "F.SilkS": [], "B.SilkS": []}
    lines = {"F.SilkS": [], "B.SilkS": []}

    for blk in find_top_level_blocks(txt, "gr_poly"):
        ml = re.search(r'\(layer\s+"([^"]+)"\)', blk)
        if not ml:
            continue
        layer = ml.group(1)
        pts = [(float(x), float(y)) for x, y in re.findall(r"\(xy\s+([-\d.]+)\s+([-\d.]+)\)", blk)]
        if not pts:
            continue
        mw = re.search(r"\(width\s+([-\d.]+)\)", blk)
        w = max(float(mw.group(1)), 0.05) if mw else 0.1
        fill = "(fill solid)" in blk
        if layer == "Edge.Cuts":
            edge_polys.append(pts)
        elif layer in polys:
            polys[layer].append((pts, w, fill))

    for blk in find_top_level_blocks(txt, "gr_line"):
        ml = re.search(r'\(layer\s+"([^"]+)"\)', blk)
        if not ml:
            continue
        layer = ml.group(1)
        ms = re.search(r"\(start\s+([-\d.]+)\s+([-\d.]+)\)", blk)
        me = re.search(r"\(end\s+([-\d.]+)\s+([-\d.]+)\)", blk)
        mw = re.search(r"\(width\s+([-\d.]+)\)", blk)
        if ms and me and layer in lines:
            w = max(float(mw.group(1)), 0.1) if mw else 0.15
            lines[layer].append(((float(ms.group(1)), float(ms.group(2))), (float(me.group(1)), float(me.group(2))), w))

    texts = []
    for blk in find_top_level_blocks(txt, "gr_text"):
        mt = re.search(r'\(gr_text\s+"((?:[^"\\]|\\.)*)"', blk)
        ml = re.search(r'\(layer\s+"([^"]+)"\)', blk)
        ma = re.search(r"\(at\s+([-\d.]+)\s+([-\d.]+)(?:\s+([-\d.]+))?\)", blk)
        ms = re.search(r"\(size\s+([-\d.]+)\s+([-\d.]+)\)", blk)
        if mt and ml and ma:
            texts.append({
                "text": mt.group(1).replace("\\n", "\n"),
                "layer": ml.group(1),
                "x": float(ma.group(1)),
                "y": float(ma.group(2)),
                "rot": float(ma.group(3)) if ma.group(3) else 0.0,
                "size": float(ms.group(2)) if ms else 1.0,
            })

    segments = {"F.Cu": [], "B.Cu": []}
    for blk in find_top_level_blocks(txt, "segment"):
        ml = re.search(r'\(layer\s+"([^"]+)"\)', blk)
        ms = re.search(r"\(start\s+([-\d.]+)\s+([-\d.]+)\)", blk)
        me = re.search(r"\(end\s+([-\d.]+)\s+([-\d.]+)\)", blk)
        mw = re.search(r"\(width\s+([-\d.]+)\)", blk)
        if ml and ms and me and ml.group(1) in segments:
            segments[ml.group(1)].append((
                (float(ms.group(1)), float(ms.group(2))),
                (float(me.group(1)), float(me.group(2))),
                float(mw.group(1)) if mw else 0.2,
            ))

    vias = []
    for blk in find_top_level_blocks(txt, "via"):
        ma = re.search(r"\(at\s+([-\d.]+)\s+([-\d.]+)\)", blk)
        ms = re.search(r"\(size\s+([-\d.]+)\)", blk)
        md = re.search(r"\(drill\s+([-\d.]+)\)", blk)
        if ma:
            vias.append((float(ma.group(1)), float(ma.group(2)), float(ms.group(1)) if ms else 0.6, float(md.group(1)) if md else 0.3))

    footprints = []
    fp_counts = Counter()
    for blk in find_top_level_blocks(txt, "footprint"):
        mn = re.search(r'\(footprint\s+"([^"]+)"', blk)
        ml = re.search(r'\(layer\s+"([^"]+)"\)', blk)
        ma = re.search(r"\n\t\t\(at\s+([-\d.]+)\s+([-\d.]+)(?:\s+([-\d.]+))?\)", blk)
        mr = re.search(r'\(property\s+"Reference"\s+"([^"]+)"', blk)
        if not (mn and ml and ma):
            continue
        name = mn.group(1)
        layer = ml.group(1)
        fx, fy = float(ma.group(1)), float(ma.group(2))
        rot = float(ma.group(3)) if ma.group(3) else 0.0
        ref = mr.group(1) if mr else ""
        fp_counts[name] += 1

        fp_polys = []
        for pb in find_nested_blocks(blk, "fp_poly"):
            pml = re.search(r'\(layer\s+"([^"]+)"\)', pb)
            pts = [(float(x), float(y)) for x, y in re.findall(r"\(xy\s+([-\d.]+)\s+([-\d.]+)\)", pb)]
            if pml and pts:
                wpts = [local_to_world(x, y, fx, fy, rot) for x, y in pts]
                fp_polys.append((pml.group(1), wpts))

        pads = []
        for padb in find_nested_blocks(blk, "pad"):
            pma = re.search(r"\(at\s+([-\d.]+)\s+([-\d.]+)(?:\s+([-\d.]+))?\)", padb)
            pms = re.search(r"\(size\s+([-\d.]+)\s+([-\d.]+)\)", padb)
            pmd = re.search(r"\(drill\s+([-\d.]+)\)", padb)
            pml = re.search(r'\(layers\s+([^\)]+)\)', padb)
            if pma and pms:
                wx, wy = local_to_world(float(pma.group(1)), float(pma.group(2)), fx, fy, rot)
                pads.append({
                    "x": wx,
                    "y": wy,
                    "w": float(pms.group(1)),
                    "h": float(pms.group(2)),
                    "drill": float(pmd.group(1)) if pmd else 0.0,
                    "thru": "thru_hole" in padb,
                    "layers": pml.group(1) if pml else "",
                })

        footprints.append({
            "name": name,
            "ref": ref,
            "layer": layer,
            "x": fx,
            "y": fy,
            "rot": rot,
            "polys": fp_polys,
            "pads": pads,
        })

    all_edge = [pt for poly in edge_polys for pt in poly]
    xs = [p[0] for p in all_edge]
    ys = [p[1] for p in all_edge]
    bbox = (min(xs), min(ys), max(xs), max(ys))

    return {
        "bbox": bbox,
        "edge_polys": edge_polys,
        "polys": polys,
        "lines": lines,
        "texts": texts,
        "segments": segments,
        "vias": vias,
        "footprints": footprints,
        "fp_counts": fp_counts,
    }


def pts_str(pts, mirror_x=False, cx=0.0):
    if mirror_x:
        return " ".join(f"{(2 * cx - x):.2f},{y:.2f}" for x, y in pts)
    return " ".join(f"{x:.2f},{y:.2f}" for x, y in pts)


def render_svg(data: dict, side: str) -> str:
    minx, miny, maxx, maxy = data["bbox"]
    w = maxx - minx
    h = maxy - miny
    cx = (minx + maxx) / 2.0
    pad = max(w, h) * 0.06
    vb_x = minx - pad
    vb_y = miny - pad
    vb_w = w + 2 * pad
    vb_h = h + 2 * pad
    mirror = side == "back"

    el = []
    for poly in data["edge_polys"]:
        el.append(f'<polygon points="{pts_str(poly, mirror, cx)}" fill="#2b211a" stroke="#d4af37" stroke-width="{w*0.004:.3f}"/>')

    if side == "front":
        for p1, p2, tw in data["segments"]["F.Cu"]:
            el.append(f'<line x1="{p1[0]:.2f}" y1="{p1[1]:.2f}" x2="{p2[0]:.2f}" y2="{p2[1]:.2f}" stroke="#7b6844" stroke-width="{tw:.2f}" stroke-linecap="round"/>')

        for pts, sw, fill in data["polys"]["F.Cu"]:
            fcol = "#d8b458" if fill else "none"
            el.append(f'<polygon points="{pts_str(pts)}" fill="{fcol}" stroke="#d8b458" stroke-width="{sw:.2f}"/>')

        for pts, sw, fill in data["polys"]["F.SilkS"]:
            fcol = "#f5f5f5" if fill else "none"
            el.append(f'<polygon points="{pts_str(pts)}" fill="{fcol}" stroke="#f5f5f5" stroke-width="{sw:.2f}" stroke-linejoin="round"/>')
        for p1, p2, sw in data["lines"]["F.SilkS"]:
            el.append(f'<line x1="{p1[0]:.2f}" y1="{p1[1]:.2f}" x2="{p2[0]:.2f}" y2="{p2[1]:.2f}" stroke="#f5f5f5" stroke-width="{sw:.2f}" stroke-linecap="round"/>')

        for fp in data["footprints"]:
            if fp["layer"] != "F.Cu":
                continue
            for ply, wpts in fp["polys"]:
                if ply == "F.Cu":
                    el.append(f'<polygon points="{pts_str(wpts)}" fill="#d8b458"/>')
                elif ply == "F.SilkS":
                    el.append(f'<polygon points="{pts_str(wpts)}" fill="none" stroke="#f5f5f5" stroke-width="0.12"/>')
            if "LED_SK6812" in fp["name"] or "LED_WS2812B" in fp["name"]:
                if "3.7x3.5" in fp["name"]:
                    el.append(
                        f'<g transform="translate({fp["x"]:.2f},{fp["y"]:.2f}) rotate({-fp["rot"]:.1f})">'
                        f'<rect x="-1.85" y="-1.75" width="3.70" height="3.50" fill="#ffffff" stroke="#d8b458" stroke-width="0.30" rx="0.30"/>'
                        f'<circle cx="0" cy="0" r="1.15" fill="#ffe680" fill-opacity="0.85" stroke="#999" stroke-width="0.14"/>'
                        f'<polygon points="1.85,1.00 1.85,1.75 1.10,1.75" fill="#d8b458"/>'
                        f'</g>'
                    )
                else:
                    s = 3.5 if "3.5x3.5" in fp["name"] else 1.6
                    r_die = s * 0.27
                    el.append(
                        f'<g transform="translate({fp["x"]:.2f},{fp["y"]:.2f}) rotate({-fp["rot"]:.1f})">'
                        f'<rect x="{-s/2:.2f}" y="{-s/2:.2f}" width="{s:.2f}" height="{s:.2f}" fill="#ffffff" stroke="#d8b458" stroke-width="{s*0.1:.2f}" rx="{s*0.09:.2f}"/>'
                        f'<circle cx="0" cy="0" r="{r_die:.2f}" fill="#ffe680" stroke="#999" stroke-width="{s*0.05:.2f}"/>'
                        f'</g>'
                    )
            elif "C_0603" in fp["name"]:
                el.append(
                    f'<g transform="translate({fp["x"]:.2f},{fp["y"]:.2f}) rotate({-fp["rot"]:.1f})">'
                    f'<rect x="-0.85" y="-0.45" width="1.7" height="0.9" fill="#c68642" stroke="#d8b458" stroke-width="0.15" rx="0.1"/>'
                    f'</g>'
                )
            for p in fp["pads"]:
                if p["thru"]:
                    el.append(f'<circle cx="{p["x"]:.2f}" cy="{p["y"]:.2f}" r="{max(p["w"]/2, 0.3):.2f}" fill="#d8b458"/>')
                    el.append(f'<circle cx="{p["x"]:.2f}" cy="{p["y"]:.2f}" r="{max(p["drill"]/2, 0.2):.2f}" fill="#111"/>')

    else:
        for p1, p2, tw in data["segments"]["B.Cu"]:
            x1, x2 = 2 * cx - p1[0], 2 * cx - p2[0]
            el.append(f'<line x1="{x1:.2f}" y1="{p1[1]:.2f}" x2="{x2:.2f}" y2="{p2[1]:.2f}" stroke="#7b6844" stroke-width="{tw:.2f}" stroke-linecap="round"/>')

        for pts, sw, fill in data["polys"]["B.SilkS"]:
            fcol = "#f5f5f5" if fill else "none"
            el.append(f'<polygon points="{pts_str(pts, True, cx)}" fill="{fcol}" stroke="#f5f5f5" stroke-width="{sw:.2f}"/>')
        for p1, p2, sw in data["lines"]["B.SilkS"]:
            x1, x2 = 2 * cx - p1[0], 2 * cx - p2[0]
            el.append(f'<line x1="{x1:.2f}" y1="{p1[1]:.2f}" x2="{x2:.2f}" y2="{p2[1]:.2f}" stroke="#f5f5f5" stroke-width="{sw:.2f}"/>')

        for t in data["texts"]:
            if t["layer"] != "B.SilkS":
                continue
            tx_pos = 2 * cx - t["x"]
            lines_t = t["text"].split("\n")
            lh = t["size"] * 1.35
            start_y = t["y"] - (len(lines_t) - 1) * lh / 2.0
            for idx_l, lt in enumerate(lines_t):
                el.append(
                    f'<text x="{tx_pos:.2f}" y="{start_y + idx_l*lh:.2f}" fill="#f5f5f5" '
                    f'font-family="sans-serif" font-size="{t["size"]*1.15:.2f}" text-anchor="middle" dominant-baseline="central">'
                    f'{html.escape(lt)}</text>'
                )

        for fp in data["footprints"]:
            if fp["layer"] == "B.Cu":
                fx = 2 * cx - fp["x"]
                for p in fp["pads"]:
                    px = 2 * cx - p["x"]
                    el.append(f'<rect x="{px - p["w"]/2:.2f}" y="{p["y"] - p["h"]/2:.2f}" width="{p["w"]:.2f}" height="{p["h"]:.2f}" fill="#d8b458" rx="0.15"/>')
                if "MCU_Seeed" in fp["name"]:
                    el.append(f'<rect x="{fx-8.75:.2f}" y="{fp["y"]-10.5:.2f}" width="17.5" height="21.0" fill="none" stroke="#f5f5f5" stroke-width="0.25" rx="1.0"/>')
                    el.append(f'<text x="{fx:.2f}" y="{fp["y"]:.2f}" fill="#f5f5f5" font-family="sans-serif" font-size="2.0" text-anchor="middle" dominant-baseline="central">{html.escape(fp["ref"])} (XIAO)</text>')
                elif "Buzzer" in fp["name"]:
                    el.append(f'<rect x="{fx-4.25:.2f}" y="{fp["y"]-4.25:.2f}" width="8.5" height="8.5" fill="none" stroke="#f5f5f5" stroke-width="0.25"/>')
                    el.append(f'<text x="{fx:.2f}" y="{fp["y"]:.2f}" fill="#f5f5f5" font-family="sans-serif" font-size="1.6" text-anchor="middle" dominant-baseline="central">{html.escape(fp["ref"])}</text>')
                elif "SW_Push" in fp["name"]:
                    el.append(f'<rect x="{fx-2.1:.2f}" y="{fp["y"]-2.1:.2f}" width="4.2" height="4.2" fill="#444" stroke="#f5f5f5" stroke-width="0.2"/>')
                    el.append(f'<circle cx="{fx:.2f}" cy="{fp["y"]:.2f}" r="1.0" fill="#111"/>')
            else:
                for p in fp["pads"]:
                    if p["thru"]:
                        px = 2 * cx - p["x"]
                        el.append(f'<circle cx="{px:.2f}" cy="{p["y"]:.2f}" r="{max(p["w"]/2, 0.3):.2f}" fill="#d8b458"/>')
                        el.append(f'<circle cx="{px:.2f}" cy="{p["y"]:.2f}" r="{max(p["drill"]/2, 0.2):.2f}" fill="#111"/>')

    for vx, vy, vs, vd in data["vias"]:
        px = (2 * cx - vx) if mirror else vx
        el.append(f'<circle cx="{px:.2f}" cy="{vy:.2f}" r="{vs/2:.2f}" fill="#b89b52"/>')
        el.append(f'<circle cx="{px:.2f}" cy="{vy:.2f}" r="{vd/2:.2f}" fill="#111"/>')

    dim_y = maxy + pad * 0.45
    el.append(f'<line x1="{minx:.2f}" y1="{dim_y:.2f}" x2="{maxx:.2f}" y2="{dim_y:.2f}" stroke="#475569" stroke-width="{w*0.004:.3f}"/>')
    el.append(f'<text x="{cx:.2f}" y="{dim_y + pad*0.32:.2f}" fill="#334155" font-family="sans-serif" font-size="{max(w*0.045, 3.0):.2f}" text-anchor="middle">{w:.2f} mm</text>')

    dim_x = maxx + pad * 0.45
    el.append(f'<line x1="{dim_x:.2f}" y1="{miny:.2f}" x2="{dim_x:.2f}" y2="{maxy:.2f}" stroke="#475569" stroke-width="{w*0.004:.3f}"/>')
    el.append(f'<text x="{dim_x + pad*0.25:.2f}" y="{(miny+maxy)/2:.2f}" fill="#334155" font-family="sans-serif" font-size="{max(w*0.045, 3.0):.2f}" text-anchor="middle" transform="rotate(-90 {dim_x + pad*0.25:.2f} {(miny+maxy)/2:.2f})">{h:.2f} mm</text>')

    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb_x:.2f} {vb_y:.2f} {vb_w + pad*0.6:.2f} {vb_h + pad*0.6:.2f}" class="pcb-svg">\n' + "\n".join(el) + "\n</svg>"


def build_html(title: str, subtitle: str, data: dict) -> str:
    minx, miny, maxx, maxy = data["bbox"]
    w, h = maxx - minx, maxy - miny
    front_svg = render_svg(data, "front")
    back_svg = render_svg(data, "back")

    segs = len(data["segments"]["F.Cu"]) + len(data["segments"]["B.Cu"])
    vias = len(data["vias"])
    routing_status = f"{segs} Segmente, {vias} Vias (geroutet)" if segs > 0 else "0 Segmente, 0 Vias (ungeroutet — bereit für Adom Hydrogen)"

    rows = "\n".join(
        f"<tr><td><code>{html.escape(k)}</code></td><td style='text-align:right'>{v}</td></tr>"
        for k, v in data["fp_counts"].most_common()
    )

    return f"""<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<style>
  @page {{ size: A4 portrait; margin: 12mm 14mm; }}
  * {{ box-sizing: border-box; }}
  body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; color: #0f172a; margin: 0; font-size: 10pt; }}
  .page {{ page-break-after: always; display: flex; flex-direction: column; height: 270mm; }}
  .page:last-child {{ page-break-after: auto; }}
  header {{ border-bottom: 1.5px solid #cbd5e1; padding-bottom: 6px; margin-bottom: 8px; display: flex; justify-content: space-between; align-items: baseline; }}
  h1 {{ font-size: 14pt; margin: 0; }}
  .sub {{ font-size: 9pt; color: #475569; }}
  .meta {{ display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-bottom: 8px; background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 6px; padding: 8px 10px; font-size: 8.5pt; }}
  .svg-wrap {{ flex: 1; display: flex; align-items: center; justify-content: center; background: #f1f5f9; border: 1px solid #cbd5e1; border-radius: 8px; padding: 8px; min-height: 0; }}
  .pcb-svg {{ max-width: 100%; max-height: 100%; width: auto; height: 100%; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 8pt; margin-top: 6px; }}
  th, td {{ border-bottom: 1px solid #e2e8f0; padding: 3px 6px; text-align: left; }}
  th {{ background: #f1f5f9; }}
  code {{ font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 7.5pt; }}
</style>
</head>
<body>
  <div class="page">
    <header>
      <div>
        <h1>{html.escape(title)} — Vorderseite (F.Cu / F.SilkS)</h1>
        <div class="sub">{html.escape(subtitle)}</div>
      </div>
      <div class="sub">Seite 1 / 2</div>
    </header>
    <div class="meta">
      <div><strong>Abmessungen (Edge.Cuts):</strong> {w:.2f} × {h:.2f} mm ({w*h/100:.1f} cm²)<br><strong>Routing-Status:</strong> {html.escape(routing_status)}</div>
      <div><strong>Footprints gesamt:</strong> {sum(data["fp_counts"].values())}<br><strong>Maßstab in Vorschau:</strong> Eingepasst auf A4 (inkl. Bemaßung)</div>
    </div>
    <div class="svg-wrap">{front_svg}</div>
  </div>
  <div class="page">
    <header>
      <div>
        <h1>{html.escape(title)} — Rückseite (B.Cu / B.SilkS, Blick von hinten)</h1>
        <div class="sub">{html.escape(subtitle)}</div>
      </div>
      <div class="sub">Seite 2 / 2</div>
    </header>
    <div class="svg-wrap" style="max-height: 175mm;">{back_svg}</div>
    <table>
      <thead><tr><th>Footprint</th><th style="text-align:right">Anzahl</th></tr></thead>
      <tbody>{rows}</tbody>
    </table>
  </div>
</body>
</html>"""


def find_browser_executable() -> str | None:
    for candidate in ("google-chrome", "chromium", "chromium-browser"):
        found = shutil.which(candidate)
        if found:
            return found
    return None


def main():
    parser = argparse.ArgumentParser(description="Generate preview PDFs for KiCad PCBs under Hardware/*/")
    parser.add_argument("--dir", type=Path, help="Only process a specific KiCad project directory")
    parser.add_argument("--force", action="store_true", help="Regenerate even if *-Vorschau.pdf is newer than .kicad_pcb")
    args = parser.parse_args()

    if args.dir:
        base = args.dir if args.dir.is_absolute() else (ROOT / args.dir)
        pcb_files = sorted(base.glob("*.kicad_pcb"))
    else:
        pcb_files = sorted((ROOT / "Hardware").glob("*/*.kicad_pcb"))

    if not pcb_files:
        print("No .kicad_pcb files found.")
        return

    script_mtime = Path(__file__).stat().st_mtime
    to_build = []
    for pcb_path in pcb_files:
        pdf_path = pcb_path.with_name(f"{pcb_path.stem}-Vorschau.pdf")
        if not args.force and pdf_path.exists():
            pdf_mtime = pdf_path.stat().st_mtime
            if pdf_mtime >= max(pcb_path.stat().st_mtime, script_mtime):
                print(f"Up-to-date: {pdf_path.relative_to(ROOT)}")
                continue
        to_build.append((pcb_path, pdf_path))

    if not to_build:
        return

    exe = find_browser_executable()
    launch_kwargs = {"headless": True, "args": ["--no-sandbox"]}
    if exe:
        launch_kwargs["executable_path"] = exe

    with sync_playwright() as p:
        browser = p.chromium.launch(**launch_kwargs)
        page = browser.new_page()
        for pcb_path, pdf_path in to_build:
            rel_pcb = pcb_path.relative_to(ROOT).as_posix()
            title = f"AITY Weihnachtsbaum ({pcb_path.stem})"
            data = parse_pcb(pcb_path)
            html_str = build_html(title, rel_pcb, data)
            page.set_content(html_str, wait_until="load")
            page.pdf(path=str(pdf_path), format="A4", print_background=True)
            print(f"Wrote {pdf_path.relative_to(ROOT)} ({pdf_path.stat().st_size} bytes)")
        browser.close()


if __name__ == "__main__":
    main()
