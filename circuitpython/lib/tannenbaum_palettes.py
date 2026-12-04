# /lib/tannenbaum_palettes.py
"""
FastLED 'TwinkleFOX.ino' Paletten- und Glitzer-Engine fuer CircuitPython.
Optimiert fuer das 60-LED Tannenbaum-Board (XIAO RP2040 / XIAO ESP32-C6).
"""

# --- 1. Basis-Farbkonstanten aus TwinkleFOX.ino (RGB) ---
RED        = (255, 0, 0)
GREEN      = (0, 255, 0)
BLUE       = (0, 0, 255)
WHITE      = (255, 255, 255)
BLACK      = (0, 0, 0)

# Spezielle Glühlampen- und Weihnachtsfarben (Mark Kriegsman / FastLED)
C9_RED     = (184, 4, 0)
C9_ORANGE  = (144, 44, 2)
C9_GREEN   = (4, 98, 2)
C9_BLUE    = (7, 7, 88)
C9_WHITE   = (224, 160, 64)

FAIRY_FULL = (255, 157, 42)   # 0xFFE42D korrigiert fuer NeoPixel
FAIRY_HALF = (127, 78, 21)
FAIRY_QTR  = (63, 39, 10)

HOLLY_GRN  = (0, 88, 12)
HOLLY_RED  = (176, 4, 2)

SNOW_WHITE = (224, 240, 255)
SNOW_HALF  = (48, 56, 64)
ICE_BLUE1  = (12, 60, 180)
ICE_BLUE2  = (24, 128, 255)
ICE_BLUE3  = (160, 220, 255)

MAGENTA     = (255, 0, 200)
LIGHT_GREEN = (100, 255, 120)
MINT_CYAN   = (0, 220, 255)
SOFT_VIOLET = (170, 80, 255)

# BEKB – Druckreferenz CMYK auf Refutura GSM (Polyconsult, 30.08.2021)
BEKB_HIMBEER        = (228, 0, 58)     # #e4003a | CMYK 0/100/70/0  | Primaerfarbe & Icon-Akzent
BEKB_ICON_DUNKELROT = (138, 23, 37)    # #8a1725 | CMYK 28/100/79/34 | Icon-Akzent
BEKB_ICON_GRAU      = (233, 233, 233)  # #e9e9e9 | CMYK 0/0/0/12    | Icon-Hintergrund
BEKB_LINDENGRUEN_1  = (244, 248, 233)  # #f4f8e9 | CMYK 6/0/12/0    | 1. Lindengruen
BEKB_LINDENGRUEN_2  = (231, 238, 221)  # #e7eedd | CMYK 10/0/18/5   | 2. Lindengruen (Orig.-Hex #e4ead6)
BEKB_LINDENGRUEN_3  = (207, 214, 194)  # #cfd6c2 | CMYK 11/0/20/16  | 3. Lindengruen
BEKB_ANTRAZIT       = (105, 119, 134)  # #697786 | CMYK 62/44/35/15 | 4. Antrazit (sic)
BEKB_SILBER         = (181, 201, 213)  # #b5c9d5 | CMYK 30/10/10/7  | 5. Silber
BEKB_OLIVE          = (179, 167, 131)  # #b3a783 | CMYK 20/20/45/22 | 6. Olive
BEKB_SAND           = (245, 214, 153)  # #f5d699 | CMYK 0/15/45/5   | 7. Sand
BEKB_AUBERGINE      = (178, 120, 149)  # #b27895 | CMYK 35/60/25/0  | 8. Aubergine
BEKB_PETROL         = (167, 201, 187)  # #a7c9bb | CMYK 38/6/29/4   | 9. Petrol
BEKB_LACHS          = (228, 151, 118)  # #e49776 | CMYK 0/45/50/9   | 10. Lachs
BEKB_FLIEDER        = (200, 182, 208)  # #c8b6d0 | CMYK 25/31/7/0   | 11. Flieder


def bekb_led(c):
    """
    Druckfarben (reflektierend, pastell) -> LED-Farben (selbstleuchtend).
    Auf Papier wirken helle Toene wie Lindengruen/Silber/Petrol farbig, als
    LED-Licht verwaschen sie zu Weiss. Der Neutral-Anteil (kleinster Kanal)
    wird daher weitgehend entfernt, der Farbton bleibt erhalten.
    """
    r, g, b = c
    sub = (min(r, g, b) * 9) // 10
    top = max(r, g, b) - sub
    if top <= 0:
        return c
    return ((r - sub) * 255 // top, (g - sub) * 255 // top, (b - sub) * 255 // top)

# --- 2. Die TwinkleFOX 16-Eintrags-Paletten ---
# Jede Palette hat exakt 16 Stuetzstellen fuer schnelles Bit-Shift-Indexing (0..15)

# 0: Klassische amerikanische C9-Weihnachtsbaumkerzen (5 Farben)
PAL_RETRO_C9 = (
    C9_RED, C9_ORANGE, C9_RED, C9_ORANGE,
    C9_ORANGE, C9_RED, C9_ORANGE, C9_RED,
    C9_GREEN, C9_GREEN, C9_GREEN, C9_GREEN,
    C9_BLUE, C9_BLUE, C9_BLUE, C9_WHITE
)

# 1: Stechpalme (Dominantes Tannengruen mit einzelnen roten Beeren)
PAL_HOLLY = (
    HOLLY_GRN, HOLLY_GRN, HOLLY_GRN, HOLLY_GRN,
    HOLLY_GRN, HOLLY_GRN, HOLLY_GRN, HOLLY_GRN,
    HOLLY_GRN, HOLLY_GRN, HOLLY_GRN, HOLLY_GRN,
    HOLLY_GRN, HOLLY_GRN, HOLLY_GRN, HOLLY_RED
)

# 2: Warmweisse Lichterkette (Fairy Lights) mit dynamischer Helligkeitsstufung
PAL_FAIRY_LIGHT = (
    FAIRY_FULL, FAIRY_FULL, FAIRY_FULL, FAIRY_FULL,
    FAIRY_HALF, FAIRY_HALF, FAIRY_FULL, FAIRY_FULL,
    FAIRY_QTR, FAIRY_QTR, FAIRY_FULL, FAIRY_FULL,
    FAIRY_FULL, FAIRY_FULL, FAIRY_FULL, FAIRY_FULL
)

# 3: Rot & Grün mit Schnee-Akzenten (Klassischer Weihnachtsbaum)
PAL_RED_GREEN_WHITE = (
    RED, RED, RED, RED,
    RED, RED, RED, GREEN,
    GREEN, GREEN, GREEN, GREEN,
    GREEN, GREEN, WHITE, WHITE
)

# 4: Zuckerstange (Rot & Weiss)
PAL_RED_WHITE = (
    RED, RED, RED, RED,
    RED, RED, RED, RED,
    WHITE, WHITE, WHITE, WHITE,
    WHITE, WHITE, WHITE, WHITE
)

# 5: Glitzernder Neuschnee
PAL_SNOW = (
    SNOW_HALF, SNOW_HALF, SNOW_HALF, SNOW_HALF,
    SNOW_HALF, SNOW_HALF, SNOW_HALF, SNOW_HALF,
    SNOW_HALF, SNOW_HALF, SNOW_HALF, SNOW_HALF,
    SNOW_HALF, SNOW_HALF, SNOW_HALF, SNOW_WHITE
)

# 6: Gefrorener Eisbaum (Blau- & Cyan-Stufen)
PAL_ICE = (
    ICE_BLUE1, ICE_BLUE1, ICE_BLUE1, ICE_BLUE1,
    ICE_BLUE1, ICE_BLUE1, ICE_BLUE1, ICE_BLUE1,
    ICE_BLUE2, ICE_BLUE2, ICE_BLUE2, ICE_BLUE2,
    ICE_BLUE2, ICE_BLUE3, ICE_BLUE3, SNOW_WHITE
)

# 7: Blaue Winternacht mit weissen Sternen
PAL_BLUE_WHITE = (
    BLUE, BLUE, BLUE, BLUE,
    BLUE, BLUE, BLUE, BLUE,
    BLUE, BLUE, BLUE, BLUE,
    BLUE, WHITE, WHITE, WHITE
)

# 8: Klassischer Regenbogen (16 gleichmaessige Spektralfarben)
PAL_RAINBOW = (
    (255, 0, 0),   (255, 64, 0),  (255, 128, 0), (255, 192, 0),
    (255, 255, 0), (128, 255, 0), (0, 255, 0),   (0, 255, 128),
    (0, 255, 255), (0, 128, 255), (0, 0, 255),   (64, 0, 255),
    (128, 0, 255), (192, 0, 255), (255, 0, 255), (255, 0, 128)
)

# 9: Magenta & Hellgruen mit Violett- und Cyan-Akzenten
PAL_MAGENTA_GREEN = (
    MAGENTA,     MAGENTA,     MAGENTA,     MAGENTA,
    MAGENTA,     SOFT_VIOLET, SOFT_VIOLET, SOFT_VIOLET,
    LIGHT_GREEN, LIGHT_GREEN, LIGHT_GREEN, LIGHT_GREEN,
    LIGHT_GREEN, MINT_CYAN,   MINT_CYAN,   MINT_CYAN
)

# 10: BEKB (Berner Kantonalbank) – Himbeer, Icon-Akzente & Refutura Sekundaerfarben
PAL_BEKB = tuple(bekb_led(c) for c in (
    BEKB_HIMBEER,       BEKB_HIMBEER,       BEKB_ICON_DUNKELROT, BEKB_LINDENGRUEN_1,
    BEKB_LINDENGRUEN_2, BEKB_LINDENGRUEN_3, BEKB_PETROL,         BEKB_SILBER,
    BEKB_HIMBEER,       BEKB_ANTRAZIT,      BEKB_OLIVE,          BEKB_SAND,
    BEKB_LACHS,         BEKB_AUBERGINE,     BEKB_FLIEDER,        BEKB_ICON_GRAU,
))

# Alle Paletten in einer Liste zum Durchschalten per Taster D5/D6
PALETTES = (
    PAL_RETRO_C9,
    PAL_HOLLY,
    PAL_FAIRY_LIGHT,
    PAL_RED_GREEN_WHITE,
    PAL_RED_WHITE,
    PAL_SNOW,
    PAL_ICE,
    PAL_BLUE_WHITE,
    PAL_RAINBOW,
    PAL_MAGENTA_GREEN,
    PAL_BEKB,
)

PALETTE_NAMES = (
    "Retro C9",
    "Holly (Tannengruen & Beeren)",
    "Fairy Light (Warmes Gold)",
    "Rot-Gruen-Weiss",
    "Zuckerstange (Rot-Weiss)",
    "Glitzerschnee",
    "Eis-Kristall",
    "Blaue Winternacht",
    "Regenbogen",
    "Magenta-Hellgruen",
    "BEKB (Berner Kantonalbank)",
)

# Dezente Hintergrundfarbe fuer nicht aktive Funkel-Pixel (wie in TwinkleFOX)
BG_DARK_GREEN = (0, 5, 1)
BG_WARM_DARK  = (8, 4, 1)
BG_BLACK      = (0, 0, 0)


# --- 3. FastLED Paletten-Interpolation & Wellenfunktionen ---
def color_from_palette(palette16, index, brightness=255, blend=True):
    """
    Liest eine Farbe aus einer 16-Eintrags-Palette ueber einen 8-Bit-Index (0..255).
    Entspricht FastLEDs ColorFromPalette().
    """
    idx = int(index) & 0xFF
    slot = idx >> 4            # Obere 4 Bit: Eintrag 0..15
    frac = (idx & 0x0F) << 4   # Untere 4 Bit skaliert auf 0..240

    c1 = palette16[slot]
    if not blend or frac == 0:
        r, g, b = c1
    else:
        c2 = palette16[(slot + 1) & 0x0F]
        inv = 256 - frac
        r = (c1[0] * inv + c2[0] * frac) >> 8
        g = (c1[1] * inv + c2[1] * frac) >> 8
        b = (c1[2] * inv + c2[2] * frac) >> 8

    if brightness < 255:
        b_scale = (int(brightness) & 0xFF) + 1
        r = (r * b_scale) >> 8
        g = (g * b_scale) >> 8
        b = (b * b_scale) >> 8

    return (r, g, b)


def attack_decay_wave8(i):
    """
    Dreieckswelle aus TwinkleFOX.ino:
    Schnelles Aufgluehen (0..85 -> 0..255) und doppelt so langsames Abkuehlen (86..255 -> 255..0).
    """
    i = int(i) & 0xFF
    if i < 86:
        return i * 3
    i -= 86
    return 255 - (i + (i >> 1))


def cool_like_incandescent(rgb, phase):
    """
    Simuliert das physikalische Abkuehlen eines Gluehdrahts (Rotverschiebung beim Ausdimmen).
    """
    if phase < 128:
        return rgb
    cooling = ((phase - 128) * 2) & 0xFF
    r, g, b = rgb
    g = (g * (256 - (cooling >> 1))) >> 8
    b = (b * (256 - cooling)) >> 8
    return (r, g, b)


def _avg_light(rgb):
    return (rgb[0] + rgb[1] + rgb[2]) // 3


def blend_palette_toward(current_pal, target_pal, max_changes=12):
    """
    Blendet eine 16-Eintrags-Palette schrittweise Richtung Zielpalette
    (entspricht FastLEDs nblendPaletteTowardPalette). Gibt eine neue Palette zurueck.
    """
    out = []
    changes = 0
    for i in range(16):
        cr, cg, cb = current_pal[i]
        tr, tg, tb = target_pal[i]
        nr, ng, nb = cr, cg, cb
        if cr != tr and changes < max_changes:
            nr = cr + 1 if cr < tr else cr - 1
            changes += 1
        if cg != tg and changes < max_changes:
            ng = cg + 1 if cg < tg else cg - 1
            changes += 1
        if cb != tb and changes < max_changes:
            nb = cb + 1 if cb < tb else cb - 1
            changes += 1
        out.append((nr, ng, nb))
    return tuple(out)


# --- 4. Die TwinkleFOX-Kernfunktion fuer ein einzelnes Pixel ---
def compute_one_twinkle(ms, salt, palette16, speed=4, density=5, cool_incandescent=True, bg_color=BG_BLACK):
    """
    Berechnet deterministisch den Funkel-Zustand eines Pixels zum Zeitpunkt `ms` (Millisekunden)
    und dem Pixel-Index `salt` (0..59). Benötigt kein Zustands-Array im RAM!
    - speed:   0 (sehr langsam) bis 8 (sehr schnell), Standard = 4
    - density: 0 (kaum Funkeln) bis 8 (alle LEDs funkeln dauerhaft), Standard = 5
    """
    # 16-Bit Pseudo-Zufallsgenerator (identische Konstanten wie Mark Kriegsman)
    prng16 = ((salt + 1) * 2053 + 1384) & 0xFFFF
    my_clock30 = (ms >> (8 - speed)) & 0x3FFFFFFF

    # Jedes Pixel erhaelt sein eigenes Tempo (Clock-Multiplier) und Phasen-Offset
    clock_offset = prng16
    prng16 = (prng16 * 2053 + 1384) & 0xFFFF
    speed_mult = ((((prng16 & 0xFF) >> 4) + (prng16 & 0x0F)) & 0x0F) + 0x08

    my_clock = ((my_clock30 * speed_mult) >> 3) + clock_offset
    my_unique8 = (prng16 >> 8) & 0xFF

    # Ticks bestimmen den aktuellen Lebenszyklus des Funkens
    ticks = (my_clock >> 8) & 0xFFFF
    phase = my_clock & 0xFF

    # Neuer PRNG-Hash fuer genau diesen Funken-Zyklus
    wave_hash = ((ticks * 2053) + 1384 + my_unique8) & 0xFFFF
    slowcycle8 = ((wave_hash >> 8) + (wave_hash & 0xFF)) & 0xFF
    color_index = (slowcycle8 - salt) & 0xFF

    # Pruefen, ob das Pixel in diesem Zyklus ueberhaupt aufleuchtet (exakt wie TwinkleFOX.ino)
    c = BLACK
    if ((slowcycle8 & 0x0E) >> 1) < density:
        brightness = attack_decay_wave8(phase)
        if brightness > 0:
            c = color_from_palette(palette16, color_index, brightness, blend=False)
            if cool_incandescent:
                c = cool_like_incandescent(c, phase)

    # Sanftes Ueberblenden mit Hintergrundfarbe (verhindert schwarze Blitzer bei bg_color != BLACK)
    if bg_color == BLACK:
        return c

    bg_bright = _avg_light(bg_color)
    c_bright = _avg_light(c)
    deltabright = c_bright - bg_bright
    if deltabright >= 32:
        return c
    if deltabright > 0:
        amount = deltabright * 8
        br, bg, bb = bg_color
        cr, cg, cb = c
        return (
            br + int(((cr - br) * amount) / 256),
            bg + int(((cg - bg) * amount) / 256),
            bb + int(((cb - bb) * amount) / 256),
        )
    return bg_color


# --- 5. High-Level Helfer fuer das gesamte Tannenbaum-Board ---
def render_twinkle_tree(pixels_obj, ms, branch_palette, star_palette=None, speed=4, density=5, bg_color=BG_BLACK):
    """
    Rendert den gesamten 60-LED-Tannenbaum mit einem einzigen Funktionsaufruf.
    Optional kann der Stern an der Spitze (Pixel 50..59) eine eigene Palette erhalten!
    """
    if star_palette is None:
        star_palette = branch_palette

    for i in range(len(pixels_obj)):
        pal = star_palette if i >= 50 else branch_palette
        pixels_obj[i] = compute_one_twinkle(
            ms, i, pal, speed=speed, density=density, bg_color=bg_color
        )
