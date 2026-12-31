"""Erzeugt die originalen Texturen fuer das Regierungsviertel deterministisch."""

import base64
import os
import sys
from xml.sax.saxutils import escape

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from gen_industrie_texturen import pixels_of
from gen_textures import write_png

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX_DIR = os.path.join(ROOT, "mods", "agitator_nodes", "textures")
TEXTUREN = (
    "agitator_regierung_wall",
    "agitator_regierung_window",
    "agitator_regierung_window_lit",
    "agitator_regierung_glass",
    "agitator_regierung_stone",
    "agitator_regierung_column",
    "agitator_regierung_roof",
    "agitator_regierung_water",
    "agitator_regierung_flag_blue",
    "agitator_regierung_flag_black",
    "agitator_regierung_warning",
)
FLAG_TEXTURES = frozenset((
    "agitator_regierung_flag_blue",
    "agitator_regierung_flag_black",
))
WARNING_TEXT = "RASEN BETRETEN, STRENGSTENS VERBOTEN"
TITLES = {
    "agitator_regierung_wall": "Regierungsfassade aus hellem Sichtbeton",
    "agitator_regierung_window": "Dunkles Regierungsfenster",
    "agitator_regierung_window_lit": "Beleuchtetes Regierungsfenster",
    "agitator_regierung_glass": "Helles Glas der geschlossenen Kanzleramtstuer",
    "agitator_regierung_stone": "Dunkler Betonsockel und Brunnenrand",
    "agitator_regierung_column": "Schalungsbeton der Kanzleramt-Saeulen",
    "agitator_regierung_roof": "Dunkles Regierungsflachdach",
    "agitator_regierung_water": "Brunnenwasser mit geometrischen Wellen",
    "agitator_regierung_flag_blue": "Blaue Wandfahne ohne Emblem",
    "agitator_regierung_flag_black": "Schwarze Wandfahne ohne Emblem",
    "agitator_regierung_warning": WARNING_TEXT,
}


def noise(x, y, strength=6):
    return ((x * 17 + y * 31 + x * y * 3) % (2 * strength + 1)) - strength


def concrete(name):
    if name == "agitator_regierung_wall":
        base, seam, period_x, period_y = (178, 182, 180), (128, 136, 134), 32, 16
    elif name == "agitator_regierung_stone":
        base, seam, period_x, period_y = (132, 138, 136), (91, 98, 96), 16, 16
    else:
        base, seam, period_x, period_y = (165, 169, 167), (112, 120, 118), 8, 32
    image = Image.new("RGBA", (64, 64))
    pixels = image.load()
    for y in range(64):
        for x in range(64):
            delta = noise(x, y, 5)
            pixels[x, y] = tuple(max(0, min(255, channel + delta))
                                 for channel in base) + (255,)
    draw = ImageDraw.Draw(image)
    for x in range(0, 64, period_x):
        draw.line((x, 0, x, 63), fill=seam + (255,), width=1)
        if x + 1 < 64:
            draw.line((x + 1, 0, x + 1, 63), fill=(196, 200, 198, 255), width=1)
    for y in range(0, 64, period_y):
        draw.line((0, y, 63, y), fill=seam + (255,), width=1)
    if name == "agitator_regierung_column":
        for x, y in ((11, 15), (51, 15), (11, 47), (51, 47)):
            draw.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(85, 92, 90, 255))
            draw.line((x - 1, y - 1, x + 1, y + 1), fill=(205, 208, 206, 255))
    return image


def window(lit):
    base = (190, 169, 105) if lit else (37, 59, 70)
    image = Image.new("RGBA", (64, 64), base + (255,))
    draw = ImageDraw.Draw(image)
    for y in range(0, 64, 16):
        color = (232, 214, 148, 255) if lit else (79, 105, 116, 255)
        draw.rectangle((0, y, 63, y + 2), fill=color)
        draw.line((0, y + 3, 63, y + 3), fill=(25, 39, 45, 255))
    for x in range(-64, 128, 32):
        color = (244, 226, 165, 255) if lit else (104, 137, 149, 255)
        draw.line((x, 63, x + 64, 0), fill=color, width=3)
    return image


def glass():
    image = Image.new("RGBA", (64, 64), (116, 171, 198, 80))
    draw = ImageDraw.Draw(image)
    draw.line((0, 52, 52, 0), fill=(205, 232, 240, 110), width=5)
    draw.line((12, 63, 63, 12), fill=(185, 220, 232, 96), width=2)
    draw.line((0, 58, 58, 0), fill=(78, 130, 160, 100), width=2)
    return image


def flag(blue):
    image = concrete("agitator_regierung_wall").resize(
        (128, 256), Image.Resampling.NEAREST)
    draw = ImageDraw.Draw(image)
    fabric = (35, 92, 180, 255) if blue else (28, 31, 34, 255)
    edge = (115, 164, 224, 255) if blue else (105, 110, 114, 255)
    draw.line((9, 12, 119, 12), fill=(69, 64, 56, 255), width=5)
    draw.line((14, 7, 14, 249), fill=(102, 96, 84, 255), width=3)
    draw.polygon(((19, 19), (116, 19), (110, 218), (92, 238),
                  (72, 221), (52, 242), (19, 226)), fill=fabric)
    draw.line((19, 19, 116, 19), fill=edge, width=3)
    draw.line((19, 19, 19, 226), fill=edge, width=3)
    draw.line((24, 29, 108, 29), fill=edge, width=2)
    return image


def roof():
    image = Image.new("RGBA", (64, 64))
    pixels = image.load()
    for y in range(64):
        for x in range(64):
            delta = noise(x, y, 9)
            pixels[x, y] = (72 + delta, 76 + delta, 78 + delta, 255)
    draw = ImageDraw.Draw(image)
    for y in range(0, 64, 16):
        draw.line((0, y, 63, y), fill=(45, 49, 51, 255), width=2)
    for x in range(0, 64, 32):
        draw.line((x, 0, x, 63), fill=(92, 96, 98, 255), width=1)
    return image


def water():
    image = Image.new("RGBA", (64, 64), (41, 100, 148, 255))
    draw = ImageDraw.Draw(image)
    for y in range(4, 64, 12):
        for x in range(-8, 72, 24):
            draw.arc((x, y - 4, x + 20, y + 5), 5, 175,
                     fill=(104, 175, 205, 255), width=2)
            draw.arc((x + 8, y + 1, x + 28, y + 10), 185, 350,
                     fill=(28, 76, 122, 255), width=2)
    return image


def warning_font(draw):
    lines = ("RASEN", "BETRETEN,", "STRENGSTENS", "VERBOTEN")
    for size in range(26, 11, -1):
        font = ImageFont.load_default(size=size)
        if all(draw.textlength(line, font=font) <= 110 for line in lines):
            return font
    raise AssertionError("Warnschildtext passt nicht")


def warning():
    image = Image.new("RGBA", (128, 128), (238, 196, 55, 255))
    draw = ImageDraw.Draw(image)
    draw.rectangle((3, 3, 124, 124), outline=(45, 43, 38, 255), width=6)
    draw.rectangle((11, 11, 116, 116), outline=(255, 230, 110, 255), width=2)
    draw.line((8, 64, 119, 64), fill=(45, 43, 38, 255), width=2)
    font = warning_font(draw)
    for text, y in (("RASEN", 25), ("BETRETEN,", 49),
                    ("STRENGSTENS", 82), ("VERBOTEN", 108)):
        draw.text((64, y), text, font=font, fill=(39, 37, 32, 255), anchor="mm")
    return image


def texture_size(name):
    if name in FLAG_TEXTURES:
        return (128, 256)
    if name == "agitator_regierung_warning":
        return (128, 128)
    return (64, 64)


def render(name):
    if name in ("agitator_regierung_wall", "agitator_regierung_stone",
                "agitator_regierung_column"):
        image = concrete(name)
    elif name == "agitator_regierung_window":
        image = window(False)
    elif name == "agitator_regierung_window_lit":
        image = window(True)
    elif name == "agitator_regierung_glass":
        image = glass()
    elif name == "agitator_regierung_roof":
        image = roof()
    elif name == "agitator_regierung_water":
        image = water()
    elif name == "agitator_regierung_flag_blue":
        image = flag(True)
    elif name == "agitator_regierung_flag_black":
        image = flag(False)
    elif name == "agitator_regierung_warning":
        image = warning()
    else:
        raise AssertionError(name)
    alpha = image.getchannel("A")
    reduced = image.convert("RGB").quantize(
        colors=16, method=Image.Quantize.MEDIANCUT,
        dither=Image.Dither.NONE).convert("RGBA")
    reduced.putalpha(alpha)
    return reduced


def write_wrapper(path, image, title):
    with open(path, "rb") as handle:
        encoded = base64.b64encode(handle.read()).decode("ascii")
    width, height = image.size
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">\n'
        f'  <title>{escape(title)}</title>\n'
        '  <desc>Originaere KUEKeN-Regierungstextur; deterministisch mit PIL erzeugt; PNG-Wrapper ohne externe Bildquelle.</desc>\n'
        f'  <image width="{width}" height="{height}" href="data:image/png;base64,{encoded}"/>\n'
        '</svg>\n'
    )
    with open(path[:-4] + ".svg", "w", encoding="utf-8", newline="\n") as handle:
        handle.write(svg)


def main():
    assert WARNING_TEXT == "RASEN BETRETEN, STRENGSTENS VERBOTEN"
    assert WARNING_TEXT.isascii()
    os.makedirs(TEX_DIR, exist_ok=True)
    for name in TEXTUREN:
        image = render(name)
        expected_size = texture_size(name)
        assert image.size == expected_size, (name, image.size)
        path = os.path.join(TEX_DIR, name + ".png")
        write_png(path, image.size[0], image.size[1], pixels_of(image))
        write_wrapper(path, image, TITLES[name])
    print(f"{len(TEXTUREN)} Regierungstexturen erzeugt; Warntext: {WARNING_TEXT}")


if __name__ == "__main__":
    main()
