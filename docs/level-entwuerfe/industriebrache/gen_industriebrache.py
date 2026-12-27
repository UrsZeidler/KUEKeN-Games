#!/usr/bin/env python3
"""Erzeugt den nicht produktiven 128x128-Entwurf fuer Issue #103.

F und R sind vorgeschlagene neue Kartenzeichen. Die TXT-Datei wird
absichtlich nicht als produktive Leveldatei abgelegt. Die PNG-Vorschau
visualisiert den von R ausgeloesten runden Schornstein bereits als Kreis.
"""

from collections import deque
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
SIZE = 128
SCALE = 8
MARGIN = 24
HEADER = 64
LEGEND = 168
SPAWN = (64, 104)
CHIMNEY = (64, 20)
CHIMNEY_RADIUS = 3

META = [
    "! zeit: 480",
    "! symbole: 3",
    "! cops: 3",
    "! passanten: 6",
    "! abstand: 20",
    "! spieler_min: 1",
    "! spieler_max: 4",
    "! tageszeit: 0.5",
    "! polizei_tempo: 1.8",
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
    (60, 16, 68, 24),
]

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

COLORS = {
    "#": (45, 48, 52),
    "-": (73, 77, 82),
    ".": (180, 182, 176),
    ",": (150, 138, 120),
    "G": (105, 137, 82),
    "F": (143, 78, 57),
    "S": (238, 190, 45),
    "P": (45, 180, 105),
    "C": (55, 105, 210),
    "N": (245, 245, 238),
    "L": (250, 220, 100),
    "R": (85, 52, 45),
}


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


def make_grid():
    grid = [["." for _ in range(SIZE)] for _ in range(SIZE)]
    for rect in GRASS:
        fill_rect(grid, rect, "G")
    for rect in PATHS:
        fill_rect(grid, rect, ",")
    for rect in ROADS:
        fill_rect(grid, rect, "-")
    for rect in HALLS:
        fill_rect(grid, rect, "F")
    for i in range(SIZE):
        grid[0][i] = "#"
        grid[SIZE - 1][i] = "#"
        grid[i][0] = "#"
        grid[i][SIZE - 1] = "#"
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

    for x, z in COPS + PASSANTS:
        assert in_any(x, z, ROADS), ("NPC-Marker nicht auf Strasse", x, z)
    for x, z in SPRAY_TARGETS:
        assert any(in_rect(x, z, hall) for hall in HALLS)
        assert any(grid[z + dz][x + dx] in ".,-GPCN"
                   for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)))

    cx, cz = CHIMNEY
    for z in range(cz - 4, cz + 5):
        for x in range(cx - 4, cx + 5):
            expected_char = "R" if (x, z) == CHIMNEY else ","
            assert grid[z][x] == expected_char, ("Schornsteinpad", x, z)
    assert not (chimney_cells() & {(x, z) for x, z in COPS + PASSANTS})

    blocked = set(chimney_cells())
    for z in range(SIZE):
        for x in range(SIZE):
            if grid[z][x] in "F#SL":
                blocked.add((x, z))
    walkable = {(x, z) for z in range(SIZE) for x in range(SIZE)
                if grid[z][x] in ".,-GPCN" and (x, z) not in blocked}
    seen = reachable(grid, SPAWN, set(".,-GPCN"), blocked)
    assert seen == walkable, ("Nicht erreichbare begehbare Zellen",
                              len(walkable - seen))
    for target in COPS + PASSANTS:
        assert target in seen, ("NPC nicht erreichbar", target)
    for x, z in SPRAY_TARGETS:
        assert any((x + dx, z + dz) in seen
                   for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)))

    road_cells = {(x, z) for z in range(SIZE) for x in range(SIZE)
                  if grid[z][x] in "-PCN"}
    road_seen = reachable(grid, SPAWN, set("-PCN"))
    assert road_seen == road_cells, ("Strassennetz nicht zusammenhaengend",
                                     len(road_cells - road_seen))
    north_target = (64, 30)
    assert north_target in road_seen
    west_road = {(x, z) for z in range(SIZE) for x in range(27, 32)}
    east_road = {(x, z) for z in range(SIZE) for x in range(96, 101)}
    assert north_target in reachable(grid, SPAWN, set("-PCN"), west_road)
    assert north_target in reachable(grid, SPAWN, set("-PCN"), east_road)


def load_font(size, bold=False):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    path = Path("/usr/share/fonts/truetype/dejavu") / name
    if path.exists():
        return ImageFont.truetype(str(path), size)
    return ImageFont.load_default(size=size)


def render_preview(grid):
    map_size = SIZE * SCALE
    width = map_size + 2 * MARGIN
    height = HEADER + map_size + LEGEND + MARGIN
    image = Image.new("RGB", (width, height), (244, 242, 236))
    draw = ImageDraw.Draw(image)
    title_font = load_font(28, True)
    label_font = load_font(17, True)
    small_font = load_font(15)
    marker_font = load_font(15, True)
    draw.text((MARGIN, 16), "Industriebrache - 128x128 Entwurf",
              fill=(35, 38, 40), font=title_font)
    ox, oy = MARGIN, HEADER

    for z in range(SIZE):
        for x in range(SIZE):
            char = grid[z][x]
            x0 = ox + x * SCALE
            y0 = oy + z * SCALE
            draw.rectangle((x0, y0, x0 + SCALE - 1, y0 + SCALE - 1),
                           fill=COLORS[char])

    for index, rect in enumerate(HALLS):
        x0, z0, x1, z1 = rect
        box = (ox + x0 * SCALE, oy + z0 * SCALE,
               ox + (x1 + 1) * SCALE - 1, oy + (z1 + 1) * SCALE - 1)
        draw.rectangle(box, outline=(80, 45, 38), width=3)
        for x in range(x0 + 4, x1, 4):
            draw.line((ox + x * SCALE, oy + z0 * SCALE,
                       ox + x * SCALE, oy + (z1 + 1) * SCALE - 1),
                      fill=(157, 91, 68), width=1)
        label = ("Zentrale Fabrikhalle", "Westwerk", "Ostwerk")[index]
        draw.text(((box[0] + box[2]) // 2, (box[1] + box[3]) // 2),
                  label, fill=(255, 244, 230), font=label_font, anchor="mm")

    for z in range(0, SIZE, 16):
        draw.line((ox, oy + z * SCALE, ox + map_size, oy + z * SCALE),
                  fill=(115, 115, 110), width=1)
        draw.line((ox + z * SCALE, oy, ox + z * SCALE, oy + map_size),
                  fill=(115, 115, 110), width=1)
    draw.rectangle((ox, oy, ox + map_size - 1, oy + map_size - 1),
                   outline=(35, 38, 40), width=2)

    cx = ox + (CHIMNEY[0] + 0.5) * SCALE
    cz = oy + (CHIMNEY[1] + 0.5) * SCALE
    radius = CHIMNEY_RADIUS * SCALE
    draw.ellipse((cx - radius - 3, cz - radius - 3,
                  cx + radius + 3, cz + radius + 3), fill=(45, 42, 40))
    draw.ellipse((cx - radius, cz - radius, cx + radius, cz + radius),
                 fill=(143, 78, 57), outline=(235, 190, 45), width=3)
    draw.ellipse((cx - radius // 2, cz - radius // 2,
                  cx + radius // 2, cz + radius // 2), fill=(35, 35, 38))
    draw.text((cx, cz), "R", fill="white", font=marker_font, anchor="mm")
    draw.text((cx, cz + radius + 18), "runder Schornstein",
              fill=(35, 38, 40), font=small_font, anchor="mm")

    for char, positions in (("S", SPRAY_TARGETS), ("C", COPS),
                            ("N", PASSANTS), ("P", [SPAWN])):
        for x, z in positions:
            px = ox + (x + 0.5) * SCALE
            pz = oy + (z + 0.5) * SCALE
            radius = 10 if char != "P" else 12
            fill = COLORS[char]
            text_color = "white" if char in "CP" else (35, 38, 40)
            draw.ellipse((px - radius, pz - radius, px + radius, pz + radius),
                         fill=fill, outline=(35, 38, 40), width=2)
            draw.text((px, pz), char, fill=text_color,
                      font=marker_font, anchor="mm")
    for x, z in LANTERNS:
        px = ox + (x + 0.5) * SCALE
        pz = oy + (z + 0.5) * SCALE
        draw.ellipse((px - 4, pz - 4, px + 4, pz + 4),
                     fill=(255, 244, 170), outline=(80, 70, 40))

    legend_y = HEADER + map_size + 18
    entries = [
        ("#", "Perimeter"), ("-", "Strasse"), (".", "Beton"),
        (",", "Pflaster"), ("F", "Fabrikhalle"), ("S", "Spruehziel"),
        ("P", "Spawn"), ("C", "Cop"), ("N", "Passant"),
        ("R", "runder Schornstein"), ("L", "Laterne"), ("G", "Gruenflaeche"),
    ]
    for index, (char, label) in enumerate(entries):
        row = index // 6
        column = index % 6
        x = MARGIN + column * 172
        y = legend_y + row * 42
        draw.rectangle((x, y, x + 24, y + 24), fill=COLORS[char],
                       outline=(60, 60, 60))
        draw.text((x + 32, y + 12), label, fill=(35, 38, 40),
                  font=small_font, anchor="lm")
    draw.text((MARGIN, height - 24),
              "Nur Entwurf: F und R sind noch nicht im produktiven Mapgen.",
              fill=(140, 45, 40), font=small_font, anchor="ls")
    return image


def main():
    grid = make_grid()
    validate(grid)
    map_path = HERE / "industriebrache_128.txt"
    preview_path = HERE / "industriebrache_128.png"
    map_path.write_text(make_map(), encoding="ascii", newline="\n")
    render_preview(grid).save(preview_path)
    print("Validiert: 128x128, 1 P, 1 R, 3 S, 3 C, 6 N, 8 L")
    print("Begehbare Zellen und beide Umgehungsrouten sind zusammenhaengend")
    print("Geschrieben:", map_path.name, preview_path.name)


if __name__ == "__main__":
    main()
