"""Struktur-Tests fuer den geteilten Behavior-Harness (Issue #123)."""

import os
import sys
import unittest

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)

from ltest.manifest import ENVIRONMENTS, STEPS
from ltest.mod_files import MODS, MOD_FILES


class TestInfrastructureTests(unittest.TestCase):
    def read(self, relative_path):
        with open(os.path.join(ROOT, relative_path), encoding="utf-8") as handle:
            return handle.read()

    def test_lua_chunks_are_compact_and_stub_is_separate(self):
        lua_root = os.path.join(TOOLS, "ltest")
        lua_files = []
        for directory, _, filenames in os.walk(lua_root):
            for filename in filenames:
                if filename.endswith(".lua"):
                    lua_files.append(os.path.join(directory, filename))
        self.assertTrue(lua_files)
        for path in lua_files:
            with open(path, encoding="utf-8") as handle:
                line_count = len(handle.read().splitlines())
            self.assertLessEqual(line_count, 400, os.path.relpath(path, ROOT))
        self.assertTrue(os.path.isfile(os.path.join(lua_root, "stub.lua")))
        behavior = self.read("tools/behavior_test.py")
        self.assertNotIn("lua.execute(r'''", behavior)
        self.assertLessEqual(len(behavior.splitlines()), 40)

    def test_manifest_covers_every_domain_exactly_once(self):
        paths = [path for _, path in STEPS]
        expected_steps = self.read("tools/ltest/expected_steps.txt").splitlines()
        self.assertEqual(
            [f"{environment} {path}" for environment, path in STEPS],
            expected_steps,
        )
        self.assertEqual(len(paths), len(set(paths)))
        self.assertGreaterEqual(len(paths), 40)
        domain_root = os.path.join(TOOLS, "ltest", "domains")
        on_disk = {
            os.path.relpath(os.path.join(directory, filename), os.path.join(TOOLS, "ltest"))
            for directory, _, filenames in os.walk(domain_root)
            for filename in filenames if filename.endswith(".lua")
        }
        self.assertEqual(set(paths), on_disk)
        for environment_name, _ in STEPS:
            self.assertIn(environment_name, ENVIRONMENTS)
        for name, spec in ENVIRONMENTS.items():
            self.assertEqual(len(spec["locals"]), len(set(spec["locals"])), name)
            parent = spec["parent"]
            if parent is not None:
                self.assertIn(parent, ENVIRONMENTS)

    def test_original_chunk_scopes_and_loader_order_are_pinned(self):
        self.assertIsNone(ENVIRONMENTS["early"]["parent"])
        self.assertIsNone(ENVIRONMENTS["late"]["parent"])
        self.assertIn("check", ENVIRONMENTS["early"]["locals"])
        self.assertIn("check", ENVIRONMENTS["late"]["locals"])
        loader = self.read("tools/ltest/loader.py")
        ordered = ["coverage_hook.lua", "stub.lua", "self.load_mods()",
                   "helpers.lua", "set_captured_texture_metadata()",
                   "for environment_name", "self.verify_check_sequence()"]
        positions = [loader.index(token) for token in ordered]
        self.assertEqual(positions, sorted(positions))
        stub = self.read("tools/ltest/stub.lua")
        self.assertIn("math.randomseed(12345)", stub)
        self.assertNotIn("math.randomseed", self.read("tools/behavior_test.py"))
        self.assertEqual(
            len(self.read("tools/ltest/expected_checks.txt").splitlines()), 904
        )

    def test_mod_catalog_is_shared_and_complete(self):
        self.assertEqual(len(MOD_FILES), 23)
        direct_files = tuple(path for _, files in MODS for path in files)
        self.assertEqual(len(direct_files), 17)
        for path in MOD_FILES:
            self.assertTrue(os.path.isfile(os.path.join(ROOT, path)), path)
        positions = [MOD_FILES.index(path) for path in direct_files]
        self.assertEqual(positions, sorted(positions))
        self.assertIn("mods/tag_agitator/init.lua", MOD_FILES)
        self.assertIn("mods/agitator_npcs/wander.lua", MOD_FILES)
        self.assertIn("mods/agitator_core/minimap.lua", MOD_FILES)
        behavior = self.read("tools/behavior_test.py")
        coverage = self.read("tools/coverage.py")
        loader = self.read("tools/ltest/loader.py")
        self.assertIn("from .mod_files import MODS", loader)
        self.assertIn("from ltest.mod_files import MOD_FILES", coverage)
        self.assertNotIn("MODS = [", behavior)
        self.assertNotIn("MOD_FILES = [", coverage)

    def test_test_dependencies_are_pinned(self):
        requirements = self.read("tools/requirements-test.txt").splitlines()
        self.assertEqual(requirements, ["lupa==2.9", "pillow==13.0.0", "pyflakes==4.1.0"])
        workflow = self.read(".github/workflows/tests.yml")
        self.assertIn("pip install -r tools/requirements-test.txt", workflow)

    def test_lua_version_difference_is_documented(self):
        readme = self.read("tools/README.md")
        for text in ("LuaJIT", "Lua 5.1", "Lua 5.4", "Lupa 2.9", "Lua 5.5", "math.atan2"):
            self.assertIn(text, readme)


if __name__ == "__main__":
    unittest.main()
