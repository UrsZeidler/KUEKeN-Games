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
SPAWN = (96, 12)
META = {
    "zeit": 600,
    "symbole": 10,
    "cops": 15,
    "passanten": 0,
    "abstand": 25,
    "spieler_min": 5,
    "spieler_max": 12,
    "seed": 8,
    "skin": "stadion",
}
META_ORDER = (
    "zeit", "symbole", "cops", "passanten", "abstand", "spieler_min",
    "spieler_max", "seed", "skin",
)
DIRECTIONS = ((1, 0), (-1, 0), (0, 1), (0, -1))
WALKABLE = frozenset("-,.PCNUdefgij")
OPEN = frozenset("-,.P")
ROAD = frozenset("-,CN")
COP_ROAD = frozenset("-,CN")
RANK_HEIGHTS = {str(height): height for height in range(1, 10)}
RANK_HEIGHTS.update({"a": 10, "b": 11, "c": 12})
HEIGHT_CHARS = {height: char for char, height in RANK_HEIGHTS.items()}
TUNNEL_HEIGHTS = {"d": 7, "e": 8, "f": 9, "g": 10, "i": 11, "j": 12}
TUNNEL_CHARS = {height: char for char, height in TUNNEL_HEIGHTS.items()}
ALLOWED_CHARS = frozenset("#-,.GSLPCNUZ123456789abcdefgij")
SPRAY_TARGET_COUNT = 32
LANTERN_COUNT = 24
GAP_COUNT = 8
COP_SPAWN_MIN_DISTANCE = 50
COP_PAIR_MIN_DISTANCE = 20
RADIALS = tuple((math.cos(gap * math.tau / GAP_COUNT),
                 math.sin(gap * math.tau / GAP_COUNT))
                for gap in range(GAP_COUNT))


def inside_ellipse(x, z, rx, rz):
    dx = (x - CENTER[0]) / rx
    dz = (z - CENTER[1]) / rz
    return dx * dx + dz * dz <= 1.0


def ellipse_cells(rx, rz):
    return {(x, z) for z in range(SIZE) for x in range(SIZE)
            if inside_ellipse(x, z, rx, rz)}


def lower_ring(height):
    return (ellipse_cells(60 + 2 * height, 42 + 2 * height)
            - ellipse_cells(58 + 2 * height, 40 + 2 * height))


def upper_ring(height):
    return (ellipse_cells(64 + 2 * height, 46 + 2 * height)
            - ellipse_cells(62 + 2 * height, 44 + 2 * height))


def rank_ring(height):
    return lower_ring(height) if height <= 6 else upper_ring(height)


def field_cells():
    return ellipse_cells(58, 40)


def fence_cells():
    return ellipse_cells(60, 42) - field_cells()


def path_cells():
    return ellipse_cells(76, 58) - ellipse_cells(72, 54)


def is_radial_gap(x, z):
    dx, dz = x - CENTER[0], z - CENTER[1]
    for ux, uz in RADIALS:
        along = dx * ux + dz * uz
        perpendicular = abs(-dx * uz + dz * ux)
        if 0 < along < 96 and perpendicular <= 1.0:
            return True
    return False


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
    outer_road = ellipse_cells(92, 74) - ellipse_cells(88, 70)
    path = path_cells()
    field = field_cells()
    fence = fence_cells()
    rings = {height: rank_ring(height) for height in range(1, 13)}
    for z in range(SIZE):
        for x in range(SIZE):
            cell = (x, z)
            if cell in outer_road:
                grid[z][x] = "-"
            if cell in path:
                grid[z][x] = "U"
            if cell in field:
                grid[z][x] = "G"
            if cell in fence:
                grid[z][x] = "Z"
            for height, cells in rings.items():
                if cell in cells:
                    grid[z][x] = HEIGHT_CHARS[height]
                    break
    for z in range(1, SIZE - 1):
        for x in range(1, SIZE - 1):
            char = grid[z][x]
            if char in RANK_HEIGHTS and is_radial_gap(x, z):
                height = RANK_HEIGHTS[char]
                grid[z][x] = "-" if height <= 6 else TUNNEL_CHARS[height]
    for z in range(SPAWN[1], 25):
        for x in range(SPAWN[0] - 3, SPAWN[0] + 4):
            grid[z][x] = "-"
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
    cop_candidates = set()
    for char in ",-":
        cop_candidates |= spawn_candidates(grid, char, 2, COP_ROAD)
    cop_candidates = {cell for cell in cop_candidates
                      if not inside_ellipse(*cell, 88, 70)
                      and distance_squared(cell, SPAWN) > COP_SPAWN_MIN_DISTANCE ** 2}
    cops = select_farthest(cop_candidates, META["cops"], {SPAWN})
    for x, z in cops:
        grid[z][x] = "C"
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
            if grid[z][x] not in ",-" or inside_ellipse(x, z, 88, 70):
                continue
            neighbors = [grid[z + dz][x + dx] for dx, dz in DIRECTIONS]
            if sum(char in OPEN for char in neighbors) < 3:
                continue
            for dx, dz in DIRECTIONS:
                if grid[z + dz][x + dx] not in RANK_HEIGHTS:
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
    assert META["skin"] == "stadion", "Stadion-Skin fehlt"
    assert META["passanten"] == 0, "Passanten muessen ausgeschlossen sein"
    expected_counts = {"P": 1, "C": META["cops"], "N": META["passanten"],
                       "S": SPRAY_TARGET_COUNT, "L": LANTERN_COUNT}
    for char, expected in expected_counts.items():
        actual = sum(row.count(char) for row in grid)
        assert actual == expected, (char, actual, expected)
    for char, height in RANK_HEIGHTS.items():
        expected = {cell for cell in rank_ring(height)
                    if not is_radial_gap(*cell)}
        actual = cells_with_char(grid, char)
        assert actual == expected, ("Stufe", char, height,
                                   len(actual), len(expected))
        for x, z in actual:
            assert (SIZE - 1 - x, z) in actual, ("Oval nicht X-symmetrisch", char, x, z)
            assert (x, SIZE - 1 - z) in actual, ("Oval nicht Z-symmetrisch", char, x, z)
    for char, height in TUNNEL_HEIGHTS.items():
        expected = {cell for cell in rank_ring(height) if is_radial_gap(*cell)}
        actual = cells_with_char(grid, char)
        assert actual == expected, ("Tunnelstufe", char, height,
                                   len(actual), len(expected))
        for x, z in actual:
            assert (SIZE - 1 - x, z) in actual, ("Tunnel nicht X-symmetrisch", char, x, z)
            assert (x, SIZE - 1 - z) in actual, ("Tunnel nicht Z-symmetrisch", char, x, z)
    assert cells_with_char(grid, "U") == path_cells(), "Tunnelweg nicht durchgehend"
    assert cells_with_char(grid, "Z") == fence_cells(), "Zaun nicht durchgehend"
    assert cells_with_char(grid, "G") == field_cells(), "Rasenflaeche veraendert"
    assert not inside_ellipse(*SPAWN, 88, 70), "Spawn nicht ausserhalb des Stadions"
    for x, z in cells_with_char(grid, "P"):
        for dz in range(-2, 3):
            for dx in range(-2, 3):
                assert grid[z + dz][x + dx] in WALKABLE, ("Spawn nicht frei", (x, z))
    cops = cells_with_char(grid, "C")
    for x, z in cops:
        for dz in range(-2, 3):
            for dx in range(-2, 3):
                assert grid[z + dz][x + dx] in COP_ROAD, ("Cop-Zone nicht frei", (x, z))
        assert not inside_ellipse(x, z, 88, 70), ("Cop nicht aussen", (x, z))
        assert distance_squared((x, z), SPAWN) > COP_SPAWN_MIN_DISTANCE ** 2, (
            "Cop zu nah am Spawn", (x, z))
    ordered_cops = sorted(cops)
    for index, cell in enumerate(ordered_cops):
        for other in ordered_cops[index + 1:]:
            assert distance_squared(cell, other) > COP_PAIR_MIN_DISTANCE ** 2, (
                "Cops zu dicht zusammen", cell, other)
    character_cells = {(x, z) for z in range(SIZE) for x in range(SIZE)
                       if grid[z][x] in WALKABLE}
    seen = reachable(grid, SPAWN, WALKABLE)
    assert seen == character_cells, ("Wege nicht zusammenhaengend",
                                    len(character_cells - seen))
    assert not any(grid[z][x] in "GZ" for x, z in seen), "Rasen oder Zaun betretbar"
    road_cells = {(x, z) for z in range(SIZE) for x in range(SIZE)
                  if grid[z][x] in ROAD and not inside_ellipse(x, z, 88, 70)}
    cop_start = min(cells_with_char(grid, "C"))
    road_seen = reachable(grid, cop_start, ROAD)
    assert road_seen == road_cells, ("Patrouillennetz nicht zusammenhaengend",
                                    len(road_cells - road_seen))
    for x, z in cells_with_char(grid, "S"):
        assert not inside_ellipse(x, z, 88, 70), ("Spruehziel nicht aussen", (x, z))
        assert any((x + dx, z + dz) in seen for dx, dz in DIRECTIONS), (
            "Spruehziel nicht erreichbar", (x, z))
        assert any(grid[z + dz][x + dx] in RANK_HEIGHTS
                   for dx, dz in DIRECTIONS), ("Keine S-Rangfassade", (x, z))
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
          f"{SPRAY_TARGET_COUNT} S, {LANTERN_COUNT} L, 12 Stufen")
    print(f"Stufen-Zellen: {sum(row.count(char) for row in grid for char in RANK_HEIGHTS)}; "
          f"G-Innenraum: {sum(row.count('G') for row in grid)}; "
          f"Zaun: {sum(row.count('Z') for row in grid)}; "
          f"Tunnelweg: {sum(row.count('U') for row in grid)}; "
          f"Tunnelzugänge: {sum(row.count(char) for row in grid for char in TUNNEL_HEIGHTS)}; "
          f"Zeichenraster zusammenhaengend: {len(seen)}; "
          f"Kapazitaetszeuge: {len(witness)}")
    print("Geschrieben:", level_path)


if __name__ == "__main__":
    main()
