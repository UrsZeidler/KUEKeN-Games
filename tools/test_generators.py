import contextlib
import io
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import gen_level2
import gen_level_maps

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


if __name__ == "__main__":
    unittest.main()
