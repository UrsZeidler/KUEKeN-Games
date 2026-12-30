#!/usr/bin/env python3
"""Erzeugt die Karten-Texturen fuer die HUD-UEbersichtskarte (ohne PIL):

- mods/agitator_mapgen/textures/agitator_mapgen_minimap_level<N>.png:
  Draufsicht auf das
  Level aus der Textkarte levels/level<N>.txt (3 px je Node).
- mods/agitator_core/textures/agitator_core_minimap_dot_{self,police,player,tag}.png:
  Markierungen fuer die eigene Position, Polizisten und andere Spieler.

Alle PNGs werden im selben RGBA-Format geschrieben wie die uebrigen
Spiel-Texturen (write_png aus gen_textures.py, im Spiel geladen).

Aufruf (Repo-Root): python3 tools/gen_minimap.py
"""
import os
import re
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
    "n": (74, 74, 80),
    "G": (95, 158, 86),     # Gras
    "h": (120, 110, 92),
    "k": (120, 110, 92),
    "H": (128, 96, 74),     # Haus
    "F": (128, 96, 74),
    "R": (35, 35, 38),
    "R_rim": (128, 96, 74),
    "S": (196, 148, 104),   # Spruehwand
    "T": (58, 132, 58),     # Baum
    "L": (238, 214, 120),   # Laterne
    "l": (238, 214, 120),
    "P": (90, 150, 235),    # Spieler-Spawn
    "Z": (60, 68, 78),      # Stadionzaun
    "Q": (60, 68, 78), "q": (60, 68, 78),
    "1": (88, 88, 86), "2": (96, 96, 94), "3": (104, 104, 102),
    "4": (112, 112, 110), "5": (120, 120, 118), "6": (128, 128, 126),
    "7": (96, 94, 90), "8": (108, 106, 102), "9": (120, 118, 114),
    "a": (132, 130, 126), "b": (144, 142, 138), "c": (156, 154, 150),
    "U": (105, 105, 102),
    "d": (70, 70, 68), "e": (76, 76, 74), "f": (82, 82, 80),
    "g": (88, 88, 86), "i": (94, 94, 92), "j": (100, 100, 98),
}

# Issue #104: Minimap-Farben pro Level-Skin. Die Karten-Zeichen behalten
# ihre Funktion, nur die Material-Farben aendern sich (Spiegelung der
# SKINS-Tabelle in mods/agitator_mapgen/init.lua). Unbekannte Skins
# fallen auf die Default-Palette zurueck.
INDUSTRIE_PALETTE = {
    "#": (55, 55, 62),      # Perimeter-Mauer (unveraendert)
    ".": (160, 160, 154),   # Betonplatten (agitator_concrete)
    ",": (69, 65, 60),      # Schotterhof (agitator_gravel)
    "X": (96, 90, 82),      # Schotter-Rand (etwas heller, Kante sichtbar)
    "-": (74, 74, 80),      # Strasse (Asphalt, unveraendert)
    "C": (74, 74, 80),      # Polizisten-Spawn (Asphalt)
    "N": (74, 74, 80),      # Passanten-Spawn (Asphalt)
    "G": (95, 158, 86),     # Gras (unveraendert)
    "h": (45, 42, 38),
    "k": (45, 42, 38),
    "H": (122, 59, 46),     # Fabrikfassade Klinker (agitator_factory_wall)
    "F": (122, 59, 46),
    "R": (35, 35, 38),
    "R_rim": (122, 59, 46),
    "S": (107, 112, 120),   # Hallentor Metall (agitator_gate_metal)
    "T": (58, 132, 58),     # Baum (unveraendert)
    "L": (238, 214, 120),   # Laterne (unveraendert)
    "P": (90, 150, 235),    # Spieler-Spawn: funktionaler Marker, bleibt
                            # wie im Default-Skin blau (Review PR #105 P3)
}

PLATTENBAU_PALETTE = {
    **PALETTE,
    ".": (168, 168, 162),
    ",": (176, 174, 166),
    "H": (140, 132, 120),
    "F": (140, 132, 120),
    "S": (210, 150, 90),
}

STADION_PALETTE = {
    **PALETTE,
    ".": (160, 160, 154),
    ",": (160, 160, 154),
    "-": (128, 128, 124),
    "C": (128, 128, 124),
    "N": (128, 128, 124),
    "n": (128, 128, 124),
    "Z": (60, 68, 78),
    "S": (205, 205, 198),
    "1": (88, 88, 86), "2": (96, 96, 94), "3": (104, 104, 102),
    "4": (112, 112, 110), "5": (120, 120, 118), "6": (128, 128, 126),
    "7": (96, 94, 90), "8": (108, 106, 102), "9": (120, 118, 114),
    "a": (132, 130, 126), "b": (144, 142, 138), "c": (156, 154, 150),
    "U": (105, 105, 102),
    "d": (70, 70, 68), "e": (76, 76, 74), "f": (82, 82, 80),
    "g": (88, 88, 86), "i": (94, 94, 92), "j": (100, 100, 98),
}

MALL_PALETTE = {
    **PALETTE,
    ".": (110, 125, 135),
    ",": (110, 125, 135),
    "-": (110, 125, 135),
    "C": (110, 125, 135),
    "N": (110, 125, 135),
    "A": (25, 80, 150),
    "E": (100, 130, 140),
    "G": (230, 230, 220),
    "u": (210, 145, 70),
    "M": (215, 218, 220),
    "W": (140, 210, 225),
    "V": (255, 235, 165),
    "O": (210, 80, 160),
    "S": (45, 135, 145),
    "B": (145, 95, 55),
    "I": (255, 255, 235),
    "J": (255, 190, 80),
}


def mall_light_at(x, z, char):
    if char not in "-PCNu" or x % 2 != 0 or z % 2 != 0:
        return None
    return "J" if ((x // 2) * 3 + (z // 2) * 5) % 8 == 1 else "I"


SKIN_PALETTES = {
    "default": PALETTE,
    "industrie": INDUSTRIE_PALETTE,
    "altstadt": PALETTE,
    "plattenbau": PLATTENBAU_PALETTE,
    "stadion": STADION_PALETTE,
    "mall": MALL_PALETTE,
}


def read_skin(path):
    """Liest die '! skin:'-Angabe einer Level-Datei (None/leer = Default).

    Spiegelt das Meta-Parsing in mods/agitator_mapgen/init.lua
    (parse_level_file): '!'-Zeilen gelten nur VOR der ersten
    Kartenzeile; ab dort ist Schluss - im Spiel waere ein spaeteres
    '! skin:' eine gemeldete Anomalie und kein Meta-Eintrag. Wiederholte
    Skin-Header ueberschreiben sich wie durch meta[k] = v in Lua; der
    letzte Wert vor der ersten Kartenzeile gewinnt (Review PR #105).
    """
    skin = None
    with open(path, "r") as fh:
        for raw in fh:
            line = raw.rstrip("\r\n")
            if line.startswith("!"):
                m = re.match(r"!\s*skin\s*:\s*(.*?)\s*$", line)
                if m:
                    skin = m.group(1)
            elif line.strip() != "":
                break  # erste Kartenzeile: ab hier gilt kein Meta mehr
    return skin


def palette_for(skin):
    """Palette zum Skin-Namen; unbekannt/None -> Default + Hinweis."""
    if skin is None or skin == "":
        return PALETTE
    pal = SKIN_PALETTES.get(skin)
    if pal is None:
        print("warnung: unbekannter Skin %r, Default-Palette" % skin)
        return PALETTE
    return pal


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


def draw_chimneys(pixels, rows, pal):
    height = len(rows)
    width = max(len(row) for row in rows)
    for z, row in enumerate(rows):
        for x, char in enumerate(row):
            if char != "R":
                continue
            for dz in range(-4, 5):
                for dx in range(-4, 5):
                    d2 = dx * dx + dz * dz
                    nx, nz = x + dx, z + dz
                    if d2 > 16 or not (0 <= nx < width and 0 <= nz < height):
                        continue
                    color = pal["R"] if d2 <= 4 else pal["R_rim"]
                    rgba = (color[0], color[1], color[2], 255)
                    for py in range(nz * PPN, (nz + 1) * PPN):
                        for px in range(nx * PPN, (nx + 1) * PPN):
                            pixels[py][px] = rgba


def render_map(src, dst):
    rows = read_level(src)
    if not rows:
        print("ueberspringe", src, "(keine Zeilen)")
        return
    skin = read_skin(src)
    pal = palette_for(skin)
    fallback = pal["."]
    w = max(len(r) for r in rows)
    h = len(rows)
    width, height = w * PPN, h * PPN
    pixels = []
    for z in range(h):
        row = rows[z]
        prow = []
        for x in range(w):
            char = row[x] if x < len(row) else "."
            color = pal.get(char, fallback)
            if skin == "mall":
                light = mall_light_at(x, z, char)
                if light is not None:
                    color = pal[light]
            rgba = (color[0], color[1], color[2], 255)
            prow.extend([rgba] * PPN)
        for _ in range(PPN):
            pixels.append(list(prow))
    draw_chimneys(pixels, rows, pal)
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
    os.makedirs(CORE_TEX, exist_ok=True)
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
