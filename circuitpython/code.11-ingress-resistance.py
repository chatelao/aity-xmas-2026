# code.11-ingress-resistance.py
# Eigenstaendiges Beispiel: Ingress (Light Blue) + Resistance (Dark Blue) Logo, scrollend L -> R
# Hardware: Standard (Seeed XIAO RP2040) / Pro (XIAO ESP32-C6)
# Abhaengigkeiten: /lib/neopixel.mpy, /lib/tannenbaum_layout.py, /lib/tannenbaum_palettes.py
#
# Steuerung:
# - D5: Scroll von links neu starten
# - D6: Geschwindigkeit wechseln (0.5x / 1.0x / 1.5x / 2.5x)

import time
from tannenbaum_layout import NUM_PIXELS, NORM_COORDS, init_pixels, init_buttons
from tannenbaum_palettes import BLACK

pixels = init_pixels(brightness=1.0)
btn_d5, btn_d6 = init_buttons()

# Blue Only: Ingress (Light Blue) + Resistance (Dark Blue)
RES_LIGHT_BLUE = (0, 0, 255)
RES_DARK_BLUE = (0, 0, 130)

SPEEDS = (0.5, 1.0, 1.5, 2.5)
speed_idx = 1
anim_t = 0.0
last_now = time.monotonic()


def render_ingress_resistance(t):
    # Scrollt von links (-0.45) nach rechts (+1.45) ueber den Baum
    scroll_x = -0.45 + ((t * 0.48) % 1.90)
    for i in range(NUM_PIXELS):
        nx, ny = NORM_COORDS[i]
        lx = nx - scroll_x
        ly = ny - 0.50

        # Ingress Schluessel (Light Blue)
        bow_d = max(abs(lx) / 0.14, abs(ly - 0.23) / 0.14)
        in_bow = bow_d <= 1.0 and (abs(lx) > 0.05 or abs(ly - 0.23) > 0.05)
        in_shaft = abs(lx) <= 0.065 and -0.34 <= ly <= 0.15
        in_tooth1 = 0.04 <= lx <= 0.19 and abs(ly + 0.12) <= 0.055
        in_tooth2 = 0.04 <= lx <= 0.17 and abs(ly + 0.27) <= 0.055

        if in_bow or in_shaft or in_tooth1 or in_tooth2:
            pixels[i] = RES_LIGHT_BLUE
        else:
            # Resistance Schild (Dark Blue)
            hex_d = max(abs(lx) / 0.36, (abs(lx) * 0.5 + abs(ly) * 0.866) / 0.44)
            if 0.68 <= hex_d <= 1.05:
                pixels[i] = RES_DARK_BLUE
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
