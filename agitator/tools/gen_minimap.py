#!/usr/bin/env python3
"""Erzeugt die Karten-Texturen fuer die HUD-UEbersichtskarte (ohne PIL):

- mods/agitator_mapgen/textures/minimap_level<N>.png: Draufsicht auf das
  Level aus der Textkarte levels/level<N>.txt (3 px je Node).
- mods/agitator_core/textures/minimap_dot_{self,police,player}.png:
  Markierungen fuer die eigene Position, Polizisten und andere Spieler.

Aufruf: python3 tools/gen_minimap.py  (aus agitator/ oder agitator/tools/)
"""
import os
import struct
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.dirname(HERE)
MAPGEN_TEX = os.path.join(GAME, "mods", "agitator_mapgen", "textures")
CORE_TEX = os.path.join(GAME, "mods", "agitator_core", "textures")
LEVELS = os.path.join(GAME, "mods", "agitator_mapgen", "levels")

PPN = 3  # Pixel je Node

# Farbpalette (RGB), passt zu den Node-Texturen von agitator_nodes
PALETTE = {
    "#": (55, 55, 62),      # Perimeter-Mauer
    ".": (168, 168, 168),   # Buergersteig
    ",": (176, 170, 156),   # Platz
    "X": (120, 118, 110),   # Pflaster-Rand
    "-": (74, 74, 80),      # Strasse (Asphalt)
    "G": (95, 158, 86),     # Gras
    "H": (128, 96, 74),     # Haus
    "S": (196, 148, 104),   # Spruehwand
    "T": (58, 132, 58),     # Baum
    "L": (238, 214, 120),   # Laterne
    "P": (90, 150, 235),    # Spieler-Spawn
}
FALLBACK = PALETTE["."]


def write_png(path, width, height, rows, ctype=2):
    # 2 = RGB (3 Byte je Pixel), 6 = RGBA (4 Byte); rows: flache Listen
    # mit je width * (3 oder 4) Werten
    raw = b""
    for row in rows:
        raw += b"\x00" + bytes(row)
    def chunk(typ, data):
        c = typ + data
        return struct.pack(">I", len(data)) + c + struct.pack(">I", zlib.crc32(c))
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, ctype, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    print("schrieb", path, f"{width}x{height}")


def read_level(path):
    """Liest eine Level-Textkarte (gleiches Format wie agitator_mapgen)."""
    rows = []
    with open(path, "r") as fh:
        for raw in fh:
            line = raw.rstrip("\r\n")
            if line.startswith("!"):
                continue
            line = line.strip()
            if line.startswith('"'):
                line = line.strip('"').rstrip(",").strip()
            if line:
                rows.append(line)
    return rows


def render_map(src, dst):
    rows = read_level(src)
    if not rows:
        print("ueberspringe", src, "(keine Zeilen)")
        return
    w = max(len(r) for r in rows)
    h = len(rows)
    width, height = w * PPN, h * PPN
    pixels = []
    for z in range(h):
        row = rows[z]
        line = []
        for x in range(w):
            color = PALETTE.get(row[x] if x < len(row) else ".", FALLBACK)
            line.extend(color * PPN)
        for _ in range(PPN):
            pixels.append(line)
    write_png(dst, width, height, pixels, ctype=2)


def render_dot(path, center, border):
    """9x9-Markierung: gefuellter Kreis mit dunklem Rand."""
    size = 9
    cx = cy = (size - 1) / 2.0
    pixels = []
    for y in range(size):
        line = []
        for x in range(size):
            d2 = (x - cx) ** 2 + (y - cy) ** 2
            if d2 <= 2.5 ** 2:
                color = border if d2 > 1.7 ** 2 else center
                line.extend(color + (255,))
            else:
                line.extend((0, 0, 0, 0))
        pixels.append(line)
    write_png(path, size, size, pixels, ctype=6)


def main():
    os.makedirs(MAPGEN_TEX, exist_ok=True)
    for n in range(1, 65):
        src = os.path.join(LEVELS, f"level{n}.txt")
        if not os.path.exists(src):
            break
        render_map(src, os.path.join(MAPGEN_TEX, f"minimap_level{n}.png"))
    render_dot(os.path.join(CORE_TEX, "minimap_dot_self.png"),
               (255, 255, 255), (60, 60, 60))
    render_dot(os.path.join(CORE_TEX, "minimap_dot_police.png"),
               (225, 45, 45), (120, 20, 20))
    render_dot(os.path.join(CORE_TEX, "minimap_dot_player.png"),
               (70, 185, 255), (25, 80, 120))


if __name__ == "__main__":
    main()
