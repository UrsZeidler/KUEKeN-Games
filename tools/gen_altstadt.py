#!/usr/bin/env python3
"""Erzeugt die produktive Level-6-Karte "Altstadt" deterministisch.

Ausgabe: mods/agitator_mapgen/levels/level6.txt.
Die produktive Minimap erzeugt anschliessend tools/gen_minimap.py.
"""
from collections import deque
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
GAME = HERE.parent
LEVELS_DIR = GAME / "mods" / "agitator_mapgen" / "levels"
SIZE = 128
SPAWN = (66, 64)
META = {
    "zeit": 420,
    "symbole": 7,
    "cops": 8,
    "passanten": 25,
    "abstand": 20,
    "spieler_min": 3,
    "spieler_max": 8,
    "seed": 6,
    "tageszeit": "0.75",
    "polizei_tempo": "3.0",
    "skin": "altstadt",
    "house_floors": 2,
    "house_doors": "closed",
}
META_ORDER = (
    "zeit", "symbole", "cops", "passanten", "abstand", "spieler_min",
    "spieler_max", "seed", "tageszeit", "polizei_tempo", "skin",
    "house_floors", "house_doors",
)
ROAD_PATHS = (
    ((1, 12), (38, 12), (38, 24), (82, 24), (82, 12), (126, 12)),
    ((1, 58), (30, 58), (30, 68), (66, 68), (66, 52), (98, 52),
     (98, 62), (126, 62)),
    ((1, 108), (48, 108), (48, 96), (88, 96), (88, 110), (126, 110)),
    ((14, 1), (14, 40), (24, 40), (24, 82), (14, 82), (14, 126)),
    ((64, 1), (64, 36), (74, 36), (74, 82), (64, 82), (64, 126)),
    ((110, 1), (110, 44), (100, 44), (100, 86), (110, 86), (110, 126)),
)
DIRECTIONS = ((1, 0), (-1, 0), (0, 1), (0, -1))
WALKABLE = frozenset("-,.CNP")
ROAD = frozenset("-CNP")
DOOR_ROAD = frozenset("-,CN")
ALLOWED_CHARS = frozenset("#-,.HSLPCN")
SPRAY_TARGET_COUNT = 28
LANTERN_COUNT = 14


def rect_cells(rect):
    x0, z0, x1, z1 = rect
    return {(x, z) for z in range(z0, z1 + 1) for x in range(x0, x1 + 1)}


def fill_rect(grid, rect, char):
    for x, z in rect_cells(rect):
        assert 0 <= x < SIZE and 0 <= z < SIZE, ("Ausserhalb", rect, (x, z))
        grid[z][x] = char


def paint_segment(grid, start, end):
    x0, z0 = start
    x1, z1 = end
    if x0 == x1:
        fill_rect(grid, (x0 - 2, min(z0, z1), x0 + 2, max(z0, z1)), "-")
    elif z0 == z1:
        fill_rect(grid, (min(x0, x1), z0 - 2, max(x0, x1), z0 + 2), "-")
    else:
        raise AssertionError(("Nur orthogonale Gassen", start, end))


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


def facade_candidates(grid):
    result = []
    for z in range(1, SIZE - 1):
        for x in range(1, SIZE - 1):
            if grid[z][x] != ",":
                continue
            road_dirs = [(dx, dz) for dx, dz in DIRECTIONS
                         if grid[z + dz][x + dx] == "-"]
            if len(road_dirs) != 1:
                continue
            dx, dz = road_dirs[0]
            if grid[z - dz][x - dx] == "H":
                result.append((x, z))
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


def make_grid():
    grid = [["H" for _ in range(SIZE)] for _ in range(SIZE)]
    for i in range(SIZE):
        grid[0][i] = grid[SIZE - 1][i] = "#"
        grid[i][0] = grid[i][SIZE - 1] = "#"
    for path in ROAD_PATHS:
        for start, end in zip(path, path[1:]):
            paint_segment(grid, start, end)

    for z in range(1, SIZE - 1):
        for x in range(1, SIZE - 1):
            if grid[z][x] == "H" and any(
                    grid[z + dz][x + dx] == "-" for dx, dz in DIRECTIONS):
                grid[z][x] = ","

    rectangularize_houses(grid)
    spray_targets = select_farthest(facade_candidates(grid), SPRAY_TARGET_COUNT)
    for x, z in spray_targets:
        grid[z][x] = "S"

    lantern_candidates = [(x, z) for z in range(1, SIZE - 1)
                          for x in range(1, SIZE - 1) if grid[z][x] == ","
                          and any(grid[z + dz][x + dx] == "-"
                                  for dx, dz in DIRECTIONS)]
    lanterns = select_farthest(lantern_candidates, LANTERN_COUNT, spray_targets)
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
    close_narrow_gaps(grid)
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


def largest_rectangle(cells):
    if not cells:
        return None
    min_x = min(x for x, z in cells)
    max_x = max(x for x, z in cells)
    min_z = min(z for x, z in cells)
    max_z = max(z for x, z in cells)
    heights = {x: 0 for x in range(min_x, max_x + 1)}
    best = None
    for z in range(min_z, max_z + 1):
        for x in range(min_x, max_x + 1):
            heights[x] = heights[x] + 1 if (x, z) in cells else 0
        stack = []
        for x in range(min_x, max_x + 2):
            height = heights.get(x, 0)
            start = x
            while stack and stack[-1][1] > height:
                index, old_height = stack.pop()
                area = old_height * (x - index)
                candidate = (area, index, z - old_height + 1, x - 1, z)
                tree_safe = (x - index < 5 or old_height < 5
                             or (x - index >= 6 and old_height >= 6))
                if tree_safe and (best is None or area > best[0]):
                    best = candidate
                start = index
            if not stack or stack[-1][1] < height:
                stack.append((start, height))
    return best


def rectangularize_houses(grid):
    for region in regions(grid, "H"):
        remaining = set(region)
        for x, z in region:
            grid[z][x] = ","
        while remaining:
            best = largest_rectangle(remaining)
            if best is None or best[0] < 4:
                break
            _, x0, z0, x1, z1 = best
            for x, z in rect_cells((x0, z0, x1, z1)):
                grid[z][x] = "H"
                remaining.discard((x, z))
            for z in range(z0 - 1, z1 + 2):
                for x in range(x0 - 1, x1 + 2):
                    remaining.discard((x, z))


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


def close_narrow_gaps(grid):
    total = 0
    while True:
        fill = narrow_gaps(grid)
        if not fill:
            return total
        total += len(fill)
        for x, z in fill:
            grid[z][x] = "H"


def tree_safe(region):
    min_x = min(x for x, z in region)
    max_x = max(x for x, z in region)
    min_z = min(z for x, z in region)
    max_z = max(z for x, z in region)
    if max_x - min_x + 1 < 5 or max_z - min_z + 1 < 5:
        return False
    center_x = (min_x + max_x) // 2
    center_z = (min_z + max_z) // 2
    if (center_x, center_z) not in region:
        return False
    if any((center_x + dx, center_z + dz) not in region
           for dx, dz in DIRECTIONS):
        return False
    return all((x, z) in region
               for x in range(center_x - 1, center_x + 2)
               for z in range(center_z - 1, center_z + 2))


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


def cells_with_char(grid, char):
    return {(x, z) for z in range(SIZE) for x in range(SIZE)
            if grid[z][x] == char}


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

    house_cells = cells_with_char(grid, "H")
    assert len(house_cells) >= 8000, ("Zu viel offene Flaeche", len(house_cells))
    house_regions = regions(grid, "H")
    assert len(house_regions) >= 12, ("Zu wenige Altstadt-Blöcke", len(house_regions))
    for region in house_regions:
        door, out = house_door(grid, region)
        assert door is not None, ("Gebaeude ohne Türkandidat", min(region))
        x, z = door
        ox, oz = out
        assert grid[z + oz][x + ox] in DOOR_ROAD, (
            "Tür ohne begehbares Aeusseres", (x, z), (ox, oz))
    remaining_gaps = narrow_gaps(grid)
    assert not remaining_gaps, ("Enge H-Luecken", sorted(remaining_gaps)[:12])

    for x, z in cells_with_char(grid, "P") | cells_with_char(grid, "C") | cells_with_char(grid, "N"):
        for dz in range(-2, 3):
            for dx in range(-2, 3):
                assert grid[z + dz][x + dx] in ROAD, (
                    "Spawn-5x5 nicht frei", (x, z), (x + dx, z + dz))

    road_cells = cells_with_char(grid, "-") | cells_with_char(grid, "C") \
        | cells_with_char(grid, "N") | cells_with_char(grid, "P")
    road_seen = reachable(grid, SPAWN, ROAD)
    assert road_seen == road_cells, ("Strassennetz nicht zusammenhaengend",
                                    len(road_cells - road_seen))
    character_cells = {(x, z) for z in range(SIZE) for x in range(SIZE)
                       if grid[z][x] in WALKABLE}
    seen = reachable(grid, SPAWN, WALKABLE)
    assert seen == character_cells, ("Gassen nicht zusammenhaengend",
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
    level_path = levels_dir / "level6.txt"
    level_path.write_text(make_map(), encoding="ascii", newline="\n")
    house_count = sum(row.count("H") for row in grid)
    character_cells = sum(char in WALKABLE for row in grid for char in row)
    witness = spray_capacity_witness(grid, reachable(grid, SPAWN, WALKABLE))
    print(f"Validiert: 128x128, 1 P, {META['cops']} C, {META['passanten']} N, "
          f"{SPRAY_TARGET_COUNT} S, {LANTERN_COUNT} L, {len(regions(grid, 'H'))} H-Blöcke")
    print(f"H-Flaeche: {house_count}; Zeichenraster zusammenhaengend: {character_cells}; "
          f"Enge H-Luecken: {len(narrow_gaps(grid))}; Kapazitaetszeuge: {len(witness)}")
    print("Geschrieben:", level_path)


if __name__ == "__main__":
    main()
