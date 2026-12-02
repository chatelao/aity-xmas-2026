#!/usr/bin/env python3
"""
Overlay realistic 3D-shaded SMD components missing from headless KiBot renders:
  - Front (aity-xmas-tree-2026-3D_Top.png):    60 × SK6812 (1.6 × 1.5 mm) RGB LEDs
  - Back  (aity-xmas-tree-2026-3D_Bottom.png): 2 × JLCPCB standard TS-1187A (5.1 × 5.1 mm) tactile buttons

All positions, rotations, and board bounds are parsed directly from
kicad/aity-xmas-tree-2026.kicad_pcb.
"""

from __future__ import annotations

from pathlib import Path
import re

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
PCB_PATH = ROOT / "Hardware" / "aity-xmas-tree-2026" / "aity-xmas-tree-2026.kicad_pcb"
TOP_PNG = ROOT / "Hardware" / "aity-xmas-tree-2026" / "images" / "aity-xmas-tree-2026-3D_Top.png"
BOT_PNG = ROOT / "Hardware" / "aity-xmas-tree-2026" / "images" / "aity-xmas-tree-2026-3D_Bottom.png"


def parse_pcb(pcb_path: Path):
    text = pcb_path.read_text(encoding="utf-8")

    # 1. Edge.Cuts bounding box
    xs, ys = [], []
    for m in re.finditer(r"\(gr_(?:line|arc|curve|poly|rect)\b", text):
        start = m.start()
        depth = 0
        end = start
        for i in range(start, len(text)):
            if text[i] == "(":
                depth += 1
            elif text[i] == ")":
                depth -= 1
                if depth == 0:
                    end = i + 1
                    break
        blk = text[start:end]
        if '"Edge.Cuts"' in blk:
            for x, y in re.findall(r"\((?:xy|start|end|mid)\s+([0-9.-]+)\s+([0-9.-]+)\)", blk):
                xs.append(float(x))
                ys.append(float(y))
    bbox_mm = (min(xs), min(ys), max(xs), max(ys))

    # 2. Footprints (LEDs and Buttons)
    fps = re.findall(
        r'\(footprint "([^"]+)".*?\(at ([0-9.-]+) ([0-9.-]+)(?: ([0-9.-]+))?\).*?\(property "Reference" "([^"]+)"',
        text,
        re.S,
    )
    leds = []
    buttons = []
    for fp, x, y, rot, ref in fps:
        fx, fy, frot = float(x), float(y), float(rot or 0.0)
        if "SK6812" in fp or "WS2812" in fp:
            leds.append((ref, fx, fy, frot))
        elif "TS-1187A" in fp or ref in ("SW101", "SW102"):
            buttons.append((ref, fx, fy, frot))

    return bbox_mm, leds, buttons


def detect_px_bbox(im: Image.Image) -> tuple[int, int, int, int]:
    w, h = im.size
    px = im.load()
    xs, ys = [], []
    for y in range(h):
        bg = px[10, y]
        for x in range(0, w, 2):
            c = px[x, y]
            if abs(c[0] - bg[0]) + abs(c[1] - bg[1]) + abs(c[2] - bg[2]) > 25:
                xs.append(x)
                ys.append(y)
    return min(xs), min(ys), max(xs), max(ys)


def make_led_sprite(px_per_mm: float) -> Image.Image:
    """Create a 3D-shaded SK6812 1.6x1.5 mm SMD LED sprite (oversampled 4x)."""
    ss = 4
    w = int(round(2.4 * px_per_mm * ss))
    h = int(round(2.3 * px_per_mm * ss))
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    cx, cy = w // 2, h // 2
    bw = int(round(1.6 * px_per_mm * ss))
    bh = int(round(1.5 * px_per_mm * ss))
    x0, y0 = cx - bw // 2, cy - bh // 2
    x1, y1 = x0 + bw, y0 + bh

    # Drop shadow
    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    off = max(2, int(0.12 * px_per_mm * ss))
    sd.rounded_rectangle((x0 + off, y0 + off, x1 + off, y1 + off), radius=max(2, bw // 10), fill=(0, 0, 0, 115))
    sh = sh.filter(ImageFilter.GaussianBlur(radius=max(1, ss)))
    img = Image.alpha_composite(img, sh)
    d = ImageDraw.Draw(img)

    # White SMD ceramic/plastic body with subtle 3D bevel
    d.rounded_rectangle((x0, y0, x1, y1), radius=max(2, bw // 10), fill=(242, 240, 235, 255), outline=(170, 168, 162, 255), width=max(1, ss // 2))
    # Inner bevel
    inset = max(2, bw // 12)
    d.rounded_rectangle((x0 + inset, y0 + inset, x1 - inset, y1 - inset), radius=max(1, bw // 14), fill=(250, 249, 246, 255))

    # Circular silicone lens cavity
    lr = int(round(0.48 * px_per_mm * ss))
    d.ellipse((cx - lr, cy - lr, cx + lr, cy + lr), fill=(215, 222, 228, 255), outline=(165, 172, 180, 255), width=max(1, ss // 2))
    # Subtle warm-gold/yellow phosphor dot + specular highlight
    dr = max(2, lr // 3)
    d.ellipse((cx - dr, cy - dr, cx + dr, cy + dr), fill=(245, 210, 115, 220))
    hr = max(1, lr // 4)
    d.ellipse((cx - lr // 2, cy - lr // 2, cx - lr // 2 + hr, cy - lr // 2 + hr), fill=(255, 255, 255, 230))

    return img.resize((w // ss, h // ss), Image.Resampling.LANCZOS)


def make_button_sprite(px_per_mm: float) -> Image.Image:
    """Create a 3D-shaded JLCPCB standard TS-1187A (5.1x5.1 mm) SMD tactile button."""
    ss = 4
    # Total footprint incl. gull-wing leads ~ 6.6 x 5.1 mm
    w = int(round(7.4 * px_per_mm * ss))
    h = int(round(6.0 * px_per_mm * ss))
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))

    cx, cy = w // 2, h // 2
    bw = int(round(5.1 * px_per_mm * ss))
    bh = int(round(5.1 * px_per_mm * ss))
    x0, y0 = cx - bw // 2, cy - bh // 2
    x1, y1 = x0 + bw, y0 + bh

    # Drop shadow
    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    off = max(3, int(0.22 * px_per_mm * ss))
    sd.rounded_rectangle((x0 + off, y0 + off, x1 + off, y1 + off), radius=max(4, bw // 14), fill=(0, 0, 0, 125))
    sh = sh.filter(ImageFilter.GaussianBlur(radius=max(2, ss * 1.5)))
    img = Image.alpha_composite(img, sh)
    d = ImageDraw.Draw(img)

    # 4 silver gull-wing SMD leads (left & right)
    lead_w = int(round(0.85 * px_per_mm * ss))
    lead_h = int(round(0.75 * px_per_mm * ss))
    lead_dy = int(round(1.6 * px_per_mm * ss))
    for sx in (x0 - lead_w + 2, x1 - 2):
        for sy in (cy - lead_dy - lead_h // 2, cy + lead_dy - lead_h // 2):
            d.rounded_rectangle((sx, sy, sx + lead_w, sy + lead_h), radius=max(1, ss), fill=(210, 214, 220, 255), outline=(130, 136, 144, 255), width=max(1, ss // 2))

    # White/ivory nylon base body
    rad = max(4, bw // 12)
    d.rounded_rectangle((x0, y0, x1, y1), radius=rad, fill=(238, 236, 230, 255), outline=(145, 145, 140, 255), width=max(1, ss // 2))

    # Brushed silver metal top plate
    m_in = int(round(0.32 * px_per_mm * ss))
    d.rounded_rectangle((x0 + m_in, y0 + m_in, x1 - m_in, y1 - m_in), radius=max(3, rad - 2), fill=(204, 209, 215, 255), outline=(150, 156, 164, 255), width=max(1, ss // 2))

    # 4 corner crimps/rivets
    riv_off = int(round(1.85 * px_per_mm * ss))
    riv_r = max(2, int(round(0.28 * px_per_mm * ss)))
    for rx in (cx - riv_off, cx + riv_off):
        for ry in (cy - riv_off, cy + riv_off):
            d.ellipse((rx - riv_r, ry - riv_r, rx + riv_r, ry + riv_r), fill=(115, 120, 128, 255), outline=(235, 238, 242, 255), width=max(1, ss // 2))

    # Center round black tactile actuator
    ar = int(round(1.35 * px_per_mm * ss))
    d.ellipse((cx - ar + 3, cy - ar + 3, cx + ar + 3, cy + ar + 3), fill=(0, 0, 0, 90))
    d.ellipse((cx - ar, cy - ar, cx + ar, cy + ar), fill=(36, 38, 42, 255), outline=(18, 20, 22, 255), width=max(1, ss // 2))
    # Specular ring + highlight on actuator
    ir = int(round(0.95 * px_per_mm * ss))
    d.ellipse((cx - ir, cy - ir, cx + ir, cy + ir), fill=(52, 55, 60, 255), outline=(85, 90, 98, 255), width=max(1, ss // 2))
    d.arc((cx - ir + 2, cy - ir + 2, cx + ir - 2, cy + ir - 2), start=200, end=295, fill=(180, 188, 198, 210), width=max(2, ss))

    return img.resize((w // ss, h // ss), Image.Resampling.LANCZOS)


def apply_enig_gold(im: Image.Image) -> Image.Image:
    """Recolor KiCad's neutral silver/gray exposed-pad pixels to authentic ENIG gold."""
    out = im.copy()
    px = out.load()
    w, h = out.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            # Exposed metal pads in KiBot render_3d are neutral gray (~200..243),
            # whereas white silkscreen is >=245 and soldermask is warm dark brown.
            if abs(r - g) <= 4 and abs(g - b) <= 4 and 195 <= r <= 243:
                t = r / 231.0
                gr = min(255, int(round(226 * t)))
                gg = min(255, int(round(182 * t)))
                gb = min(255, int(round(78 * t)))
                px[x, y] = (gr, gg, gb, a)
    return out


def main() -> None:
    bbox_mm, leds, buttons = parse_pcb(PCB_PATH)
    x_min, y_min, x_max, y_max = bbox_mm

    # --- Front (Top) ---
    top_im = apply_enig_gold(Image.open(TOP_PNG).convert("RGBA"))
    px0, py0, px1, py1 = detect_px_bbox(top_im)
    sx = (px1 - px0) / (x_max - x_min)
    sy = (py1 - py0) / (y_max - y_min)
    px_per_mm = 0.5 * (sx + sy)

    led_base = make_led_sprite(px_per_mm)
    for _, x_mm, y_mm, rot in leds:
        cx = px0 + (x_mm - x_min) * sx
        cy = py0 + (y_mm - y_min) * sy
        spr = led_base.rotate(rot, resample=Image.Resampling.BICUBIC, expand=True)
        top_im.alpha_composite(spr, (int(round(cx - spr.width / 2)), int(round(cy - spr.height / 2))))
    top_im.convert("RGB").save(TOP_PNG, optimize=True)
    print(f"Updated {TOP_PNG} with ENIG gold + {len(leds)} 3D LEDs")

    # --- Back (Bottom: X mirrored) ---
    bot_im = apply_enig_gold(Image.open(BOT_PNG).convert("RGBA"))
    bpx0, bpy0, bpx1, bpy1 = detect_px_bbox(bot_im)
    bsx = (bpx1 - bpx0) / (x_max - x_min)
    bsy = (bpy1 - bpy0) / (y_max - y_min)
    b_px_per_mm = 0.5 * (bsx + bsy)

    btn_base = make_button_sprite(b_px_per_mm)
    for _, x_mm, y_mm, rot in buttons:
        # Bottom view mirrors X
        cx = bpx1 - (x_mm - x_min) * bsx
        cy = bpy0 + (y_mm - y_min) * bsy
        spr = btn_base.rotate(-rot, resample=Image.Resampling.BICUBIC, expand=True)
        bot_im.alpha_composite(spr, (int(round(cx - spr.width / 2)), int(round(cy - spr.height / 2))))
    bot_im.convert("RGB").save(BOT_PNG, optimize=True)
    print(f"Updated {BOT_PNG} with ENIG gold + {len(buttons)} JLCPCB TS-1187A buttons")


if __name__ == "__main__":
    main()
