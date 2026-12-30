"""Erzeugt die produktive Level-10-Karte "Regierungsviertel" deterministisch."""

from collections import deque
from pathlib import Path

HERE = Path(__file__).resolve().parent
GAME = HERE.parent
LEVELS_DIR = GAME / "mods" / "agitator_mapgen" / "levels"
SIZE = 256
SPAWN = (128, 244)
FOUNTAIN = (128, 88)
KANZLERAMT = (104, 8, 153, 46)
WINGS = ((62, 8, 103, 46), (154, 8, 191, 46))
BUILDINGS = (
    (8, 42, 37, 84),
    (218, 42, 247, 84),
    (8, 125, 22, 228),
    (233, 125, 247, 228),
)
COLUMNS = (
    (80, 52, 83, 55),
    (100, 52, 103, 55),
    (154, 52, 157, 55),
    (174, 52, 177, 55),
)
LAWNS = (
    (11, 102, 83, 108),
    (173, 102, 245, 108),
    (37, 126, 211, 132),
    (56, 144, 67, 232),
    (90, 144, 100, 232),
    (148, 144, 159, 232),
    (176, 144, 188, 232),
)
WARNING_PAIRS = ((60, 61), (94, 95), (153, 154), (181, 182))
WARNING_Z = 233
ROAD_RECTS = (
    (1, 1, 254, 6),
    (1, 250, 254, 254),
    (1, 1, 6, 254),
    (249, 1, 254, 254),
    (1, 60, 254, 66),
    (1, 116, 254, 122),
    (1, 136, 254, 142),
    (1, 238, 254, 244),
    (124, 1, 132, 254),
    (40, 1, 48, 254),
    (208, 1, 216, 254),
    (72, 133, 78, 238),
    (105, 133, 111, 238),
    (137, 133, 143, 238),
    (165, 133, 171, 238),
)
ROAD_CELLS = frozenset(
    (x, z) for x0, z0, x1, z1 in ROAD_RECTS
    for z in range(z0, z1 + 1) for x in range(x0, x1 + 1))
TREES = (
    (25, 105), (60, 105), (190, 105), (232, 105),
    (62, 166), (95, 206), (153, 176), (182, 216),
)
LAMPS = (
    (108, 47), (149, 47), (108, 7), (149, 7), (75, 47),
    (180, 47), (38, 60), (217, 70), (23, 160), (232, 200),
)
META = {
    "zeit": 720,
    "symbole": 12,
    "cops": 30,
    "passanten": 40,
    "abstand": 25,
    "spieler_min": 5,
    "spieler_max": 12,
    "seed": 10,
    "tageszeit": 0.75,
    "polizei_tempo": 3.4,
    "skin": "regierung",
    "house_floors": 3,
    "house_doors": "closed",
}
META_ORDER = (
    "zeit", "symbole", "cops", "passanten", "abstand", "spieler_min",
    "spieler_max", "seed", "tageszeit", "polizei_tempo", "skin",
    "house_floors", "house_doors",
)
DIRECTIONS = ((1, 0), (-1, 0), (0, 1), (0, -1))
OPEN = frozenset("-,.PCN")
ROAD = frozenset("-,.CN")
PLAYER = frozenset("-,.PCNG")
COP_ROAD = frozenset("-,.CN")
ALLOWED_CHARS = frozenset("#-,.GHKWIBZASPCNT")
SPRAY_TARGET_COUNT = 24
COP_SPAWN_MIN_DISTANCE = 40
COP_PAIR_MIN_DISTANCE = 20


def rect_cells(rect):
    x0, z0, x1, z1 = rect
    return {(x, z) for z in range(z0, z1 + 1) for x in range(x0, x1 + 1)}


def fill(grid, rect, char):
    for x, z in rect_cells(rect):
        grid[z][x] = char


def distance_squared(a, b):
    return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2


def select_farthest(candidates, count, initial=()):
    remaining = sorted(set(candidates) - set(initial))
    reference = set(initial)
    chosen = []
    while remaining and len(chosen) < count:
        cell = max(remaining, key=lambda p: (
            min(distance_squared(p, other) for other in reference),
            -p[0], -p[1]))
        chosen.append(cell)
        reference.add(cell)
        remaining.remove(cell)
    assert len(chosen) == count, ("Zu wenige Kandidaten", count, len(chosen))
    return chosen


def fountain_cells():
    cx, cz = FOUNTAIN
    result = {"W": set(), "B": set(), "Z": set(), "road": set()}
    for z in range(SIZE):
        for x in range(SIZE):
            d2 = (x - cx) ** 2 + (z - cz) ** 2
            if d2 <= 14 ** 2:
                result["W"].add((x, z))
            elif d2 <= 16 ** 2:
                result["B"].add((x, z))
            elif d2 <= 18 ** 2:
                result["Z"].add((x, z))
            elif d2 <= 23 ** 2:
                result["road"].add((x, z))
    return result


def base_grid():
    grid = [["," for _ in range(SIZE)] for _ in range(SIZE)]
    for i in range(SIZE):
        grid[0][i] = grid[SIZE - 1][i] = "#"
        grid[i][0] = grid[i][SIZE - 1] = "#"
    for rect in ROAD_RECTS:
        fill(grid, rect, "-")
    fill(grid, KANZLERAMT, "K")
    for rect in WINGS + BUILDINGS:
        fill(grid, rect, "H")
    for rect in COLUMNS:
        fill(grid, rect, "I")
    for rect in LAWNS:
        fill(grid, rect, "G")
    for x, z in ROAD_CELLS:
        if grid[z][x] == "G":
            grid[z][x] = "-"
    fountain = fountain_cells()
    for char in ("W", "B", "Z"):
        for x, z in fountain[char]:
            assert grid[z][x] in "-,", ("Brunnen kollidiert", char, x, z, grid[z][x])
            grid[z][x] = char
    for x, z in fountain["road"]:
        if grid[z][x] in "-,":
            grid[z][x] = "-"
    for x0, x1 in WARNING_PAIRS:
        for x in (x0, x1):
            assert grid[WARNING_Z][x] in "-,", ("Warnschildzone", x)
            assert grid[WARNING_Z - 1][x] == "G", ("Warnschild nicht am Rasen", x)
            assert grid[WARNING_Z + 1][x] in "-,", ("Warnschild ohne Südzugang", x)
            grid[WARNING_Z][x] = "A"
    for x, z in TREES:
        assert grid[z][x] == "G", ("Baum nicht auf Rasen", x, z, grid[z][x])
        grid[z][x] = "T"
    assert grid[SPAWN[1]][SPAWN[0]] == "-"
    grid[SPAWN[1]][SPAWN[0]] = "P"
    return grid


def spray_candidates(grid):
    result = set()
    for z in range(1, SIZE - 1):
        for x in range(1, SIZE - 1):
            if grid[z][x] not in "-,":
                continue
            neighbors = [grid[z + dz][x + dx] for dx, dz in DIRECTIONS]
            if sum(char in "-," for char in neighbors) < 3:
                continue
            if any(char in "HK" for char in neighbors):
                result.add((x, z))
    return result


def select_spray_targets(grid):
    remaining = set(spray_candidates(grid))
    reference = {SPAWN}
    chosen = []
    while remaining and len(chosen) < SPRAY_TARGET_COUNT:
        valid = [cell for cell in remaining
                 if all(distance_squared(cell, other) > META["abstand"] ** 2
                        for other in reference)]
        if not valid:
            break
        cell = max(valid, key=lambda p: (
            min(distance_squared(p, other) for other in reference),
            -p[0], -p[1]))
        chosen.append(cell)
        reference.add(cell)
        remaining.remove(cell)
    assert len(chosen) == SPRAY_TARGET_COUNT, (
        "Zu wenig verteilte Fassaden", len(chosen))
    return chosen


def spawn_candidates(grid):
    result = set()
    for z in range(2, SIZE - 2):
        for x in range(2, SIZE - 2):
            if grid[z][x] not in "-,":
                continue
            if distance_squared((x, z), SPAWN) <= COP_SPAWN_MIN_DISTANCE ** 2:
                continue
            if all(grid[z + dz][x + dx] in "-,"
                   for dz in range(-2, 3) for dx in range(-2, 3)):
                result.add((x, z))
    return result


def make_grid():
    grid = base_grid()
    spray = select_spray_targets(grid)
    for x, z in spray:
        grid[z][x] = "S"
    cops = select_farthest(spawn_candidates(grid), META["cops"], {SPAWN})
    for x, z in cops:
        grid[z][x] = "C"
    civilian_candidates = {(x, z) for z in range(1, SIZE - 1)
                           for x in range(1, SIZE - 1) if grid[z][x] in "-,"}
    civilians = select_farthest(civilian_candidates, META["passanten"],
                                {SPAWN} | set(cops))
    for x, z in civilians:
        grid[z][x] = "N"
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
    unseen = cells_with_char(grid, char)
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


def spray_capacity_witness(grid, seen):
    targets = cells_with_char(grid, "S")
    for x, z in targets:
        assert any((x + dx, z + dz) in seen for dx, dz in DIRECTIONS), (
            "Spruehziel nicht erreichbar", (x, z))
    ordered = sorted(targets)
    for index, cell in enumerate(ordered):
        for other in ordered[index + 1:]:
            assert distance_squared(cell, other) > META["abstand"] ** 2, (
                "Spruehziele zu dicht", cell, other)
    assert len(targets) >= META["symbole"] + 2
    return targets


def validate(grid):
    assert len(grid) == SIZE
    assert all(len(row) == SIZE for row in grid)
    for z, row in enumerate(grid):
        for x, char in enumerate(row):
            assert char in ALLOWED_CHARS, ("Unbekanntes Zeichen", x, z, char)
    for i in range(SIZE):
        assert grid[0][i] == grid[SIZE - 1][i] == "#"
        assert grid[i][0] == grid[i][SIZE - 1] == "#"
    assert META == {
        "zeit": 720, "symbole": 12, "cops": 30, "passanten": 40,
        "abstand": 25, "spieler_min": 5, "spieler_max": 12, "seed": 10,
        "tageszeit": 0.75, "polizei_tempo": 3.4, "skin": "regierung",
        "house_floors": 3, "house_doors": "closed",
    }
    assert cells_with_char(grid, "K") == rect_cells(KANZLERAMT)
    expected_h = set()
    for rect in WINGS + BUILDINGS:
        expected_h |= rect_cells(rect)
    assert cells_with_char(grid, "H") == expected_h
    assert len(regions(grid, "K")) == 1
    h_regions = regions(grid, "H")
    assert len(h_regions) == len(WINGS) + len(BUILDINGS)
    assert {frozenset(region) for region in h_regions} == {
        frozenset(rect_cells(rect)) for rect in WINGS + BUILDINGS}
    expected_columns = set()
    for rect in COLUMNS:
        expected_columns |= rect_cells(rect)
    assert cells_with_char(grid, "I") == expected_columns
    column_regions = regions(grid, "I")
    assert len(column_regions) == 4
    assert all(len(region) == 16 for region in column_regions)
    expected_lawns = {cell for rect in LAWNS for cell in rect_cells(rect)
                      if cell not in ROAD_CELLS and cell not in TREES}
    assert cells_with_char(grid, "G") == expected_lawns
    assert cells_with_char(grid, "T") == set(TREES)
    assert not ((expected_lawns | set(TREES)) & ROAD_CELLS)
    lawn_regions = regions(grid, "G")
    assert len(lawn_regions) == 11
    assert all(region <= expected_lawns for region in lawn_regions)
    tree_regions = regions(grid, "T")
    assert len(tree_regions) == len(TREES)
    assert all(len(region) == 1 for region in tree_regions)
    for x, z in TREES:
        for dx in range(-3, 4):
            for dz in range(-3, 4):
                cell = (x + dx, z + dz)
                if dx * dx + dz * dz <= 11:
                    assert cell == (x, z) or cell in expected_lawns, (
                        "Baumkrone ausserhalb Rasen", cell)
    for x in range(120, 133):
        for z in range(144, 233):
            assert grid[z][x] in OPEN, ("Mittlerer Weg blockiert", x, z, grid[z][x])
    for x, z in LAMPS:
        assert grid[z][x] in OPEN, ("Lampe nicht ueber offenem Boden", x, z)
    fountain = fountain_cells()
    for char in ("W", "B", "Z"):
        assert cells_with_char(grid, char) == fountain[char], char
    expected_warning = {(x, WARNING_Z) for pair in WARNING_PAIRS for x in pair}
    assert cells_with_char(grid, "A") == expected_warning
    warning_regions = regions(grid, "A")
    assert len(warning_regions) == len(WARNING_PAIRS)
    assert all(len(region) == 2 for region in warning_regions)
    for x0, x1 in WARNING_PAIRS:
        assert x1 == x0 + 1
        for x in (x0, x1):
            assert grid[WARNING_Z - 1][x] == "G"
            assert grid[WARNING_Z + 1][x] in OPEN
    expected_counts = {"P": 1, "C": 30, "N": 40, "S": SPRAY_TARGET_COUNT,
                       "A": 2 * len(WARNING_PAIRS), "T": len(TREES)}
    for char, expected in expected_counts.items():
        actual = sum(row.count(char) for row in grid)
        assert actual == expected, (char, actual, expected)
    assert cells_with_char(grid, "P") == {SPAWN}
    assert SPAWN[1] > max(z for _x, z in expected_lawns)
    open_cells = {(x, z) for z in range(SIZE) for x in range(SIZE)
                  if grid[z][x] in OPEN}
    seen = reachable(grid, SPAWN, OPEN)
    assert seen == open_cells, ("Wege nicht zusammenhaengend", len(open_cells - seen))
    player_cells = open_cells | expected_lawns
    player_seen = reachable(grid, SPAWN, PLAYER)
    assert player_seen == player_cells, ("Rasen nicht erreichbar", len(player_cells - player_seen))
    road_cells = {(x, z) for z in range(SIZE) for x in range(SIZE)
                  if grid[z][x] in ROAD}
    cops = cells_with_char(grid, "C")
    road_seen = reachable(grid, min(cops), ROAD)
    assert road_seen == road_cells, ("Patrouillennetz nicht zusammenhaengend",
                                    len(road_cells - road_seen))
    for x, z in cops:
        for dz in range(-2, 3):
            for dx in range(-2, 3):
                assert grid[z + dz][x + dx] in COP_ROAD, ("Cop-Zone nicht frei", (x, z))
        assert distance_squared((x, z), SPAWN) > COP_SPAWN_MIN_DISTANCE ** 2
    ordered_cops = sorted(cops)
    for index, cell in enumerate(ordered_cops):
        for other in ordered_cops[index + 1:]:
            assert distance_squared(cell, other) > COP_PAIR_MIN_DISTANCE ** 2, (
                "Cops zu dicht", cell, other)
    civilians = cells_with_char(grid, "N")
    assert civilians <= seen
    for x, z in cells_with_char(grid, "S"):
        assert any(grid[z + dz][x + dx] in "HK" for dx, dz in DIRECTIONS), (
            "Keine Regierungsfassade", (x, z))
    spray_capacity_witness(grid, seen)
    for region in warning_regions:
        for x, z in region:
            assert (x, z + 1) in seen, ("Warnschild nicht lesbar", (x, z))


def main():
    grid = make_grid()
    validate(grid)
    levels_dir = Path(LEVELS_DIR)
    levels_dir.mkdir(parents=True, exist_ok=True)
    level_path = levels_dir / "level10.txt"
    level_path.write_text(make_map(grid), encoding="ascii", newline="\n")
    seen = reachable(grid, SPAWN, OPEN)
    counts = {char: sum(row.count(char) for row in grid)
              for char in sorted(ALLOWED_CHARS)}
    print("Validiert: 256x256, Kanzleramt, 4 Saeulen, 11 Rasenbereiche, "
          f"{len(TREES)} Baeume, {len(LAMPS)} Lampen, Brunnenzaun")
    print("Zeichen:", counts)
    print(f"Wege zusammenhaengend: {len(seen)}; Cops: {META['cops']}; "
          f"Passanten: {META['passanten']}; Spruehziele: {SPRAY_TARGET_COUNT}")
    print("Geschrieben:", level_path)


if __name__ == "__main__":
    main()
