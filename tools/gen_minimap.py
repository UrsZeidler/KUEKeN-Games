#!/usr/bin/env python3
"""Erzeugt die Karten-Texturen fuer die HUD-UEbersichtskarte (ohne PIL):

- mods/agitator_mapgen/textures/agitator_mapgen_minimap_level<N>.png:
  Draufsicht auf das
  Level aus der Textkarte levels/level<N>.txt (3 px je Node).
- mods/agitator_core/textures/agitator_core_minimap_dot_{self,police,player,tag}.png:
  Markierungen fuer die eigene Position, Polizisten und andere Spieler.

Alle PNGs werden im selben RGBA-Format geschrieben wie die uebrigen
Spiel-Texturen (write_png aus gen_textures.py, im Spiel geladen).

Aufruf: python3 tools/gen_minimap.py  (aus agitator/ oder agitator/tools/)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from gen_textures import write_png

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
    "C": (74, 74, 80),      # Polizisten-Spawn (Asphalt + Marker)
    "N": (74, 74, 80),      # Passanten-Spawn (Asphalt + Marker)
    "G": (95, 158, 86),     # Gras
    "H": (128, 96, 74),     # Haus
    "S": (196, 148, 104),   # Spruehwand
    "T": (58, 132, 58),     # Baum
    "L": (238, 214, 120),   # Laterne
    "P": (90, 150, 235),    # Spieler-Spawn
}
FALLBACK = PALETTE["."]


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
        prow = []
        for x in range(w):
            color = PALETTE.get(row[x] if x < len(row) else ".", FALLBACK)
            rgba = (color[0], color[1], color[2], 255)
            prow.extend([rgba] * PPN)
        for _ in range(PPN):
            pixels.append(list(prow))
    write_png(dst, width, height, pixels)


def render_dot(path, center, border):
    """9x9-Markierung: gefuellter Kreis mit dunklem Rand."""
    size = 9
    cx = cy = (size - 1) / 2.0
    pixels = []
    for y in range(size):
        row = []
        for x in range(size):
            d2 = (x - cx) ** 2 + (y - cy) ** 2
            if d2 <= 2.5 ** 2:
                color = border if d2 > 1.7 ** 2 else center
                row.append((color[0], color[1], color[2], 255))
            else:
                row.append((0, 0, 0, 0))
        pixels.append(row)
    write_png(path, size, size, pixels)


def main():
    os.makedirs(MAPGEN_TEX, exist_ok=True)
    for n in range(1, 65):
        src = os.path.join(LEVELS, f"level{n}.txt")
        if not os.path.exists(src):
            break
        render_map(src, os.path.join(MAPGEN_TEX,
            f"agitator_mapgen_minimap_level{n}.png"))
    render_dot(os.path.join(CORE_TEX, "agitator_core_minimap_dot_self.png"),
               (255, 255, 255), (60, 60, 60))
    render_dot(os.path.join(CORE_TEX, "agitator_core_minimap_dot_police.png"),
               (225, 45, 45), (120, 20, 20))
    render_dot(os.path.join(CORE_TEX, "agitator_core_minimap_dot_player.png"),
               (70, 185, 255), (25, 80, 120))
    render_dot(os.path.join(CORE_TEX, "agitator_core_minimap_dot_tag.png"),
               (225, 80, 220), (105, 25, 100))


if __name__ == "__main__":
    main()
