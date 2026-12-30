import base64
import os
import sys
from xml.sax.saxutils import escape

from PIL import Image, ImageDraw, ImageEnhance, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from gen_mall import SHOP_SEGMENTS
from gen_textures import write_png

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX_DIR = os.path.join(ROOT, "mods", "agitator_nodes", "textures")
LUA_PATH = os.path.join(ROOT, "mods", "agitator_nodes", "mall_schilder.lua")
NODE_SIZE = 64
SIGN_HEIGHT = 2
BACKGROUND = (82, 90, 130, 255)
TEXT = (244, 245, 255, 255)
ACCENTS = ("#4fd8ff", "#ff4fa3", "#ff9a3d")
ANIMATED_IDS = frozenset(("L01", "L03", "L06", "R02"))
UMLAUT_BASE = {
    "Ä": "A", "Ö": "O", "Ü": "U",
    "ä": "a", "ö": "o", "ü": "u",
}
SPECS = (
    {"id": "L01", "lines": ("NEBELKAUF",), "effect": "pulse",
     "period": 4.0, "phase": 0.0, "switch": 3.0},
    {"id": "L02", "lines": ("LADEN LORE",)},
    {"id": "L03", "lines": ("ZUM ZERBROCHENEN", "RABEN"),
     "poster": "rabe", "alternate": ("TRETET EIN",), "effect": "text",
     "period": 8.0, "phase": 1.0, "switch": 6.0},
    {"id": "L04", "lines": ("WACHS & WESEN",), "poster": "drogerie"},
    {"id": "L05", "lines": ("KANTER & KIEN",)},
    {"id": "L06", "lines": ("BÄCKEREI BRÜMMER",), "poster": "baeckerei",
     "effect": "pulse",
     "period": 5.0, "phase": 2.0, "switch": 3.0},
    {"id": "L07", "lines": ("ANTIQUARIAT", "ALPTRAUM")},
    {"id": "L08", "lines": ("UTENSILIEN UHL",)},
    {"id": "L09", "lines": ("STÖPSEL & SÖHNE",)},
    {"id": "L10", "lines": ("PELTZNERS PELZE",)},
    {"id": "R01", "lines": ("FIORA & SOHN",)},
    {"id": "R02", "lines": ("PFEFFERMÜHLE",),
     "alternate": ("TRITT EIN",), "effect": "text",
     "period": 8.0, "phase": 0.5, "switch": 6.0},
    {"id": "R03", "lines": ("MALVINS", "MEISTERLAMPEN"), "poster": "lampen"},
    {"id": "R04", "lines": ("KRAMLADEN KRÖNECK",)},
    {"id": "R05", "lines": ("PAPETERIE PUHMANN",)},
    {"id": "R06", "lines": ("SCHUHMANS", "SCHNÜRSENKEL")},
    {"id": "R07", "lines": ("MANUFAKTUR", "MOHRENWITZ")},
    {"id": "R08", "lines": ("SALON SIEBENSCHÖN",)},
    {"id": "R09", "lines": ("LOTTERIE LORENZ",), "poster": "lotterie"},
    {"id": "R10", "lines": ("KAUFHAUS KADELKE",)},
    {"id": "R11", "base": "R06", "segment": 15,
     "lines": ("Schuster - Schustar",), "y0": 8,
     "background": (250, 198, 55, 255), "text": (45, 35, 20, 255),
     "accent": "#7a4d00"},
)


def states_for(effect):
    if effect == "pulse":
        return ({"suffix": "base", "light": 9},
                {"suffix": "dim", "light": 6})
    if effect == "text":
        return ({"suffix": "base", "light": 7},
                {"suffix": "alternate", "light": 7})
    return ({"suffix": "base", "light": 7},)


def build_signs():
    signs = []
    for index, spec in enumerate(SPECS):
        segment_index = spec.get("segment", index)
        row_index, front0, front1 = SHOP_SEGMENTS[segment_index]
        prefix = "L" if row_index == 0 else "R"
        expected_id = f"{prefix}{segment_index % 10 + 1:02d}"
        assert spec.get("base", spec["id"]) == expected_id, (spec["id"], expected_id)
        front_width = front1 - front0 + 1
        width = min(12, front_width - 4)
        z0 = front0 + (front_width - width) // 2
        effect = spec.get("effect", "static")
        sign = {
            "id": spec["id"],
            "label": " ".join(spec["lines"]),
            "lines": spec["lines"],
            "alternate": spec.get("alternate"),
            "effect": effect,
            "poster": spec.get("poster"),
            "y0": spec.get("y0", 6),
            "background": spec.get("background", BACKGROUND),
            "text": spec.get("text", TEXT),
            "accent": spec.get("accent", ACCENTS[index % len(ACCENTS)]),
            "row": row_index,
            "side": "xp" if row_index == 0 else "xn",
            "x": 59 if row_index == 0 else 132,
            "front0": front0,
            "front1": front1,
            "z0": z0,
            "width": width,
            "tiles": width * SIGN_HEIGHT,
            "name": "agitator_nodes:mall_sign_" + spec["id"].lower(),
            "texture": "agitator_mall_sign_" + spec["id"].lower(),
            "states": states_for(effect),
        }
        for key in ("period", "phase", "switch"):
            if key in spec:
                sign[key] = spec[key]
        signs.append(sign)
    return signs


SIGNS = build_signs()


def atlas_specs(signs):
    result = []
    for sign in signs:
        for state in sign["states"]:
            result.append((sign, state))
    return result


def hexcol(value):
    value = value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


def font_text(text):
    return "".join(UMLAUT_BASE.get(char, char) for char in text)


def supported_text(text):
    return all(char in UMLAUT_BASE or (ord(char) < 128 and char.isprintable())
               for char in text)


def fit_font(lines, pixel_width):
    start = 42 if len(lines) == 1 else 36
    for size in range(start, 19, -2):
        font = ImageFont.load_default(size=size)
        if all(font.getlength(font_text(line)) + 4 <= pixel_width - 32
               for line in lines):
            return size, font
    return 20, ImageFont.load_default(size=20)


def draw_sign_text(draw, x, y, text, size, font, fill, stroke_fill):
    plain = font_text(text)
    draw.text((x, y), plain, font=font, fill=fill, anchor="mm",
              stroke_width=2, stroke_fill=stroke_fill)
    left = x - font.getlength(plain) / 2
    for index, char in enumerate(text):
        base = UMLAUT_BASE.get(char)
        if base is None:
            continue
        prefix = font.getlength(font_text(text[:index]))
        center = left + prefix + font.getlength(base) / 2
        bbox = draw.textbbox((center, y), base, font=font, anchor="mm",
                             stroke_width=2)
        radius = max(1, round(size / 18))
        dot_y = bbox[1] - 2 * radius
        for dot_x in (center - 2 * radius, center + 2 * radius):
            draw.ellipse((dot_x - radius, dot_y - radius,
                          dot_x + radius, dot_y + radius),
                         fill=fill, outline=stroke_fill, width=1)


def validate(signs):
    assert len(signs) == 21, "21 Schilder erwartet"
    ids = [sign["id"] for sign in signs]
    assert len(set(ids)) == len(ids), "Schilder-IDs eindeutig"
    animated = {sign["id"] for sign in signs if sign["effect"] != "static"}
    assert animated == ANIMATED_IDS, "Vier animierte Schilder"
    assert sum(sign["tiles"] for sign in signs) == 492, "492 Basis-Nodes"
    variants = sum(sign["tiles"] * len(sign["states"]) for sign in signs)
    assert variants == 582, "582 Node-Varianten"
    assert len(atlas_specs(signs)) == 25, "25 Atlanten"
    extra = signs[-1]
    assert extra["id"] == "R11" and extra["label"] == "Schuster - Schustar"
    assert extra["y0"] == 8 and extra["background"] == (250, 198, 55, 255)
    assert extra["text"] == (45, 35, 20, 255) and extra["effect"] == "static"
    posters = {sign["id"]: sign["poster"] for sign in signs if sign["poster"]}
    assert posters == {
        "L03": "rabe", "L04": "drogerie", "L06": "baeckerei",
        "R03": "lampen", "R09": "lotterie",
    }, "Plakat-Zuordnung"
    for sign in signs:
        front_width = sign["front1"] - sign["front0"] + 1
        assert sign["width"] == min(12, front_width - 4), "Schildbreite"
        assert sign["front0"] <= sign["z0"], "Schild ausserhalb Front"
        assert sign["z0"] + sign["width"] - 1 <= sign["front1"], "Schild ausserhalb Front"
        assert sign["tiles"] == sign["width"] * SIGN_HEIGHT, "Schild-Kachelzahl"
        texts = list(sign["lines"]) + list(sign["alternate"] or ())
        assert all(supported_text(text) for text in texts + [sign["label"]]), "Nur ASCII und ÄÖÜäöü"
        size, _font = fit_font(sign["lines"], sign["width"] * NODE_SIZE)
        assert size >= 30, "Schrift zu klein"
        if sign["alternate"]:
            alternate_size, _font = fit_font(
                sign["alternate"], sign["width"] * NODE_SIZE)
            assert alternate_size >= 30, "Schrift zu klein"
        effect = sign["effect"]
        states = sign["states"]
        if effect == "static":
            assert len(states) == 1 and states[0] == {"suffix": "base", "light": 7}, "Statischer Schild-Zustand"
        elif effect == "pulse":
            assert [(s["suffix"], s["light"]) for s in states] == [("base", 9), ("dim", 6)], "Puls-Zustaende"
        elif effect == "text":
            assert sign["alternate"], "Alternativtext"
            assert [(s["suffix"], s["light"]) for s in states] == [("base", 7), ("alternate", 7)], "Text-Zustaende"
        else:
            raise AssertionError("Unbekannter Schild-Effekt")
        if effect != "static":
            assert 0 < sign["switch"] < sign["period"], "Animationszeitraum"
            assert sign["phase"] >= 0, "Animationsphase"


def render_atlas(sign, state):
    suffix = state["suffix"]
    lines = sign["alternate"] if suffix == "alternate" else sign["lines"]
    width = sign["width"] * NODE_SIZE
    height = SIGN_HEIGHT * NODE_SIZE
    image = Image.new("RGBA", (width, height), sign["background"])
    draw = ImageDraw.Draw(image)
    accent = hexcol(sign["accent"])
    draw.rounded_rectangle((4, 4, width - 5, height - 5), radius=12,
                           outline=accent, width=4)
    draw.rounded_rectangle((10, 10, width - 11, height - 11), radius=8,
                           outline=accent, width=1)
    for x, y in ((14, 14), (width - 15, 14), (14, height - 15),
                 (width - 15, height - 15)):
        draw.ellipse((x - 2, y - 2, x + 2, y + 2), fill=accent)
    size, font = fit_font(lines, width)
    line_height = 46 if len(lines) == 1 else 42
    center_y = height / 2 - (len(lines) - 1) * line_height / 2
    for index, line in enumerate(lines):
        draw_sign_text(draw, width / 2, center_y + index * line_height,
                       line, size, font, sign["text"], accent)
    if suffix == "dim":
        image = ImageEnhance.Brightness(image).enhance(0.80)
    alpha = image.getchannel("A")
    reduced = image.convert("RGB").quantize(
        colors=16, method=Image.Quantize.MEDIANCUT,
        dither=Image.Dither.NONE).convert("RGBA")
    reduced.putalpha(alpha)
    return reduced


def pixels_of(image):
    pixels = image.load()
    width, height = image.size
    return [[pixels[x, y] for x in range(width)] for y in range(height)]


def write_wrapper(path, image, title):
    with open(path, "rb") as handle:
        encoded = base64.b64encode(handle.read()).decode("ascii")
    width, height = image.size
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">\n'
        f'  <title>{escape(title)}</title>\n'
        '  <desc>Eigene KUEKeN-Leuchtreklame nach User-Vorlage; PNG-Wrapper ohne externe Bildquelle.</desc>\n'
        f'  <image width="{width}" height="{height}" href="data:image/png;base64,{encoded}"/>\n'
        '</svg>\n'
    )
    with open(path[:-4] + ".svg", "w", encoding="utf-8", newline="\n") as handle:
        handle.write(svg)


def lua_quote(value):
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def write_lua(path, signs):
    lines = ["local signs = {"]
    for sign in signs:
        lines.extend((
            "\t{",
            f'\t\tid = {lua_quote(sign["id"])}, label = {lua_quote(sign["label"])},',
            f'\t\tside = {lua_quote(sign["side"])}, x = {sign["x"]}, y0 = {sign["y0"]},',
            f'\t\tfront0 = {sign["front0"]}, front1 = {sign["front1"]}, z0 = {sign["z0"]},',
            f'\t\twidth = {sign["width"]}, tiles = {sign["tiles"]},',
            f'\t\tname = {lua_quote(sign["name"])},',
            f'\t\ttexture = {lua_quote(sign["texture"])},',
            f'\t\teffect = {lua_quote(sign["effect"])},',
        ))
        if sign["poster"]:
            lines.append(f'\t\tposter = {lua_quote(sign["poster"])},')
        if sign["effect"] != "static":
            lines.append(
                f'\t\tperiod = {sign["period"]}, phase = {sign["phase"]}, switch = {sign["switch"]},')
        lines.append("\t\tstates = {")
        for state in sign["states"]:
            lines.append(
                f'\t\t\t{{ suffix = {lua_quote(state["suffix"])}, light = {state["light"]} }},')
        lines.extend(("\t\t},", "\t},"))
    lines.extend(("}", "", "return signs", ""))
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(lines))


def main():
    validate(SIGNS)
    os.makedirs(TEX_DIR, exist_ok=True)
    os.makedirs(os.path.dirname(LUA_PATH), exist_ok=True)
    for sign, state in atlas_specs(SIGNS):
        image = render_atlas(sign, state)
        name = sign["texture"] + "_" + state["suffix"]
        path = os.path.join(TEX_DIR, name + ".png")
        write_png(path, image.size[0], image.size[1], pixels_of(image))
        write_wrapper(path, image, sign["label"] + " " + state["suffix"])
    write_lua(LUA_PATH, SIGNS)
    print("21 Schilder, 25 Atlanten, 492 Basis-Nodes, 582 Node-Varianten")


if __name__ == "__main__":
    main()
