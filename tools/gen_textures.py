#!/usr/bin/env python3
"""Erzeugt die Charakter-Skins fuer das Agitator-Spiel (ohne PIL):
Passanten/Spieler/Maler als Skins im klassischen Minecraft-Layout, in
4x Aufloesung (256x256, UV-Layout unveraendert), plus Hi-Res-Details
(Gesicht, Haare, Stoff). Die Stadt-Node-Texturen kommen inzwischen aus
tools/upgrade_city_textures.py (SharpNet-Basen) und werden hier nicht
mehr angeruehrt. Die Polizei-Skins rendert tools/render_police_hires.py;
dieses Skript leitet daraus die Polizistin ab.
Aufruf (Repo-Root): python3 tools/gen_textures.py
"""
import os
import struct
import zlib
import random

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.dirname(HERE)
NPCS = os.path.join(GAME, "mods", "agitator_npcs", "textures")
CORE = os.path.join(GAME, "mods", "agitator_core", "textures")
TAG = os.path.join(GAME, "mods", "tag_agitator", "textures")

SCALE = 4


def hires_canvas(px, k):
    """Skaliert das 64x32-Logikraster auf 64*k x 64*k (untere Haelfte
    transparent, person.b3d sampelt nur v in [0, 0.5])."""
    out = [[(0, 0, 0, 0)] * (64 * k) for _ in range(64 * k)]
    for y in range(32):
        row = px[y]
        for x in range(64):
            c = row[x]
            if c[3] == 0:
                continue
            for dy in range(k):
                orow = out[y * k + dy]
                for dx in range(k):
                    orow[x * k + dx] = c
    return out


def hrect(px, x0, y0, x1, y1, color):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            px[y][x] = color


def clamp(v):
    return max(0, min(255, int(v)))


def shade(c, f):
    return (clamp(c[0] * f), clamp(c[1] * f), clamp(c[2] * f), c[3])


def mouth_detail(px, k, skin, mood, female, rng):
    """Hi-Res-Mund auf der Kopf-Front: radierert die 64px-Mundbloecke
    (logische Reihen 13..15) weg und zeichnet glücklich einen Lachbogen
    mit hochgezogenen Winkeln, unglücklich einen nach unten gezogenen
    Mund. Mitte liegt bei Gesichtsmitte, unterhalb der Nase."""
    fx = 8 * k
    cx = fx + 4 * k                       # Gesichtsmitte (phys 48)
    lip = (172, 92, 92, 255) if female else (140, 72, 62, 255)

    # alte Mundbloecke ausradieren (Hautton mit ganz feinem Rauschen)
    for y in range(13 * k, 16 * k):
        for x in range(fx + 2 * k, fx + 6 * k):
            px[y][x] = shade(skin, rng.uniform(0.97, 1.02))

    if mood == "happy":
        # Lachbogen: Ecken oben (Reihe 14k), Bogen unten (14k+2..3)
        hrect(px, cx - 5, 14 * k, cx - 4, 14 * k + 1, lip)
        hrect(px, cx + 4, 14 * k, cx + 5, 14 * k + 1, lip)
        hrect(px, cx - 4, 14 * k + 1, cx - 3, 14 * k + 2, lip)
        hrect(px, cx + 3, 14 * k + 1, cx + 4, 14 * k + 2, lip)
        hrect(px, cx - 3, 14 * k + 2, cx + 2, 14 * k + 3, lip)
        # Unterlippen-Glanz
        hrect(px, cx - 2, 14 * k + 4, cx + 1, 14 * k + 4, shade(skin, 1.06))
    else:
        # Mundlinie Mitte oben, Winkel nach unten gezogen
        hrect(px, cx - 3, 14 * k, cx + 2, 14 * k + 1, lip)
        hrect(px, cx - 4, 14 * k + 1, cx - 3, 14 * k + 2, lip)
        hrect(px, cx + 3, 14 * k + 1, cx + 4, 14 * k + 2, lip)
        hrect(px, cx - 5, 14 * k + 2, cx - 4, 14 * k + 4, lip)
        hrect(px, cx + 4, 14 * k + 2, cx + 5, 14 * k + 4, lip)


def face_detail(px, k, skin, hair, mood, rng, female=False):
    """Hi-Res-Gesicht auf der Kopf-Front (logisch 8..15,8..15):
    Augen mit Iris und Glanzpunkt, Augenbrauen, Nase, Wangen, Kinn."""
    dark = (18, 20, 26, 255)
    iris = (58, 66, 82, 255)
    white = (248, 244, 238, 255)
    fx = 8 * k                     # linke Kante der Kopf-Front

    def h(x0, y0, x1, y1, c):
        hrect(px, x0, y0, x1, y1, c)

    # Augenpaare: sclera 6 breit, Iris 3, Pupille 1, Glanzpunkt oben
    for ex in (fx + 2 * k, fx + (11 * k) // 2):
        h(ex, 12 * k, ex + 6, 12 * k + 3, white)
        h(ex + 2, 12 * k, ex + 4, 12 * k + 3, iris)
        px[12 * k + 1][ex + 3] = dark
        px[12 * k + 2][ex + 3] = dark
        px[12 * k][ex + 2] = (235, 235, 235, 255)
    # Augenbrauen ueber den Augen
    if mood == "sad":              # Binnenenden hochgezogen
        h(fx + 2 * k - 1, 11 * k, fx + 2 * k + 6, 11 * k + 1, hair)
        h(fx + (11 * k) // 2 - 1, 11 * k, fx + (11 * k) // 2 + 6,
          11 * k + 1, hair)
        h(fx + 2 * k + 4, 11 * k - 1, fx + 2 * k + 5, 11 * k,
          shade(hair, 0.9))
        h(fx + (11 * k) // 2 + 2, 11 * k - 1, fx + (11 * k) // 2 + 3,
          11 * k, shade(hair, 0.9))
    else:
        h(fx + 2 * k - 1, 11 * k, fx + 2 * k + 6, 11 * k + 1, hair)
        h(fx + (11 * k) // 2 - 1, 11 * k, fx + (11 * k) // 2 + 6,
          11 * k + 1, hair)
    # Mund (vor der Nase, da er die alten 64px-Bloecke wegradierert)
    mouth_detail(px, k, skin, mood, female, rng)
    # Nase (Gesichtsmitte) mit Nasenloechern
    h(fx + 4 * k - 1, 12 * k + 4, fx + 4 * k, 13 * k + 2, shade(skin, 0.92))
    px[13 * k + 2][fx + 4 * k - 3] = shade(skin, 0.85)
    px[13 * k + 2][fx + 4 * k + 2] = shade(skin, 0.85)
    # Wangen
    h(fx + k // 2, 13 * k, fx + 3 * k // 2, 13 * k + 3, shade(skin, 0.94))
    h(fx + 13 * k // 2, 13 * k, fx + 15 * k // 2, 13 * k + 3,
      shade(skin, 0.94))
    # Kinn-Glanz
    h(fx + 3 * k, 16 * k - 2, fx + 5 * k, 16 * k - 1, shade(skin, 1.06))


def write_png(path, width, height, pixels):
    raw = b""
    for y in range(height):
        raw += b"\x00"
        for x in range(width):
            raw += bytes(pixels[y][x])
    def chunk(typ, data):
        c = typ + data
        return struct.pack(">I", len(data)) + c + struct.pack(">I", zlib.crc32(c))
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    print("schrieb", path, f"{width}x{height}")


def cloth_detail(px, k, x0, x1, y0, y1, color, rng, density=300):
    """Feines Stoff-Rauschen (1-Physikpixel) im Rechteck."""
    w = len(px[0])
    for _ in range(density):
        x = rng.randrange(x0, min(x1, w - 1))
        y = rng.randrange(y0, min(y1, len(px) - 1))
        if px[y][x][3] > 0:
            px[y][x] = shade(color, rng.uniform(0.88, 1.1))


def person_detail(px, k, shirt, pants, hair, mood, rng, female=False):
    """Hi-Res-Details fuer Passanten/Maler: Gesicht, Haar-Straehnen,
    Knopfleiste, Aermelbund, Haende, Schuhe."""
    skin = (222, 184, 140, 255)
    shoes = (40, 38, 36, 255)

    face_detail(px, k, skin, hair, mood, rng, female)

    # Haar-Straehnen (vertikal, im Kopfbereich 0..7 logisch)
    for lx in range(8, 24):
        if lx % 2 == 0:
            for ly in range(0, 8):
                x = lx * k + rng.randrange(k)
                y = ly * k + rng.randrange(k)
                px[y][x] = shade(hair, rng.uniform(0.78, 0.95))
    # Knopfleiste + Knopfe auf der Torso-Vorderseite (20..27 logisch)
    hrect(px, 24 * k, 21 * k, 24 * k + 1, 31 * k - 1, shade(shirt, 0.88))
    for ly in (23, 26, 29):
        hrect(px, 23 * k + 2, ly * k, 24 * k + 2, ly * k + 1,
              shade(shirt, 0.7))
    # Aermelbund (logische Reihe 29 der Arm-Seiten 40..55)
    hrect(px, 40 * k, 29 * k, 55 * k + 3, 30 * k - 1, shade(shirt, 0.78))
    # Haende: unterste zwei logische Reihen der Arme in Hautfarbe
    for x in range(40 * k, 56 * k):
        for y in range(30 * k, 32 * k):
            px[y][x] = shade(skin, rng.uniform(0.95, 1.03))
    hrect(px, 40 * k, 31 * k, 55 * k + 3, 31 * k + 1, shade(skin, 0.9))
    # Hosen: Naht + Falte auf der Bein-Vorderseite (logisch 4..7)
    pants_seam_end = 26 * k - 1 if female else 28 * k
    hrect(px, 4 * k, 20 * k, 4 * k + 1, pants_seam_end, shade(pants, 0.85))
    hrect(px, 6 * k, 20 * k, 6 * k + 1, pants_seam_end, shade(pants, 1.12))
    # Schuhe: Sohle + Schnuerung auf der Bein-Vorderseite (logisch 4..7,
    # phys 16..31; logische Reihen 29..31)
    hrect(px, 4 * k, 31 * k + 2, 7 * k + 3, 31 * k + 3, shade(shoes, 0.55))
    for i in range(4):
        y0 = 29 * k + 1 + i * 2
        hrect(px, 4 * k + 1 + i, y0, 5 * k + 2 - i, y0 + 1, shade(shoes, 1.6))
        hrect(px, 6 * k + 1 + i, y0, 7 * k + 2 - i, y0 + 1, shade(shoes, 1.6))
    cloth_detail(px, k, 16 * k, 40 * k, 20 * k, 32 * k, shirt, rng)
    pants_noise_end = 26 * k if female else 29 * k
    cloth_detail(px, k, 0, 16 * k, 20 * k, pants_noise_end, pants, rng,
                 density=120)


def female_head_side_hair(px, hair, seed):
    """Haarfarbe auf den Kopf-Seitenzeilen 9..12 (Issue #26).

    Eigener, aus dem Seed abgeleiteter RNG: die gemeinsame Sequenz in
    character_skin darf nicht gestoert werden, sonst aendern sich per
    Zufalls-Rauschen auch Gesichts- und Kleidungspixel."""
    side_rng = random.Random(seed * 7919 + 13)
    for y in range(9, 13):
        for x in range(0, 8):
            px[y][x] = shade(hair, side_rng.uniform(0.8, 1.0))
        for x in range(16, 24):
            px[y][x] = shade(hair, side_rng.uniform(0.9, 1.1))


def hand_texture(path, hoodie=(168, 54, 48, 255)):
    """Leere Hand fuer die First-Person-Ansicht (Issue #13): Arm im
    Hoodie-Aermel vom unteren rechten Bildrand, Hand mit vier Fingern
    und Daumen. 64x64, transparenter Hintergrund, deterministisch."""
    skin = (222, 184, 140, 255)
    hoodie_dark = shade(hoodie, 0.7)
    px = [[(0, 0, 0, 0)] * 64 for _ in range(64)]

    def r(x0, y0, x1, y1, c):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                px[y][x] = c

    # Daumen (links an der Hand)
    r(10, 30, 17, 37, shade(skin, 0.9))
    # Handflaeche
    r(20, 26, 43, 47, skin)
    r(21, 48, 42, 52, shade(skin, 0.85))
    # Vier Finger nach oben, mit Luecken dazwischen
    for fx in (20, 27, 34, 41):
        r(fx, 10, fx + 3, 27, skin)
        px[10][fx] = shade(skin, 0.9)
        px[10][fx + 3] = shade(skin, 0.9)
    # Aermel diagonal aus der unteren rechten Ecke, mit Bund
    for y in range(64):
        for x in range(64):
            if x + y >= 92:
                px[y][x] = hoodie
            elif x + y >= 84:
                px[y][x] = hoodie_dark
    write_png(path, 64, 64, px)


def spray_can_hand_texture(path, can_png):
    """Wield-Optik der Spruehdose (Issue #13): die vorhandene Dose
    aus spray_can.png, davor eine Hand, die umgreift, und ein
    Aermel in der unteren rechten Ecke - die Dose schwebt nicht
    mehr. 128x128, transparenter Hintergrund, deterministisch."""
    _, _, can = read_png(can_png)
    skin = (222, 184, 140, 255)
    hoodie = (168, 54, 48, 255)
    hoodie_dark = shade(hoodie, 0.7)
    px = [[(0, 0, 0, 0)] * 128 for _ in range(128)]

    def r(x0, y0, x1, y1, c):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                px[y][x] = c

    # Dose uebernehmen
    for y in range(128):
        for x in range(128):
            c = can[y][x]
            if c[3] > 0:
                px[y][x] = c
    # Aermel: Keil in der unteren rechten Ecke, ueberdeckt die Dose
    # nicht, nur der Handansatz verbindet beide
    for y in range(88, 128):
        for x in range(88, 128):
            if x + y >= 204:
                px[y][x] = hoodie
            elif x + y >= 192:
                px[y][x] = hoodie_dark
    # Daumen hinter dem Dosenkoerper links sichtbar
    r(24, 72, 34, 92, shade(skin, 0.85))
    r(25, 68, 33, 71, shade(skin, 0.9))
    # Handflaeche rechts neben der Dose, geht in den Aermel ueber
    r(92, 84, 112, 112, skin)
    r(94, 113, 110, 118, shade(skin, 0.85))
    # Vier Finger vor dem Dosenkoerper: gestaffelt, mit dunklen
    # Luecken dazwischen und abgerundeten Kuppen
    for fx, fy in ((56, 58), (67, 64), (78, 70), (89, 76)):
        r(fx, fy, fx + 9, 108, skin)
        px[fy][fx] = shade(skin, 0.9)
        px[fy][fx + 9] = shade(skin, 0.9)
        px[fy + 1][fx] = shade(skin, 0.9)
        px[fy + 1][fx + 9] = shade(skin, 0.9)
    for gap in (66, 77, 88):
        r(gap, 62, gap + 1, 108, shade(skin, 0.72))
    write_png(path, 128, 128, px)


def character_skin(path, shirt, pants, hair, mood, seed, female=False):
    """64x32 Skin im klassischen MC-Layout, passend zum Standard-character.b3d:
    Kopf 8x8 (Front 8,8-15,15), Koerper 8x12 (Front 20,20-27,31),
    Arm 4x12 (Front 44,20-47,31), Bein 4x12 (Front 4,20-7,31).
    mood: "sad" = gedeckt, haengender Mund; "happy" = warm, laechelnd."""
    rng = random.Random(seed)

    def clamp(v):
        return max(0, min(255, int(v)))

    def shade(c, f):
        return (clamp(c[0] * f), clamp(c[1] * f), clamp(c[2] * f), c[3])

    px = [[(0, 0, 0, 0)] * 64 for _ in range(32)]
    skin = (222, 184, 140, 255)
    shoes = (40, 38, 36, 255)
    white = (240, 240, 240, 255)
    pupil = (40, 40, 46, 255)
    mouth = (120, 70, 60, 255)

    def rect(x0, y0, x1, y1, color):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                px[y][x] = color

    def part(top, side_y, w, h, base):
        # top = (x0, y0) der Top-Flaeche (w breit, 4 hoch), side = Rundum-Streifen
        tx, ty = top
        rect(tx, ty, tx + w - 1, ty + 3, shade(base, 0.85))
        rect(tx + w, ty, tx + 2 * w - 1, ty + 3, shade(base, 0.55))
        x0 = tx - w
        rect(x0, side_y, x0 + w - 1, side_y + h - 1, shade(base, 0.8))
        rect(x0 + w, side_y, x0 + 2 * w - 1, side_y + h - 1, base)
        rect(x0 + 2 * w, side_y, x0 + 3 * w - 1, side_y + h - 1, shade(base, 0.9))
        rect(x0 + 3 * w, side_y, x0 + 4 * w - 1, side_y + h - 1, shade(base, 0.7))

    part((8, 0), 8, 8, 8, skin)       # Kopf: Top (8,0), Rundum (0,8)-(31,15)
    part((20, 16), 20, 8, 12, shirt)  # Koerper: Top (20,16), Rundum (16,20)-(39,31)
    part((44, 16), 20, 4, 12, shirt)  # Arm: Top (44,16), Rundum (40,20)-(55,31)
    part((4, 16), 20, 4, 12, pants)   # Bein: Top (4,16), Rundum (0,20)-(15,31)
    rect(0, 29, 15, 31, shoes)        # Schuhe unten am Bein

    # Gesicht auf der Kopf-Front (8..15, 8..15)
    rect(8, 8, 15, 9, hair)
    px[12][10] = white
    px[12][11] = pupil
    px[12][13] = pupil
    px[12][14] = white
    if mood == "sad":
        # Mundwinkel nach unten: Mitte oben, Ecken eine Reihe tiefer
        px[13][11] = mouth
        px[13][12] = mouth
        px[14][10] = mouth
        px[14][13] = mouth
    else:
        px[13][11] = mouth
        px[13][12] = mouth

    # weiblich: lange Haare (Hinterkopf, Seiten, schmale Straehnen am
    # Gesicht), duenne Lippen statt Mundlinie
    if female:
        lips = (172, 92, 92, 255)
        for y in range(9, 16):                     # Hinterkopf
            for x in range(24, 32):
                px[y][x] = shade(hair, rng.uniform(0.85, 1.05))
        for y in range(13, 16):                     # Seiten (Bob-Look)
            for x in range(0, 8):
                px[y][x] = shade(hair, rng.uniform(0.8, 1.0))
            for x in range(16, 24):
                px[y][x] = shade(hair, rng.uniform(0.9, 1.1))
        female_head_side_hair(px, hair, seed)
        for y in range(10, 16):                     # schmale Straehnen vorn
            px[y][8] = shade(hair, rng.uniform(0.9, 1.05))
            px[y][15] = shade(hair, rng.uniform(0.8, 0.95))
        # Mund: nur eine Pixelreihe, duenn; ungluecklich = Ecken nach
        # unten gezogen (eine Reihe unter der Mundmitte). Zuerst die
        # Sad-Ecken des Standard-Munds in Reihe 14 wieder zu Haut machen.
        px[14][10] = shade(skin, rng.uniform(0.95, 1.05))
        px[14][13] = shade(skin, rng.uniform(0.95, 1.05))
        px[14][11] = lips
        px[14][12] = lips
        if mood == "sad":
            px[15][10] = shade(lips, 0.8)
            px[15][13] = shade(lips, 0.8)

    # Haare: Kopf-Top und oberer Rand der Rundum-Streifen
    for y in range(0, 8):
        for x in range(8, 24):
            px[y][x] = shade(hair, rng.uniform(0.85, 1.1))
    for x in range(0, 32):
        px[8][x] = shade(hair, rng.uniform(0.85, 1.1))

    # dezentes Rauschen auf Torso/Beinen
    for _ in range(40):
        x, y = rng.randrange(16, 40), rng.randrange(20, 32)
        px[y][x] = shade(shirt, rng.uniform(0.8, 1.15))
    if female:
        # Rock statt Hose: Beine oben im Rock-Farbton, darunter Haut
        for y in range(20, 26):
            for x in range(0, 16):
                px[y][x] = shade(pants, rng.uniform(0.9, 1.1))
        for y in range(26, 29):
            for x in range(0, 16):
                px[y][x] = shade(skin, rng.uniform(0.95, 1.05))
    else:
        for _ in range(25):
            x, y = rng.randrange(0, 16), rng.randrange(20, 29)
            px[y][x] = shade(pants, rng.uniform(0.8, 1.15))

    # person.b3d sampelt per UV nur die obere Bildhaelfte (v in [0, 0.5])
    # - das klassische 64x32-Layout liegt in den Zeilen 0..31. Hi-Res:
    # 4x skaliert (256x256), UV-Layout unveraendert.
    out = hires_canvas(px, SCALE)
    person_detail(out, SCALE, shirt, pants, hair, mood, rng, female)
    write_png(path, 64 * SCALE, 64 * SCALE, out)


def player_detail(px, k, hoodie, jeans, rng):
    """Hi-Res-Details fuer den Spieler: Gesicht, Kapuzen-Falten,
    Kordeln mit Agraffe, Taschen-Naht, Jeans-Naefte, Sneaker."""
    skin = (222, 184, 140, 255)
    white = (238, 238, 238, 255)
    hoodie_dark = shade(hoodie, 0.7)

    face_detail(px, k, skin, shade(hoodie, 0.5), "happy", rng)

    # Kapuzen-Falten (Boegen ueber dem Kopf-Top, logisch 8..23, 0..7)
    for i in range(3):
        y0 = (1 + i * 2) * k
        hrect(px, (9 + i) * k, y0, (23 - i) * k, y0 + 1,
              shade(hoodie, 0.8 - i * 0.05))
    # Kordeln: weiche Streifen mit Metall-Agraffe (logisch 22/25, 21..23)
    for lx in (22, 25):
        hrect(px, lx * k + 1, 21 * k, lx * k + 2, 23 * k + 3, white)
        hrect(px, lx * k + 1, 23 * k + 2, lx * k + 2, 23 * k + 3,
              (120, 118, 110, 255))
    # Kängurutaschen-Naht (gestrichelt, logische Reihe 27)
    for x in range(21 * k, 27 * k, 4):
        hrect(px, x, 27 * k, x + 1, 27 * k + 1, shade(hoodie, 1.15))
    # Hoodie-Bund an den Armeln (logische Reihe 30) + Faltenschatten
    hrect(px, 40 * k, 30 * k, 55 * k + 3, 31 * k - 1, hoodie_dark)
    # Haende (logische Reihen 30..31 unten bleiben Bund) - hier: nur
    # Falten im Arm-Stoff
    for i in range(3):
        x = (41 + i * 5) * k
        hrect(px, x, 20 * k + 2 * k, x + 1, 29 * k, shade(hoodie, 0.88))
    # Jeans-Naefte (Bein-Vorderseite logisch 4..7, phys 16..31)
    hrect(px, 4 * k, 20 * k, 4 * k + 1, 29 * k, shade(jeans, 1.25))
    hrect(px, 6 * k + 2, 20 * k, 6 * k + 3, 29 * k, shade(jeans, 1.25))
    hrect(px, 5 * k, 20 * k, 5 * k + 1, 21 * k, shade(jeans, 0.7))
    # Sneaker: Sohle + Schnuerung (logisch 4..7, Reihen 29..31)
    hrect(px, 4 * k, 31 * k + 2, 7 * k + 3, 31 * k + 3, shade(white, 0.75))
    for i in range(4):
        y0 = 29 * k + 1 + i * 2
        hrect(px, 4 * k + 1 + i, y0, 5 * k + 2 - i, y0 + 1,
              shade(white, 0.8))
        hrect(px, 6 * k + 1 + i, y0, 7 * k + 2 - i, y0 + 1,
              shade(white, 0.8))
    cloth_detail(px, k, 16 * k, 40 * k, 20 * k, 32 * k, hoodie, rng)
    cloth_detail(px, k, 0, 16 * k, 20 * k, 29 * k, jeans, rng, density=120)


def player_skin(path, hoodie, jeans, skin, seed, female=False):
    """64x32-Skin fuer den Spieler (agitaror_player.b3d = person.b3d-Layout):
    Hoodie mit Kapuze (Kopf), Kängurutasche und Kordeln (Torso), Aermel
    mit Buendchen, Jeans und Sneaker. Gesicht schaut unter der Kapuze hervor.
    """
    rng = random.Random(seed)

    def clamp(v):
        return max(0, min(255, int(v)))

    def shade(c, f):
        return (clamp(c[0] * f), clamp(c[1] * f), clamp(c[2] * f), c[3])

    px = [[(0, 0, 0, 0)] * 64 for _ in range(32)]
    white = (238, 238, 238, 255)
    pupil = (38, 38, 46, 255)
    mouth = (130, 80, 70, 255)
    hoodie_dark = shade(hoodie, 0.7)
    hood_in = shade(hoodie, 0.45)

    def rect(x0, y0, x1, y1, color):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                px[y][x] = color

    def part(top, side_y, w, h, base):
        tx, ty = top
        rect(tx, ty, tx + w - 1, ty + 3, shade(base, 0.85))
        rect(tx + w, ty, tx + 2 * w - 1, ty + 3, shade(base, 0.55))
        x0 = tx - w
        rect(x0, side_y, x0 + w - 1, side_y + h - 1, shade(base, 0.8))
        rect(x0 + w, side_y, x0 + 2 * w - 1, side_y + h - 1, base)
        rect(x0 + 2 * w, side_y, x0 + 3 * w - 1, side_y + h - 1, shade(base, 0.9))
        rect(x0 + 3 * w, side_y, x0 + 4 * w - 1, side_y + h - 1, shade(base, 0.7))

    # Koerper: Torso und Arme im Hoodie-Stoff, Beine in Jeans
    part((20, 16), 20, 8, 12, hoodie)
    part((44, 16), 20, 4, 12, hoodie)
    part((4, 16), 20, 4, 12, jeans)

    # Kopf: Basis Haut, danach Kapuze darueber
    part((8, 0), 8, 8, 8, skin)

    # Kapuze: Kopf-Deckel und Rueckseite/Seiten komplett, vorn nur Rand
    for y in range(0, 8):
        for x in range(8, 24):
            px[y][x] = shade(hoodie, rng.uniform(0.75, 1.0))
    for x in range(0, 32):
        for y in (8, 9):
            px[y][x] = shade(hoodie, rng.uniform(0.7, 1.05))
    rect(16, 10, 31, 15, hoodie)          # Rueckseite (16..23) + rechte Seite
    rect(0, 10, 7, 15, hoodie_dark)       # linke Seite (Schatten)
    # Vorderseite: Stirn unter der Kapuzenkante im Schatten
    rect(8, 10, 15, 10, hood_in)

    # Gesicht (8..15, 11..15)
    px[12][10] = white
    px[12][11] = pupil
    px[12][13] = pupil
    px[12][14] = white
    px[14][11] = mouth
    px[14][12] = mouth

    # Kapuzenkante vorn leicht gefuehrt (Kordeln am Torso)
    rect(22, 21, 22, 23, white)
    rect(25, 21, 25, 23, white)
    # Kängurutasche auf der Torso-Vorderseite (20..27, 20..31)
    rect(21, 28, 26, 31, hoodie_dark)
    rect(21, 27, 26, 27, shade(hoodie, 0.55))
    # Buendchen an den Aermeln (vorderer Streifen 44..47)
    rect(40, 30, 55, 31, hoodie_dark)
    # Sneaker unten am Bein
    rect(0, 30, 15, 31, white)
    rect(0, 29, 15, 29, shade(white, 0.85))

    # dezentes Stoff-Rauschen auf Torso/Jeans
    for _ in range(40):
        x, y = rng.randrange(16, 40), rng.randrange(20, 32)
        px[y][x] = shade(hoodie, rng.uniform(0.85, 1.1))
    for _ in range(25):
        x, y = rng.randrange(0, 16), rng.randrange(20, 29)
        px[y][x] = shade(jeans, rng.uniform(0.8, 1.15))

    # weiblich: Haarstrahnen unter der Kapuze am Gesicht sichtbar,
    # Haar am Kapuzen-Ausgang (Rueckseite) hervorschauend, Lippen
    if female:
        hair = (96, 56, 40, 255)
        lips = (168, 88, 88, 255)
        for y in range(11, 16):
            px[y][8] = shade(hair, rng.uniform(0.85, 1.0))
            px[y][15] = shade(hair, rng.uniform(0.8, 0.95))
        for x in range(16, 24):                     # Rueckseite: Haar
            px[14][x] = shade(hair, rng.uniform(0.8, 1.0))
            px[15][x] = shade(hair, rng.uniform(0.85, 1.05))
        px[14][11] = lips
        px[14][12] = lips

    # person.b3d sampelt nur die obere Bildhaelfte (v in [0, 0.5]) -
    # Hi-Res: 4x skaliert (256x256), UV-Layout unveraendert.
    out = hires_canvas(px, SCALE)
    player_detail(out, SCALE, hoodie, jeans, rng)
    write_png(path, 64 * SCALE, 64 * SCALE, out)


def read_png(path):
    """64x64-RGBA-PNG ohne PIL lesen (Filter 0-4, Farbtiefe 8)."""
    with open(path, "rb") as f:
        data = f.read()
    pos = 8
    idat = b""
    width = height = None
    while pos < len(data):
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        typ = data[pos + 4:pos + 8]
        body = data[pos + 8:pos + 8 + length]
        if typ == b"IHDR":
            width, height, depth, color = struct.unpack(">IIBB", body[:10])
            assert depth == 8 and color == 6, (depth, color)
        elif typ == b"IDAT":
            idat += body
        pos += 12 + length
    raw = zlib.decompress(idat)
    bpp = 4
    stride = width * bpp
    pixels = []
    prev = [0] * stride
    p = 0
    for _y in range(height):
        ftype = raw[p]
        p += 1
        line = list(raw[p:p + stride])
        p += stride
        for x in range(stride):
            a = line[x - bpp] if x >= bpp else 0
            b = prev[x]
            c = prev[x - bpp] if x >= bpp else 0
            if ftype == 1:
                line[x] = (line[x] + a) & 0xFF
            elif ftype == 2:
                line[x] = (line[x] + b) & 0xFF
            elif ftype == 3:
                line[x] = (line[x] + (a + b) // 2) & 0xFF
            elif ftype == 4:
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                pred = a if (pa <= pb and pa <= pc) else \
                    (b if pb <= pc else c)
                line[x] = (line[x] + pred) & 0xFF
        prev = line
        pixels.append([tuple(line[x * bpp:x * bpp + bpp])
                       for x in range(width)])
    return width, height, pixels


def _load_png_pixels(path):
    """Laedt ein RGBA-PNG als Pixelraster - bevorzugt per PIL, denn der
    Hand-Decoder (read_png) kann PILs adaptive Filter falsch rekonstruieren
    (verstreute Farbpixel). Fallback nur fuer eigene write_png-Dateien."""
    try:
        from PIL import Image
    except ImportError:
        return None
    im = Image.open(path).convert("RGBA")
    w, h = im.size
    return w, h, [[im.getpixel((x, y)) for x in range(w)] for y in range(h)]


def police_female_skin(src_path, dst_path):
    """Polizistin: leitet police_skin.png ab (reine Pixel-Operationen,
    damit der SVG-Umweg entfaellt). Haarfarbe aendern, lange Haare an
    Hinterkopf/Seiten/Strahnen, Lippen."""
    rng = random.Random(777)

    def clamp(v):
        return max(0, min(255, int(v)))

    def shade(c, f):
        return (clamp(c[0] * f), clamp(c[1] * f), clamp(c[2] * f), c[3])

    loaded = _load_png_pixels(src_path)
    if loaded is not None:
        width, height, px = loaded
    else:
        width, height, px = read_png(src_path)
    k = max(1, width // 64)             # Skalierung (64er-Basis -> hires)
    hair_old = (60, 52, 44)             # #3c342c
    hair = (110, 62, 40, 255)           # kastanie
    lips = (168, 88, 88, 255)
    skin = (242, 201, 154, 255)         # #f2c99a aus dem SVG
    for y in range(16 * k):             # Haarfarbe im Kopfstreifen tauschen
        for x in range(32 * k):
            if px[y][x][:3] == hair_old:
                px[y][x] = hair
    for y in range(12 * k, 16 * k):     # lange Haare: Seiten + Hinterkopf
        for x in range(0, 8 * k):
            px[y][x] = shade(hair, rng.uniform(0.8, 1.0))
        for x in range(16 * k, 32 * k):
            px[y][x] = shade(hair, rng.uniform(0.85, 1.05))
    for y in range(11 * k, 16 * k):     # Strahnen am Gesicht (Front 8..15)
        for x in range(8 * k, 9 * k):
            px[y][x] = shade(hair, rng.uniform(0.9, 1.05))
        for x in range(15 * k, 16 * k):
            px[y][x] = shade(hair, rng.uniform(0.8, 0.95))
    # SVG-Mundblock (#a5694a, 11..12 x 14 logisch) zu Haut machen und
    # dafuer schmale weibliche Lippen mit leichtem Laecheln zeichnen
    for y in range(14 * k, 15 * k):
        for x in range(11 * k, 13 * k):
            if px[y][x][:3] == (165, 105, 74):
                px[y][x] = shade(skin, rng.uniform(0.97, 1.02))
    for y in range(14 * k + 1, 14 * k + 3):
        for x in range(11 * k + 2, 12 * k + 2):
            px[y][x] = lips
    for x in range(11 * k, 11 * k + 2):
        px[14 * k][x] = shade(lips, 0.92)
    for x in range(12 * k + 2, 13 * k):
        px[14 * k][x] = shade(lips, 0.92)
    big = [row[:] for row in px]
    if height > 32 * k:                 # Layout unten unveraendert lassen
        pass
    write_png(dst_path, width, height, big)


def main():
    os.makedirs(NPCS, exist_ok=True)

    # Node-Texturen stammen aus tools/upgrade_city_textures.py

    sad_variants = [
        ((70, 76, 92, 255), (48, 48, 56, 255), (50, 40, 34, 255)),
        ((88, 84, 78, 255), (58, 52, 46, 255), (30, 26, 22, 255)),
        ((76, 88, 78, 255), (44, 50, 58, 255), (66, 52, 38, 255)),
        ((96, 78, 82, 255), (54, 44, 52, 255), (84, 84, 88, 255)),
        ((64, 70, 84, 255), (60, 64, 60, 255), (40, 30, 26, 255)),
    ]
    for i, (shirt, pants, hair) in enumerate(sad_variants, 1):
        character_skin(os.path.join(NPCS, "agitator_person_sad_%d.png" % i),
                       shirt=shirt, pants=pants, hair=hair, mood="sad",
                       seed=100 + i)
        character_skin(os.path.join(NPCS, "agitator_person_sad_f_%d.png" % i),
                       shirt=shirt, pants=pants, hair=hair, mood="sad",
                       seed=300 + i, female=True)
    happy_variants = [
        ((196, 122, 58, 255), (70, 60, 90, 255), (50, 40, 34, 255)),
        ((210, 170, 70, 255), (60, 90, 70, 255), (30, 26, 22, 255)),
        ((120, 160, 90, 255), (80, 70, 110, 255), (66, 52, 38, 255)),
        ((100, 140, 190, 255), (90, 80, 70, 255), (84, 84, 88, 255)),
        ((190, 100, 100, 255), (60, 70, 100, 255), (40, 30, 26, 255)),
    ]
    for i, (shirt, pants, hair) in enumerate(happy_variants, 1):
        character_skin(os.path.join(NPCS, "agitator_person_happy_%d.png" % i),
                       shirt=shirt, pants=pants, hair=hair, mood="happy",
                       seed=200 + i)
        character_skin(
            os.path.join(NPCS, "agitator_person_happy_f_%d.png" % i),
            shirt=shirt, pants=pants, hair=hair, mood="happy",
            seed=400 + i, female=True)

    # Spieler: Hoodie (dunkles Rot) + Jeans, Kapuze um den Kopf;
    # weibliche Variante in Petrol mit sichtbarem Haar und Lippen.
    player_skin(os.path.join(CORE, "agitator_player_hoodie.png"),
                hoodie=(168, 54, 48, 255), jeans=(58, 66, 92, 255),
                skin=(222, 184, 140, 255), seed=900)
    player_skin(os.path.join(CORE, "agitator_player_hoodie_f.png"),
                hoodie=(54, 120, 120, 255), jeans=(70, 62, 88, 255),
                skin=(226, 188, 148, 255), seed=901, female=True)

    # Polizistin aus der bestehenden police_skin.png ableiten
    police_female_skin(os.path.join(TAG, "police_skin.png"),
                       os.path.join(TAG, "police_skin_f.png"))

    # First-Person-Hand und Dose-mit-Hand (Issue #13)
    hand_texture(os.path.join(CORE, "agitator_hand.png"))
    spray_can_hand_texture(
        os.path.join(TAG, "spray_can_hand.png"),
        os.path.join(TAG, "spray_can.png"))

    # Maler: weisse Malerkleidung, Blau-Kombi, Muetze (Character-Skin)
    character_skin(os.path.join(TAG, "agitator_painter.png"),
                   shirt=(235, 235, 228, 255), pants=(90, 110, 150, 255),
                   hair=(52, 46, 40, 255), mood="happy", seed=500)


if __name__ == "__main__":
    main()
