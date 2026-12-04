# code.12-bekb.py
# Eigenstaendiges Beispiel: Berner Kantonalbank (BEKB) Marken-Animation
# Hardware: Standard (Seeed XIAO RP2040) / Pro (XIAO ESP32-C6)
# Abhaengigkeiten: /lib/neopixel.mpy, /lib/tannenbaum_layout.py, /lib/tannenbaum_palettes.py
#
# Farben: BEKB Druckreferenz CMYK auf Refutura GSM (Polyconsult, 30.08.2021)
# - Stern: BEKB Himbeer (#e4003a) & Icon_Dunkelrot (#8a1725) mit Icon_Grau-Glanz (#e9e9e9)
# - Zweige: Fliessende Refutura-Sekundaerfarben mit wanderndem BEKB Himbeer-Akzentband
#
# Steuerung:
# - D5: Animation neu starten
# - D6: Geschwindigkeit wechseln (0.5x / 1.0x / 1.5x / 2.5x)

import time
import math
from tannenbaum_layout import (
    NUM_PIXELS, PIXEL_COORDS, NORM_COORDS, VIRTUAL_SEGMENTS, Y_MAX,
    init_pixels, init_buttons,
)
from tannenbaum_palettes import (
    BLACK,
    BEKB_HIMBEER, BEKB_ICON_DUNKELROT, BEKB_ICON_GRAU,
    BEKB_LINDENGRUEN_1, BEKB_LINDENGRUEN_2, BEKB_LINDENGRUEN_3,
    BEKB_ANTRAZIT, BEKB_SILBER, BEKB_OLIVE, BEKB_SAND,
    BEKB_AUBERGINE, BEKB_PETROL, BEKB_LACHS, BEKB_FLIEDER,
    color_from_palette, bekb_led,
)

pixels = init_pixels(brightness=1.0)
btn_d5, btn_d6 = init_buttons()

# 16-Eintrags-Palette der BEKB Refutura-Sekundaerfarben fuer weiche Zweig-Verlaeufe
BEKB_SEC_PAL = tuple(bekb_led(c) for c in (
    BEKB_LINDENGRUEN_1, BEKB_LINDENGRUEN_2, BEKB_LINDENGRUEN_3, BEKB_PETROL,
    BEKB_SILBER,        BEKB_ANTRAZIT,      BEKB_OLIVE,         BEKB_SAND,
    BEKB_LACHS,         BEKB_AUBERGINE,     BEKB_FLIEDER,       BEKB_ICON_GRAU,
    BEKB_LINDENGRUEN_2, BEKB_PETROL,        BEKB_SAND,          BEKB_FLIEDER,
))

STAR_INNER = VIRTUAL_SEGMENTS[4]
SPEEDS = (0.5, 1.0, 1.5, 2.5)
speed_idx = 1
anim_t = 0.0
last_now = time.monotonic()


def _lerp_rgb(c1, c2, t):
    return (
        int(c1[0] + (c2[0] - c1[0]) * t),
        int(c1[1] + (c2[1] - c1[1]) * t),
        int(c1[2] + (c2[2] - c1[2]) * t),
    )


def render_bekb(t):
    # Stern (50..59): BEKB Himbeer (innen) & Icon_Dunkelrot (aussen) mit Icon_Grau-Glanz
    breath = 0.62 + 0.38 * math.sin(t * 2.4)
    hr, hg, hb = BEKB_HIMBEER
    dr, dg, db = BEKB_ICON_DUNKELROT
    gr, gg, gb = BEKB_ICON_GRAU
    glint_pos = (t * 1.8) % 5.0

    for idx_in_star, i in enumerate(range(50, NUM_PIXELS)):
        if i in STAR_INNER:
            pixels[i] = (int(hr * breath), int(hg * breath), int(hb * breath))
        else:
            # Aeusserer Stern: Uebergang Icon_Dunkelrot <-> Himbeer + umlaufender Icon_Grau-Akzent
            mix = 0.5 + 0.5 * math.sin(t * 2.4 + idx_in_star * 0.6)
            base = _lerp_rgb((dr, dg, db), (hr, hg, hb), mix)
            pt = idx_in_star // 2
            d = min(abs(pt - glint_pos), 5.0 - abs(pt - glint_pos))
            glint = max(0.0, 1.0 - d / 1.1) ** 2
            pixels[i] = _lerp_rgb(base, (gr, gg, gb), glint * 0.55)

    # Zweige & Stiel (0..49): Refutura-Sekundaerfarben + wanderndes BEKB-Himbeer-Band
    band_y = Y_MAX - ((t * 18.0) % (Y_MAX + 22.0)) + 8.0
    for i in range(50):
        nx, ny = NORM_COORDS[i]
        y = PIXEL_COORDS[i][1]

        # Sanfte Welle durch die 11 BEKB-Sekundaerfarben
        pal_idx = int((nx * 0.35 + ny * 0.55 + t * 0.14) * 255) & 0xFF
        sec_col = color_from_palette(BEKB_SEC_PAL, pal_idx, brightness=195)

        # BEKB Himbeer / Icon_Dunkelrot Akzentband gleitet von oben nach unten
        dist = abs(y - band_y)
        if dist < 11.0:
            ribbon = (1.0 - dist / 11.0) ** 1.5
            accent = _lerp_rgb(BEKB_ICON_DUNKELROT, BEKB_HIMBEER, min(1.0, ribbon * 1.25))
            pixels[i] = _lerp_rgb(sec_col, accent, ribbon)
        else:
            pixels[i] = sec_col


print("Berner Kantonalbank (BEKB) Animation gestartet")
pixels.fill(BLACK)

while True:
    now = time.monotonic()
    dt = now - last_now
    if dt < 0.0:
        dt = 0.0
    elif dt > 0.2:
        dt = 0.2
    last_now = now

    if btn_d5.pressed():
        anim_t = 0.0
        print("Berner Kantonalbank: Animation neu gestartet")

    if btn_d6.pressed():
        speed_idx = (speed_idx + 1) % len(SPEEDS)
        print(f"Berner Kantonalbank Tempo: {SPEEDS[speed_idx]}x")

    anim_t += dt * SPEEDS[speed_idx]
    render_bekb(anim_t)
    pixels.show()
    time.sleep(0.015)
