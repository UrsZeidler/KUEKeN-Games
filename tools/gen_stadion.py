#!/usr/bin/env python3
"""Erzeugt die produktive Level-8-Karte "Stadion" deterministisch."""

from collections import deque
from pathlib import Path
import math

HERE = Path(__file__).resolve().parent
GAME = HERE.parent
LEVELS_DIR = GAME / "mods" / "agitator_mapgen" / "levels"
SIZE = 192
CENTER = (95.5, 95.5)
SPAWN = (96, 96)
META = {
    "zeit": 600,
    "symbole": 10,
    "cops": 15,
    "passanten": 50,
    "abstand": 15,
    "spieler_min": 5,
    "spieler_max": 12,
    "seed": 8,
    "skin": "default",
    "house_floors": 1,
    "house_doors": "closed",
    "house_solid": "true",
}
META_ORDER = (
    "zeit", "symbole", "cops", "passanten", "abstand", "spieler_min",
    "spieler_max", "seed", "skin", "house_floors", "house_doors",
    "house_solid",
)
DIRECTIONS = ((1, 0), (-1, 0), (0, 1), (0, -1))
WALKABLE = frozenset("-,.GCNP")
OPEN = frozenset("-,.GP")
ROAD = frozenset("-,CN")
COP_ROAD = frozenset("-CN")
ALLOWED_CHARS = frozenset("#-,.HGSLPCN")
SPRAY_TARGET_COUNT = 32
LANTERN_COUNT = 24
GAP_COUNT = 8


def inside_ellipse(x, z, rx, rz):
    dx = (x - CENTER[0]) / rx
    dz = (z - CENTER[1]) / rz
    return dx * dx + dz * dz <= 1.0


def ellipse_cells(rx, rz):
    return {(x, z) for z in range(SIZE) for x in range(SIZE)
            if inside_ellipse(x, z, rx, rz)}


def distance_squared(a, b):
    return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2


def select_farthest(candidates, count, initial=()):
    remaining = sorted(set(candidates) - set(initial))
    reference = set(initial)
    chosen = []
    if not reference and remaining:
        first = remaining.pop(0)
        chosen.append(first)
        reference.add(first)
    while remaining and len(chosen) < count:
        cell = max(remaining, key=lambda p: (
            min(distance_squared(p, other) for other in reference),
            -p[0], -p[1]))
        chosen.append(cell)
        reference.add(cell)
        remaining.remove(cell)
    assert len(chosen) == count, ("Zu wenige Kandidaten", count, len(chosen))
    return chosen


def base_grid():
    grid = [["," for _ in range(SIZE)] for _ in range(SIZE)]
    for i in range(SIZE):
        grid[0][i] = grid[SIZE - 1][i] = "#"
        grid[i][0] = grid[i][SIZE - 1] = "#"
    road = ellipse_cells(88, 70) - ellipse_cells(81, 63)
    outer_rank = ellipse_cells(76, 58) - ellipse_cells(72, 54)
    inner_rank = ellipse_cells(68, 50) - ellipse_cells(64, 46)
    inner_core = ellipse_cells(64, 46)
    ranks = outer_rank | inner_rank
    for z in range(SIZE):
        for x in range(SIZE):
            if (x, z) in road:
                grid[z][x] = "-"
            if (x, z) in inner_core:
                grid[z][x] = "G"
            if (x, z) in ranks:
                grid[z][x] = "H"
            if inside_ellipse(x, z, 10, 8):
                grid[z][x] = ","
    for z in range(1, SIZE - 1):
        for x in range(1, SIZE - 1):
            if grid[z][x] not in "HG":
                continue
            dx, dz = x - CENTER[0], z - CENTER[1]
            for gap in range(GAP_COUNT):
                angle = gap * math.tau / GAP_COUNT
                ux, uz = math.cos(angle), math.sin(angle)
                along = dx * ux + dz * uz
                perpendicular = abs(-dx * uz + dz * ux)
                if 0 < along < 96 and perpendicular <= 1.0:
                    grid[z][x] = ","
                    break
    grid[SPAWN[1]][SPAWN[0]] = "P"
    return grid


def make_grid():
    grid = base_grid()
    spray_targets = select_farthest(facade_candidates(grid), SPRAY_TARGET_COUNT)
    for x, z in spray_targets:
        grid[z][x] = "S"
    lanterns = select_farthest(lantern_candidates(grid), LANTERN_COUNT,
                               spray_targets)
    for x, z in lanterns:
        grid[z][x] = "L"
    cop_candidates = spawn_candidates(grid, "-", 2, frozenset("-"))
    cops = select_farthest(cop_candidates, META["cops"], {SPAWN})
    for x, z in cops:
        grid[z][x] = "C"
    selected = {SPAWN} | set(cops)
    interior = passive_candidates(grid, True)
    inner_passants = select_farthest(interior - selected, 25, selected)
    for x, z in inner_passants:
        grid[z][x] = "N"
    selected |= set(inner_passants)
    exterior = passive_candidates(grid, False) - selected
    outer_passants = select_farthest(exterior, 25, selected)
    for x, z in outer_passants:
        grid[z][x] = "N"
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
        for dx, dz in DIRECTIONS:
            nx, nz = x + dx, z + dz
            if not (0 <= nx < SIZE and 0 <= nz < SIZE):
                continue
            if (nx, nz) in seen or grid[nz][nx] not in allowed:
                continue
            seen.add((nx, nz))
            queue.append((nx, nz))
    return seen


def regions(grid, char):
    unseen = {(x, z) for z in range(SIZE) for x in range(SIZE)
              if grid[z][x] == char}
    result = []
    while unseen:
        start = min(unseen)
        component = reachable(grid, start, {char})
        result.append(component)
        unseen -= component
    return result


def cells_with_char(grid, char):
    return {(x, z) for z in range(SIZE) for x in range(SIZE)
            if grid[z][x] == char}


def facade_candidates(grid):
    result = set()
    for z in range(1, SIZE - 1):
        for x in range(1, SIZE - 1):
            if grid[z][x] not in ",G":
                continue
            neighbors = [grid[z + dz][x + dx] for dx, dz in DIRECTIONS]
            if sum(char in OPEN for char in neighbors) < 3:
                continue
            for dx, dz in DIRECTIONS:
                if grid[z + dz][x + dx] != "H":
                    continue
                if grid[z - dz][x - dx] in OPEN:
                    result.add((x, z))
                    break
    return result


def lantern_candidates(grid):
    result = set()
    for z in range(1, SIZE - 1):
        for x in range(1, SIZE - 1):
            if grid[z][x] != ",":
                continue
            neighbors = [grid[z + dz][x + dx] for dx, dz in DIRECTIONS]
            if "-" in neighbors and all(char in WALKABLE for char in neighbors):
                result.add((x, z))
    return result


def spawn_candidates(grid, char, radius, allowed):
    result = set()
    for z in range(radius, SIZE - radius):
        for x in range(radius, SIZE - radius):
            if grid[z][x] != char:
                continue
            if all(grid[z + dz][x + dx] in allowed
                   for dz in range(-radius, radius + 1)
                   for dx in range(-radius, radius + 1)):
                result.add((x, z))
    return result


def passive_candidates(grid, interior):
    result = set()
    for z in range(2, SIZE - 2):
        for x in range(2, SIZE - 2):
            if grid[z][x] not in ",-":
                continue
            if interior != inside_ellipse(x, z, 76, 58):
                continue
            if all(grid[z + dz][x + dx] in WALKABLE
                   for dz in range(-2, 3) for dx in range(-2, 3)):
                result.add((x, z))
    return result


def spray_capacity_witness(grid, seen):
    remaining = sorted((x, z) for x, z in cells_with_char(grid, "S")
                       if any((x + dx, z + dz) in seen
                              for dx, dz in DIRECTIONS))
    witness = []
    while remaining:
        valid = [cell for cell in remaining
                 if all(distance_squared(cell, other) > META["abstand"] ** 2
                        for other in witness)]
        if not valid:
            break
        if witness:
            cell = max(valid, key=lambda p: (
                min(distance_squared(p, other) for other in witness),
                -p[0], -p[1]))
        else:
            cell = valid[0]
        witness.append(cell)
        remaining.remove(cell)
    assert len(witness) >= META["symbole"] + 2, (
        "Zu wenig verteilte Spruehflaeche", len(witness))
    return set(witness)


def validate(grid):
    assert len(grid) == SIZE
    assert all(len(row) == SIZE for row in grid)
    for z, row in enumerate(grid):
        for x, char in enumerate(row):
            assert char in ALLOWED_CHARS, ("Unbekanntes Zeichen", x, z, char)
    for i in range(SIZE):
        assert grid[0][i] == grid[SIZE - 1][i] == "#"
        assert grid[i][0] == grid[i][SIZE - 1] == "#"
    expected_counts = {"P": 1, "C": META["cops"], "N": META["passanten"],
                       "S": SPRAY_TARGET_COUNT, "L": LANTERN_COUNT}
    for char, expected in expected_counts.items():
        actual = sum(row.count(char) for row in grid)
        assert actual == expected, (char, actual, expected)
    assert META["house_solid"] == "true", "House-Solid fuer massive Raenge fehlt"
    assert META["house_floors"] == 1 and META["house_doors"] == "closed"
    house_cells = cells_with_char(grid, "H")
    house_regions = regions(grid, "H")
    assert len(house_regions) == 2 * GAP_COUNT, ("H-Rangsegmente", len(house_regions))
    assert min(len(region) for region in house_regions) >= 20, "Zu kurze Rangsegmente"
    for x, z in house_cells:
        assert (SIZE - 1 - x, z) in house_cells, ("Oval nicht X-symmetrisch", (x, z))
        assert (x, SIZE - 1 - z) in house_cells, ("Oval nicht Z-symmetrisch", (x, z))
    assert sum(row.count("G") for row in grid) >= 8000, "Zu wenig G-Innenraum"
    for x, z in cells_with_char(grid, "P"):
        for dz in range(-2, 3):
            for dx in range(-2, 3):
                assert grid[z + dz][x + dx] in WALKABLE, ("Spawn nicht frei", (x, z))
    for x, z in cells_with_char(grid, "C"):
        for dz in range(-2, 3):
            for dx in range(-2, 3):
                assert grid[z + dz][x + dx] in COP_ROAD, ("Cop-Zone nicht frei", (x, z))
    for x, z in cells_with_char(grid, "N"):
        for dz in range(-2, 3):
            for dx in range(-2, 3):
                assert grid[z + dz][x + dx] in WALKABLE, ("Passanten-Zone nicht frei", (x, z))
    character_cells = {(x, z) for z in range(SIZE) for x in range(SIZE)
                       if grid[z][x] in WALKABLE}
    seen = reachable(grid, SPAWN, WALKABLE)
    assert seen == character_cells, ("Innenraum oder Wege nicht zusammenhaengend",
                                    len(character_cells - seen))
    road_cells = {(x, z) for z in range(SIZE) for x in range(SIZE)
                  if grid[z][x] in ROAD}
    cop_start = min(cells_with_char(grid, "C"))
    road_seen = reachable(grid, cop_start, ROAD)
    assert road_seen == road_cells, ("Patrouillennetz nicht zusammenhaengend",
                                    len(road_cells - road_seen))
    for x, z in cells_with_char(grid, "S"):
        assert any((x + dx, z + dz) in seen for dx, dz in DIRECTIONS), (
            "Spruehziel nicht erreichbar", (x, z))
        assert any(grid[z + dz][x + dx] == "H" for dx, dz in DIRECTIONS), (
            "Keine S-Rangfassade", (x, z))
    for x, z in cells_with_char(grid, "L"):
        assert any((x + dx, z + dz) in seen for dx, dz in DIRECTIONS), (
            "Laterne nicht erreichbar", (x, z))
    spray_capacity_witness(grid, seen)


def main():
    grid = make_grid()
    validate(grid)
    levels_dir = Path(LEVELS_DIR)
    levels_dir.mkdir(parents=True, exist_ok=True)
    level_path = levels_dir / "level8.txt"
    level_path.write_text(make_map(), encoding="ascii", newline="\n")
    seen = reachable(grid, SPAWN, WALKABLE)
    witness = spray_capacity_witness(grid, seen)
    print(f"Validiert: 192x192, 1 P, {META['cops']} C, {META['passanten']} N, "
          f"{SPRAY_TARGET_COUNT} S, {LANTERN_COUNT} L, {len(regions(grid, 'H'))} Rangsegmente")
    print(f"H-Flaeche: {sum(row.count('H') for row in grid)}; "
          f"G-Innenraum: {sum(row.count('G') for row in grid)}; "
          f"Zeichenraster zusammenhaengend: {len(seen)}; "
          f"Kapazitaetszeuge: {len(witness)}")
    print("Geschrieben:", level_path)


if __name__ == "__main__":
    main()
