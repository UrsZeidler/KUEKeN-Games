#!/usr/bin/env python3
"""Erzeugt das produktive Industriebrachen-Level 1 fuer Issue #103.

Die Karte wird deterministisch aus dem freigegebenen Entwurf abgeleitet
und validiert. F und R werden durch die Mapgen-Builder in init.lua umgesetzt.
"""

from collections import deque
import os

HERE = os.path.dirname(os.path.abspath(__file__))
LEVELS_DIR = os.path.join(HERE, "..", "mods", "agitator_mapgen", "levels")

SIZE = 128
SPAWN = (64, 104)
CHIMNEY = (64, 20)
CHIMNEY_RADIUS = 3
HILL_SPECS = (
    ((14, 18), "h", 6),
    ((114, 18), "h", 6),
    ((14, 110), "h", 6),
    ((114, 110), "h", 6),
    ((46, 95), "k", 4),
    ((82, 95), "k", 4),
)
HILL_CENTERS = tuple(center for center, _char, _radius in HILL_SPECS)
HILL_HEIGHT_LIMITS = {"h": 6, "k": 4}
HILL_CHARS = frozenset(HILL_HEIGHT_LIMITS)

META = [
    "! zeit: 480",
    "! symbole: 3",
    "! cops: 3",
    "! passanten: 6",
    "! abstand: 20",
    "! spieler_min: 1",
    "! spieler_max: 4",
    "! seed: 1",
    "! tageszeit: 0.5",
    "! polizei_tempo: 1.8",
    "! skin: industrie",
]

HALLS = [
    (38, 47, 89, 74),
    (8, 48, 22, 72),
    (105, 48, 119, 72),
]

PATHS = [
    (34, 43, 93, 78),
    (4, 44, 26, 76),
    (101, 44, 123, 76),
]

CHIMNEY_PAD = (60, 16, 68, 24)

ROADS = [
    (27, 8, 31, 119),
    (96, 8, 100, 119),
    (27, 8, 100, 12),
    (27, 38, 100, 42),
    (27, 78, 100, 82),
    (27, 108, 100, 112),
    (60, 78, 67, 119),
    (60, 26, 67, 38),
]

GRASS = [
    (3, 90, 14, 103),
    (113, 90, 124, 103),
]

SPRAY_TARGETS = [(64, 74), (22, 60), (80, 47)]
COPS = [(29, 20), (98, 20), (84, 110)]
PASSANTS = [(40, 40), (88, 40), (40, 80), (88, 80), (45, 110), (64, 92)]
LANTERNS = [(26, 36), (32, 36), (95, 36), (101, 36),
            (26, 84), (32, 84), (95, 84), (101, 84)]


def in_rect(x, z, rect):
    x0, z0, x1, z1 = rect
    return x0 <= x <= x1 and z0 <= z <= z1


def in_any(x, z, rects):
    return any(in_rect(x, z, rect) for rect in rects)


def fill_rect(grid, rect, char):
    x0, z0, x1, z1 = rect
    for z in range(z0, z1 + 1):
        for x in range(x0, x1 + 1):
            grid[z][x] = char


def hill_footprint(center=None):
    specs = HILL_SPECS
    if center is not None:
        specs = tuple(spec for spec in HILL_SPECS if spec[0] == center)
    assert specs, ("Unbekannter Huegel", center)
    cells = set()
    for (cx, cz), _char, radius in specs:
        for dz in range(-radius, radius + 1):
            for dx in range(-radius, radius + 1):
                if dx * dx + dz * dz <= radius * radius:
                    cells.add((cx + dx, cz + dz))
    return cells


def fill_hills(grid):
    for center, char, _radius in HILL_SPECS:
        for x, z in hill_footprint(center):
            if (0 <= z < len(grid) and 0 <= x < len(grid[z])
                    and grid[z][x] == "."):
                grid[z][x] = char


def make_grid():
    grid = [["." for _ in range(SIZE)] for _ in range(SIZE)]
    for rect in GRASS:
        fill_rect(grid, rect, "G")
    for rect in PATHS:
        fill_rect(grid, rect, ",")
    fill_rect(grid, CHIMNEY_PAD, ".")
    for rect in ROADS:
        fill_rect(grid, rect, "-")
    for rect in HALLS:
        fill_rect(grid, rect, "F")
    for i in range(SIZE):
        grid[0][i] = "#"
        grid[SIZE - 1][i] = "#"
        grid[i][0] = "#"
        grid[i][SIZE - 1] = "#"
    fill_hills(grid)
    for x, z in SPRAY_TARGETS:
        grid[z][x] = "S"
    for x, z in LANTERNS:
        grid[z][x] = "L"
    for x, z in COPS:
        grid[z][x] = "C"
    for x, z in PASSANTS:
        grid[z][x] = "N"
    grid[SPAWN[1]][SPAWN[0]] = "P"
    grid[CHIMNEY[1]][CHIMNEY[0]] = "R"
    return grid


def make_map():
    grid = make_grid()
    rows = ["".join(row) for row in grid]
    return "\n".join(META + [""] + rows) + "\n"


def chimney_cells():
    cx, cz = CHIMNEY
    cells = set()
    for dz in range(-CHIMNEY_RADIUS, CHIMNEY_RADIUS + 1):
        for dx in range(-CHIMNEY_RADIUS, CHIMNEY_RADIUS + 1):
            if dx * dx + dz * dz <= CHIMNEY_RADIUS * CHIMNEY_RADIUS:
                cells.add((cx + dx, cz + dz))
    return cells


def reachable(grid, start, allowed, banned=frozenset()):
    queue = deque([start])
    seen = {start}
    while queue:
        x, z = queue.popleft()
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, nz = x + dx, z + dz
            pos = (nx, nz)
            if not (0 <= nx < SIZE and 0 <= nz < SIZE):
                continue
            if pos in seen or pos in banned:
                continue
            if grid[nz][nx] not in allowed:
                continue
            seen.add(pos)
            queue.append(pos)
    return seen


GATE_DIRECTIONS = ((1, 0), (-1, 0), (0, 1), (0, -1))
GATE_OPEN_CHARS = frozenset((".", ",", "X", "-", "G", "P", "C", "N"))


def grid_char(grid, x, z):
    if 0 <= z < len(grid) and 0 <= x < len(grid[z]):
        return grid[z][x]
    return "."


def hill_heights(grid):
    heights = {}
    for z, row in enumerate(grid):
        for x, char in enumerate(row):
            if char not in HILL_CHARS:
                continue
            height = HILL_HEIGHT_LIMITS[char]
            for distance in range(1, height + 1):
                outside = False
                for dx in range(-distance, distance + 1):
                    dz = distance - abs(dx)
                    if (grid_char(grid, x + dx, z + dz) not in HILL_CHARS
                            or grid_char(grid, x + dx, z - dz) not in HILL_CHARS):
                        outside = True
                if outside:
                    height = distance
                    break
            heights[(x, z)] = height
    return heights


def hill_components(grid, chars=HILL_CHARS):
    seen = set()
    components = []
    for z, row in enumerate(grid):
        for x, char in enumerate(row):
            if char not in chars or (x, z) in seen:
                continue
            queue = deque([(x, z)])
            seen.add((x, z))
            component = set()
            while queue:
                cx, cz = queue.popleft()
                component.add((cx, cz))
                for dx, dz in GATE_DIRECTIONS:
                    nx, nz = cx + dx, cz + dz
                    if ((nx, nz) not in seen
                            and grid_char(grid, nx, nz) in chars):
                        seen.add((nx, nz))
                        queue.append((nx, nz))
            components.append(component)
    return components


def factory_walls(grid):
    walls = set()
    for z, row in enumerate(grid):
        for x, char in enumerate(row):
            if char != "F":
                continue
            if any(grid_char(grid, x + dx, z + dz) != "F"
                   for dx, dz in GATE_DIRECTIONS):
                walls.add((x, z))
    return walls


def gate_geometry(grid):
    openings, frames = set(), set()
    for z, row in enumerate(grid):
        for x, char in enumerate(row):
            if char != "S":
                continue
            outward = [(dx, dz) for dx, dz in GATE_DIRECTIONS
                       if grid_char(grid, x + dx, z + dz) in GATE_OPEN_CHARS]
            if len(outward) != 1:
                continue
            ox, oz = outward[0]
            ix, iz = -ox, -oz
            perp_x, perp_z = -oz, ox
            for side in (1, -1):
                cells = []
                valid = True
                for step in (1, 2, 3):
                    bx = x + perp_x * side * step
                    bz = z + perp_z * side * step
                    for depth in (0, 1):
                        cell = (bx + ix * depth, bz + iz * depth)
                        if grid_char(grid, *cell) != "F":
                            valid = False
                        cells.append(cell)
                if valid:
                    openings.update(cells)
                    frame = (x + perp_x * side * 4, z + perp_z * side * 4)
                    if grid_char(grid, *frame) == "F":
                        frames.add((x, z))
                        frames.add(frame)
                    break
    return openings, frames


def gate_openings(grid):
    return gate_geometry(grid)[0]


def gate_frames(grid):
    return gate_geometry(grid)[1]


def factory_hollow_cells(grid, openings):
    hollow = set()
    for start in sorted(openings):
        if start in hollow:
            continue
        stack = [start]
        region = set()
        while stack:
            x, z = stack.pop()
            if (x, z) in region or grid_char(grid, x, z) != "F":
                continue
            region.add((x, z))
            for dx, dz in GATE_DIRECTIONS:
                stack.append((x + dx, z + dz))
        hollow.update(region)
    return hollow


def validate(grid):
    assert len(grid) == SIZE
    assert all(len(row) == SIZE for row in grid)
    for i in range(SIZE):
        assert grid[0][i] == grid[SIZE - 1][i] == "#"
        assert grid[i][0] == grid[i][SIZE - 1] == "#"

    expected = {"P": 1, "R": 1, "S": 3, "C": 3, "N": 6, "L": 8}
    for char, count in expected.items():
        actual = sum(row.count(char) for row in grid)
        assert actual == count, (char, actual, count)

    heights = hill_heights(grid)
    big_components = hill_components(grid, "h")
    small_components = hill_components(grid, "k")
    assert len(big_components) == 4, ("Vier grosse Schotterhuegel",
                                      len(big_components))
    assert len(small_components) == 2, ("Zwei kleine Schotterhuegel",
                                        len(small_components))
    assert set(heights) == hill_footprint(), ("Schotterhuegel-Fussabdruecke",
                                               len(heights))
    expected_limits = {"h": 6, "k": 4}
    for (x, z), height in heights.items():
        char = grid[z][x]
        limit = expected_limits[char]
        assert height <= limit, ("Huegelhoehe", char, x, z, height, limit)

    for x, z in COPS + PASSANTS:
        assert in_any(x, z, ROADS), ("NPC-Marker nicht auf Strasse", x, z)
    for x, z in SPRAY_TARGETS:
        assert any(in_rect(x, z, hall) for hall in HALLS)
        assert any(grid[z + dz][x + dx] in ".,-GPCN"
                   for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)))

    cx, cz = CHIMNEY
    for z in range(cz - 4, cz + 5):
        for x in range(cx - 4, cx + 5):
            expected_char = "R" if (x, z) == CHIMNEY else "."
            assert grid[z][x] == expected_char, ("Schornsteinpad", x, z)
    assert not (chimney_cells() & {(x, z) for x, z in COPS + PASSANTS})

    gates, frames = gate_geometry(grid)
    assert len(gates) == 18, ("Hallentor-Oeffnungen", len(gates))
    assert len(frames) == 6, ("Hallentor-Rahmen", len(frames))
    hollow = factory_hollow_cells(grid, gates)
    all_factory = {(x, z) for z in range(SIZE) for x in range(SIZE)
                   if grid[z][x] == "F"}
    blocked = (set(chimney_cells()) | (all_factory - hollow)
               | (factory_walls(grid) - gates))
    for z in range(SIZE):
        for x in range(SIZE):
            if grid[z][x] in "#SL":
                blocked.add((x, z))
    walkable = {(x, z) for z in range(SIZE) for x in range(SIZE)
                if (grid[z][x] in ".,-GPCN" or grid[z][x] == "F")
                and (x, z) not in blocked}
    seen = reachable(grid, SPAWN, set(".,-GPCNF"), blocked)
    for x, z in SPRAY_TARGETS:
        assert any((x + dx, z + dz) in seen
                   for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))
                   ), ("Spruehziel nicht erreichbar", (x, z))
    for cell in gates:
        assert cell in seen, ("Hallentor nicht erreichbar", cell)
    assert seen == walkable, ("Nicht erreichbare begehbare Zellen",
                              len(walkable - seen))
    for target in COPS + PASSANTS:
        assert target in seen, ("NPC nicht erreichbar", target)

    road_cells = {(x, z) for z in range(SIZE) for x in range(SIZE)
                  if grid[z][x] in "-PCN"}
    road_seen = reachable(grid, SPAWN, set("-PCN"))
    assert road_seen == road_cells, ("Strassennetz nicht zusammenhaengend",
                                     len(road_cells - road_seen))
    north_target = (64, 30)
    assert north_target in road_seen
    west_road = {(x, z) for z in range(SIZE) for x in range(27, 32)}
    east_road = {(x, z) for z in range(SIZE) for x in range(96, 101)}
    assert north_target in reachable(grid, SPAWN, set("-PCN"), west_road), \
        "Ostumgehung nicht erreichbar"
    assert north_target in reachable(grid, SPAWN, set("-PCN"), east_road), \
        "Westumgehung nicht erreichbar"


def main():
    os.makedirs(LEVELS_DIR, exist_ok=True)
    grid = make_grid()
    validate(grid)
    path = os.path.join(LEVELS_DIR, "level1.txt")
    with open(path, "w", encoding="ascii", newline="\n") as fh:
        fh.write(make_map())
    print("Validiert: 128x128, 1 P, 1 R, 3 S, 3 C, 6 N, 8 L")
    print("Begehbare Zellen und beide Umgehungsrouten sind zusammenhaengend")
    print("Geschrieben:", os.path.normpath(path))


if __name__ == "__main__":
    main()
