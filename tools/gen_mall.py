#!/usr/bin/env python3

from collections import deque
from pathlib import Path

HERE = Path(__file__).resolve().parent
GAME = HERE.parent
LEVELS_DIR = GAME / "mods" / "agitator_mapgen" / "levels"
SIZE = 192
VERTICAL = ((60, 89), (102, 131))
WATER_X = (90, 101)
CROSS_Z = ((30, 34), (90, 94), (150, 154))
SHOP_ROWS = ((1, 59), (132, 190))
SHOP_BANDS = (
    ((1, 14), (15, 29)),
    ((35, 53), (54, 71), (72, 89)),
    ((95, 113), (114, 132), (133, 149)),
    ((155, 172), (173, 190)),
)
SHOP_SEGMENTS = tuple(
    (row_index, z0, z1)
    for row_index in range(len(SHOP_ROWS))
    for band in SHOP_BANDS
    for z0, z1 in band
)
SPAWN = (75, 1)
META = {
    "zeit": 480,
    "symbole": 8,
    "cops": 10,
    "passanten": 60,
    "abstand": 25,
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
WALKABLE = frozenset("-PCNIJurvmowx")
ROAD = frozenset("-CNIJurvmowx")
COP_ROAD = ROAD
LIGHT_ANCHOR_CHARS = frozenset("IJrv")
LIGHT_SATELLITE_FOR = {"I": "m", "J": "o", "r": "w", "v": "x"}
LIGHT_CHARS = frozenset("IJrvmowx")
LIGHT_BLOCK_OFFSETS = tuple((dx, dz) for dz in (-1, 0) for dx in (-1, 0))
BRIDGE_CHARS = frozenset("urvGwx")
BRIDGE_WALK_CHARS = frozenset("urvwx")
WATER_CHARS = frozenset("AE")
FENCE_CHARS = frozenset("EG")
SHOP_CHARS = frozenset("MWVOS")
ALLOWED_CHARS = frozenset("#-PCNIJurvmowxABMWVOSEG")
BENCH_CELLS = tuple(
    [(x, z) for z in (20, 80, 140, 175) for x in range(65, 70)]
    + [(x, z) for z in (55, 115) for x in range(116, 121)]
)
LIGHT_RADIUS = 5
LIGHT_OFFSETS = tuple(
    (dx, dz)
    for dz in range(-LIGHT_RADIUS, LIGHT_RADIUS + 1)
    for dx in range(-LIGHT_RADIUS, LIGHT_RADIUS + 1)
    if abs(dx) + abs(dz) <= LIGHT_RADIUS
)
COP_SPAWN_MIN_DISTANCE = 25
COP_PAIR_MIN_DISTANCE = 15


def distance_squared(a, b):
    return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2


def select_farthest(candidates, count, initial=()):
    remaining = set(candidates) - set(initial)
    reference = set(initial)
    chosen = []
    if not reference and remaining:
        first = min(remaining)
        chosen.append(first)
        reference.add(first)
        remaining.remove(first)
    nearest = {
        cell: min(distance_squared(cell, other) for other in reference)
        for cell in remaining
    }
    while remaining and len(chosen) < count:
        cell = max(remaining, key=lambda p: (nearest[p], -p[0], -p[1]))
        chosen.append(cell)
        reference.add(cell)
        remaining.remove(cell)
        for other in remaining:
            nearest[other] = min(nearest[other], distance_squared(other, cell))
    assert len(chosen) == count, ("Zu wenige Kandidaten", count, len(chosen))
    return chosen


def base_grid():
    grid = [["M" for _ in range(SIZE)] for _ in range(SIZE)]
    for i in range(SIZE):
        grid[0][i] = grid[SIZE - 1][i] = "#"
        grid[i][0] = grid[i][SIZE - 1] = "#"
    return grid


def in_cross(z):
    return any(z0 <= z <= z1 for z0, z1 in CROSS_Z)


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


def make_spec(front, behind, aisle, segment):
    return {
        "front": tuple(front),
        "behind": {cell: tuple(behind(cell)) for cell in front},
        "aisle": {cell: tuple(aisle(cell)) for cell in front},
        "segment": segment,
    }


def front_specs():
    specs = []
    segment = 0
    for row_index, z0, z1 in SHOP_SEGMENTS:
        if row_index == 0:
            x, behind_x, aisle_x = 59, (58, 57), 60
        else:
            x, behind_x, aisle_x = 132, (133, 134), 131
        front = [(x, z) for z in range(z0, z1 + 1)]
        specs.append(make_spec(
            front,
            lambda cell, xs=behind_x: ((xs[0], cell[1]), (xs[1], cell[1])),
            lambda cell, ax=aisle_x: (ax, cell[1]),
            segment,
        ))
        segment += 1
    for row_index, (start, end) in enumerate(SHOP_ROWS):
        x0, x1 = (1, 56) if row_index == 0 else (135, 190)
        for band in SHOP_BANDS:
            for z, direction in ((band[0][0], 1), (band[-1][1], -1)):
                aisle_z = z - direction
                if not in_cross(aisle_z):
                    continue
                front = [(x, z) for x in range(x0, x1 + 1)]
                specs.append(make_spec(
                    front,
                    lambda cell, d=direction: (
                        (cell[0], cell[1] + d),
                        (cell[0], cell[1] + 2 * d),
                    ),
                    lambda cell, d=direction: (cell[0], cell[1] - d),
                    segment,
                ))
                segment += 1
    return specs


def apply_front(grid, spec):
    front = spec["front"]
    middle = len(front) // 2
    for index, (x, z) in enumerate(front):
        if grid[z][x] != "M":
            continue
        if index == middle:
            char = "S"
        elif index == 0 or index == len(front) - 1 or index % 7 == 0:
            char = "M"
        else:
            char = "V" if (x + z + spec["segment"]) % 3 else "W"
        grid[z][x] = char
        if char in "WV":
            for px, pz in spec["behind"][(x, z)]:
                if grid[pz][px] == "M":
                    grid[pz][px] = "O"


def place_lights(grid):
    targets = {(x, z) for z in range(SIZE) for x in range(SIZE)
               if grid[z][x] in "-Pu"}
    candidates = {(x, z) for z in range(SIZE) for x in range(SIZE)
                  if grid[z][x] in "-u"}
    lights = {cell for cell in candidates
              if cell[0] % 6 == 0 and cell[1] % 5 == 0}
    for x, z in sorted(targets, key=lambda p: (p[1], p[0])):
        if any((x + dx, z + dz) in lights for dx, dz in LIGHT_OFFSETS):
            continue
        if (x, z) in candidates and (x, z) not in lights:
            chosen = (x, z)
        else:
            options = [(x + dx, z + dz) for dx, dz in LIGHT_OFFSETS
                       if (x + dx, z + dz) in candidates
                       and (x + dx, z + dz) not in lights]
            assert options, ("Keine Lichtposition", x, z)
            chosen = min(options, key=lambda p: (
                distance_squared(p, (x, z)), p[1], p[0]))
        lights.add(chosen)
    bridge_index = 0
    for index, (x, z) in enumerate(sorted(lights, key=lambda p: (p[1], p[0]))):
        if grid[z][x] == "u":
            flicker = bridge_index % 3 == 1
            bridge_index += 1
            grid[z][x] = "v" if flicker else "r"
        else:
            flicker = index % 8 == 1
            grid[z][x] = "J" if flicker else "I"


def block_cells(x, z, dx, dz):
    return tuple((x + dx + ox, z + dz + oz)
                 for oz in (0, 1) for ox in (0, 1))


def expand_light_blocks(grid):
    anchors = sorted((x, z) for z in range(SIZE) for x in range(SIZE)
                     if grid[z][x] in LIGHT_ANCHOR_CHARS)
    assert len(anchors) == 572, ("Lichtanker", len(anchors), 572)
    used = set()
    displaced = []
    for x, z in anchors:
        anchor = grid[z][x]
        base = "u" if anchor in "rv" else "-"
        options = []
        for dx, dz in LIGHT_BLOCK_OFFSETS:
            cells = block_cells(x, z, dx, dz)
            if all(0 <= cx < SIZE and 0 <= cz < SIZE
                   and ((cx, cz) == (x, z) or grid[cz][cx] in (base, "N"))
                   for cx, cz in cells):
                markers = sum(grid[cz][cx] == "N" for cx, cz in cells)
                options.append((markers, cells))
        assert options, ("Keine 2x2-Lichtposition", x, z)
        cells = min(options, key=lambda option: option[0])[1]
        assert not used.intersection(cells), ("Lichtblock ueberlappt", x, z)
        satellite = LIGHT_SATELLITE_FOR[anchor]
        for cx, cz in cells:
            if (cx, cz) != (x, z):
                if grid[cz][cx] == "N":
                    displaced.append((cx, cz))
                grid[cz][cx] = satellite
        used.update(cells)
    assert len(used) == 2288, ("Lampen-Nodes", len(used), 2288)
    for x, z in displaced:
        options = [(distance_squared((x, z), (nx, nz)), nz, nx)
                   for nz in range(SIZE) for nx in range(SIZE)
                   if grid[nz][nx] == "-" and (nx, nz) not in used]
        assert options, ("Kein Ersatz-Passantenspawn", x, z)
        _, nz, nx = min(options)
        grid[nz][nx] = "N"
    assert len(cells_with_char(grid, "N")) == META["passanten"]


def light_block_options(grid, x, z):
    anchor = grid[z][x]
    satellite = LIGHT_SATELLITE_FOR[anchor]
    options = []
    for dx, dz in LIGHT_BLOCK_OFFSETS:
        cells = block_cells(x, z, dx, dz)
        if all(0 <= cx < SIZE and 0 <= cz < SIZE
               and grid[cz][cx] == (anchor if (cx, cz) == (x, z) else satellite)
               for cx, cz in cells):
            options.append(cells)
    return options


def light_blocks(grid):
    blocks = []
    used = set()
    for x, z in sorted((x, z) for z in range(SIZE) for x in range(SIZE)
                       if grid[z][x] in LIGHT_ANCHOR_CHARS):
        options = light_block_options(grid, x, z)
        assert len(options) == 1, ("Lichtblock fehlt/mehrdeutig", x, z, len(options))
        cells = options[0]
        assert not used.intersection(cells), ("Lichtblock ueberlappt", x, z)
        used.update(cells)
        blocks.append(cells)
    lights = set()
    for char in LIGHT_CHARS:
        lights |= cells_with_char(grid, char)
    assert used == lights, ("Lichtblock unvollstaendig",
                            len(lights - used), len(used - lights))
    return blocks


def max_light_distance(grid):
    lights = set()
    for char in LIGHT_CHARS:
        lights |= cells_with_char(grid, char)
    worst = 0
    for z in range(SIZE):
        for x in range(SIZE):
            if grid[z][x] not in WALKABLE:
                continue
            distance = min((abs(x - lx) + abs(z - lz) for lx, lz in lights),
                           default=SIZE * 2)
            worst = max(worst, distance)
    return worst


def place_fences(grid):
    for z in range(1, SIZE - 1):
        if in_cross(z):
            continue
        for x in (WATER_X[0], WATER_X[1]):
            assert grid[z][x] == "A", ("Wasserzaun", x, z, grid[z][x])
            grid[z][x] = "E"
    for z0, z1 in CROSS_Z:
        for z in (z0, z1):
            for x in range(WATER_X[0], WATER_X[1] + 1):
                assert grid[z][x] == "u", ("Brueckenzaun", x, z, grid[z][x])
                grid[z][x] = "G"


def make_grid():
    grid = base_grid()
    for start, end in VERTICAL:
        for z in range(1, SIZE - 1):
            for x in range(start, end + 1):
                grid[z][x] = "-"
    for z in range(1, SIZE - 1):
        for x in range(WATER_X[0], WATER_X[1] + 1):
            grid[z][x] = "A"
    for z0, z1 in CROSS_Z:
        for z in range(z0, z1 + 1):
            for x in range(1, SIZE - 1):
                grid[z][x] = "-"
            for x in range(WATER_X[0], WATER_X[1] + 1):
                grid[z][x] = "u"
    place_fences(grid)
    for spec in front_specs():
        apply_front(grid, spec)
    for x, z in BENCH_CELLS:
        assert grid[z][x] == "-", ("Bankzone", x, z, grid[z][x])
        grid[z][x] = "B"
    assert grid[SPAWN[1]][SPAWN[0]] == "-"
    grid[SPAWN[1]][SPAWN[0]] = "P"
    place_lights(grid)
    cop_candidates = {cell for cell in spawn_candidates(grid)
                      if distance_squared(cell, SPAWN) > COP_SPAWN_MIN_DISTANCE ** 2}
    cops = select_farthest(cop_candidates, META["cops"], {SPAWN})
    for x, z in cops:
        grid[z][x] = "C"
    selected = {SPAWN} | set(cops)
    civilians = select_farthest(cells_with_char(grid, "-"), META["passanten"], selected)
    for x, z in civilians:
        grid[z][x] = "N"
    expand_light_blocks(grid)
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


def cells_with_char(grid, char):
    return {(x, z) for z in range(SIZE) for x in range(SIZE)
            if grid[z][x] == char}


def front_cells(specs=None):
    if specs is None:
        specs = front_specs()
    return {cell for spec in specs for cell in spec["front"]}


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
    assert len(SHOP_SEGMENTS) == 20
    assert len(front_specs()) == 32
    assert META["skin"] == "mall" and META["seed"] == 9
    assert META["passanten"] == 60 and META["abstand"] == 25
    bridges = set()
    for char in BRIDGE_CHARS:
        bridges |= cells_with_char(grid, char)
    assert len(bridges) == 180, ("Bruecken", len(bridges), 180)
    walkable_bridges = set()
    for char in BRIDGE_WALK_CHARS:
        walkable_bridges |= cells_with_char(grid, char)
    assert len(walkable_bridges) == 108, ("Bruecken begehbar", len(walkable_bridges), 108)
    water = set()
    for char in WATER_CHARS:
        water |= cells_with_char(grid, char)
    assert len(water) == 2100, ("Wasser", len(water), 2100)
    for z in range(1, SIZE - 1):
        if not in_cross(z):
            assert grid[z][WATER_X[0]] == grid[z][WATER_X[1]] == "E", ("Wasserzaun", z)
    for z0, z1 in CROSS_Z:
        for x in range(WATER_X[0], WATER_X[1] + 1):
            assert grid[z0][x] == grid[z1][x] == "G", ("Brueckenzaun", x, z0, z1)
            for z in range(z0 + 1, z1):
                assert grid[z][x] in BRIDGE_WALK_CHARS, ("Bruecke offen", x, z)
    expected_counts = {
        "P": 1, "C": 10, "N": 60, "B": 30, "S": 32,
        "A": 1750, "E": 350, "G": 72,
        "I": 494, "J": 72, "r": 4, "v": 2,
        "m": 1482, "o": 216, "w": 12, "x": 6, "u": 84,
    }
    for char, expected in expected_counts.items():
        actual = sum(row.count(char) for row in grid)
        assert actual == expected, (char, actual, expected)
    blocks = light_blocks(grid)
    assert len(blocks) == 572, ("Lichtbloecke", len(blocks), 572)
    for row_index, z0, z1 in SHOP_SEGMENTS:
        start, end = SHOP_ROWS[row_index]
        for z in range(z0, z1 + 1):
            for x in range(start, end + 1):
                assert grid[z][x] in SHOP_CHARS, ("Shop offen", x, z, grid[z][x])
    specs = front_specs()
    glass = cells_with_char(grid, "W") | cells_with_char(grid, "V")
    assert len(glass) * 3 > len(front_cells(specs)) * 2, "Zu wenig Schaufenster"
    assert len(cells_with_char(grid, "V")) * 2 > len(glass), "Zu wenig Licht im Glas"
    assert set(BENCH_CELLS) == cells_with_char(grid, "B")
    assert max_light_distance(grid) <= LIGHT_RADIUS, ("Lichtabdeckung", max_light_distance(grid))
    seen = reachable(grid, SPAWN, WALKABLE)
    character_cells = {(x, z) for z in range(SIZE) for x in range(SIZE)
                       if grid[z][x] in WALKABLE}
    assert seen == character_cells, ("Wege nicht zusammenhaengend",
                                    len(character_cells - seen))
    assert not any(grid[z][x] in SHOP_CHARS or grid[z][x] in "BAEG"
                   for x, z in seen)
    for char in WALKABLE:
        assert cells_with_char(grid, char) <= seen, ("Marker nicht erreichbar", char)
    for spec in specs:
        spray = 0
        for cell in spec["front"]:
            x, z = cell
            ax, az = spec["aisle"][cell]
            assert grid[az][ax] in WALKABLE, ("Front nicht erreichbar", x, z)
            char = grid[z][x]
            if char in "WV":
                for px, pz in spec["behind"][cell]:
                    assert grid[pz][px] == "O", ("Produkte fehlen", x, z, px, pz)
            if char == "S":
                spray += 1
        assert spray == 1, ("Spruehziel", spec["segment"], spray)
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
    level_path.write_text(make_map(grid), encoding="ascii", newline="\n")
    seen = reachable(grid, SPAWN, WALKABLE)
    witness = spray_capacity_witness(grid, seen)
    counts = {char: sum(row.count(char) for row in grid)
              for char in sorted(ALLOWED_CHARS)}
    print("Validiert: 192x192, 2 breite Laengsgaenge, 3 Quergaenge, 20 Shops")
    print("Zeichen:", counts)
    print(f"Begehbar zusammenhaengend: {len(seen)}; Kapazitaetszeuge: {len(witness)}")
    print("Lichtbloecke:", len(light_blocks(grid)), "; Lampen-Nodes: 2288")
    print("Maximaler Lichtabstand:", max_light_distance(grid))
    print("Geschrieben:", level_path)


if __name__ == "__main__":
    main()
