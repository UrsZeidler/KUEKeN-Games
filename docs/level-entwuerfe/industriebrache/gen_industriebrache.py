#!/usr/bin/env python3
"""Rendert TXT und PNG-Vorschau aus dem produktiven Level-1-Generator."""

from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "tools"))
import gen_industriebrache as produktiv

SIZE = produktiv.SIZE
SCALE = 8
MARGIN = 24
HEADER = 64
LEGEND = 168
SPAWN = produktiv.SPAWN
CHIMNEY = produktiv.CHIMNEY
CHIMNEY_RADIUS = produktiv.CHIMNEY_RADIUS
HALLS = produktiv.HALLS
SPRAY_TARGETS = produktiv.SPRAY_TARGETS
COPS = produktiv.COPS
PASSANTS = produktiv.PASSANTS
LANTERNS = produktiv.LANTERNS

COLORS = {
    "#": (45, 48, 52),
    "-": (73, 77, 82),
    ".": (180, 182, 176),
    ",": (150, 138, 120),
    "h": (95, 82, 65),
    "k": (95, 82, 65),
    "G": (105, 137, 82),
    "F": (143, 78, 57),
    "S": (238, 190, 45),
    "P": (45, 180, 105),
    "C": (55, 105, 210),
    "N": (245, 245, 238),
    "L": (250, 220, 100),
    "R": (85, 52, 45),
}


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
    cap_radius = (CHIMNEY_RADIUS + 1) * SCALE
    opening_radius = (CHIMNEY_RADIUS - 1) * SCALE
    draw.ellipse((cx - cap_radius - 3, cz - cap_radius - 3,
                  cx + cap_radius + 3, cz + cap_radius + 3), fill=(45, 42, 40))
    draw.ellipse((cx - cap_radius, cz - cap_radius,
                  cx + cap_radius, cz + cap_radius),
                 fill=(143, 78, 57), outline=(235, 190, 45), width=3)
    draw.ellipse((cx - opening_radius, cz - opening_radius,
                  cx + opening_radius, cz + opening_radius), fill=(35, 35, 38))
    draw.text((cx, cz), "R", fill="white", font=marker_font, anchor="mm")
    draw.text((cx, cz + cap_radius + 18), "runder Schornstein",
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
        (",", "Schotter"), ("h", "Schotterhuegel"),
        ("k", "kleiner Huegel"), ("F", "Fabrikhalle"), ("S", "Spruehziel"),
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
              "Vorschau aus dem produktiven Level-1-Generator.",
              fill=(140, 45, 40), font=small_font, anchor="ls")
    return image



def main():
    grid = produktiv.make_grid()
    produktiv.validate(grid)
    map_path = HERE / "industriebrache_128.txt"
    preview_path = HERE / "industriebrache_128.png"
    map_path.write_text(produktiv.make_map(), encoding="ascii", newline="\n")
    render_preview(grid).save(preview_path)
    print("Validiert: 128x128, 1 P, 1 R, 3 S, 3 C, 6 N, 8 L")
    print("Geschrieben:", map_path.name, preview_path.name)


if __name__ == "__main__":
    main()
