#!/usr/bin/env python3
"""Erzeugt die Textur-PNGs fuer das Agitator-Spiel (ohne PIL):
Nodes als geflammte Farbflaechen, Passanten als 64x32-Skins im klassischen
Minecraft-Layout (passend zu models/character.b3d, wie im Amenaza-Beispiel).
Aufruf: python3 tools/gen_textures.py  (aus agitator/ oder agitator/tools/)
"""
import os
import struct
import zlib
import random

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.dirname(HERE)
NODES = os.path.join(GAME, "mods", "agitator_nodes", "textures")
NPCS = os.path.join(GAME, "mods", "agitator_npcs", "textures")
CORE = os.path.join(GAME, "mods", "agitator_core", "textures")
TAG = os.path.join(GAME, "mods", "tag_agitator", "textures")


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


def noise_texture(path, base, variance, size=16, seed=1, blotches=None):
    rng = random.Random(seed)
    def clamp(v):
        return max(0, min(255, int(v)))
    pixels = []
    for _y in range(size):
        row = []
        for _x in range(size):
            n = rng.uniform(-variance, variance)
            row.append((clamp(base[0] + n), clamp(base[1] + n),
                        clamp(base[2] + n), 255))
        pixels.append(row)
    if blotches:
        for color, count in blotches:
            for _ in range(count):
                x, y = rng.randrange(size), rng.randrange(size)
                pixels[y][x] = color
    write_png(path, size, size, pixels)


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
        for y in range(9, 16):
            for x in range(24, 32):                 # Hinterkopf
                px[y][x] = shade(hair, rng.uniform(0.85, 1.05))
        for y in range(13, 16):                     # Seiten (Bob-Look)
            for x in range(0, 8):
                px[y][x] = shade(hair, rng.uniform(0.8, 1.0))
            for x in range(16, 24):
                px[y][x] = shade(hair, rng.uniform(0.9, 1.1))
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

    # Auf 64x64 erweitern: Das person.b3d-Modell (police.b3d-Geometrie)
    # sampelt per UV nur die obere Bildhaelfte (v in [0, 0.5]) - das
    # klassische 64x32-Layout liegt also in den Zeilen 0..31, unten transparent.
    big = [row[:] + [(0, 0, 0, 0)] * 0 for row in px] + [[(0, 0, 0, 0)] * 64 for _ in range(32)]
    write_png(path, 64, 64, big)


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

    # person.b3d sampelt nur die obere Bildhaelfte (v in [0, 0.5])
    big = [row[:] for row in px] + [[(0, 0, 0, 0)] * 64 for _ in range(32)]
    write_png(path, 64, 64, big)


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
                pa, pb, pc = abs(a - c), abs(b - c), abs(a + b - 2 * c)
                pred = a if (pa <= pb and pa <= pc) else \
                    (b if pb <= pc else c)
                line[x] = (line[x] + pred) & 0xFF
        prev = line
        pixels.append([tuple(line[x * bpp:x * bpp + bpp])
                       for x in range(width)])
    return width, height, pixels


def police_female_skin(src_path, dst_path):
    """Polizistin: leitet police_skin.png ab (reine Pixel-Operationen,
    damit der SVG-Umweg entfaellt). Haarfarbe aendern, lange Haare an
    Hinterkopf/Seiten/Strahnen, Lippen."""
    rng = random.Random(777)

    def clamp(v):
        return max(0, min(255, int(v)))

    def shade(c, f):
        return (clamp(c[0] * f), clamp(c[1] * f), clamp(c[2] * f), c[3])

    width, height, px = read_png(src_path)
    hair_old = (60, 52, 44)             # #3c342c
    hair = (110, 62, 40, 255)           # kastanie
    lips = (168, 88, 88, 255)
    for y in range(16):                 # Haarfarbe im Kopfstreifen tauschen
        for x in range(32):
            if px[y][x][:3] == hair_old:
                px[y][x] = hair
    for y in range(12, 16):             # lange Haare: Seiten + Hinterkopf
        for x in range(0, 8):
            px[y][x] = shade(hair, rng.uniform(0.8, 1.0))
        for x in range(16, 32):
            px[y][x] = shade(hair, rng.uniform(0.85, 1.05))
    for y in range(11, 16):             # Strahnen am Gesicht (Front 8..15)
        px[y][8] = shade(hair, rng.uniform(0.9, 1.05))
        px[y][15] = shade(hair, rng.uniform(0.8, 0.95))
    px[14][11] = lips
    px[14][12] = lips
    big = [row[:] for row in px]
    if height > 32:                     # Layout unten unveraendert lassen
        pass
    write_png(dst_path, width, height, big)


def main():
    os.makedirs(NODES, exist_ok=True)
    os.makedirs(NPCS, exist_ok=True)

    noise_texture(os.path.join(NODES, "agitator_asphalt.png"),
                  (52, 52, 56), 10, seed=11,
                  blotches=[((70, 70, 74, 255), 6), ((38, 38, 42, 255), 6)])
    noise_texture(os.path.join(NODES, "agitator_sidewalk.png"),
                  (140, 136, 128), 8, seed=22,
                  blotches=[((120, 116, 108, 255), 10)])
    noise_texture(os.path.join(NODES, "agitator_facade.png"),
                  (158, 84, 60), 12, seed=33,
                  blotches=[((120, 60, 44, 255), 8), ((180, 100, 74, 255), 8)])
    noise_texture(os.path.join(NODES, "agitator_facade2.png"),
                  (168, 150, 118), 10, seed=44,
                  blotches=[((140, 124, 96, 255), 10)])
    noise_texture(os.path.join(NODES, "agitator_wall.png"),
                  (86, 88, 92), 8, seed=55,
                  blotches=[((70, 72, 76, 255), 8)])
    noise_texture(os.path.join(NODES, "agitator_courtyard.png"),
                  (92, 120, 70), 14, seed=66,
                  blotches=[((78, 104, 58, 255), 12)])
    noise_texture(os.path.join(NODES, "agitator_street_line.png"),
                  (200, 190, 120), 6, seed=77)
    noise_texture(os.path.join(NODES, "agitator_base.png"),
                  (46, 44, 42), 6, seed=88)

    # Altstadt-Detailnodes (Amenaza-Stil)
    noise_texture(os.path.join(NODES, "agitator_curb.png"),
                  (168, 164, 154), 7, seed=91,
                  blotches=[((150, 146, 136, 255), 8)])
    noise_texture(os.path.join(NODES, "agitator_cobble.png"),
                  (118, 116, 112), 12, seed=92,
                  blotches=[((96, 94, 90, 255), 30), ((136, 134, 128, 255), 20),
                            ((84, 82, 78, 255), 10)])
    noise_texture(os.path.join(NODES, "agitator_cobble_trim.png"),
                  (146, 142, 134), 10, seed=93,
                  blotches=[((124, 120, 112, 255), 20),
                            ((164, 160, 150, 255), 12)])
    noise_texture(os.path.join(NODES, "agitator_window.png"),
                  (42, 52, 72), 8, seed=94,
                  blotches=[((96, 92, 84, 255), 14), ((60, 70, 92, 255), 8)])
    noise_texture(os.path.join(NODES, "agitator_window_lit.png"),
                  (244, 204, 122), 10, seed=95,
                  blotches=[((255, 224, 150, 255), 6),
                            ((96, 92, 84, 255), 12)])
    noise_texture(os.path.join(NODES, "agitator_cornice.png"),
                  (186, 180, 168), 7, seed=96,
                  blotches=[((160, 154, 142, 255), 10)])
    noise_texture(os.path.join(NODES, "agitator_wall_cream.png"),
                  (202, 186, 142), 9, seed=97,
                  blotches=[((180, 164, 120, 255), 8)])
    noise_texture(os.path.join(NODES, "agitator_wall_ochre.png"),
                  (192, 142, 82), 10, seed=98,
                  blotches=[((168, 120, 66, 255), 8)])
    noise_texture(os.path.join(NODES, "agitator_wall_terra.png"),
                  (172, 92, 72), 10, seed=99,
                  blotches=[((146, 74, 58, 255), 8)])
    noise_texture(os.path.join(NODES, "agitator_wall_slate.png"),
                  (112, 118, 130), 9, seed=100,
                  blotches=[((92, 98, 110, 255), 8)])
    noise_texture(os.path.join(NODES, "agitator_rusticated.png"),
                  (132, 126, 114), 16, seed=101,
                  blotches=[((106, 100, 90, 255), 24),
                            ((154, 148, 134, 255), 12)])
    noise_texture(os.path.join(NODES, "agitator_roof.png"),
                  (88, 64, 58), 10, seed=102,
                  blotches=[((70, 50, 46, 255), 14), ((104, 78, 68, 255), 10)])
    noise_texture(os.path.join(NODES, "agitator_lantern_post.png"),
                  (44, 44, 50), 6, seed=103,
                  blotches=[((34, 34, 40, 255), 8)])
    noise_texture(os.path.join(NODES, "agitator_lantern_on.png"),
                  (255, 222, 140), 12, seed=104)
    noise_texture(os.path.join(NODES, "agitator_grass.png"),
                  (94, 142, 72), 14, seed=105,
                  blotches=[((80, 126, 60, 255), 16),
                            ((110, 158, 84, 255), 10)])
    noise_texture(os.path.join(NODES, "agitator_tree_trunk.png"),
                  (94, 66, 46), 10, seed=106,
                  blotches=[((76, 52, 36, 255), 10)])
    noise_texture(os.path.join(NODES, "agitator_tree_leaves.png"),
                  (62, 112, 52), 16, seed=107,
                  blotches=[((50, 94, 42, 255), 20), ((78, 130, 62, 255), 14)])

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

    # Maler: weisse Malerkleidung, Blau-Kombi, Muetze (Character-Skin)
    character_skin(os.path.join(TAG, "agitator_painter.png"),
                   shirt=(235, 235, 228, 255), pants=(90, 110, 150, 255),
                   hair=(52, 46, 40, 255), mood="happy", seed=500)


if __name__ == "__main__":
    main()
