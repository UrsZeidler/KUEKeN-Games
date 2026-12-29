#!/usr/bin/env python3

from collections import deque
from pathlib import Path

HERE = Path(__file__).resolve().parent
GAME = HERE.parent
LEVELS_DIR = GAME / "mods" / "agitator_mapgen" / "levels"
SIZE = 192
Z_START = 11
Z_END = 180
SHOP_LENGTH = Z_END - Z_START + 1
SPAWN = (96, 11)
META = {
    "zeit": 480,
    "symbole": 8,
    "cops": 10,
    "passanten": 30,
    "abstand": 20,
    "spieler_min": 4,
    "spieler_max": 10,
    "seed": 9,
    "skin": "mall",
}
META_ORDER = (
    "zeit", "symbole", "cops", "passanten", "abstand", "spieler_min",
    "spieler_max", "seed", "skin",
)
DIRECTIONS = ((1, 0), (-1, 0), (0, 1), (0, -1))
WALKABLE = frozenset("-PCNIJ")
ROAD = frozenset("-CN")
COP_ROAD = ROAD
SHOP_CHARS = frozenset("MWVOS")
ALLOWED_CHARS = frozenset("#-PCNIJBMWVOS")
SHOP_ROWS = (
    (1, 25),
    (40, 63),
    (128, 151),
    (166, 190),
)
FRONTS = (
    (0, 25, (24, 23), 26),
    (1, 40, (41, 42), 39),
    (1, 63, (62, 61), 64),
    (2, 128, (129, 130), 127),
    (2, 151, (150, 149), 152),
    (3, 166, (167, 168), 165),
)
SEGMENTS = tuple(
    (index, Z_START + index * 17, Z_START + index * 17 + 16)
    for index in range(10)
)
BENCH_CENTERS = (25, 55, 85, 115, 145, 175)
LIGHT_X = (32, 80, 112, 158)
COP_SPAWN_MIN_DISTANCE = 25
COP_PAIR_MIN_DISTANCE = 15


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
    grid = [["-" for _ in range(SIZE)] for _ in range(SIZE)]
    for i in range(SIZE):
        grid[0][i] = grid[SIZE - 1][i] = "#"
        grid[i][0] = grid[i][SIZE - 1] = "#"
    return grid


def spawn_candidates(grid, radius=2):
    result = set()
    for z in range(radius, SIZE - radius):
        for x in range(radius, SIZE - radius):
            if grid[z][x] != "-":
                continue
            if all(grid[z + dz][x + dx] in COP_ROAD
                   for dz in range(-radius, radius + 1)
                   for dx in range(-radius, radius + 1)):
                result.add((x, z))
    return result


def make_grid():
    grid = base_grid()
    for row_index, (start, end) in enumerate(SHOP_ROWS):
        for segment_index, z0, z1 in SEGMENTS:
            for z in range(z0, z1 + 1):
                for x in range(start, end + 1):
                    grid[z][x] = "M"
            mid = z0 + 8
            for z in range(z0, z1 + 1):
                for front_row, x, behind, _ in FRONTS:
                    if front_row != row_index:
                        continue
                    if z == mid:
                        char = "S" if segment_index % 2 == 0 else "M"
                    elif (z + segment_index) % 7 == 0:
                        char = "M"
                    else:
                        char = "V" if (z + row_index) % 3 else "W"
                    grid[z][x] = char
                    if char in "WV":
                        for product_x in behind:
                            if grid[z][product_x] == "M":
                                grid[z][product_x] = "O"
            for x in range(start, end + 1):
                grid[z0][x] = "M"
                if segment_index == len(SEGMENTS) - 1:
                    grid[z1][x] = "M"
    for z in BENCH_CENTERS:
        for x in range(94, 99):
            grid[z][x] = "B"
    for index, z in enumerate(range(15, 176, 10)):
        char = "J" if index % 3 == 1 else "I"
        for x in LIGHT_X:
            grid[z][x] = char
    for x in LIGHT_X:
        grid[5][x] = "I"
        grid[186][x] = "J"
    grid[SPAWN[1]][SPAWN[0]] = "P"
    cop_candidates = {cell for cell in spawn_candidates(grid)
                      if distance_squared(cell, SPAWN) > COP_SPAWN_MIN_DISTANCE ** 2}
    cops = select_farthest(cop_candidates, META["cops"], {SPAWN})
    for x, z in cops:
        grid[z][x] = "C"
    selected = {SPAWN} | set(cops)
    civilians = select_farthest(cells_with_char(grid, "-"), META["passanten"], selected)
    for x, z in civilians:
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


def cells_with_char(grid, char):
    return {(x, z) for z in range(SIZE) for x in range(SIZE)
            if grid[z][x] == char}


def front_cells():
    return {(x, z) for _, x, _, _ in FRONTS
            for z in range(Z_START, Z_END + 1)}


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
    assert SHOP_LENGTH == 170
    assert len(SEGMENTS) * len(SHOP_ROWS) == 40
    assert META["skin"] == "mall" and META["seed"] == 9
    expected_counts = {"P": 1, "C": 10, "N": 30, "B": 30,
                       "I": 48, "J": 28, "S": 30}
    for char, expected in expected_counts.items():
        actual = sum(row.count(char) for row in grid)
        assert actual == expected, (char, actual, expected)
    for start, end in SHOP_ROWS:
        for z in range(Z_START, Z_END + 1):
            for x in range(start, end + 1):
                assert grid[z][x] in SHOP_CHARS, ("Shop offen", x, z, grid[z][x])
    glass = cells_with_char(grid, "W") | cells_with_char(grid, "V")
    assert len(glass) * 3 > len(front_cells()) * 2, "Zu wenig Schaufenster"
    assert len(cells_with_char(grid, "V")) * 2 > len(glass), "Zu wenig Licht im Glas"
    for _, x, behind, aisle_x in FRONTS:
        for z in range(Z_START, Z_END + 1):
            char = grid[z][x]
            assert grid[z][aisle_x] in WALKABLE, ("Front nicht erreichbar", x, z)
            if char in "WV":
                assert grid[z][behind[0]] == "O", ("Produkte fehlen", x, z)
            if char == "S":
                assert grid[z][aisle_x] in WALKABLE, ("S nicht erreichbar", x, z)
    for z in BENCH_CENTERS:
        assert {x for x in range(SIZE) if grid[z][x] == "B"} == set(range(94, 99))
    for z in range(SIZE):
        for x in range(SIZE):
            if grid[z][x] in "IJ":
                assert x in LIGHT_X, ("Lichtposition", x, z)
    seen = reachable(grid, SPAWN, WALKABLE)
    character_cells = {(x, z) for z in range(SIZE) for x in range(SIZE)
                       if grid[z][x] in WALKABLE}
    assert seen == character_cells, ("Wege nicht zusammenhaengend",
                                    len(character_cells - seen))
    assert not any(grid[z][x] in SHOP_CHARS or grid[z][x] == "B" for x, z in seen)
    for char in "PCNIJ":
        assert cells_with_char(grid, char) <= seen, ("Marker nicht erreichbar", char)
    cops = cells_with_char(grid, "C")
    for x, z in cops:
        for dz in range(-2, 3):
            for dx in range(-2, 3):
                assert grid[z + dz][x + dx] in COP_ROAD, ("Cop-Zone nicht frei", (x, z))
        assert distance_squared((x, z), SPAWN) > COP_SPAWN_MIN_DISTANCE ** 2
    ordered_cops = sorted(cops)
    for index, cell in enumerate(ordered_cops):
        for other in ordered_cops[index + 1:]:
            assert distance_squared(cell, other) > COP_PAIR_MIN_DISTANCE ** 2, (
                "Cops zu dicht zusammen", cell, other)
    road_cells = {(x, z) for z in range(SIZE) for x in range(SIZE)
                  if grid[z][x] in ROAD}
    cop_start = min(cops)
    assert reachable(grid, cop_start, ROAD) == road_cells, "Patrouillennetz nicht zusammenhaengend"
    witness = spray_capacity_witness(grid, seen)
    assert len(witness) >= META["symbole"] + 2, ("Zu wenig verteilte Spruehflaeche", len(witness))


def main():
    grid = make_grid()
    validate(grid)
    levels_dir = Path(LEVELS_DIR)
    levels_dir.mkdir(parents=True, exist_ok=True)
    level_path = levels_dir / "level9.txt"
    level_path.write_text(make_map(), encoding="ascii", newline="\n")
    seen = reachable(grid, SPAWN, WALKABLE)
    witness = spray_capacity_witness(grid, seen)
    counts = {char: sum(row.count(char) for row in grid)
              for char in sorted(ALLOWED_CHARS)}
    print("Validiert: 192x192, 170er-Hauptgang, 2 Seitengänge, 40 Shops")
    print("Zeichen:", counts)
    print(f"Begehbar zusammenhaengend: {len(seen)}; Kapazitaetszeuge: {len(witness)}")
    print("Geschrieben:", level_path)


if __name__ == "__main__":
    main()
