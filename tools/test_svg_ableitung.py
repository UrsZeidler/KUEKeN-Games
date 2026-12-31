"""Regressionstests für die gemeinsam genutzten SVG-Ableitungshelfer."""

import ast
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
RECIPES = ROOT / "docs" / "textur-beispiele" / "industriebrache"
RECIPE_NAMES = ("beton_v2", "hallentor_v2", "schotter_v2", "sheddach_v2")
SHARED_HELPERS = {
    "tokenize", "dist", "flatten_cubic", "parse_path", "hexcol", "color",
    "render_original", "render_svg", "make_seamless", "plateau_blend",
    "offset_blend", "derive", "derive_crop", "download_source",
    "write_wrapper", "write_comparison", "save_png", "png_base64",
    "load_module",
}


class SvgAbleitungTests(unittest.TestCase):
    def test_recipes_do_not_define_shared_helpers(self):
        for name in RECIPE_NAMES:
            path = RECIPES / name / "ableiten.py"
            with self.subTest(recipe=name):
                source = path.read_text(encoding="utf-8")
                tree = ast.parse(source)
                defined = {
                    node.name for node in tree.body
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                }
                self.assertEqual(defined & SHARED_HELPERS, set())
                self.assertNotIn("importlib.util", source)

    def test_common_module_import_has_no_side_effects(self):
        code = '''
import urllib.request
import xml.etree.ElementTree as ET
from PIL import Image

def forbidden(*args, **kwargs):
    raise AssertionError("Unerwarteter Seiteneffekt beim Import")

urllib.request.urlopen = forbidden
ET.parse = forbidden
Image.new = forbidden
import tools.svg_ableitung
'''
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        result = subprocess.run(
            [sys.executable, "-c", code], cwd=ROOT, env=env,
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_sheddach_reproduction_is_byteidentical(self):
        relative_recipe = (
            Path("docs") / "textur-beispiele" / "industriebrache" / "sheddach_v2"
        )
        with tempfile.TemporaryDirectory() as temporary:
            temporary_root = Path(temporary)
            target_recipe = temporary_root / relative_recipe
            target_recipe.mkdir(parents=True)
            (temporary_root / "tools").mkdir()
            shutil.copy2(
                ROOT / "tools" / "svg_ableitung.py",
                temporary_root / "tools" / "svg_ableitung.py",
            )
            for filename in ("ableiten.py", "quelle_corrugated_asbestos_original.svg"):
                shutil.copy2(RECIPES / "sheddach_v2" / filename, target_recipe / filename)
            env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
            result = subprocess.run(
                [sys.executable, "ableiten.py"], cwd=target_recipe, env=env,
                capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            for filename in ("beispiel_dach_sheddach_v2.png", "beispiel_dach_sheddach_v2.svg"):
                with self.subTest(filename=filename):
                    self.assertEqual(
                        (target_recipe / filename).read_bytes(),
                        (RECIPES / "sheddach_v2" / filename).read_bytes(),
                    )


if __name__ == "__main__":
    unittest.main()
