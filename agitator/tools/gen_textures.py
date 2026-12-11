#!/usr/bin/env python3
"""Erzeugt die simplen Textur-PNGs fuer das Agitator-Spiel (ohne PIL):
Nodes als geflammte Farbflaechen, Passanten als 16x32-Pixel-Sprites.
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


def person_texture(path, body, hair, mood):
    """16x32 Sprite: Kopf, Koerper, Beine. mood aendert Mund + Haltungsfarbe."""
    w, h = 16, 32
    px = [[(0, 0, 0, 0)] * w for _ in range(h)]

    def rect(x0, y0, x1, y1, color):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                px[y][x] = color

    def dot(x, y, color):
        px[y][x] = color

    skin = (222, 184, 140, 255)
    rect(5, 2, 10, 8, skin)                 # Kopf
    rect(4, 1, 11, 3, hair)                 # Haare
    rect(5, 8, 10, 18, body)                # Torso
    rect(3, 9, 4, 15, body)                 # Arm links
    rect(11, 9, 12, 15, body)               # Arm rechts
    rect(6, 19, 7, 28, (40, 40, 60, 255))   # Bein links
    rect(8, 19, 9, 28, (40, 40, 60, 255))   # Bein rechts
    rect(5, 29, 7, 30, (20, 20, 20, 255))   # Schuhe
    rect(8, 29, 10, 30, (20, 20, 20, 255))
    if mood == "sad":
        # haengende Mundwinkel, leicht gebeugt (Kopf tiefer)
        dot(6, 7, (60, 40, 30, 255))
        dot(9, 7, (60, 40, 30, 255))
        dot(7, 8, (60, 40, 30, 255))
        dot(8, 8, (60, 40, 30, 255))
        dot(6, 5, (20, 20, 30, 255))
        dot(9, 5, (20, 20, 30, 255))
    else:
        # laechelnd, Arme angehoben
        dot(6, 6, (60, 40, 30, 255))
        dot(9, 6, (60, 40, 30, 255))
        dot(7, 7, (60, 40, 30, 255))
        dot(8, 7, (60, 40, 30, 255))
        rect(2, 7, 3, 8, body)
        rect(12, 7, 13, 8, body)
    write_png(path, w, h, px)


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

    person_texture(os.path.join(NPCS, "agitator_person_sad.png"),
                   (70, 76, 92, 255), (50, 40, 34, 255), "sad")
    person_texture(os.path.join(NPCS, "agitator_person_happy.png"),
                   (190, 120, 60, 255), (50, 40, 34, 255), "happy")


if __name__ == "__main__":
    main()
