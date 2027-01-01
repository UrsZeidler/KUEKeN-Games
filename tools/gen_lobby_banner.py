"""Erzeugt die blinkende Leuchtschrift fuer das Lobby-Banner (Issue #83).

Liest die User-Vorlage docs/textur-beispiele/lobby/grafik.png und erzeugt
daraus zwei Texturen (on hell mit Glow, off gedimmt), einen Rahmen und
das 4-seitige Mesh lobby_banner.obj (5.0 x 1.25 x 0.02 Nodes = 4:1).
"""

import hashlib
from pathlib import Path

from PIL import Image, ImageEnhance, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "docs" / "textur-beispiele" / "lobby" / "grafik.png"
TEX_DIR = ROOT / "mods" / "agitator_nodes" / "textures"
MODEL_DIR = ROOT / "mods" / "agitator_nodes" / "models"
SIZE = (128, 32)
OFF_BRIGHTNESS = 0.12

BANNER_OBJ = """# Lobby-Banner (Issue #83): 5.0 x 1.25 x 0.02 Nodes, 4-seitig
# Material 1 = banner (vorne/hinten), Material 2 = frame (Kanten)
v -2.5 -0.625 0.01
v 2.5 -0.625 0.01
v 2.5 0.625 0.01
v -2.5 0.625 0.01
v -2.5 -0.625 -0.01
v 2.5 -0.625 -0.01
v 2.5 0.625 -0.01
v -2.5 0.625 -0.01
vt 0 0
vt 1 0
vt 1 1
vt 0 1
usemtl banner
f 1/1 2/2 3/3 4/4
f 8/3 7/2 6/1 5/4
usemtl frame
f 4/1 3/2 7/3 8/4
f 5/1 6/2 2/3 1/4
f 1/4 5/3 8/2 4/1
f 2/4 6/3 7/2 3/1
"""


def letterbox(image):
    """Seitenverhaeltnis erhalten: passend skalieren und zentriert auf
    schwarz (SIZE) einpassen (Quelle ist voll deckend, Alpha ueberall 255)."""
    scale = min(SIZE[0] / image.width, SIZE[1] / image.height)
    scaled = image.resize((round(image.width * scale), round(image.height * scale)),
                          Image.LANCZOS)
    if scaled.size == SIZE:
        return scaled
    canvas = Image.new("RGBA", SIZE, (0, 0, 0, 255))
    canvas.paste(scaled, ((SIZE[0] - scaled.width) // 2, (SIZE[1] - scaled.height) // 2))
    return canvas


def generate_on(image):
    im = letterbox(image)
    glow = im.filter(ImageFilter.GaussianBlur(2))
    im = Image.alpha_composite(glow, im)
    im = ImageEnhance.Sharpness(im).enhance(1.6)
    return im


def generate_off(image):
    return ImageEnhance.Brightness(letterbox(image)).enhance(OFF_BRIGHTNESS)


def generate_frame():
    im = Image.new("RGBA", (16, 16), (24, 24, 28, 255))
    px = im.load()
    for i in range(16):
        px[i, 0] = (90, 90, 100, 255)
        px[i, 15] = (90, 90, 100, 255)
        px[0, i] = (90, 90, 100, 255)
        px[15, i] = (90, 90, 100, 255)
    return im


def main():
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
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
    obj_path = MODEL_DIR / "lobby_banner.obj"
    obj_path.write_text(BANNER_OBJ)
    print("lobby_banner.obj", hashlib.sha256(obj_path.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
