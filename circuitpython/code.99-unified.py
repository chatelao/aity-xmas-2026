# code.99-unified.py
# Unified Firmware: Alle Tannenbaum-Animationen in einem Skript
# Hardware: Standard (Seeed XIAO RP2040) / Pro (XIAO ESP32-C6)
# Abhaengigkeiten: /lib/neopixel.mpy, /lib/tannenbaum_layout.py, /lib/tannenbaum_palettes.py
#
# Steuerung ueber D5 (Zurueck / Langsamer / Dunkler) & D6 (Vor / Schneller / Heller):
# - Einzelklick (Single Tap): Sujet/Modus wechseln (D5: vorheriges, D6: naechstes)
# - Doppelklick (Double Tap): Farbpalette wechseln (D5: vorherige, D6: naechste)
# - Dreifachklick (Triple Tap): Geschwindigkeit anpassen (D5: langsamer, D6: schneller)
# - Langer Klick (Long Hold): Helligkeit anpassen (D5: dunkler, D6: heller)
# - Jede Aenderung (Modus/Palette/Tempo/Helligkeit, per Taster oder seriell) wird automatisch gespeichert
#   (microcontroller.nvm) und nach einem Stromunterbruch wiederhergestellt
#
# Serielle Konsole (USB, Terminal anklicken & tippen):
# - '+' / '-'        : naechster / vorheriger Modus
# - Pfeil hoch/runter: schneller / langsamer
# - Pfeil rechts/links: naechste / vorherige Palette

import time
import math
import random
import sys
try:
    import supervisor
except ImportError:
    supervisor = None
try:
    import microcontroller
    NVM = microcontroller.nvm
except (ImportError, AttributeError, NotImplementedError):
    NVM = None
from tannenbaum_layout import (
    NUM_PIXELS, init_pixels, init_buttons,
    get_tree_type, get_pixel_order,
    PIXEL_COORDS, NORM_COORDS, CENTER_TREE, CENTER_STAR, POLAR_TREE,
    Y_MIN, Y_MAX, WIDTH_MM, HEIGHT_MM,
    SEG_BOUGH_LOW, SEG_BOUGH_MID, SEG_BOUGH_HIGH, SEG_STEM, SEG_STAR, SEGMENTS,
    VSEG_STAR_INNER, VSEG_STAR_OUTER, VIRTUAL_SEGMENTS,
    EPICENTERS, GAMMA_LUT, build_distance_lut,
)
from tannenbaum_palettes import (
    BLACK, PALETTES, PALETTE_NAMES, PAL_FAIRY_LIGHT,
    BEKB_HIMBEER, BEKB_ICON_DUNKELROT, BEKB_ICON_GRAU,
    BEKB_LINDENGRUEN_1, BEKB_LINDENGRUEN_2, BEKB_LINDENGRUEN_3,
    BEKB_ANTRAZIT, BEKB_SILBER, BEKB_OLIVE, BEKB_SAND,
    BEKB_AUBERGINE, BEKB_PETROL, BEKB_LACHS, BEKB_FLIEDER,
    color_from_palette, blend_palette_toward, render_twinkle_tree, bekb_led,
)

# --- Hardware-Setup ---
TREE_TYPE = None  # None = Auto-Erkennung ueber D2/D3 ("PCB", "Holz", "Holz_105"; Fallback: "PCB")
pixels = init_pixels(brightness=1.0, tree_type=TREE_TYPE)
btn_d5, btn_d6 = init_buttons()

# --- Geometrie- & Paletten-Vorberechnung ---
TWO_PI = 2.0 * math.pi
DIST_LUT = tuple(build_distance_lut(ep) for ep in EPICENTERS)
CX, CY = CENTER_TREE
STAR_CX, STAR_CY = CENTER_STAR
GEOM = tuple(
    (x, y, (x - CX) * 0.08, (y - CY) * 0.08, r, theta, seg)
    for (x, y, seg), (r, theta) in zip(PIXEL_COORDS, POLAR_TREE)
)

# Komet (Modus 15): Geometrie einmalig beim Start vorberechnen (kein pow()/div in der Hauptschleife)
_star_inner_set = set(VIRTUAL_SEGMENTS[VSEG_STAR_INNER])
_star_ys = tuple(PIXEL_COORDS[i][1] for i in range(50, NUM_PIXELS))
_star_y_min = min(_star_ys)
_star_y_span = (max(_star_ys) - _star_y_min) or 1.0
COMET_STAR_LUT = tuple(
    (
        i,
        0.88 if i in _star_inner_set else (0.68 + 0.20 * ((PIXEL_COORDS[i][1] - _star_y_min) / _star_y_span)),
        120.0 + 135.0 * ((PIXEL_COORDS[i][1] - _star_y_min) / _star_y_span),  # br: Cyan -> Warm-Weiss an Spitze
        215.0 + 35.0 * ((PIXEL_COORDS[i][1] - _star_y_min) / _star_y_span),   # bg
        255.0 - 30.0 * ((PIXEL_COORDS[i][1] - _star_y_min) / _star_y_span),   # bb
        PIXEL_COORDS[i][1] * 0.22,                                             # Phasen-Offset
    )
    for i in range(50, NUM_PIXELS)
)

_tail_y_max = max(PIXEL_COORDS[i][1] for i in range(50)) or 1.0
COMET_TAIL_LUT = tuple(
    (
        i,
        (0.22 + 0.78 * ((PIXEL_COORDS[i][1] / _tail_y_max) ** 0.85))
        * (1.0 - 0.38 * min(1.0, abs(PIXEL_COORDS[i][0] - STAR_CX) / 21.2)),   # amp_base
        20.0 + 155.0 * (PIXEL_COORDS[i][1] / _tail_y_max),                      # br
        90.0 + 145.0 * (PIXEL_COORDS[i][1] / _tail_y_max),                      # bg
        230.0 + 25.0 * (PIXEL_COORDS[i][1] / _tail_y_max),                      # bb
        (PIXEL_COORDS[i][1] + 0.16 * abs(PIXEL_COORDS[i][0] - STAR_CX)) * 0.16, # ph1 (aliasfrei, V-Wake)
        (PIXEL_COORDS[i][1] + 0.16 * abs(PIXEL_COORDS[i][0] - STAR_CX)) * 0.23
        + (PIXEL_COORDS[i][0] - STAR_CX) * 0.11,                                # ph2 (Filament-Querwelle)
        0.28 + 0.52 * (PIXEL_COORDS[i][1] / _tail_y_max),                       # sp_max
    )
    for i in range(50)
)
del _star_inner_set, _star_ys, _star_y_min, _star_y_span, _tail_y_max

# BEKB Sekundaerpalette (Modus 13) einmalig beim Start berechnen
BEKB_SEC_PALETTE = tuple(bekb_led(c) for c in (
    BEKB_LINDENGRUEN_1, BEKB_LINDENGRUEN_2, BEKB_LINDENGRUEN_3, BEKB_PETROL,
    BEKB_SILBER,        BEKB_ANTRAZIT,      BEKB_OLIVE,         BEKB_SAND,
    BEKB_LACHS,         BEKB_AUBERGINE,     BEKB_FLIEDER,       BEKB_ICON_GRAU,
    BEKB_LINDENGRUEN_2, BEKB_PETROL,        BEKB_SAND,          BEKB_FLIEDER,
))

# --- Modi & Geschwindigkeitsstufen ---
MODE_NAMES = (
    "0: TwinkleFOX",
    "1: Sechs LEDs",
    "2: Lauflicht",
    "3: Segmente",
    "4: Koordinaten-Welle",
    "5: 2D-Plasma",
    "6: Polar-Wirbel",
    "7: Gravitations-Puls",
    "8: Adventskranz",
    "9: Schlittenfahrt",
    "10: Stern von Bethlehem",
    "11: Kaminfeuer & Eis",
    "12: Stille Nacht Atemzug",
    "13: Berner Kantonalbank",
    "14: Schweizer Kreuz Bandenwerbung",
    "15: Komet (quer)",
    "16: Show Mode (Zufall)",
)
NUM_MODES = len(MODE_NAMES)
SHOW_MODE_IDX = NUM_MODES - 1
SHOW_INTRO_S = 2.0
SHOW_INTERVAL_S = 10.0

# --- Helligkeitsstufen & Geschwindigkeitsstufen ---
BRIGHTNESS_LEVELS = (0.05, 0.1, 0.15, 0.25, 0.35, 0.5, 0.65, 0.8, 1.0)
DEFAULT_BRIGHTNESS_IDX = 7  # 0.8 (80%)
pixels.brightness = BRIGHTNESS_LEVELS[DEFAULT_BRIGHTNESS_IDX]

SPEED_FACTORS = (0.25, 0.35, 0.5, 0.7, 1.0, 1.4, 2.0, 2.8, 4.0)
DEFAULT_SPEED_IDX = 4  # 1.0x

# --- Gesten-Erkennung (Single/Double/Triple/Quad Tap, Long Hold) ---
DEBOUNCE_S = 0.025
TAP_WINDOW_S = 0.42
LONG_HOLD_S = 0.55
HOLD_REPEAT_S = 0.25


class ButtonGesture:
    def __init__(self, pin):
        self.pin = pin
        self.debounced_pressed = False
        self.last_edge_time = -DEBOUNCE_S
        self.press_time = 0.0
        self.release_time = 0.0
        self.tap_count = 0
        self.long_active = False
        self.last_repeat = 0.0
        self.suppress_release = False

    def update(self, now):
        events = []
        raw = not self.pin.value

        # Leading-edge Debounce: erste Flanke sofort uebernehmen, Prellen fuer DEBOUNCE_S ignorieren.
        # Verhindert verschluckte kurze Klicks bei Polling-Intervallen >= DEBOUNCE_S (z.B. im Simulator).
        if raw != self.debounced_pressed and (now - self.last_edge_time) >= DEBOUNCE_S:
            self.debounced_pressed = raw
            self.last_edge_time = now
            if raw:
                # Gedrueckt
                self.press_time = now
                self.long_active = False
                if self.tap_count > 0 and (now - self.release_time) <= TAP_WINDOW_S:
                    if self.tap_count == 3:
                        self.tap_count = 0
                        self.suppress_release = True
                        events.append("quad_tap")
                    else:
                        self.suppress_release = False
                else:
                    self.tap_count = 0
                    self.suppress_release = False
            else:
                # Losgelassen
                if not self.suppress_release and not self.long_active:
                    self.tap_count += 1
                    self.release_time = now
                self.long_active = False
                self.suppress_release = False

        if self.debounced_pressed and not self.suppress_release:
            if not self.long_active and (now - self.press_time) >= LONG_HOLD_S:
                self.long_active = True
                self.tap_count = 0
                self.last_repeat = now
                events.append("long_hold")
            elif self.long_active and (now - self.last_repeat) >= HOLD_REPEAT_S:
                self.last_repeat = now
                events.append("long_hold")

        if not self.debounced_pressed and self.tap_count > 0 and (now - self.release_time) > TAP_WINDOW_S:
            if self.tap_count == 1:
                events.append("single_tap")
            elif self.tap_count == 2:
                events.append("double_tap")
            elif self.tap_count == 3:
                events.append("triple_tap")
            self.tap_count = 0

        return events


gest_d5 = ButtonGesture(btn_d5)
gest_d6 = ButtonGesture(btn_d6)

# --- Persistenz (nvm: Magic 'XB' + Modus, Palette, Tempo, Helligkeit, Pruefsumme) ---
SAVE_MAGIC = b"XB"
LEGACY_SAVE_MAGIC = b"XM"
SAVE_DELAY_S = 0.8  # Entprellung: schont den Flash bei schnellen Folgeaenderungen


def save_selection(mode, pal, speed, bright):
    if NVM is None:
        print("Speichern nicht moeglich (kein nvm)")
        return False
    try:
        data = bytes((mode, pal, speed, bright))
        blob = SAVE_MAGIC + data + bytes(((mode + pal + speed + bright) & 0xFF,))
        if bytes(NVM[0:7]) == blob:
            return True
        NVM[0:7] = blob
        print(f"Gespeichert: Modus {mode} | Palette {pal} | Tempo-Stufe {speed} | Helligkeit-Stufe {bright}")
        return True
    except Exception as e:
        print("Speichern fehlgeschlagen:", e)
        return False


def load_selection():
    if NVM is None:
        return None
    try:
        raw = bytes(NVM[0:7])
    except Exception:
        return None
    if raw[0:2] == SAVE_MAGIC:
        mode, pal, speed, bright, chk = raw[2], raw[3], raw[4], raw[5], raw[6]
        if chk != ((mode + pal + speed + bright) & 0xFF):
            return None
        if (
            mode >= NUM_MODES
            or pal >= len(PALETTES)
            or speed >= len(SPEED_FACTORS)
            or bright >= len(BRIGHTNESS_LEVELS)
        ):
            return None
        return mode, pal, speed, bright
    if raw[0:2] == LEGACY_SAVE_MAGIC:
        mode, pal, speed, chk = raw[2], raw[3], raw[4], raw[5]
        if chk != ((mode + pal + speed) & 0xFF):
            return None
        if mode >= NUM_MODES or pal >= len(PALETTES) or speed >= len(SPEED_FACTORS):
            return None
        return mode, pal, speed, DEFAULT_BRIGHTNESS_IDX
    return None


# --- Zustand ---
class _State:
    def __init__(self):
        self.mode_idx = 0
        self.pal_idx = 0
        self.speed_idx = DEFAULT_SPEED_IDX
        self.brightness_idx = DEFAULT_BRIGHTNESS_IDX
        self.save_due = None
        self.esc_buf = ""
        self.chase_accum = 0.0
        self.seg_accum = 0.0
        self.wave_radius = 0.0
        self.comet_p1 = 0.0
        self.comet_p2 = 0.0
        self.secret_active = False
        self.secret_t = 0.0
        self.show_phase = "intro"
        self.show_timer = 0.0
        self.show_active_mode = 0


st = _State()
_saved = load_selection()
if _saved is not None:
    st.mode_idx, st.pal_idx, st.speed_idx, st.brightness_idx = _saved
    pixels.brightness = BRIGHTNESS_LEVELS[st.brightness_idx]
    print("Gespeicherte Auswahl wiederhergestellt")

current_palette = PALETTES[st.pal_idx]
st.target_palette = PALETTES[st.pal_idx]

# Animations-Zustand
last_now = time.monotonic()
phase_t = 0.0
chase_head = 0
seg_active = 0
wave_epi = 0


def reset_mode_state():
    pixels.fill(BLACK)
    st.chase_accum = 0.0
    st.seg_accum = 0.0
    st.wave_radius = 0.0


def pick_random_show_mode(exclude=None):
    candidates = [m for m in range(SHOW_MODE_IDX) if m != exclude]
    return random.choice(candidates)


def reset_show_mode():
    st.show_phase = "intro"
    st.show_timer = 0.0
    st.show_active_mode = None


def change_mode(step):
    st.secret_active = False
    st.save_due = time.monotonic() + SAVE_DELAY_S
    st.mode_idx = (st.mode_idx + step) % NUM_MODES
    if st.mode_idx == SHOW_MODE_IDX:
        reset_show_mode()
    reset_mode_state()
    print(f"Modus: {MODE_NAMES[st.mode_idx]}")


def change_palette(step):
    st.save_due = time.monotonic() + SAVE_DELAY_S
    st.pal_idx = (st.pal_idx + step) % len(PALETTES)
    st.target_palette = PALETTES[st.pal_idx]
    print(f"Palette: {PALETTE_NAMES[st.pal_idx]}")


def change_speed(step):
    n = st.speed_idx + step
    if 0 <= n < len(SPEED_FACTORS):
        st.speed_idx = n
        st.save_due = time.monotonic() + SAVE_DELAY_S
        print(f"Tempo: {SPEED_FACTORS[st.speed_idx]}x (Stufe {st.speed_idx}/{len(SPEED_FACTORS) - 1})")


def change_brightness(step):
    n = st.brightness_idx + step
    if 0 <= n < len(BRIGHTNESS_LEVELS):
        st.brightness_idx = n
        pixels.brightness = BRIGHTNESS_LEVELS[st.brightness_idx]
        st.save_due = time.monotonic() + SAVE_DELAY_S
        pct = int(BRIGHTNESS_LEVELS[st.brightness_idx] * 100 + 0.5)
        print(f"Helligkeit: {pct}% (Stufe {st.brightness_idx}/{len(BRIGHTNESS_LEVELS) - 1})")


# --- Verstecktes Motiv: Ingress Resistance Logo (Unicolor unten Oben -> Unten, helleres Ingress-Blau am Stern) ---
RES_LOGO_BLUE = (0, 145, 230)  # Unicolor Resistance-Blau (wie im Logo)


def toggle_secret_mode():
    if st.secret_active:
        exit_secret_mode()
    else:
        st.secret_active = True
        st.secret_t = 0.0
        pixels.fill(BLACK)
        print("Verstecktes Motiv: Ingress Resistance")


def exit_secret_mode():
    st.secret_active = False
    if st.mode_idx == SHOW_MODE_IDX:
        reset_show_mode()
    reset_mode_state()
    print(f"Modus: {MODE_NAMES[st.mode_idx]}")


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
        lx = (x - CX) / scale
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


def handle_serial_key(ch):
    # Pfeiltasten kommen als ESC [ A/B/C/D
    if st.esc_buf:
        st.esc_buf += ch
        if len(st.esc_buf) == 2:
            if ch != "[":
                st.esc_buf = ""
            return
        st.esc_buf = ""
        if ch == "A":
            change_speed(1)
        elif ch == "B":
            change_speed(-1)
        elif ch == "C":
            change_palette(1)
        elif ch == "D":
            change_palette(-1)
        return
    if ch == "\x1b":
        st.esc_buf = ch
    elif ch in "+=":
        change_mode(1)
    elif ch in "-_":
        change_mode(-1)


def poll_serial():
    if supervisor is None:
        return
    n = 0
    while supervisor.runtime.serial_bytes_available and n < 8:
        handle_serial_key(sys.stdin.read(1))
        n += 1


print("=== AITY XMAS 2026 UNIFIED FIRMWARE ===")
print(f"Baum-Typ: {get_tree_type()} | Order: {get_pixel_order()}")
print("1x D5/D6: Sujet | 2x D5/D6: Palette | 3x D5/D6: Tempo | Hold D5/D6: Helligkeit")
print(
    f"Modus: {MODE_NAMES[st.mode_idx]} | Palette: {PALETTE_NAMES[st.pal_idx]}"
    f" | Tempo: {SPEED_FACTORS[st.speed_idx]}x"
    f" | Helligkeit: {int(BRIGHTNESS_LEVELS[st.brightness_idx] * 100 + 0.5)}%"
)

while True:
    now = time.monotonic()
    dt = now - last_now
    if dt < 0.0:
        dt = 0.0
    elif dt > 0.2:
        dt = 0.2
    last_now = now

    # --- Serielle Steuerung ---
    poll_serial()

    # --- Taster-Gesten auswerten ---
    ev5 = gest_d5.update(now)
    ev6 = gest_d6.update(now)

    for ev in ev5:
        if ev == "quad_tap":
            toggle_secret_mode()
        elif ev == "single_tap":
            if st.secret_active:
                exit_secret_mode()
            else:
                change_mode(-1)
        elif ev == "double_tap":
            change_palette(-1)
        elif ev == "triple_tap":
            change_speed(-1)
        elif ev == "long_hold":
            change_brightness(-1)

    for ev in ev6:
        if ev == "quad_tap":
            toggle_secret_mode()
        elif ev == "single_tap":
            if st.secret_active:
                exit_secret_mode()
            else:
                change_mode(1)
        elif ev == "double_tap":
            change_palette(1)
        elif ev == "triple_tap":
            change_speed(1)
        elif ev == "long_hold":
            change_brightness(1)

    # Automatisch speichern (entprellt)
    if st.save_due is not None and now >= st.save_due:
        st.save_due = None
        save_selection(st.mode_idx, st.pal_idx, st.speed_idx, st.brightness_idx)

    # Sanfter Paletten-Uebergang
    if current_palette != st.target_palette:
        current_palette = blend_palette_toward(current_palette, st.target_palette, 18)

    speed_factor = SPEED_FACTORS[st.speed_idx]
    phase_t += dt * speed_factor

    # --- Aktiven Modus rendern ---
    render_mode = st.mode_idx
    if not st.secret_active and st.mode_idx == SHOW_MODE_IDX:
        st.show_timer += dt
        if st.show_phase == "intro":
            if st.show_timer < SHOW_INTRO_S:
                # 2s Blink-Intro als Startsignal fuer den Show Mode
                blink_on = (int(st.show_timer * 4.0) % 2) == 0
                pixels.fill((255, 220, 140) if blink_on else BLACK)
                render_mode = None
            else:
                st.show_phase = "play"
                st.show_timer = 0.0
                st.show_active_mode = pick_random_show_mode()
                reset_mode_state()
                print(f"Show: {MODE_NAMES[st.show_active_mode]}")
                render_mode = st.show_active_mode
        else:
            if st.show_timer >= SHOW_INTERVAL_S:
                st.show_timer = 0.0
                st.show_active_mode = pick_random_show_mode(exclude=st.show_active_mode)
                reset_mode_state()
                print(f"Show: {MODE_NAMES[st.show_active_mode]}")
            render_mode = st.show_active_mode

    if st.secret_active:
        st.secret_t += dt * speed_factor
        render_ingress_resistance(st.secret_t)

    elif render_mode is None:
        pass

    elif render_mode == 0:
        # 0: TwinkleFOX
        render_twinkle_tree(
            pixels,
            int(now * 1000),
            current_palette,
            star_palette=PAL_FAIRY_LIGHT,
            speed=st.speed_idx,
            density=5,
        )

    elif render_mode == 1:
        # 1: Sechs LEDs (statisch aus aktiver Palette)
        pixels.fill(BLACK)
        for i in range(6):
            pixels[i] = color_from_palette(current_palette, i * 42)

    elif render_mode == 2:
        # 2: Lauflicht mit Schweif
        st.chase_accum += dt * speed_factor
        if st.chase_accum >= 0.04:
            st.chase_accum = 0.0
            for i in range(NUM_PIXELS):
                r, g, b = pixels[i]
                pixels[i] = (r >> 1, g >> 1, b >> 1)
            pixels[chase_head] = color_from_palette(current_palette, (chase_head * 4) & 0xFF)
            chase_head = (chase_head + 1) % NUM_PIXELS

    elif render_mode == 3:
        # 3: Segmente durchlaufen
        st.seg_accum += dt * speed_factor
        if st.seg_accum >= 0.6:
            st.seg_accum = 0.0
            seg_active = (seg_active + 1) % len(VIRTUAL_SEGMENTS)
        pixels.fill(BLACK)
        col = color_from_palette(current_palette, (seg_active * 42) & 0xFF)
        for i in VIRTUAL_SEGMENTS[seg_active]:
            pixels[i] = col

    elif render_mode == 4:
        # 4: Koordinaten-Wellenexplosion
        st.wave_radius += dt * 45.0 * speed_factor
        if st.wave_radius > 95.0:
            st.wave_radius = 0.0
            wave_epi = (wave_epi + 1) % len(EPICENTERS)
        dists = DIST_LUT[wave_epi]
        wave_width = 9.0
        for i in range(NUM_PIXELS):
            d = abs(dists[i] - st.wave_radius)
            if d < wave_width:
                intensity = 1.0 - (d / wave_width)
                intensity_sq = intensity * intensity
                seg = PIXEL_COORDS[i][2]
                br, bg, bb = color_from_palette(current_palette, (seg * 51) & 0xFF)
                white_boost = int(180 * (intensity_sq ** 2))
                pixels[i] = (
                    min(255, int(br * intensity_sq) + white_boost),
                    min(255, int(bg * intensity_sq) + white_boost),
                    min(255, int(bb * intensity_sq) + white_boost),
                )
            else:
                pixels[i] = BLACK

    elif render_mode == 5:
        # 5: 2D-Interferenz-Plasmafeld
        for i in range(NUM_PIXELS):
            _, _, nx, ny, r, _, seg = GEOM[i]
            v1 = math.sin(nx + phase_t * 2.1)
            v2 = math.sin(ny + phase_t * 1.7)
            v3 = math.sin((nx + ny + r * 0.12) - phase_t * 2.5)
            idx = int(((v1 + v2 + v3) * 0.16 + seg * 0.04) * 255) & 0xFF
            pixels[i] = color_from_palette(current_palette, idx, brightness=230)

    elif render_mode == 6:
        # 6: Polar-Wirbelsturm
        angle_sweep = phase_t * 3.5
        for i in range(NUM_PIXELS):
            _, _, _, _, r, theta, _ = GEOM[i]
            wave = (math.sin(theta * 2.0 - angle_sweep + r * 0.15) + 1.0) * 0.5
            idx = int((theta / (2.0 * math.pi) + phase_t * 0.1) * 255) & 0xFF
            pixels[i] = color_from_palette(current_palette, idx, brightness=int(wave * 255))

    elif render_mode == 7:
        # 7: Gravitations-Puls von der Sternspitze zur Basis
        y_front = Y_MAX - ((phase_t * 48.0) % 80.0)
        for i in range(NUM_PIXELS):
            _, y, _, _, _, _, seg = GEOM[i]
            dist_y = y - y_front
            if 0.0 <= dist_y < 22.0:
                val = 1.0 - (dist_y / 22.0)
                idx = int((seg * 0.08 + dist_y * 0.01) * 255) & 0xFF
                pixels[i] = color_from_palette(current_palette, idx, brightness=int(val * 255))
            else:
                pixels[i] = BLACK

    elif render_mode == 8:
        # 8: Adventskranz (4 Kerzenzonen nacheinander + warmer weisser Stern)
        pixels.fill(BLACK)
        candles = int((phase_t % 16.0) // 4.0) + 1
        zones = (SEG_BOUGH_LOW, SEG_BOUGH_MID, SEG_BOUGH_HIGH)
        for z_idx in range(min(candles, 3)):
            start, end = SEGMENTS[zones[z_idx]]
            for i in range(start, end):
                flick = 0.72 + 0.28 * math.sin(phase_t * 6.5 + i * 1.3)
                pixels[i] = (int(255 * flick), int(125 * flick), int(14 * flick))
        if candles >= 4:
            s_start, s_end = SEGMENTS[SEG_STEM]
            for i in range(s_start, s_end):
                flick = 0.75 + 0.25 * math.sin(phase_t * 5.2 + i)
                pixels[i] = (int(180 * flick), int(95 * flick), int(15 * flick))
            st_start, st_end = SEGMENTS[SEG_STAR]
            for i in range(st_start, st_end):
                shim = 0.88 + 0.12 * math.sin(phase_t * 4.2 + i)
                pixels[i] = (int(255 * shim), int(240 * shim), int(205 * shim))

    elif render_mode == 9:
        # 9: Schlittenfahrt durch die Sternennacht (X-Sweep + Silber-Gold-Glocken)
        sweep_x = (phase_t * 26.0) % (WIDTH_MM + 14.0) - 7.0
        bell_tick = int(phase_t * 5.0)
        bell_frac = (phase_t * 5.0) - bell_tick
        bell_a = (bell_tick * 23 + 7) % 50
        bell_b = (bell_tick * 37 + 19) % NUM_PIXELS
        bell_spark = (1.0 - bell_frac / 0.45) if bell_frac < 0.45 else 0.0
        for i in range(NUM_PIXELS):
            x = PIXEL_COORDS[i][0]
            r, g, b = 4, 10, 48
            dx = abs(x - sweep_x)
            if dx < 6.5:
                tr = 1.0 - dx / 6.5
                r = int(r + (255 - r) * tr)
                g = int(g + (225 - g) * tr)
                b = int(b + (140 - b) * tr)
            if bell_spark > 0.0 and (i == bell_a or i == bell_b):
                r = min(255, int(r + (255 - r) * bell_spark))
                g = min(255, int(g + (248 - g) * bell_spark))
                b = min(255, int(b + (210 - b) * bell_spark))
            pixels[i] = (r, g, b)

    elif render_mode == 10:
        # 10: Stern von Bethlehem (Wegweiser in der Nacht)
        cycle = phase_t % 10.0
        breath = 0.55 + 0.45 * math.sin(phase_t * 3.1)
        beam_active = cycle >= 4.0
        p = (cycle - 4.0) / 6.0 if beam_active else 0.0
        beam_y = Y_MAX - p * (HEIGHT_MM + 12.0)
        cone_half = 0.45 + 0.35 * p

        for i in range(NUM_PIXELS):
            if i >= 50:
                if i in VIRTUAL_SEGMENTS[4]:  # VSEG_STAR_INNER
                    pixels[i] = (int(255 * breath), int(175 * breath), int(25 * breath))
                else:  # VSEG_STAR_OUTER
                    pixels[i] = (int(255 * breath), int(220 * breath), int(95 * breath))
            else:
                r, g, b = 6, 5, 4
                if beam_active:
                    x, y, _ = PIXEL_COORDS[i]
                    if y >= beam_y - 4.0:
                        ang = math.atan2(y - STAR_CY, x - STAR_CX)
                        ang_diff = abs(ang + 1.5707963)
                        cone = max(0.0, 1.0 - ang_diff / cone_half)
                        pool = max(0.0, (1.0 - y / 16.0) * (p - 0.55) * 2.2) if p > 0.55 and y < 16.0 else 0.0
                        glow = min(1.0, max(cone, pool))
                        r = int(6 + 249 * glow)
                        g = int(5 + 215 * glow)
                        b = int(4 + 135 * glow)
                pixels[i] = (r, g, b)

    elif render_mode == 11:
        # 11: Kaminfeuer am Eisblick (ny < 0.45 Glut vs ny >= 0.45 Gletscher-Eis)
        for i in range(NUM_PIXELS):
            nx, ny = NORM_COORDS[i]
            if ny < 0.45:
                ember = (
                    0.50
                    + 0.30 * math.sin(phase_t * 3.8 + i * 1.7)
                    + 0.20 * math.sin(phase_t * 7.1 + nx * 9.0)
                )
                pixels[i] = (
                    min(255, int(255 * ember)),
                    min(255, int(75 * ember * ember + 25 * ember)),
                    int(6 * ember),
                )
            else:
                tw = max(0.0, math.sin(phase_t * 2.9 + i * 2.3 + nx * 11.0)) ** 10
                pixels[i] = (
                    12 + int(225 * tw),
                    42 + int(205 * tw),
                    72 + int(183 * tw),
                )

    elif render_mode == 12:
        # 12: Stille Nacht Atemzug (4s Einatmen, 1s Halten, 6s Ausatmen + Gamma via MappedPixels)
        c = phase_t % 11.0
        if c < 4.0:
            raw_b = 0.5 - 0.5 * math.cos(math.pi * (c / 4.0))
        elif c < 5.0:
            raw_b = 1.0
        else:
            raw_b = 0.5 + 0.5 * math.cos(math.pi * ((c - 5.0) / 6.0))
        g_b = raw_b  # Gamma uebernimmt MappedPixels.show()
        pilot_r, pilot_g, pilot_b = color_from_palette(PAL_FAIRY_LIGHT, 32)
        star_scale = 0.28 + 0.72 * g_b
        for i in range(NUM_PIXELS):
            if i >= 50:
                pixels[i] = (
                    int(pilot_r * star_scale),
                    int(pilot_g * star_scale),
                    int(pilot_b * star_scale),
                )
            else:
                pixels[i] = (
                    int(85 * g_b),
                    int((88 + 95 * g_b) * g_b),
                    int((12 + 48 * g_b) * g_b),
                )

    elif render_mode == 13:
        # 13: Berner Kantonalbank (BEKB Himbeer & Icon_Dunkelrot + Refutura Sekundaerfarben)
        breath = 0.62 + 0.38 * math.sin(phase_t * 2.4)
        hr, hg, hb = BEKB_HIMBEER
        dr, dg, db = BEKB_ICON_DUNKELROT
        gr, gg, gb = BEKB_ICON_GRAU
        glint_pos = (phase_t * 1.8) % 5.0
        star_inner = VIRTUAL_SEGMENTS[4]
        for idx_in_star, i in enumerate(range(50, NUM_PIXELS)):
            if i in star_inner:
                pixels[i] = (int(hr * breath), int(hg * breath), int(hb * breath))
            else:
                mix = 0.5 + 0.5 * math.sin(phase_t * 2.4 + idx_in_star * 0.6)
                br = dr + (hr - dr) * mix
                bg = dg + (hg - dg) * mix
                bb = db + (hb - db) * mix
                pt = idx_in_star // 2
                d = min(abs(pt - glint_pos), 5.0 - abs(pt - glint_pos))
                glint = max(0.0, 1.0 - d / 1.1) ** 2 * 0.55
                pixels[i] = (
                    int(br + (gr - br) * glint),
                    int(bg + (gg - bg) * glint),
                    int(bb + (gb - bb) * glint),
                )
        band_y = Y_MAX - ((phase_t * 18.0) % (Y_MAX + 22.0)) + 8.0
        for i in range(50):
            nx, ny = NORM_COORDS[i]
            y = PIXEL_COORDS[i][1]
            pal_idx = int((nx * 0.35 + ny * 0.55 + phase_t * 0.14) * 255) & 0xFF
            sr, sg, sb = color_from_palette(BEKB_SEC_PALETTE, pal_idx, brightness=195)
            dist = abs(y - band_y)
            if dist < 11.0:
                ribbon = (1.0 - dist / 11.0) ** 1.5
                at = min(1.0, ribbon * 1.25)
                ar = dr + (hr - dr) * at
                ag = dg + (hg - dg) * at
                ab = db + (hb - db) * at
                pixels[i] = (
                    int(sr + (ar - sr) * ribbon),
                    int(sg + (ag - sg) * ribbon),
                    int(sb + (ab - sb) * ribbon),
                )
            else:
                pixels[i] = (sr, sg, sb)

    elif render_mode == 14:
        # 14: Bandenwerbung mit endlos durchscrollendem Schweizer Kreuz
        # Die 4 realen Baum-Girlanden (Segmente 0..3) bilden die Zeilen der Bandenwerbung,
        # die horizontale Position nutzt die echte X-Koordinate in mm (PIXEL_COORDS).
        period = 46.0
        half_period = period * 0.5
        scroll_x = phase_t * 16.0
        aa = 0.9  # knappe weiche Kante gegen Spruenge beim Scrollen

        for i in range(50):
            x, _, seg = PIXEL_COORDS[i]
            dx = abs(((x + scroll_x) % period) - half_period)
            half_w = 10.5 if seg in (1, 2) else 3.5
            d = dx - half_w

            if d <= -aa:
                pixels[i] = (255, 255, 255)
            elif d < aa:
                w = (aa - d) / (2.0 * aa)
                gb = int(255 * w)
                pixels[i] = (255, gb, gb)
            else:
                pixels[i] = (255, 0, 0)

        # Stern (50..59): Schweizer Weiss im Kern, sanftes Rot/Weiss-Pulsieren aussen
        pulse = 0.5 + 0.5 * math.sin(phase_t * 2.6)
        gb_star = int(255 * pulse)
        star_inner = VIRTUAL_SEGMENTS[4]
        for i in range(50, NUM_PIXELS):
            if i in star_inner:
                pixels[i] = (255, 255, 255)
            else:
                pixels[i] = (255, gb_star, gb_star)

    elif render_mode == 15:
        # 15: Komet (Baum quer: Stern rechts = Bug/Koma, Zweige links = Plasmaschweif)
        step_t = dt * speed_factor
        st.comet_p1 = (st.comet_p1 + step_t * 4.8) % TWO_PI
        st.comet_p2 = (st.comet_p2 + step_t * 7.6) % TWO_PI
        p1 = st.comet_p1
        p2 = st.comet_p2

        # Stern (50..59): Warm-weisse Bugwelle an Spitze (55), cyanfarbene Koma zum Schweif (51, 59)
        for i, floor, br, bg, bb, ph in COMET_STAR_LUT:
            k = floor + (1.0 - floor) * (0.5 + 0.5 * math.sin(ph + p1))
            pixels[i] = (int(br * k), int(bg * k), int(bb * k))

        # Schweif (0..49): Aliasfreie Plasmawellen + Ionen-Filamente von rechts (Stern) nach links (Basis)
        for i, amp_base, br, bg, bb, ph1, ph2, sp_max in COMET_TAIL_LUT:
            w1 = 0.5 + 0.5 * math.sin(ph1 + p1)
            w2 = 0.5 + 0.5 * math.sin(ph2 + p2)
            amp = amp_base * (0.42 + 0.58 * w1)
            r = br * amp
            g = bg * amp
            b = bb * amp
            sp = (w1 * w2) * (w1 * w2) * sp_max
            pixels[i] = (
                int(r + (235.0 - r) * sp),
                int(g + (250.0 - g) * sp),
                int(b + (255.0 - b) * sp),
            )

    pixels.show()
    time.sleep(0.015)
