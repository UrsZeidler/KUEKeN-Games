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
OFF_BRIGHTNESS = 0.35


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


def main():
    TEX_DIR.mkdir(parents=True, exist_ok=True)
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


if __name__ == "__main__":
    main()
