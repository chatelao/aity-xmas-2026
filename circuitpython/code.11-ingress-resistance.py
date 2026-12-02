# code.11-ingress-resistance.py
# Eigenstaendiges Beispiel: Ingress Resistance Logo (Unicolor unten Oben -> Unten, helleres Ingress-Blau am Stern)
# Hardware: Standard (Seeed XIAO RP2040) / Pro (XIAO ESP32-C6)
# Abhaengigkeiten: /lib/neopixel.mpy, /lib/tannenbaum_layout.py, /lib/tannenbaum_palettes.py
#
# Steuerung:
# - D5: Scroll von oben neu starten
# - D6: Geschwindigkeit wechseln (0.5x / 1.0x / 1.5x / 2.5x)

import time
import math
from tannenbaum_layout import (
    NUM_PIXELS, PIXEL_COORDS, CENTER_TREE, CENTER_STAR, init_pixels, init_buttons,
)
from tannenbaum_palettes import BLACK

pixels = init_pixels(brightness=1.0)
btn_d5, btn_d6 = init_buttons()

TREE_CX = CENTER_TREE[0]
STAR_CX = CENTER_STAR[0]
RES_LOGO_BLUE = (0, 145, 230)  # Unicolor Resistance-Blau (wie im Logo)

SPEEDS = (0.5, 1.0, 1.5, 2.5)
speed_idx = 1
anim_t = 0.0
last_now = time.monotonic()


def render_ingress_resistance(t):
    # Stern (50..59): gleiche Logo-Farbe, langsam um die vertikale Y-Achse rotierend
    angle = t * 1.1
    face = 0.30 + 0.70 * abs(math.cos(angle))
    lr, lg, lb = RES_LOGO_BLUE
    for i in range(50, NUM_PIXELS):
        dx = PIXEL_COORDS[i][0] - STAR_CX
        sweep = 0.55 + 0.45 * math.cos(angle - dx * 0.25)
        k = face * sweep
        pixels[i] = (int(lr * k), int(lg * k), int(lb * k))

    # Untere Segmente (0..49): Unicolor Resistance-Logo scrollt in exakten mm-Koordinaten Oben -> Unten
    scroll_y = 58.0 - ((t * 22.0) % 74.0)
    scale = 42.0
    for i in range(50):
        x, y, _ = PIXEL_COORDS[i]
        lx = (x - TREE_CX) / scale
        ly = (y - scroll_y) / scale

        # Aeusserer Schild (oben flach mit Luecke, Seiten senkrecht, unten V-Spitze)
        in_shield_top = abs(lx) <= 0.30 and 0.23 <= ly <= 0.30 and abs(lx) >= 0.04
        in_shield_side = 0.24 <= abs(lx) <= 0.31 and -0.13 <= ly <= 0.28
        v_y = -0.30 + abs(lx) * 0.58
        in_shield_bot = abs(lx) <= 0.31 and -0.32 <= ly <= -0.10 and abs(ly - v_y) <= 0.045

        # Schluessel (Kopf-Querbalken, Trichter, Kragen, Schaft, Bart links)
        in_key_top = abs(lx) <= 0.20 and 0.14 <= ly <= 0.21
        funnel_y = 0.04 + max(0.0, abs(lx) - 0.04) * 0.78
        in_key_funnel = 0.04 <= abs(lx) <= 0.20 and 0.03 <= ly <= 0.17 and abs(ly - funnel_y) <= 0.045
        in_collar = abs(lx) <= 0.09 and -0.02 <= ly <= 0.04
        in_shaft = abs(lx) <= 0.055 and -0.24 <= ly <= 0.04
        in_bit = -0.18 <= lx <= -0.04 and -0.21 <= ly <= -0.09

        if (
            in_shield_top
            or in_shield_side
            or in_shield_bot
            or in_key_top
            or in_key_funnel
            or in_collar
            or in_shaft
            or in_bit
        ):
            pixels[i] = RES_LOGO_BLUE
        else:
            pixels[i] = BLACK


print("Ingress Resistance Logo Animation gestartet")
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
        print("Ingress Resistance: Scroll neu gestartet")

    if btn_d6.pressed():
        speed_idx = (speed_idx + 1) % len(SPEEDS)
        print(f"Ingress Resistance Tempo: {SPEEDS[speed_idx]}x")

    anim_t += dt * SPEEDS[speed_idx]
    render_ingress_resistance(anim_t)
    pixels.show()
    time.sleep(0.015)
