import contextlib
import io
import os
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import gen_level2
import gen_level_maps
import gen_textures

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEVELS = os.path.join(ROOT, "mods", "agitator_mapgen", "levels")


class LevelGeneratorTests(unittest.TestCase):
    def test_committed_levels_are_reproducible(self):
        old_maps_dir = gen_level_maps.LEVELS_DIR
        old_level2_dir = gen_level2.LEVELS_DIR
        self.addCleanup(setattr, gen_level_maps, "LEVELS_DIR", old_maps_dir)
        self.addCleanup(setattr, gen_level2, "LEVELS_DIR", old_level2_dir)

        with tempfile.TemporaryDirectory() as tmp:
            gen_level_maps.LEVELS_DIR = tmp
            gen_level2.LEVELS_DIR = tmp
            with contextlib.redirect_stdout(io.StringIO()):
                gen_level_maps.main()

            self.assertFalse(os.path.exists(os.path.join(tmp, "level2.txt")))
            for level in (1, 3):
                with open(os.path.join(LEVELS, f"level{level}.txt")) as fh:
                    expected = fh.read()
                with open(os.path.join(tmp, f"level{level}.txt")) as fh:
                    self.assertEqual(fh.read(), expected)

            with contextlib.redirect_stdout(io.StringIO()):
                gen_level2.main()
            with open(os.path.join(LEVELS, "level2.txt")) as fh:
                expected = fh.read()
            with open(os.path.join(tmp, "level2.txt")) as fh:
                self.assertEqual(fh.read(), expected)


class PngDecoderTests(unittest.TestCase):
    def test_paeth_filter(self):
        rows = [
            [(10, 20, 30, 255), (40, 50, 60, 255)],
            [(100, 110, 120, 255), (150, 160, 170, 255)],
        ]
        raw = bytearray([0])
        for pixel in rows[0]:
            raw.extend(pixel)
        raw.append(4)
        for x in range(2):
            for channel in range(4):
                a = rows[1][x - 1][channel] if x else 0
                b = rows[0][x][channel]
                c = rows[0][x - 1][channel] if x else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                predictor = a if pa <= pb and pa <= pc else b if pb <= pc else c
                raw.append((rows[1][x][channel] - predictor) & 0xFF)

        def chunk(kind, data):
            return (struct.pack(">I", len(data)) + kind + data
                    + struct.pack(">I", zlib.crc32(kind + data)))

        png = (b"\x89PNG\r\n\x1a\n"
               + chunk(b"IHDR", struct.pack(">IIBBBBB", 2, 2, 8, 6, 0, 0, 0))
               + chunk(b"IDAT", zlib.compress(bytes(raw)))
               + chunk(b"IEND", b""))
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "paeth.png")
            with open(path, "wb") as fh:
                fh.write(png)
            width, height, pixels = gen_textures.read_png(path)

        self.assertEqual((width, height), (2, 2))
        self.assertEqual(pixels, rows)


class BillboardGeneratorTests(unittest.TestCase):
    def test_seed_is_independent_of_python_hash_seed(self):
        tools = os.path.dirname(os.path.abspath(__file__))
        headline = "DIE REGIERUNG HAT RECHT"
        values = []
        for seed in ("1", "2"):
            env = os.environ.copy()
            env["PYTHONHASHSEED"] = seed
            code = f"import gen_billboards as g; print(g.poster_seed({headline!r}))"
            result = subprocess.run([sys.executable, "-c", code], cwd=tools, env=env,
                                    check=True, capture_output=True, text=True)
            values.append(result.stdout.strip())

        self.assertEqual(values[0], values[1])
        self.assertEqual(int(values[0]), zlib.crc32(headline.encode("utf-8")))


if __name__ == "__main__":
    unittest.main()
