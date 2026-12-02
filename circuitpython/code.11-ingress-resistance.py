# code.11-ingress-resistance.py
# Eigenstaendiges Beispiel: Ingress Resistance Logo (Schild & Schluessel) als Animation
# Hardware: Standard (Seeed XIAO RP2040) / Pro (XIAO ESP32-C6)
# Abhaengigkeiten: /lib/neopixel.mpy, /lib/tannenbaum_layout.py, /lib/tannenbaum_palettes.py
#
# Steuerung:
# - D5: Aufbau-Intro neu starten
# - D6: Geschwindigkeit wechseln (0.5x / 1.0x / 1.5x / 2.5x)

import time
import math
from tannenbaum_layout import NORM_COORDS, init_pixels, init_buttons
from tannenbaum_palettes import BLACK

pixels = init_pixels(brightness=1.0)
btn_d5, btn_d6 = init_buttons()

# --- Geometrie-Gruppen fuer das Ingress Resistance Logo ---
RES_SHIELD = (8, 11, 13, 15, 17, 31, 44, 49, 32, 18, 0, 2, 4)
RES_KEY_BOW_OUTER = (51, 52, 55, 56, 59)
RES_KEY_BOW_INNER = (50, 53, 54, 57, 58)
RES_KEY_SHAFT = (46, 45, 38, 39, 24, 9)
RES_KEY_TEETH = (23, 22, 21, 7, 6, 5)
RES_KEY_ALL = RES_KEY_BOW_INNER + RES_KEY_BOW_OUTER + RES_KEY_SHAFT + RES_KEY_TEETH

SPEEDS = (0.5, 1.0, 1.5, 2.5)
speed_idx = 1
anim_t = 0.0
last_now = time.monotonic()


def render_ingress_resistance(t):
    # Hintergrund: tiefes XM-Blau mit dezentem Schimmer
    bg_pulse = 0.5 + 0.5 * math.sin(t * 1.4)
    bg_b = int(10 + 8 * bg_pulse)
    pixels.fill((0, 2, bg_b))

    # Phase 1 (0.0 .. 1.8s): Aufbau Schild -> Schluessel -> Portal-Flash
    if t < 1.8:
        if t < 0.6:
            lit_n = int((t / 0.6) * len(RES_SHIELD)) + 1
            for idx in range(min(lit_n, len(RES_SHIELD))):
                pixels[RES_SHIELD[idx]] = (0, 95, 255)
            return
        for i in RES_SHIELD:
            pixels[i] = (0, 85, 255)

        if t < 1.2:
            p = (t - 0.6) / 0.6
            for i in RES_KEY_BOW_OUTER:
                pixels[i] = (0, int(190 * min(1.0, p * 2.2)), 255)
            for i in RES_KEY_BOW_INNER:
                v = min(1.0, p * 2.0)
                pixels[i] = (int(150 * v), int(245 * v), 255)
            shaft_n = int(p * len(RES_KEY_SHAFT)) + 1
            for idx in range(min(shaft_n, len(RES_KEY_SHAFT))):
                pixels[RES_KEY_SHAFT[idx]] = (40, 225, 255)
            if p > 0.45:
                teeth_n = int(((p - 0.45) / 0.55) * len(RES_KEY_TEETH)) + 1
                for idx in range(min(teeth_n, len(RES_KEY_TEETH))):
                    pixels[RES_KEY_TEETH[idx]] = (80, 235, 255)
            return

        # Portal-Hack Flash (1.2 .. 1.8s)
        flash = math.sin(((t - 1.2) / 0.6) * math.pi)
        sr = int(130 * flash)
        sg = int(90 + 165 * flash)
        for i in RES_SHIELD:
            pixels[i] = (sr, sg, 255)
        kr = int(80 + 175 * flash)
        kg = int(225 + 30 * flash)
        for i in RES_KEY_ALL:
            pixels[i] = (kr, kg, 255)
        return

    # Phase 2: Dauer-Animation (Resistance Schild + XM-Energiewelle durch den Schluessel)
    shield_breath = 0.65 + 0.35 * math.sin(t * 2.2)
    scan_pos = (t * 8.5) % len(RES_SHIELD)
    for idx, i in enumerate(RES_SHIELD):
        dist = abs(idx - scan_pos)
        if dist > len(RES_SHIELD) * 0.5:
            dist = len(RES_SHIELD) - dist
        glow = max(0.0, 1.0 - dist / 2.2)
        r = int(40 * glow * glow)
        g = int(75 * shield_breath + 160 * glow)
        b = int(210 * shield_breath + 45 * glow)
        pixels[i] = (r, min(255, g), min(255, b))

    # XM-Welle wandert vom Stern-Kopf (ny=1.0) den Schaft hinunter bis zum Schluesselbart (ny=0.0)
    wave_y = 1.15 - ((t * 0.65) % 1.45)
    for i in RES_KEY_BOW_OUTER:
        ny = NORM_COORDS[i][1]
        w = max(0.0, 1.0 - abs(ny - wave_y) / 0.28)
        pixels[i] = (int(120 * w), int(185 + 70 * w), 255)

    bow_pulse = 0.75 + 0.25 * math.sin(t * 3.6)
    for i in RES_KEY_BOW_INNER:
        ny = NORM_COORDS[i][1]
        w = max(0.0, 1.0 - abs(ny - wave_y) / 0.28)
        pixels[i] = (
            min(255, int(130 * bow_pulse + 125 * w)),
            min(255, int(235 * bow_pulse + 20 * w)),
            255,
        )

    for i in RES_KEY_SHAFT:
        ny = NORM_COORDS[i][1]
        w = max(0.0, 1.0 - abs(ny - wave_y) / 0.24)
        pixels[i] = (int(35 + 215 * w), int(210 + 45 * w), 255)

    for i in RES_KEY_TEETH:
        ny = NORM_COORDS[i][1]
        w = max(0.0, 1.0 - abs(ny - wave_y) / 0.26)
        pixels[i] = (int(70 + 185 * w), int(225 + 30 * w), 255)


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
        print("Ingress Resistance: Intro neu gestartet")

    if btn_d6.pressed():
        speed_idx = (speed_idx + 1) % len(SPEEDS)
        print(f"Ingress Resistance Tempo: {SPEEDS[speed_idx]}x")

    anim_t += dt * SPEEDS[speed_idx]
    render_ingress_resistance(anim_t)
    pixels.show()
    time.sleep(0.015)
