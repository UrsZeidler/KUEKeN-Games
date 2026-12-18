#!/usr/bin/env python3
"""Erzeugt mods/agitator_mapgen/levels/level2.txt als "Marktviertel".

Layout (Sicht von oben, 1 Zeichen = 1 Node, Legende in
mods/agitator_mapgen/init.lua):

- Grosser Marktplatz (Asphalt, 23x23) in der Mitte, Spielerstart (P)
  im Zentrum; vier Grasecken mit Baeumen als Marktplatz-Inseln.
- 8 Radialgassen (2 breit, abwechselnd Asphalt "-" und Kopfstein ",")
  fuehren vom Platz zu allen Seiten.
- Patrouillenring: 8 Block breiter Asphaltring nahe des Kartenrands
  (Polizei- und Passanten-Spawns brauchen 5x5-Strassenzonen).
- Dazwischen Haeuserblocks (H), geschnitten von schmalen
  Kopfsteinlaenen (2 breit) und vier Gras-Innenhoefen mit Baeumen.

Nicht mit tools/gen_level_maps.py neu erzeugen (das schreibt alle drei
Level als Strassengitter) - fuer Level 2 ist dieses Skript massgeblich.
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
LEVELS_DIR = os.path.join(HERE, "..", "mods", "agitator_mapgen", "levels")

SIZE = 128
META = {"zeit": 360, "symbole": 5, "cops": 6, "passanten": 20,
        "abstand": 20, "spieler_min": 2, "spieler_max": 6}

# Patrouillenring: 8 breit, symmetrisch (127-15=112, 127-8=119)
RING_LO, RING_HI = 8, 15
RING_LO2, RING_HI2 = 112, 119
# Marktplatz 23x23, Zentrum 63/63
PLAZA_LO, PLAZA_HI = 52, 74
CENTER = 63
# Radialgassen (2 breit): (x0, x1, z0, z1, material)
GASSEN = [
    # Nord (Platzkante z=52 -> Ring z=15)
    (56, 57, 16, 51, "-"),
    (68, 69, 16, 51, ","),
    # Sued (z=75 -> Ring z=112)
    (56, 57, 76, 111, ","),
    (68, 69, 76, 111, "-"),
    # West (x=16 -> Platz x=52)
    (16, 51, 56, 57, ","),
    (16, 51, 68, 69, "-"),
    # Ost (x=75 -> Ring x=112)
    (75, 111, 56, 57, "-"),
    (75, 111, 68, 69, ","),
]
# Kopfstein-Laenen zum Aufteilen der Blocks (2 breit)
LAENEN_X = [(30, 31), (92, 93)]
LAENEN_Z = [(30, 31), (92, 93)]
# Gras-Innenhoefe (x0, x1, z0, z1) mit einem Baum
HOEFE = [(36, 39, 36, 39), (98, 101, 36, 39),
         (36, 39, 98, 101), (98, 101, 98, 101)]
# Grasecken auf dem Marktplatz (bleiben von den 5x5-Spawnzonen fern)
PLATZ_INSELN = [(53, 56, 53, 56), (70, 73, 53, 56),
                (53, 56, 70, 73), (70, 73, 70, 73)]
# Laternen (Karte-Zellen, ausserhalb der 5x5-Spawnzonen waehlen)
LANTERNEN = (
    # Marktplatz-Rand und Gassenmuendungen
    [(CENTER, PLAZA_LO), (CENTER, PLAZA_HI), (PLAZA_LO, CENTER),
     (PLAZA_HI, CENTER)]
    + [(x, PLAZA_LO) for x in (55, 58, 67, 70)]
    + [(x, PLAZA_HI) for x in (55, 58, 67, 70)]
    + [(PLAZA_LO, z) for z in (55, 58, 67, 70)]
    + [(PLAZA_HI, z) for z in (55, 58, 67, 70)]
    # Ring: Ecken und Mitten
    + [(8, 8), (8, 119), (119, 8), (119, 119),
       (CENTER, RING_LO), (CENTER, RING_HI2),
       (RING_LO, CENTER), (RING_HI2, CENTER)]
    # Ring: dazwischen (vorher dunkle Strecken, Test 2026-12-18)
    + [(x, RING_LO) for x in (21, 34, 47, 79, 92, 105)]
    + [(x, RING_HI2) for x in (21, 34, 47, 79, 92, 105)]
    + [(RING_LO, z) for z in (21, 34, 47, 79, 92, 105)]
    + [(RING_HI2, z) for z in (21, 34, 47, 79, 92, 105)]
    # Radialgassen: alle ~12 Nodes eine Laterne (Spawnpunkte freihalten)
    + [(56, 22), (56, 34), (57, 45),      # Nord-West
       (68, 22), (69, 34), (68, 45),      # Nord-Ost
       (56, 82), (56, 94), (57, 105),     # Sued-West
       (68, 82), (69, 94), (68, 105),     # Sued-Ost
       (22, 56), (34, 56), (45, 57),      # West-Nord
       (22, 68), (34, 69), (45, 68),      # West-Sued
       (82, 56), (94, 57), (105, 56),     # Ost-Nord
       (82, 68), (94, 69), (105, 68)]     # Ost-Sued
    # Kopfstein-Laenen: Kreuzungspunkte der beiden Nord-Sued-/Ost-West-
    # Laenen (vorher voellig unbeleuchtet)
    + [(30, 30), (92, 30), (30, 92), (92, 92)]
)
# Spawn-Marker im Kartenformat: "C" = Polizist, "N" = Passant (Boden
# wird wie Asphalt gebaut). Auf Asphaltzellen setzen, sonst Warnung.
# (Vom User im Kartenfile verschoben: statt 2 am Marktplatz je 1 in den
# Asphalt-Radialgassen Ost/West.)
COP_SPAWNS = [(11, 63), (116, 63),                 # Ring West/Ost
              (63, 11), (63, 116),                 # Ring Nord/Sued
              (104, 56), (40, 68)]                 # Radialgassen Ost/West
PASSANT_SPAWNS = (
    # Marktplatz: Kreuz um den Startpunkt
    [(58, 63), (68, 63), (63, 58), (63, 68)]
    # je ein Marker in den vier Asphalt-Radialgassen
    + [(56, 30), (95, 56), (68, 95), (30, 68)]
    # Ring, verteilt
    + [(12, 20), (20, 12), (116, 20), (108, 12),
       (12, 108), (20, 116), (116, 108), (108, 116)]
    + [(63, 12), (116, 60), (67, 116), (12, 67)])


def build_map():
    g = [["." for _ in range(SIZE)] for _ in range(SIZE)]

    def rect(x0, x1, z0, z1, ch):
        for z in range(z0, z1 + 1):
            for x in range(x0, x1 + 1):
                g[z][x] = ch

    # Rand
    for i in range(SIZE):
        g[0][i] = g[SIZE - 1][i] = "#"
        g[i][0] = g[i][SIZE - 1] = "#"

    # Patrouillenring
    rect(RING_LO, RING_HI2, RING_LO, RING_HI, "-")
    rect(RING_LO, RING_HI2, RING_HI2 - 7, RING_HI2, "-")
    rect(RING_LO, RING_HI, RING_LO, RING_HI2, "-")
    rect(RING_HI2 - 7, RING_HI2, RING_LO, RING_HI2, "-")

    # Haeuserblocks: alles zwischen Ring und Rand als H vorbefuellen,
    # Platz und Gassen darunter wieder freistechen
    rect(RING_HI + 1, RING_LO2 - 1, RING_HI + 1, RING_LO2 - 1, "H")

    # Kopfstein-Laenen (nur H ueberschreiben)
    for x0, x1 in LAENEN_X:
        for z in range(RING_HI + 1, RING_LO2):
            for x in (x0, x1):
                if g[z][x] == "H":
                    g[z][x] = ","
    for z0, z1 in LAENEN_Z:
        for x in range(RING_HI + 1, RING_LO2):
            for z in (z0, z1):
                if g[z][x] == "H":
                    g[z][x] = ","

    # Gras-Innenhoefe mit Baum
    for x0, x1, z0, z1 in HOEFE:
        rect(x0, x1, z0, z1, "G")
        g[z0][x0] = "T"

    # Marktplatz
    rect(PLAZA_LO, PLAZA_HI, PLAZA_LO, PLAZA_HI, "-")
    for x0, x1, z0, z1 in PLATZ_INSELN:
        rect(x0, x1, z0, z1, "G")
        g[z0][x0] = "T"

    # Radialgassen
    for x0, x1, z0, z1, ch in GASSEN:
        rect(x0, x1, z0, z1, ch)

    # Laternen
    for x, z in LANTERNEN:
        g[z][x] = "L"

    # Spawn-Marker (nur auf Asphaltzellen; Laternen haben Vorrang)
    for x, z in COP_SPAWNS:
        if g[z][x] == "-":
            g[z][x] = "C"
        else:
            print("WARNUNG: C-Marker (%d,%d) keine Asphaltzelle (%s)"
                  % (x, z, g[z][x]))
    for x, z in PASSANT_SPAWNS:
        if g[z][x] == "-":
            g[z][x] = "N"
        else:
            print("WARNUNG: N-Marker (%d,%d) keine Asphaltzelle (%s)"
                  % (x, z, g[z][x]))

    # Spielerstart
    g[CENTER][CENTER] = "P"
    return g


def main():
    g = build_map()
    lines = ["! zeit: %d" % META["zeit"],
             "! symbole: %d" % META["symbole"],
             "! cops: %d" % META["cops"],
             "! passanten: %d" % META["passanten"],
             "! abstand: %d" % META["abstand"],
             "! spieler_min: %d" % META["spieler_min"],
             "! spieler_max: %d" % META["spieler_max"]]
    lines += ["".join(row) for row in g]
    path = os.path.join(LEVELS_DIR, "level2.txt")
    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")
    print("schrieb", path)


if __name__ == "__main__":
    main()
