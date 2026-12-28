#!/usr/bin/env python3
"""Erzeugt die produktive Level-5-Karte "Stadtpark" deterministisch.

Ausgabe: mods/agitator_mapgen/levels/level5.txt.
Die produktive Minimap erzeugt anschliessend tools/gen_minimap.py.
"""
from collections import deque
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
GAME = HERE.parent
LEVELS_DIR = GAME / "mods" / "agitator_mapgen" / "levels"
SIZE = 128
CENTER = (64, 64)
SPAWN = (64, 88)
META = {
    "zeit": 420,
    "symbole": 8,
    "cops": 7,
    "passanten": 18,
    "abstand": 24,
    "spieler_min": 2,
    "spieler_max": 6,
    "seed": 5,
    "tageszeit": "0.5",
    "polizei_tempo": "2.0",
    "skin": "default",
}
META_ORDER = (
    "zeit", "symbole", "cops", "passanten", "abstand", "spieler_min",
    "spieler_max", "seed", "tageszeit", "polizei_tempo", "skin",
)
ROAD_RECTS = (
    (8, 8, 119, 15),
    (8, 112, 119, 119),
    (8, 8, 15, 119),
    (112, 8, 119, 119),
    (60, 8, 67, 119),
    (8, 60, 119, 67),
)
BUILDINGS = (
    (38, 20, 50, 28),
    (78, 20, 90, 28),
    (38, 93, 50, 103),
)
BUILDING_SPRAY_TARGETS = ((44, 31), (84, 31))
PLAZA_SPRAY_TARGETS = ((54, 54), (74, 74))
OUTER_SPRAY_TARGETS = (
    (24, 48), (104, 48),
    (24, 80), (104, 80),
)
SPRAY_TARGETS = (BUILDING_SPRAY_TARGETS + PLAZA_SPRAY_TARGETS
                 + OUTER_SPRAY_TARGETS)
CAPACITY_WITNESS = (
    (24, 48), (24, 80), (50, 28), (50, 103), (54, 54),
    (74, 74), (90, 28), (104, 48), (104, 80),
)
COP_SPAWNS = (
    (11, 32), (116, 32),
    (32, 11), (96, 11),
    (32, 116), (96, 116),
    (64, 40),
)
PASSANT_SPAWNS = (
    (11, 48), (116, 48), (11, 80), (116, 80),
    (48, 11), (80, 11), (48, 116), (80, 116),
    (64, 32), (64, 48), (64, 80), (64, 96),
    (24, 64), (32, 64), (48, 64),
    (80, 64), (96, 64), (104, 64),
)
LANTERNS = (
    (38, 32), (50, 32), (78, 32), (90, 32),
    (54, 50), (74, 50), (54, 78), (74, 78),
    (22, 46), (106, 46), (22, 82), (106, 82),
    (36, 104), (52, 104),
)
PLAZA_TREES = ((74, 54), (54, 74))
TREE_CLUSTERS = (
    (30, 34), (98, 34), (30, 94), (98, 94),
    (40, 44), (88, 44), (40, 84), (88, 84),
)
TREE_OFFSETS = (
    (0, 0), (-4, 0), (4, 0), (0, -4), (0, 4),
    (-3, -3), (3, -3), (-3, 3), (3, 3),
)
DIAGONALS = (
    ((52, 52), (16, 16)),
    ((76, 52), (111, 16)),
    ((52, 76), (16, 111)),
    ((76, 76), (111, 111)),
)
WALKABLE = frozenset("G-,.XCNP")
ROAD = frozenset("-CNP")
ALLOWED_CHARS = frozenset("#-,.XGTHSLPCN")


def rect_cells(rect):
    x0, z0, x1, z1 = rect
    return {(x, z) for z in range(z0, z1 + 1) for x in range(x0, x1 + 1)}


def fill_rect(grid, rect, char, only=None):
    for x, z in rect_cells(rect):
        if only is None or grid[z][x] in only:
            grid[z][x] = char


def line_cells(start, end):
    x0, z0 = start
    x1, z1 = end
    dx = abs(x1 - x0)
    sx = 1 if x0 < x1 else -1
    dz = -abs(z1 - z0)
    sz = 1 if z0 < z1 else -1
    error = dx + dz
    cells = []
    while True:
        cells.append((x0, z0))
        if x0 == x1 and z0 == z1:
            return cells
        doubled = 2 * error
        if doubled >= dz:
            error += dz
            x0 += sx
        if doubled <= dx:
            error += dx
            z0 += sz


def paint_line(grid, start, end):
    for x, z in line_cells(start, end):
        for dz in range(-1, 2):
            for dx in range(-1, 2):
                nx, nz = x + dx, z + dz
                if 0 <= nx < SIZE and 0 <= nz < SIZE:
                    if grid[nz][nx] in ("G", "X"):
                        grid[nz][nx] = ","


def make_grid():
    grid = [["G" for _ in range(SIZE)] for _ in range(SIZE)]
    for i in range(SIZE):
        grid[0][i] = grid[SIZE - 1][i] = "#"
        grid[i][0] = grid[i][SIZE - 1] = "#"
    for rect in ROAD_RECTS:
        fill_rect(grid, rect, "-")

    cx, cz = CENTER
    for z in range(SIZE):
        for x in range(SIZE):
            distance = (x - cx) ** 2 + (z - cz) ** 2
            if grid[z][x] != "G":
                continue
            if distance <= 18 ** 2:
                grid[z][x] = ","
            elif distance <= 19 ** 2:
                grid[z][x] = "X"
            elif 24 ** 2 <= distance <= 26 ** 2:
                grid[z][x] = ","

    for start, end in DIAGONALS:
        paint_line(grid, start, end)

    for rect in (
        (36, 29, 52, 33), (76, 29, 92, 33),
        (52, 30, 59, 32), (68, 30, 76, 32),
        (36, 104, 52, 107), (51, 96, 59, 98), (44, 108, 46, 111),
    ):
        fill_rect(grid, rect, ",", only=("G", "X"))

    for x, z in OUTER_SPRAY_TARGETS:
        fill_rect(grid, (x - 2, z - 2, x + 2, z + 2), ",", only=("G", "X"))
        if x < cx:
            connector = (16, z - 1, x - 2, z + 1)
        else:
            connector = (x + 2, z - 1, 111, z + 1)
        fill_rect(grid, connector, ",", only=("G", "X"))

    for rect in BUILDINGS:
        cells = rect_cells(rect)
        collisions = {(x, z): grid[z][x] for x, z in cells if grid[z][x] != "G"}
        assert not collisions, ("Gebaeude-Kollision", rect, collisions)
        fill_rect(grid, rect, "H")

    for x, z in SPRAY_TARGETS:
        assert grid[z][x] == ",", ("Spruehziel ohne Platz", (x, z), grid[z][x])
        grid[z][x] = "S"

    for x, z in PLAZA_TREES:
        assert grid[z][x] in (",", "X"), ("Plaza-Baum ohne Platz", (x, z))
        grid[z][x] = "T"

    tree_cells = set(PLAZA_TREES)
    for cx, cz in TREE_CLUSTERS:
        for dx, dz in TREE_OFFSETS:
            x, z = cx + dx, cz + dz
            if not (0 < x < SIZE - 1 and 0 < z < SIZE - 1):
                continue
            if grid[z][x] != "G":
                continue
            if any((x - tx) ** 2 + (z - tz) ** 2 < 16 for tx, tz in tree_cells):
                continue
            grid[z][x] = "T"
            tree_cells.add((x, z))

    for x, z in LANTERNS:
        assert grid[z][x] in (",", "X", "G"), ("Laterne ohne Grund", (x, z), grid[z][x])
        grid[z][x] = "L"

    for char, positions in (("C", COP_SPAWNS), ("N", PASSANT_SPAWNS)):
        for x, z in positions:
            assert grid[z][x] == "-", ("Marker nicht auf Asphalt", char, (x, z), grid[z][x])
            grid[z][x] = char
    x, z = SPAWN
    assert grid[z][x] == "-", ("Spawn nicht auf Asphalt", grid[z][x])
    grid[z][x] = "P"
    return grid


def make_map():
    rows = ["".join(row) for row in make_grid()]
    headers = [f"! {key}: {META[key]}" for key in META_ORDER]
    return "\n".join(headers + [""] + rows) + "\n"


def reachable(grid, start, allowed):
    queue = deque([start])
    seen = {start}
    while queue:
        x, z = queue.popleft()
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, nz = x + dx, z + dz
            if not (0 <= nx < SIZE and 0 <= nz < SIZE):
                continue
            if (nx, nz) in seen or grid[nz][nx] not in allowed:
                continue
            seen.add((nx, nz))
            queue.append((nx, nz))
    return seen


def regions(grid, char):
    unseen = {(x, z) for z in range(SIZE) for x in range(SIZE) if grid[z][x] == char}
    result = []
    while unseen:
        start = next(iter(unseen))
        component = reachable(grid, start, {char})
        result.append(component)
        unseen -= component
    return result


def building_boundary_cells():
    cells = set()
    for rect in BUILDINGS:
        x0, z0, x1, z1 = rect
        for x, z in rect_cells(rect):
            if x in (x0, x1) or z in (z0, z1):
                cells.add((x, z))
    return cells


def spray_capacity_witness(grid, seen):
    walls = set(SPRAY_TARGETS) | building_boundary_cells()
    witness = set(CAPACITY_WITNESS)
    assert witness <= walls, ("Kapazitaetszeuge keine Wand", witness - walls)
    for x, z in witness:
        assert grid[z][x] in ("S", "H"), ("Kapazitaetszeuge ohne Wand", (x, z))
        assert any((x + dx, z + dz) in seen
                   for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))), \
            ("Kapazitaetszeuge nicht erreichbar", (x, z))
    ordered = sorted(witness)
    for index, (x, z) in enumerate(ordered):
        for ox, oz in ordered[index + 1:]:
            distance = math.sqrt((x - ox) ** 2 + (z - oz) ** 2)
            assert distance > META["abstand"], ("Kapazitaetszeuge zu nah", (x, z), (ox, oz))
    assert len(witness) > META["symbole"], ("Keine Spruehflaechen-Reserve", len(witness))
    return witness


def validate(grid):
    assert len(grid) == SIZE
    assert all(len(row) == SIZE for row in grid)
    allowed = ALLOWED_CHARS
    for z, row in enumerate(grid):
        for x, char in enumerate(row):
            assert char in allowed, ("Unbekanntes Zeichen", x, z, char)
    for i in range(SIZE):
        assert grid[0][i] == grid[SIZE - 1][i] == "#"
        assert grid[i][0] == grid[i][SIZE - 1] == "#"

    expected_counts = {"P": 1, "C": len(COP_SPAWNS), "N": len(PASSANT_SPAWNS),
                       "S": len(SPRAY_TARGETS), "L": len(LANTERNS)}
    for char, expected in expected_counts.items():
        actual = sum(row.count(char) for row in grid)
        assert actual == expected, (char, actual, expected)
    assert sum(row.count("C") for row in grid) == META["cops"]
    assert sum(row.count("N") for row in grid) == META["passanten"]
    assert sum(row.count("S") for row in grid) == META["symbole"]

    for char, positions in (("C", COP_SPAWNS), ("N", PASSANT_SPAWNS),
                            ("S", SPRAY_TARGETS), ("L", LANTERNS), ("P", (SPAWN,))):
        actual = {(x, z) for z in range(SIZE) for x in range(SIZE) if grid[z][x] == char}
        assert actual == set(positions), (char, "Positionen", actual ^ set(positions))

    expected_halls = set().union(*(rect_cells(rect) for rect in BUILDINGS))
    actual_halls = {(x, z) for z in range(SIZE) for x in range(SIZE) if grid[z][x] == "H"}
    assert actual_halls == expected_halls, ("Gebaeudeflaechen", len(actual_halls))
    assert len(regions(grid, "H")) == len(BUILDINGS), ("Gebaeudekomponenten", len(regions(grid, "H")))
    for x, z in PLAZA_TREES:
        assert grid[z][x] == "T", ("Plaza-Baum fehlt", (x, z))
    assert sum(row.count("T") for row in grid) >= 24, "Zu wenige Baeume"

    for x, z in COP_SPAWNS + PASSANT_SPAWNS + (SPAWN,):
        for dz in range(-2, 3):
            for dx in range(-2, 3):
                assert grid[z + dz][x + dx] in ROAD, ("Spawn-5x5 nicht frei", (x, z), (x + dx, z + dz))

    road_cells = {(x, z) for z in range(SIZE) for x in range(SIZE) if grid[z][x] in ROAD}
    road_seen = reachable(grid, SPAWN, ROAD)
    assert road_seen == road_cells, ("Strassennetz nicht zusammenhaengend", len(road_cells - road_seen))

    character_cells = {(x, z) for z in range(SIZE) for x in range(SIZE)
                       if grid[z][x] in WALKABLE}
    seen = reachable(grid, SPAWN, WALKABLE)
    assert seen == character_cells, ("Parkwege im Zeichenraster nicht zusammenhaengend",
                                    len(character_cells - seen))
    for x, z in SPRAY_TARGETS + LANTERNS:
        assert any((x + dx, z + dz) in seen
                   for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))), ("Ziel nicht erreichbar", (x, z))

    spray_capacity_witness(grid, seen)
    for index, (x, z) in enumerate(SPRAY_TARGETS):
        for ox, oz in SPRAY_TARGETS[index + 1:]:
            distance = math.sqrt((x - ox) ** 2 + (z - oz) ** 2)
            assert distance > META["abstand"], ("Spruehziele zu nah", (x, z), (ox, oz), distance)


def main():
    grid = make_grid()
    validate(grid)
    levels_dir = Path(LEVELS_DIR)
    levels_dir.mkdir(parents=True, exist_ok=True)
    level_path = levels_dir / "level5.txt"
    level_path.write_text(make_map(), encoding="ascii", newline="\n")
    trees = sum(row.count("T") for row in grid)
    character_cells = sum(char in WALKABLE for row in grid for char in row)
    print(f"Validiert: 128x128, 1 P, {len(COP_SPAWNS)} C, {len(PASSANT_SPAWNS)} N, "
          f"{len(SPRAY_TARGETS)} S, {len(LANTERNS)} L, {trees} T")
    print(f"Zeichenraster zusammenhaengend: {character_cells} Zellen; "
          "Voxel-Reachability in tools/behavior_test.py")
    print("Geschrieben:", level_path)


if __name__ == "__main__":
    main()
