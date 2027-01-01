"""Erzeugt die blinkende Leuchtschrift fuer das Lobby-Banner (Issue #83).

Liest die User-Vorlage docs/textur-beispiele/lobby/grafik.png und erzeugt
daraus zwei Texturen: on (hell, leichter Glow) und off (gedimmt).
"""

import hashlib
from pathlib import Path

from PIL import Image, ImageEnhance, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "docs" / "textur-beispiele" / "lobby" / "grafik.png"
TEX_DIR = ROOT / "mods" / "agitator_nodes" / "textures"
SIZE = (128, 32)
OFF_BRIGHTNESS = 0.12


def generate_on(image):
    im = image.resize(SIZE, Image.LANCZOS)
    glow = im.filter(ImageFilter.GaussianBlur(2))
    im = Image.alpha_composite(glow, im)
    im = ImageEnhance.Sharpness(im).enhance(1.6)
    return im


def generate_off(image):
    im = image.resize(SIZE, Image.LANCZOS)
    return ImageEnhance.Brightness(im).enhance(OFF_BRIGHTNESS)


def generate_frame():
    im = Image.new("RGBA", (16, 16), (24, 24, 28, 255))
    px = im.load()
    for i in range(16):
        px[i, 0] = (90, 90, 100, 255)
        px[i, 15] = (90, 90, 100, 255)
        px[0, i] = (90, 90, 100, 255)
        px[15, i] = (90, 90, 100, 255)
    return im


# Banner als Mesh-Plane ueber 5 Bloecke (5.0 x 1.25 Nodes = 4:1 wie die
# 128x32-Textur), doppelseitig (vorne/hinten), damit es freistehend in der
# Lobby-Mitte voll sichtbar ist.
BANNER_OBJ = """# Lobby-Banner (Issue #83): 5.0 x 1.25 Nodes, doppelseitig
v -2.5 -0.625 0.001
v 2.5 -0.625 0.001
v 2.5 0.625 0.001
v -2.5 0.625 0.001
v -2.5 -0.625 -0.001
v 2.5 -0.625 -0.001
v 2.5 0.625 -0.001
v -2.5 0.625 -0.001
vt 0 0
vt 1 0
vt 1 1
vt 0 1
vt 0 0
vt 1 0
vt 1 1
vt 0 1
f 1/1 2/2 3/3 4/4
f 8/4 7/3 6/2 5/1
"""


def main():
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    (ROOT / "mods" / "agitator_nodes" / "models").mkdir(exist_ok=True)
    src = Image.open(SRC).convert("RGBA")
    images = [
        ("agitator_lobby_banner_on.png", generate_on(src)),
        ("agitator_lobby_banner_off.png", generate_off(src)),
        ("agitator_banner_frame.png", generate_frame()),
    ]
    for name, img in images:
        path = TEX_DIR / name
        img.save(path)
        print(name, hashlib.sha256(path.read_bytes()).hexdigest())
    obj_path = ROOT / "mods" / "agitator_nodes" / "models" / "lobby_banner.obj"
    obj_path.write_text(BANNER_OBJ)
    print("lobby_banner.obj", hashlib.sha256(obj_path.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
