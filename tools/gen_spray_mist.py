"""Erzeugt die weiche Partikeltextur fuer den Spruehnebel."""

import hashlib
import math
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
TEX_DIR = ROOT / "mods" / "tag_agitator" / "textures"
TEXTURE = "spray_mist.png"
SIZE = 32
COLOR = (96, 96, 96)
MAX_ALPHA = 255


def generate_texture():
    image = Image.new("RGBA", (SIZE, SIZE))
    center = (SIZE - 1) / 2
    pixels = image.load()
    for y in range(SIZE):
        for x in range(SIZE):
            distance = math.hypot(x - center, y - center) / center
            falloff = max(0.0, 1.0 - distance)
            alpha = round(MAX_ALPHA * math.sqrt(falloff))
            pixels[x, y] = (*COLOR, alpha)
    return image


def main():
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    path = TEX_DIR / TEXTURE
    generate_texture().save(path)
    print(TEXTURE, hashlib.sha256(path.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
