# code.11-ingress-resistance.py
# Eigenstaendiges Beispiel: Ingress Resistance Logo (weisser Schluessel im blauen Schild, Stern pulsiert)
# Hardware: Standard (Seeed XIAO RP2040) / Pro (XIAO ESP32-C6)
# Abhaengigkeiten: /lib/neopixel.mpy, /lib/tannenbaum_layout.py, /lib/tannenbaum_palettes.py
#
# Steuerung:
# - D5: Scroll von links neu starten
# - D6: Geschwindigkeit wechseln (0.5x / 1.0x / 1.5x / 2.5x)

import time
import math
from tannenbaum_layout import NUM_PIXELS, NORM_COORDS, init_pixels, init_buttons
from tannenbaum_palettes import BLACK

pixels = init_pixels(brightness=1.0)
btn_d5, btn_d6 = init_buttons()

RES_KEY_WHITE = (255, 255, 255)  # Weisser Schluessel (wie im Ingress Resistance Logo)
RES_SHIELD_BLUE = (0, 0, 255)    # Helleres Blau fuer den Schildrand
RES_SHIELD_DARK = (0, 0, 75)     # Dunkelblau fuer den Schild-Hintergrund

SPEEDS = (0.5, 1.0, 1.5, 2.5)
speed_idx = 1
anim_t = 0.0
last_now = time.monotonic()


def render_ingress_resistance(t):
    # Stern (50..59): nur ruhiges blaues Pulsieren
    star_pulse = 0.5 + 0.5 * math.sin(t * 2.5)
    star_col = (0, 0, int(75 + 180 * star_pulse))
    for i in range(50, NUM_PIXELS):
        pixels[i] = star_col

    # Untere Segmente (0..49): Resistance Schild (Blau) + weisser Schluessel scrollen L -> R
    scroll_x = -0.45 + ((t * 0.45) % 1.90)
    for i in range(50):
        nx, ny = NORM_COORDS[i]
        lx = nx - scroll_x
        ly = ny - 0.25

        in_bow = (abs(lx) <= 0.14 and 0.05 <= ly <= 0.34) and not (
            abs(lx) <= 0.05 and 0.12 <= ly <= 0.24
        )
        in_shaft = abs(lx) <= 0.055 and -0.25 <= ly <= 0.07
        in_t1 = 0.04 <= lx <= 0.16 and -0.07 <= ly <= 0.02
        in_t2 = 0.04 <= lx <= 0.19 and -0.25 <= ly <= -0.12

        if in_bow or in_shaft or in_t1 or in_t2:
            pixels[i] = RES_KEY_WHITE
        else:
            hex_d = max(abs(lx) / 0.34, (abs(lx) * 0.5 + abs(ly - 0.02) * 0.866) / 0.38)
            if 0.72 <= hex_d <= 1.05:
                pixels[i] = RES_SHIELD_BLUE
            elif hex_d < 0.72:
                pixels[i] = RES_SHIELD_DARK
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
