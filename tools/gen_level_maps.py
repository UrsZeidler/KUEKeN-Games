#!/usr/bin/env python3
"""Erzeugt die Level-Karten mods/agitator_mapgen/levels/level<N>.txt.

Die Textdateien sind die Quelle fuer den Mapgen (Sicht von oben,
1 Zeichen = 1 Node, Legende siehe mods/agitator_mapgen/init.lua).
Dieses Skript schreibt das Stadtviertel als Level 2 und das Nachtlevel
als Level 4. Die Varianten-Indizes 1 und 3 bleiben fuer Meta und Zufall
erhalten, damit beide Bestandslevel beim Shift byteidentisch bleiben.
Zum Anpassen: Werte unten aendern und das Skript neu ausfuehren.
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
LEVELS_DIR = os.path.join(HERE, "..", "mods", "agitator_mapgen", "levels")

SIZE = 128
STREETS = [(12, 18), (60, 66), (106, 112)]
META = {
    1: {"zeit": 300, "symbole": 4, "cops": 5, "passanten": 15,
        "abstand": 20, "spieler_min": 1, "spieler_max": 4, "seed": 1},
    3: {"zeit": 420, "symbole": 6, "cops": 10, "passanten": 28,
        "abstand": 20, "spieler_min": 3, "spieler_max": 8, "seed": 3,
        "tageszeit": 0.95, "polizei_tempo": 2.6},
}
SPAWN = (75, 76)  # im zentralen Platz


def in_street(v):
    return any(a <= v <= b for a, b in STREETS)


def block_areas():
    xs, last = [], 1
    for a, b in STREETS:
        xs.append((last, a - 1))
        last = b + 1
    xs.append((last, SIZE - 2))
    return [(x0, z0, x1, z1) for (x0, x1) in xs for (z0, z1) in xs]


class LCG:
    def __init__(self, seed):
        self.s = seed % 2147483647

    def __call__(self, n):
        self.s = (self.s * 1103515245 + 12345) % 2147483647
        return self.s % n


def make_level(index):
    rng = LCG(index * 1000003 + 12345)
    g = [["."] * SIZE for _ in range(SIZE)]

    for z in range(SIZE):
        for x in range(SIZE):
            if in_street(x) or in_street(z):
                g[z][x] = "-"

    for (x0, z0, x1, z1) in block_areas():
        cx, cz = (x0 + x1) // 2, (z0 + z1) // 2
        if x0 <= SPAWN[0] <= x1 and z0 <= SPAWN[1] <= z1:
            # zentraler Platz: Pflaster mit Randring, Laternen, Baeume
            for z in range(z0, z1 + 1):
                for x in range(x0, x1 + 1):
                    g[z][x] = ","
            for x in range(x0, x1 + 1):
                g[z0][x] = g[z1][x] = "X"
            for z in range(z0, z1 + 1):
                g[z][x0] = g[z][x1] = "X"
            for dx, dz in ((-3, -3), (3, -3), (-3, 3), (3, 3)):
                if x0 < cx + dx < x1 and z0 < cz + dz < z1:
                    g[cz + dz][cx + dx] = "T"
            g[SPAWN[1]][SPAWN[0]] = "P"
            continue
        # grosse Blocks per Kopfsteinpflaster-Gassen (3 breit) teilen
        sub = [(x0, z0, x1, z1)]
        while sub:
            bx0, bz0, bx1, bz1 = sub.pop(0)
            w, d = bx1 - bx0, bz1 - bz0
            mx, mz = bx0 + w // 2, bz0 + d // 2
            if w > 24 and d > 24:
                for z in range(bz0, bz1 + 1):
                    for x in range(mx - 1, mx + 2):
                        g[z][x] = ","
                for x in range(bx0, bx1 + 1):
                    for z in range(mz - 1, mz + 2):
                        g[z][x] = ","
                sub += [(bx0, bz0, mx - 2, mz - 2), (mx + 2, bz0, bx1, mz - 2),
                        (bx0, mz + 2, mx - 2, bz1), (mx + 2, mz + 2, bx1, bz1)]
            elif w > 24:
                for z in range(bz0, bz1 + 1):
                    for x in range(mx - 1, mx + 2):
                        g[z][x] = ","
                sub += [(bx0, bz0, mx - 2, bz1), (mx + 2, bz0, bx1, bz1)]
            elif d > 24:
                for x in range(bx0, bx1 + 1):
                    for z in range(mz - 1, mz + 2):
                        g[z][x] = ","
                sub += [(bx0, bz0, bx1, mz - 2), (bx0, mz + 2, bx1, bz1)]
            else:
                inset = 3 if (w > 16 and d > 16) else 2
                hx0, hz0, hx1, hz1 = bx0 + inset, bz0 + inset, bx1 - inset, bz1 - inset
                if hx1 - hx0 < 3 or hz1 - hz0 < 3:
                    continue
                kind = rng(10)
                if kind == 9:
                    # Park: Gras, Kreuzwege, Hecke (H-Ring), Baeume
                    for z in range(hz0, hz1 + 1):
                        for x in range(hx0, hx1 + 1):
                            g[z][x] = "G"
                    pm = (hz0 + hz1) // 2
                    for x in range(hx0, hx1 + 1):
                        g[pm][x] = g[pm + 1][x] = ","
                    pm2 = (hx0 + hx1) // 2
                    for z in range(hz0, hz1 + 1):
                        g[z][pm2] = g[z][pm2 + 1] = ","
                    for z in range(hz0, hz1 + 1):
                        g[z][hx0] = g[z][hx1] = "H"
                    for x in range(hx0, hx1 + 1):
                        g[hz0][x] = g[hz1][x] = "H"
                    for z in range(hz0 + 2, hz1 - 1, 4):
                        for x in range(hx0 + 2, hx1 - 1, 4):
                            if abs(x - pm2) > 2 and abs(z - pm) > 2:
                                g[z][x] = "T"
                else:
                    for z in range(hz0, hz1 + 1):
                        for x in range(hx0, hx1 + 1):
                            g[z][x] = "H"

    # Laternen auf dem Bordstein, Versatz 6 mod 12 (nicht im Kreuzungsbereich)
    for a, b in STREETS:
        e0, e1 = a - 1, b + 1
        for v in range(6, SIZE, 12):
            for (x, z) in ((e0, v), (e1, v), (v, e0), (v, e1)):
                if 0 < x < SIZE - 1 and 0 < z < SIZE - 1 and g[z][x] == ".":
                    g[z][x] = "L"

    # Perimeter-Mauer rundherum
    for i in range(SIZE):
        g[0][i] = g[SIZE - 1][i] = g[i][0] = g[i][SIZE - 1] = "#"
    g[SPAWN[1]][SPAWN[0]] = "P"

    meta = META[index]
    lines = [f"! zeit: {meta['zeit']}", f"! symbole: {meta['symbole']}",
             f"! cops: {meta['cops']}", f"! passanten: {meta['passanten']}",
             f"! abstand: {meta['abstand']}",
             f"! spieler_min: {meta['spieler_min']}",
             f"! spieler_max: {meta['spieler_max']}",
             f"! seed: {meta['seed']}"]
    if "tageszeit" in meta:
        # Level-eigene Tageszeit (Issue #29): 0.5 = Mittag, 0/1 = Mitternacht
        lines.append(f"! tageszeit: {meta['tageszeit']}")
    if "polizei_tempo" in meta:
        # Level-eigenes Patrouillen-Tempo (Issue #91) in Nodes/s
        lines.append(f"! polizei_tempo: {meta['polizei_tempo']}")
    lines.append("")
    lines += ["".join(row) for row in g]
    return "\n".join(lines) + "\n"


def main():
    os.makedirs(LEVELS_DIR, exist_ok=True)
    for variant, output in ((1, 2), (3, 4)):
        path = os.path.join(LEVELS_DIR, f"level{output}.txt")
        with open(path, "w") as fh:
            fh.write(make_level(variant))
        print("geschrieben:", os.path.normpath(path))


if __name__ == "__main__":
    main()
