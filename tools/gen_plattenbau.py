#!/usr/bin/env python3
"""Erzeugt die produktive Level-7-Karte "Plattenbau-Siedlung" deterministisch."""

from collections import deque
from pathlib import Path
import math

HERE = Path(__file__).resolve().parent
GAME = HERE.parent
LEVELS_DIR = GAME / "mods" / "agitator_mapgen" / "levels"
SIZE = 192
SPAWN = (80, 80)
ROAD_CENTERS = (4, 42, 80, 118, 156, 188)
META = {
    "zeit": 540,
    "symbole": 9,
    "cops": 12,
    "passanten": 35,
    "abstand": 15,
    "spieler_min": 4,
    "spieler_max": 10,
    "seed": 7,
    "skin": "plattenbau",
}
META_ORDER = (
    "zeit", "symbole", "cops", "passanten", "abstand", "spieler_min",
    "spieler_max", "seed", "skin",
)
DIRECTIONS = ((1, 0), (-1, 0), (0, 1), (0, -1))
WALKABLE = frozenset("-,.CNP")
ROAD = frozenset("-CNP")
DOOR_ROAD = frozenset("-,CN")
ALLOWED_CHARS = frozenset("#-,.HSLPCN")
SPRAY_TARGET_COUNT = 32
LANTERN_COUNT = 20


def rect_cells(rect):
    x0, z0, x1, z1 = rect
    return {(x, z) for z in range(z0, z1 + 1) for x in range(x0, x1 + 1)}


def fill_rect(grid, rect, char):
    for x, z in rect_cells(rect):
        assert 0 <= x < SIZE and 0 <= z < SIZE, ("Ausserhalb", rect, (x, z))
        grid[z][x] = char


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
    nearest = {}
    if remaining and len(chosen) < count:
        nearest = {
            cell: min(distance_squared(cell, other) for other in reference)
            for cell in remaining
        }
    while remaining and len(chosen) < count:
        cell = max(remaining, key=lambda p: (nearest[p], -p[0], -p[1]))
        chosen.append(cell)
        remaining.remove(cell)
        for other in remaining:
            nearest[other] = min(nearest[other], distance_squared(other, cell))
    assert len(chosen) == count, ("Zu wenige Kandidaten", count, len(chosen))
    return chosen


def block_intervals():
    return [(left + 3, right - 3)
            for left, right in zip(ROAD_CENTERS, ROAD_CENTERS[1:])]


def make_grid():
    grid = [["," for _ in range(SIZE)] for _ in range(SIZE)]
    for i in range(SIZE):
        grid[0][i] = grid[SIZE - 1][i] = "#"
        grid[i][0] = grid[i][SIZE - 1] = "#"
    for center in ROAD_CENTERS:
        fill_rect(grid, (center - 2, 1, center + 2, SIZE - 2), "-")
        fill_rect(grid, (1, center - 2, SIZE - 2, center + 2), "-")
    intervals = block_intervals()
    for row, (z0, z1) in enumerate(intervals):
        for column, (x0, x1) in enumerate(intervals):
            margin_x = 4 + (row * 2 + column) % 3
            margin_z = 4 + (row + column * 2) % 3
            fill_rect(grid, (x0 + margin_x, z0 + margin_z,
                             x1 - margin_x, z1 - margin_z), "H")
    spray_targets = select_farthest(facade_candidates(grid), SPRAY_TARGET_COUNT)
    for x, z in spray_targets:
        grid[z][x] = "S"
    lanterns = select_farthest(lantern_candidates(grid), LANTERN_COUNT,
                               spray_targets)
    for x, z in lanterns:
        grid[z][x] = "L"
    eligible = spawn_cells(grid)
    assert SPAWN in eligible, ("Spawn ohne 5x5-Strassenzone", SPAWN)
    x, z = SPAWN
    grid[z][x] = "P"
    selected = {SPAWN}
    for char, count in (("C", META["cops"]), ("N", META["passanten"])):
        chosen = select_farthest(eligible - selected, count, selected)
        for x, z in chosen:
            grid[z][x] = char
            selected.add((x, z))
    return grid


def make_map(grid=None):
    if grid is None:
        grid = make_grid()
    rows = ["".join(row) for row in grid]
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
            if grid[z][x] != ",":
                continue
            for dx, dz in DIRECTIONS:
                if grid[z + dz][x + dx] != "H":
                    continue
                if grid[z - dz][x - dx] not in WALKABLE:
                    continue
                result.add((x, z))
                break
    return result


def lantern_candidates(grid):
    result = set()
    for z in range(1, SIZE - 1):
        for x in range(1, SIZE - 1):
            if grid[z][x] != ",":
                continue
            if any(grid[z + dz][x + dx] == "-" for dx, dz in DIRECTIONS):
                result.add((x, z))
    return result


def spawn_cells(grid):
    result = set()
    for z in range(2, SIZE - 2):
        for x in range(2, SIZE - 2):
            if grid[z][x] != "-":
                continue
            if all(grid[z + dz][x + dx] == "-"
                   for dz in range(-2, 3) for dx in range(-2, 3)):
                result.add((x, z))
    return result


def narrow_gaps(grid):
    result = set()
    for z in range(1, SIZE - 1):
        for x in range(1, SIZE - 1):
            if grid[z][x] != ",":
                continue
            horizontal = grid[z][x - 1] == "H" and grid[z][x + 1] == "H"
            vertical = grid[z - 1][x] == "H" and grid[z + 1][x] == "H"
            if horizontal or vertical:
                result.add((x, z))
    return result


def house_door(grid, region):
    xs = [x for x, z in region]
    zs = [z for x, z in region]
    min_x, max_x = min(xs), max(xs)
    min_z, max_z = min(zs), max(zs)
    center_x = (min_x + max_x) // 2
    center_z = (min_z + max_z) // 2

    def is_wall(x, z):
        return (x, z) in region and any(
            (x + dx, z + dz) not in region for dx, dz in DIRECTIONS)

    def find(x0, z0, x1, z1, out_x, out_z):
        best = None
        best_distance = math.inf
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                if not is_wall(x, z):
                    continue
                outside_x, outside_z = x + out_x, z + out_z
                if not (0 <= outside_x < SIZE and 0 <= outside_z < SIZE):
                    continue
                if grid[outside_z][outside_x] not in DOOR_ROAD:
                    continue
                distance = abs(x - center_x) + abs(z - center_z)
                if distance < best_distance:
                    best = (x, z)
                    best_distance = distance
        return best

    for args in (
            (min_x, max_z, max_x, max_z, 0, 1),
            (min_x, min_z, max_x, min_z, 0, -1),
            (min_x, min_z, min_x, max_z, -1, 0),
            (max_x, min_z, max_x, max_z, 1, 0)):
        door = find(*args)
        if door is not None:
            return door, (args[4], args[5])
    return None, None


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
    house_regions = regions(grid, "H")
    assert len(house_regions) == 25, ("H-Blockzahl", len(house_regions))
    for region in house_regions:
        width = max(x for x, z in region) - min(x for x, z in region) + 1
        depth = max(z for x, z in region) - min(z for x, z in region) + 1
        assert len(region) == width * depth, ("H-Block nicht rechteckig", min(region))
        assert 12 <= width <= 26 and 12 <= depth <= 26, (
            "H-Blockgroesse", width, depth)
        door, out = house_door(grid, region)
        assert door is not None, ("Gebaeude ohne Türkandidat", min(region))
        x, z = door
        ox, oz = out
        assert grid[z + oz][x + ox] in DOOR_ROAD, (
            "Tür ohne begehbares Aeusseres", (x, z), (ox, oz))
    assert not narrow_gaps(grid), ("Enge H-Luecken", sorted(narrow_gaps(grid))[:12])
    assert sum(row.count(",") for row in grid) >= 12000, "Zu wenige Platzflaechen"
    for x, z in cells_with_char(grid, "P") | cells_with_char(grid, "C") | cells_with_char(grid, "N"):
        for dz in range(-2, 3):
            for dx in range(-2, 3):
                assert grid[z + dz][x + dx] in ROAD, (
                    "Spawn-5x5 nicht frei", (x, z), (x + dx, z + dz))
    road_cells = set()
    for char in "-CNP":
        road_cells |= cells_with_char(grid, char)
    road_seen = reachable(grid, SPAWN, ROAD)
    assert road_seen == road_cells, ("Strassennetz nicht zusammenhaengend",
                                    len(road_cells - road_seen))
    character_cells = {(x, z) for z in range(SIZE) for x in range(SIZE)
                       if grid[z][x] in WALKABLE}
    seen = reachable(grid, SPAWN, WALKABLE)
    assert seen == character_cells, ("Platzflaechen nicht zusammenhaengend",
                                    len(character_cells - seen))
    for x, z in cells_with_char(grid, "S"):
        assert any((x + dx, z + dz) in seen
                   for dx, dz in DIRECTIONS), ("Spruehziel nicht erreichbar", (x, z))
        assert any(grid[z + dz][x + dx] in WALKABLE
                   and grid[z - dz][x - dx] == "H"
                   for dx, dz in DIRECTIONS), ("Keine S-Fassade", (x, z))
    for x, z in cells_with_char(grid, "L"):
        assert any((x + dx, z + dz) in seen
                   for dx, dz in DIRECTIONS), ("Laterne nicht erreichbar", (x, z))
    spray_capacity_witness(grid, seen)


def main():
    grid = make_grid()
    validate(grid)
    levels_dir = Path(LEVELS_DIR)
    levels_dir.mkdir(parents=True, exist_ok=True)
    level_path = levels_dir / "level7.txt"
    level_path.write_text(make_map(), encoding="ascii", newline="\n")
    house_count = sum(row.count("H") for row in grid)
    character_cells = sum(char in WALKABLE for row in grid for char in row)
    witness = spray_capacity_witness(grid, reachable(grid, SPAWN, WALKABLE))
    print(f"Validiert: 192x192, 1 P, {META['cops']} C, {META['passanten']} N, "
          f"{SPRAY_TARGET_COUNT} S, {LANTERN_COUNT} L, {len(regions(grid, 'H'))} H-Blöcke")
    print(f"H-Flaeche: {house_count}; Zeichenraster zusammenhaengend: {character_cells}; "
          f"Kapazitaetszeuge: {len(witness)}")
    print("Geschrieben:", level_path)


if __name__ == "__main__":
    main()
