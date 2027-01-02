import contextlib
import copy
import io
import os
from pathlib import Path
import random
import re
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib

from PIL import Image, ImageDraw, ImageStat

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import generator_sampling
import gen_altstadt as altstadt
import gen_altstadt_texturen
import gen_industrie_texturen
import gen_industriebrache
import gen_level3
import gen_level_maps
import gen_mall as mall
import gen_mall_auslagen
import gen_mall_schilder
import gen_mall_texturen
import gen_minimap
import gen_plattenbau as plattenbau
import gen_plattenbau_texturen
import gen_regierung as regierung
import gen_regierung_texturen
import gen_stadion as stadion
import gen_stadion_texturen
import gen_spray_mist
import gen_lobby_banner
import gen_spray_viewmodel
import gen_stadtpark as stadtpark
import gen_textures
import make_hud_icons
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEVELS = os.path.join(ROOT, "mods", "agitator_mapgen", "levels")


class CachedGeneratorTestCase(unittest.TestCase):
    generator = None

    @classmethod
    def setUpClass(cls):
        assert cls.generator is not None, f"generator fehlt in {cls.__name__}"
        cls._base_grid = cls.generator.make_grid()

    def base_grid(self):
        return copy.deepcopy(self._base_grid)


class SamplingTests(unittest.TestCase):
    modules = (altstadt, plattenbau, stadion, mall, regierung)

    @staticmethod
    def naive_select(candidates, count, initial):
        remaining = sorted(set(candidates) - set(initial))
        reference = set(initial)
        chosen = []
        if not reference and remaining:
            first = remaining.pop(0)
            chosen.append(first)
            reference.add(first)
        while remaining and len(chosen) < count:
            cell = max(remaining, key=lambda p: (
                min((p[0] - other[0]) ** 2 + (p[1] - other[1]) ** 2
                    for other in reference),
                -p[0], -p[1]))
            chosen.append(cell)
            reference.add(cell)
            remaining.remove(cell)
        assert len(chosen) == count, ("Zu wenige Kandidaten", count, len(chosen))
        return chosen

    @staticmethod
    def outcome(function, candidates, count, initial):
        try:
            return "ok", function(candidates, count, initial)
        except AssertionError as error:
            return "assert", error.args

    def test_select_farthest_matches_naive_reference(self):
        rng = random.Random(128)
        cells = [(x, z) for x in range(7) for z in range(7)]
        cases = [
            (set(), 0, set()),
            ({(0, 0), (1, 1)}, 0, set()),
            ({(0, 0), (1, 1)}, 1, set()),
            ({(0, 0), (1, 1)}, 3, set()),
            ({(0, 0), (1, 1)}, 1, {(1, 1)}),
        ]
        for _ in range(50):
            candidates = set(rng.sample(cells, rng.randrange(len(cells) + 1)))
            initial = set(rng.sample(cells, rng.randrange(6)))
            remaining = candidates - initial
            count = rng.randrange(len(remaining) + 3)
            cases.append((candidates, count, initial))
        for module in self.modules:
            self.assertIs(module.select_farthest,
                          generator_sampling.select_farthest)
            for case, (candidates, count, initial) in enumerate(cases):
                with self.subTest(module=module.__name__, case=case):
                    expected = self.outcome(
                        self.naive_select, candidates, count, initial)
                    actual = self.outcome(
                        module.select_farthest, candidates, count, initial)
                    self.assertEqual(actual, expected)


class DocumentationConsistencyTests(unittest.TestCase):
    def read(self, path):
        with open(os.path.join(ROOT, path), encoding="utf-8") as fh:
            return fh.read()

    def test_minimap_settings_and_base_resolution_match_code(self):
        code = self.read("mods/agitator_core/minimap.lua")
        settingtypes = self.read("mods/agitator_core/settingtypes.txt")
        rows = {}
        for line in settingtypes.splitlines():
            parts = line.split()
            if parts and parts[0].startswith("agitator_minimap_"):
                rows[parts[0]] = parts[-4:]
        for name, default, minimum, maximum in (
                ("agitator_minimap_range", 24, 8, 64),
                ("agitator_minimap_ppn", 3, 1, 8)):
            with self.subTest(setting=name):
                self.assertEqual(rows[name], [
                    "int", str(default), str(minimum), str(maximum)])
                self.assertIn(
                    f'setting_int("{name}", {default}, {minimum}, {maximum})',
                    code)
        generator = self.read("tools/gen_minimap.py")
        generator_ppn = re.search(r"^PPN = (\d+)", generator, re.MULTILINE)
        base_ppn = re.search(r"^local BASE_PPN = (\d+)$", code, re.MULTILINE)
        self.assertIsNotNone(generator_ppn)
        self.assertIsNotNone(base_ppn)
        self.assertEqual(int(base_ppn.group(1)), int(generator_ppn.group(1)))

    def test_node_header_matches_default_groups(self):
        code = self.read("mods/agitator_nodes/init.lua")
        header = code.split("local S =", 1)[0]
        self.assertIn("Standardgruppe ist mit Spitzhacken", header)
        self.assertIn("abbaubar", header)
        self.assertNotIn("nicht abbaubare", header)
        self.assertIn(
            "groups = { cracky = 1, level = 2, oddly_breakable_by_hand = 0 }",
            code)

    def test_mod_metadata_matches_game(self):
        def values(path):
            result = {}
            for line in self.read(path).splitlines():
                if "=" in line and not line.lstrip().startswith("#"):
                    key, value = line.split("=", 1)
                    result[key.strip()] = value.strip()
            return result

        game = values("game.conf")
        mod = values("mods/agitator_tag/mod.conf")
        self.assertEqual(game["min_minetest_version"], "5.17")
        self.assertEqual(mod["min_minetest_version"],
                         game["min_minetest_version"])
        self.assertNotRegex(
            self.read("mods/agitator_tag/mod.conf"),
            r"(?m)^\s*optional_depends\s*=.*\bdefault\b")

    def test_fov_setting_bounds(self):
        settingtypes = self.read("mods/agitator_tag/settingtypes.txt")
        match = re.search(
            r"(?m)^agitator_tag\.police_fov_deg .* int (\d+) (\d+) (\d+)$",
            settingtypes)
        self.assertIsNotNone(match)
        self.assertEqual(tuple(int(value) for value in match.groups()),
                         (140, 10, 180))
        self.assertIn("10–180", self.read("mods/agitator_tag/README.md"))

    def test_minor_changes_is_linked(self):
        knowledge = self.read("docs/WISSEN.md")
        self.assertIn("[`minor-changes.md`](../minor-changes.md)", knowledge)
        self.assertTrue(os.path.isfile(os.path.join(ROOT, "minor-changes.md")))

    def test_level_size_legacy_constant_is_removed(self):
        active_paths = [
            "mods/agitator_mapgen/init.lua",
            "mods/agitator_core/init.lua",
            "mods/agitator_core/README.md",
        ]
        domain_root = os.path.join(ROOT, "tools", "ltest", "domains")
        active_paths.extend(
            os.path.join("tools", "ltest", "domains", filename)
            for filename in os.listdir(domain_root) if filename.endswith(".lua")
        )
        for path in active_paths:
            with self.subTest(path=path):
                self.assertFalse(
                    "LEVEL_SIZE" in self.read(path), f"LEVEL_SIZE in {path}"
                )
        perimeter = self.read(
            "tools/ltest/domains/early_001_start_level_1_ok.lua"
        )
        self.assertTrue(
            "s = agitator_mapgen.level_size(1)" in perimeter,
            "Perimeter nutzt nicht level_size(1)",
        )

    def test_issue_121_init_and_dead_exports_removed(self):
        init = self.read("mods/agitator_tag/init.lua")
        self.assertIn("TagAgitator.graffiti.load()", init)
        self.assertNotIn("TagAgitator.graffiti.respawn_all()", init)
        graffiti = self.read("mods/agitator_tag/src/graffiti.lua")
        self.assertIn("minetest.register_globalstep", graffiti)
        self.assertIn("TagAgitator.graffiti.respawn_all()", graffiti)
        sprint = self.read("mods/agitator_tag/src/sprint.lua")
        self.assertNotIn("speed_for", sprint)
        self.assertIn("sprint_speed()", sprint)
        perception = self.read("mods/agitator_tag/src/police_perception.lua")
        self.assertNotIn("perceived_dist", perception)
        domain_root = os.path.join(ROOT, "tools", "ltest", "domains")
        behavior = "\n".join(
            self.read(os.path.join("tools", "ltest", "domains", filename))
            for filename in os.listdir(domain_root) if filename.endswith(".lua")
        )
        self.assertNotIn("copc.perceived_dist", behavior)

    def test_graffiti_proximity_is_boolean_predicate(self):
        code = self.read("mods/agitator_npcs/init.lua")
        self.assertIn("local function has_graffiti_near(pos, radius)", code)
        self.assertNotIn("count_graffiti_near", code)
        self.assertIn("return true", code)
        self.assertIn("return false", code)
        self.assertIn("local happy = has_graffiti_near(pos, HAPPY_RADIUS)", code)
        self.assertIn("if happy ~= self.happy then", code)


class LevelGeneratorTests(unittest.TestCase):
    def test_committed_levels_are_reproducible(self):
        modules = (gen_industriebrache, gen_level_maps, gen_level3, stadtpark,
                   altstadt, plattenbau, stadion, mall, regierung)
        old_dirs = {module: module.LEVELS_DIR for module in modules}
        for module, old_dir in old_dirs.items():
            self.addCleanup(setattr, module, "LEVELS_DIR", old_dir)
        with tempfile.TemporaryDirectory() as tmp:
            for module in modules:
                module.LEVELS_DIR = tmp
            with contextlib.redirect_stdout(io.StringIO()):
                for module in modules:
                    module.main()
            self.assertEqual(sorted(os.listdir(tmp)),
                             sorted(f"level{i}.txt" for i in range(1, 11)))
            for level in range(1, 11):
                with open(os.path.join(LEVELS, f"level{level}.txt")) as fh:
                    expected = fh.read()
                with open(os.path.join(tmp, f"level{level}.txt")) as fh:
                    self.assertEqual(fh.read(), expected, f"level{level}")

    def test_level_reihenfolge_und_meta(self):
        expected = {
            1: ("! zeit: 480", "! skin: industrie", "! polizei_tempo: 1.8", "! seed: 1"),
            2: ("! zeit: 300", "! symbole: 4", "! cops: 5", "! seed: 1"),
            3: ("! zeit: 360", "! symbole: 5", "! cops: 6", "! seed: 2"),
            4: ("! zeit: 420", "! tageszeit: 0.95", "! polizei_tempo: 2.6", "! seed: 3"),
            5: ("! zeit: 420", "! symbole: 8", "! cops: 7", "! passanten: 18",
                "! abstand: 24", "! spieler_min: 2", "! spieler_max: 6",
                "! seed: 5", "! tageszeit: 0.5", "! polizei_tempo: 2.0",
                "! skin: default"),
            6: ("! zeit: 420", "! symbole: 7", "! cops: 8", "! passanten: 25",
                "! abstand: 20", "! spieler_min: 3", "! spieler_max: 8",
                "! seed: 6", "! tageszeit: 0.75", "! polizei_tempo: 3.0",
                "! skin: altstadt", "! house_floors: 2",
                "! house_doors: closed"),
            7: ("! zeit: 540", "! symbole: 9", "! cops: 12", "! passanten: 35",
                "! abstand: 15", "! spieler_min: 4", "! spieler_max: 10",
                "! seed: 7", "! skin: plattenbau"),
            8: ("! zeit: 600", "! symbole: 10", "! cops: 15", "! passanten: 50",
                "! abstand: 25", "! spieler_min: 5", "! spieler_max: 12",
                "! seed: 8", "! skin: stadion"),
            9: ("! zeit: 480", "! symbole: 8", "! cops: 10", "! passanten: 60",
                "! abstand: 25", "! spieler_min: 4", "! spieler_max: 10",
                "! seed: 9", "! skin: mall"),
            10: ("! zeit: 720", "! symbole: 12", "! cops: 30", "! passanten: 40",
                 "! abstand: 25", "! spieler_min: 5", "! spieler_max: 12",
                 "! seed: 10", "! tageszeit: 0.75", "! polizei_tempo: 3.4",
                 "! skin: regierung", "! house_floors: 3",
                 "! house_doors: closed"),
        }
        for level, headers in expected.items():
            with self.subTest(level=level):
                with open(os.path.join(LEVELS, f"level{level}.txt")) as fh:
                    text = fh.read()
                for header in headers:
                    self.assertIn(header + "\n", text)


class StadtparkGeneratorTests(unittest.TestCase):
    def test_karte_ist_reproduzierbar_und_valide(self):
        grid = stadtpark.make_grid()
        stadtpark.validate(grid)
        with open(os.path.join(LEVELS, "level5.txt"), encoding="ascii") as fh:
            self.assertEqual(stadtpark.make_map(), fh.read())

    def test_spruehflaeche_hat_abstand_und_reserve(self):
        grid = stadtpark.make_grid()
        seen = stadtpark.reachable(grid, stadtpark.SPAWN, stadtpark.WALKABLE)
        witness = stadtpark.spray_capacity_witness(grid, seen)
        self.assertEqual(len(witness), 9)
        self.assertGreater(len(witness), stadtpark.META["symbole"])

    def test_produktiv_minimap_renderer_akzeptiert_level_5(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = os.path.join(tmp, "minimap.png")
            with contextlib.redirect_stdout(io.StringIO()):
                gen_minimap.render_map(
                    os.path.join(LEVELS, "level5.txt"), output)
            width, height, pixels = gen_textures.read_png(output)
        self.assertEqual((width, height), (384, 384))
        self.assertEqual(pixels[0][0][:3], gen_minimap.PALETTE["#"])


class AltstadtGeneratorTests(CachedGeneratorTestCase):
    generator = altstadt

    def test_karte_ist_reproduzierbar_und_valide(self):
        grid = self.base_grid()
        altstadt.validate(grid)
        with open(os.path.join(LEVELS, "level6.txt"), encoding="ascii") as fh:
            self.assertEqual(altstadt.make_map(grid), fh.read())
        self.assertEqual(sum(row.count("H") for row in grid), 10060)
        self.assertEqual(altstadt.META["skin"], "altstadt")
        self.assertEqual(altstadt.META["house_floors"], 2)
        self.assertEqual(len(altstadt.regions(grid, "H")), 16)
        self.assertEqual(altstadt.narrow_gaps(grid), set())
        for char, count in {"P": 1, "C": 8, "N": 25, "S": 28, "L": 14}.items():
            self.assertEqual(sum(row.count(char) for row in grid), count, char)

    def test_h_regionen_und_hofbaeume_sind_geometrisch_sicher(self):
        grid = self.base_grid()
        regions = altstadt.regions(grid, "H")
        self.assertEqual(len(regions), 16)
        rectangular = 0
        for region in regions:
            width = max(x for x, z in region) - min(x for x, z in region) + 1
            depth = max(z for x, z in region) - min(z for x, z in region) + 1
            if len(region) == width * depth:
                rectangular += 1
            if not altstadt.tree_safe(region):
                continue
            center_x = (min(x for x, z in region) + max(x for x, z in region)) // 2
            center_z = (min(z for x, z in region) + max(z for x, z in region)) // 2
            for z in range(center_z - 1, center_z + 2):
                for x in range(center_x - 1, center_x + 2):
                    self.assertEqual(grid[z][x], "H", (x, z))
        self.assertEqual(rectangular, 4)
        self.assertEqual(sum(altstadt.tree_safe(region) for region in regions), 11)

    def test_tuerkandidaten_haben_keine_x_anfluege(self):
        grid = self.base_grid()
        self.assertEqual(sum(row.count("X") for row in grid), 0)
        doors = []
        for region in altstadt.regions(grid, "H"):
            door, out = altstadt.house_door(grid, region)
            self.assertIsNotNone(door, min(region))
            x, z = door
            ox, oz = out
            self.assertIn(grid[z + oz][x + ox], altstadt.DOOR_ROAD)
            doors.append(door)
        self.assertEqual(len(doors), 16)
        self.assertEqual(len(set(doors)), 16)

    def test_spruehflaeche_hat_abstand_und_reserve(self):
        grid = self.base_grid()
        seen = altstadt.reachable(grid, altstadt.SPAWN, altstadt.WALKABLE)
        witness = altstadt.spray_capacity_witness(grid, seen)
        self.assertEqual(len(witness), 24)
        self.assertGreater(len(witness), altstadt.META["symbole"])
        ordered = sorted(witness)
        for index, (x, z) in enumerate(ordered):
            for ox, oz in ordered[index + 1:]:
                distance_squared = (x - ox) ** 2 + (z - oz) ** 2
                self.assertGreater(distance_squared, altstadt.META["abstand"] ** 2)

    def test_marker_haben_freie_5x5_zonen_und_zusammenhaengende_gassen(self):
        grid = self.base_grid()
        markers = set()
        for char in "PCN":
            markers |= altstadt.cells_with_char(grid, char)
        self.assertEqual(len(markers), 34)
        for x, z in markers:
            for dz in range(-2, 3):
                for dx in range(-2, 3):
                    self.assertIn(grid[z + dz][x + dx], altstadt.ROAD, (x, z))
        road_cells = set()
        for char in "-CNP":
            road_cells |= altstadt.cells_with_char(grid, char)
        self.assertEqual(
            altstadt.reachable(grid, altstadt.SPAWN, altstadt.ROAD), road_cells)

    def test_produktiv_minimap_renderer_akzeptiert_level_6(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = os.path.join(tmp, "minimap.png")
            with contextlib.redirect_stdout(io.StringIO()):
                gen_minimap.render_map(
                    os.path.join(LEVELS, "level6.txt"), output)
            width, height, pixels = gen_textures.read_png(output)
        self.assertEqual((width, height), (384, 384))
        self.assertEqual(pixels[0][0][:3], gen_minimap.PALETTE["#"])


class AltstadtTextureTests(unittest.TestCase):
    def test_committed_altstadt_texturen_sind_reproduzierbar(self):
        old_dir = gen_altstadt_texturen.TEX_DIR
        self.addCleanup(setattr, gen_altstadt_texturen, "TEX_DIR", old_dir)
        with tempfile.TemporaryDirectory() as tmp:
            for name in gen_altstadt_texturen.TEXTUREN:
                shutil.copy(os.path.join(old_dir, name + ".svg"), tmp)
            gen_altstadt_texturen.TEX_DIR = tmp
            with contextlib.redirect_stdout(io.StringIO()):
                gen_altstadt_texturen.main()
            for name in gen_altstadt_texturen.TEXTUREN:
                with open(os.path.join(old_dir, name + ".png"), "rb") as fh:
                    expected = fh.read()
                with open(os.path.join(tmp, name + ".png"), "rb") as fh:
                    self.assertEqual(fh.read(), expected, name)

    def test_altstadt_texturen_haben_griff_und_fensterfarben(self):
        pixels = {}
        for name in gen_altstadt_texturen.TEXTUREN:
            width, height, rows = gen_textures.read_png(os.path.join(
                gen_altstadt_texturen.TEX_DIR, name + ".png"))
            self.assertEqual((width, height), (64, 64))
            pixels[name] = {pixel for row in rows for pixel in row}
        self.assertIn((210, 170, 78, 255), pixels["agitator_door_lower"])
        self.assertIn((96, 125, 134, 255), pixels["agitator_door_upper"])

    def test_fachwerk_und_fenster_varianten_sind_sichtbar_verschieden(self):
        names = gen_altstadt_texturen.TEXTUREN[2:]
        pixel_sets = {}
        for name in names:
            width, height, rows = gen_textures.read_png(os.path.join(
                gen_altstadt_texturen.TEX_DIR, name + ".png"))
            self.assertEqual((width, height), (64, 64))
            pixel_sets[name] = {pixel for row in rows for pixel in row}
        self.assertEqual(len({frozenset(values) for values in pixel_sets.values()}),
                         len(names))
        self.assertIn((85, 67, 47, 255), pixel_sets["agitator_fachwerk"])
        self.assertIn((74, 59, 45, 255), pixel_sets["agitator_fachwerk"])
        for name in names[1:]:
            self.assertIn((74, 59, 45, 255), pixel_sets[name], name)
        self.assertIn((184, 206, 210, 255),
                      pixel_sets["agitator_window_altstadt"])
        self.assertIn((199, 187, 165, 255),
                      pixel_sets["agitator_window_altstadt_curtain"])
        self.assertIn((38, 59, 71, 255),
                      pixel_sets["agitator_window_altstadt_dark"])
        self.assertIn((243, 217, 140, 255),
                      pixel_sets["agitator_window_altstadt_lit"])

    def test_rasterizer_erkennt_alle_altstadt_formen(self):
        for name in gen_altstadt_texturen.TEXTUREN:
            with self.subTest(name=name):
                with open(os.path.join(gen_altstadt_texturen.TEX_DIR,
                                       name + ".svg"), encoding="utf-8") as fh:
                    svg = fh.read()
                svg = re.sub(r"<defs>.*?</defs>", "", svg, flags=re.S)
                matches = list(gen_industrie_texturen.SHAPE.finditer(svg))
                for kind in ("rect", "circle", "ellipse", "polygon"):
                    expected = len(re.findall(r"<" + kind + r" ", svg))
                    drawn = sum(m.group(0).startswith("<" + kind)
                                for m in matches)
                    self.assertEqual(drawn, expected, name + " " + kind)


class IndustriebracheGeneratorTests(unittest.TestCase):
    def assert_validation_error(self, grid, message):
        with self.assertRaises(AssertionError) as caught:
            gen_industriebrache.validate(grid)
        self.assertIn(message, str(caught.exception))

    def test_marker_und_erreichbarkeit(self):
        grid = gen_industriebrache.make_grid()
        gen_industriebrache.validate(grid)
        self.assertEqual(len(grid), 128)
        self.assertTrue(all(len(row) == 128 for row in grid))
        for char, count in {"P": 1, "R": 1, "S": 3, "C": 3, "N": 6, "L": 8}.items():
            self.assertEqual(sum(row.count(char) for row in grid), count, char)
        self.assertIn("! skin: industrie\n", gen_industriebrache.make_map())

    def test_schotterhuegel_sind_gestuft_und_hoehenbegrenzt(self):
        grid = gen_industriebrache.make_grid()
        heights = gen_industriebrache.hill_heights(grid)
        self.assertEqual(len(heights), 550)
        self.assertEqual(set(heights), gen_industriebrache.hill_footprint())
        self.assertEqual(len(gen_industriebrache.hill_components(grid)), 6)
        self.assertEqual(max(heights.values()), 6)
        self.assertEqual(min(heights.values()), 1)
        self.assertEqual(sum(row.count("h") for row in grid), 452)
        self.assertEqual(sum(row.count("k") for row in grid), 98)
        for (cx, cz), char, radius in gen_industriebrache.HILL_SPECS:
            limit = gen_industriebrache.HILL_HEIGHT_LIMITS[char]
            self.assertEqual(grid[cz][cx], char)
            self.assertEqual(heights[(cx, cz)], limit)
            self.assertEqual(heights[(cx + radius, cz)], 1)
            self.assertNotIn((cx + radius + 1, cz), heights)
        self.assertEqual(heights[(46, 95)], 4)
        self.assertEqual(heights[(82, 95)], 4)
        gen_industriebrache.validate(grid)

    def test_validator_erkennt_zu_hohe_kleine_schotterhuegel(self):
        original = gen_industriebrache.HILL_HEIGHT_LIMITS["k"]
        gen_industriebrache.HILL_HEIGHT_LIMITS["k"] = 5
        try:
            grid = gen_industriebrache.make_grid()
            heights = gen_industriebrache.hill_heights(grid)
            self.assertEqual(heights[(46, 95)], 5)
            self.assertEqual(heights[(82, 95)], 5)
            self.assert_validation_error(grid, "Huegelhoehe")
        finally:
            gen_industriebrache.HILL_HEIGHT_LIMITS["k"] = original

    def test_validator_erkennt_fehlenden_grossen_schotterhuegel(self):
        grid = gen_industriebrache.make_grid()
        for x, z in gen_industriebrache.hill_footprint(
                gen_industriebrache.HILL_CENTERS[0]):
            grid[z][x] = "."
        self.assert_validation_error(grid, "Vier grosse Schotterhuegel")

    def test_validator_erkennt_fehlenden_kleinen_schotterhuegel(self):
        grid = gen_industriebrache.make_grid()
        for x, z in gen_industriebrache.hill_footprint((46, 95)):
            grid[z][x] = "."
        self.assert_validation_error(grid, "Zwei kleine Schotterhuegel")

    def test_validator_erkennt_verschobenen_schotterhuegel_fussabdruck(self):
        grid = gen_industriebrache.make_grid()
        source_cells = gen_industriebrache.hill_footprint((14, 18))
        target_cells = {(x + 1, z) for x, z in source_cells}
        self.assertEqual(len(target_cells), 113)
        for x, z in source_cells:
            self.assertEqual(grid[z][x], "h")
            grid[z][x] = "."
        for x, z in target_cells:
            self.assertEqual(grid[z][x], ".")
            grid[z][x] = "h"
        self.assertEqual(sum(row.count("h") for row in grid), 452)
        self.assertEqual(sum(row.count("k") for row in grid), 98)
        self.assertEqual(len(gen_industriebrache.hill_components(grid, "h")), 4)
        self.assertEqual(len(gen_industriebrache.hill_components(grid, "k")), 2)
        self.assertEqual(len(gen_industriebrache.hill_heights(grid)), 550)
        self.assert_validation_error(grid, "Schotterhuegel-Fussabdruecke")

    def test_hallentore_haben_begehbare_oefnungen(self):
        grid = gen_industriebrache.make_grid()
        expected = {
            (63, 74), (62, 74), (61, 74),
            (63, 73), (62, 73), (61, 73),
            (22, 61), (22, 62), (22, 63),
            (21, 61), (21, 62), (21, 63),
            (81, 47), (82, 47), (83, 47),
            (81, 48), (82, 48), (83, 48),
        }
        expected_frames = {
            (64, 74), (60, 74), (22, 60), (22, 64), (80, 47), (84, 47),
        }
        self.assertEqual(gen_industriebrache.gate_openings(grid), expected)
        self.assertEqual(gen_industriebrache.gate_frames(grid), expected_frames)
        self.assertEqual(len(gen_industriebrache.factory_walls(grid) & expected), 9)
        hollow = gen_industriebrache.factory_hollow_cells(grid, expected)
        self.assertIn((64, 60), hollow)
        self.assertNotIn((112, 60), hollow)
        gen_industriebrache.validate(grid)

    def test_validator_erkennt_ungueltiges_schornsteinpad(self):
        grid = gen_industriebrache.make_grid()
        x, z = gen_industriebrache.CHIMNEY
        grid[z + 1][x] = ","
        self.assert_validation_error(grid, "Schornsteinpad")

    def test_validator_erkennt_unerreichbares_spruehziel(self):
        grid = gen_industriebrache.make_grid()
        for x in range(1, gen_industriebrache.SIZE - 1):
            grid[76][x] = "#"
        self.assert_validation_error(grid, "Spruehziel nicht erreichbar")

    def test_validator_erkennt_getrenntes_strassennetz(self):
        grid = gen_industriebrache.make_grid()
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            grid[30 + dz][64 + dx] = "."
        self.assert_validation_error(grid, "Strassennetz nicht zusammenhaengend")

    def test_validator_erkennt_fehlende_ostumgehung(self):
        grid = gen_industriebrache.make_grid()
        for x in range(96, 101):
            grid[60][x] = "."
        self.assert_validation_error(grid, "Ostumgehung nicht erreichbar")

    def test_validator_erkennt_fehlende_westumgehung(self):
        grid = gen_industriebrache.make_grid()
        for x in range(27, 32):
            grid[60][x] = "."
        self.assert_validation_error(grid, "Westumgehung nicht erreichbar")

    def test_validator_erkennt_ungueltiges_hallentor(self):
        grid = gen_industriebrache.make_grid()
        grid[74][63] = "."
        self.assert_validation_error(grid, "Hallentor-Oeffnungen")

    def test_validator_erkennt_fehlenden_hallentor_rahmen(self):
        grid = gen_industriebrache.make_grid()
        grid[74][60] = "."
        self.assert_validation_error(grid, "Hallentor-Rahmen")

    def test_validator_erkennt_unerreichbares_hallentor(self):
        grid = gen_industriebrache.make_grid()
        for z in range(61, 64):
            grid[z][23] = "#"
        self.assertEqual(len(gen_industriebrache.gate_openings(grid)), 18)
        self.assert_validation_error(grid, "Hallentor nicht erreichbar")

    def test_validator_erkennt_isolierten_spawn(self):
        grid = gen_industriebrache.make_grid()
        x, z = gen_industriebrache.SPAWN
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            grid[z + dz][x + dx] = "F"
        with self.assertRaises(AssertionError):
            gen_industriebrache.validate(grid)


class PlattenbauGeneratorTests(CachedGeneratorTestCase):
    generator = plattenbau

    def assert_validation_error(self, grid, message):
        with self.assertRaises(AssertionError) as caught:
            plattenbau.validate(grid)
        self.assertIn(message, str(caught.exception))

    def test_karte_ist_reproduzierbar_und_valide(self):
        grid = self.base_grid()
        plattenbau.validate(grid)
        with open(os.path.join(LEVELS, "level7.txt"), encoding="ascii") as fh:
            self.assertEqual(plattenbau.make_map(grid), fh.read())
        self.assertEqual((len(grid), len(grid[0])), (192, 192))
        self.assertEqual(sum(row.count("H") for row in grid), 12009)
        self.assertEqual(sum(row.count(",") for row in grid), 13539)
        self.assertEqual(len(plattenbau.regions(grid, "H")), 25)
        self.assertEqual(plattenbau.narrow_gaps(grid), set())
        for char, count in {"P": 1, "C": 12, "N": 35, "S": 32, "L": 20}.items():
            self.assertEqual(sum(row.count(char) for row in grid), count, char)

    def test_bloecke_und_tueren_sind_klein_und_rechteckig(self):
        grid = self.base_grid()
        doors = []
        for region in plattenbau.regions(grid, "H"):
            width = max(x for x, z in region) - min(x for x, z in region) + 1
            depth = max(z for x, z in region) - min(z for x, z in region) + 1
            self.assertEqual(len(region), width * depth)
            self.assertGreaterEqual(width, 12)
            self.assertLessEqual(width, 26)
            self.assertGreaterEqual(depth, 12)
            self.assertLessEqual(depth, 26)
            door, out = plattenbau.house_door(grid, region)
            self.assertIsNotNone(door)
            x, z = door
            ox, oz = out
            self.assertIn(grid[z + oz][x + ox], plattenbau.DOOR_ROAD)
            doors.append(door)
        self.assertEqual(len(set(doors)), 25)

    def test_spruehflaeche_und_wege_haben_reserve(self):
        grid = self.base_grid()
        seen = plattenbau.reachable(grid, plattenbau.SPAWN, plattenbau.WALKABLE)
        self.assertEqual(len(seen), 24039)
        witness = plattenbau.spray_capacity_witness(grid, seen)
        self.assertEqual(len(witness), 32)
        ordered = sorted(witness)
        for index, (x, z) in enumerate(ordered):
            for ox, oz in ordered[index + 1:]:
                self.assertGreater((x - ox) ** 2 + (z - oz) ** 2,
                                   plattenbau.META["abstand"] ** 2)
        road_cells = set()
        for char in "-CNP":
            road_cells |= plattenbau.cells_with_char(grid, char)
        self.assertEqual(plattenbau.reachable(
            grid, plattenbau.SPAWN, plattenbau.ROAD), road_cells)

    def test_validator_erkennt_fehlenden_block_und_markerzone(self):
        grid = self.base_grid()
        region = plattenbau.regions(grid, "H")[0]
        for x, z in region:
            grid[z][x] = ","
        self.assert_validation_error(grid, "H-Blockzahl")
        grid = self.base_grid()
        x, z = next(iter(plattenbau.cells_with_char(grid, "C")))
        grid[z][x + 1] = ","
        self.assert_validation_error(grid, "Spawn-5x5")

    def test_validator_erkennt_unerreichbares_spruehziel(self):
        grid = self.base_grid()
        x, z = next(iter(plattenbau.cells_with_char(grid, "S")))
        for dx, dz in plattenbau.DIRECTIONS:
            if grid[z + dz][x + dx] in plattenbau.WALKABLE:
                grid[z + dz][x + dx] = "#"
        self.assert_validation_error(grid, "Spruehziel nicht erreichbar")

    def test_validator_erkennt_fehlende_haustuer(self):
        grid = self.base_grid()
        for region in plattenbau.regions(grid, "H"):
            outside = {(x + dx, z + dz) for x, z in region
                       for dx, dz in plattenbau.DIRECTIONS
                       if (x + dx, z + dz) not in region
                       and grid[z + dz][x + dx] in plattenbau.DOOR_ROAD}
            if all(grid[z][x] in "-," for x, z in outside):
                for x, z in outside:
                    grid[z][x] = "#"
                break
        else:
            self.fail("Kein Block ohne Marker an den Tuerkandidaten")
        self.assert_validation_error(grid, "Gebaeude ohne")

    def test_validator_erkennt_getrenntes_strassennetz(self):
        grid = self.base_grid()
        markers = (plattenbau.cells_with_char(grid, "P")
                   | plattenbau.cells_with_char(grid, "C")
                   | plattenbau.cells_with_char(grid, "N"))
        candidate = None
        for z in range(3, plattenbau.SIZE - 3):
            for x in range(3, plattenbau.SIZE - 3):
                if grid[z][x] != "-" or (x, z) == plattenbau.SPAWN:
                    continue
                if any(abs(x - mx) <= 3 and abs(z - mz) <= 3
                       for mx, mz in markers):
                    continue
                neighbors = [(x + dx, z + dz)
                             for dx, dz in plattenbau.DIRECTIONS]
                if all(grid[nz][nx] == "-" for nx, nz in neighbors):
                    candidate = (x, z, neighbors)
                    break
            if candidate:
                break
        self.assertIsNotNone(candidate)
        _, _, neighbors = candidate
        for x, z in neighbors:
            grid[z][x] = ","
        self.assert_validation_error(grid, "Strassennetz nicht zusammenhaengend")

    def test_validator_erkennt_zu_wenig_spruehflaechenreserve(self):
        grid = self.base_grid()
        old_abstand = plattenbau.META["abstand"]
        self.addCleanup(plattenbau.META.__setitem__, "abstand", old_abstand)
        plattenbau.META["abstand"] = 1000
        self.assert_validation_error(grid, "Zu wenig verteilte Spruehflaeche")

    def test_produktiv_minimap_renderer_akzeptiert_level_7(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = os.path.join(tmp, "minimap.png")
            with contextlib.redirect_stdout(io.StringIO()):
                gen_minimap.render_map(
                    os.path.join(LEVELS, "level7.txt"), output)
            width, height, pixels = gen_textures.read_png(output)
        self.assertEqual((width, height), (576, 576))
        self.assertEqual(pixels[0][0][:3], gen_minimap.PLATTENBAU_PALETTE["#"])
        self.assertEqual(gen_minimap.PLATTENBAU_PALETTE["S"], (210, 150, 90))


class PlattenbauTextureTests(unittest.TestCase):
    def test_committed_textur_ist_reproduzierbar_und_reduziert(self):
        old_dir = gen_plattenbau_texturen.TEX_DIR
        self.addCleanup(setattr, gen_plattenbau_texturen, "TEX_DIR", old_dir)
        with tempfile.TemporaryDirectory() as tmp:
            for name in gen_plattenbau_texturen.TEXTUREN:
                shutil.copy(os.path.join(old_dir, name + ".svg"), tmp)
            gen_plattenbau_texturen.TEX_DIR = tmp
            with contextlib.redirect_stdout(io.StringIO()):
                gen_plattenbau_texturen.main()
            for name in gen_plattenbau_texturen.TEXTUREN:
                with open(os.path.join(old_dir, name + ".png"), "rb") as fh:
                    expected = fh.read()
                with open(os.path.join(tmp, name + ".png"), "rb") as fh:
                    self.assertEqual(fh.read(), expected, name)

    def test_textur_hat_64_pixel_16_farben_und_keine_originalpfade(self):
        name = gen_plattenbau_texturen.TEXTUREN[0]
        width, height, rows = gen_textures.read_png(os.path.join(
            gen_plattenbau_texturen.TEX_DIR, name + ".png"))
        self.assertEqual((width, height), (64, 64))
        self.assertEqual(len({pixel for row in rows for pixel in row}), 16)
        svg_path = os.path.join(gen_plattenbau_texturen.TEX_DIR, name + ".svg")
        with open(svg_path, encoding="utf-8") as fh:
            svg = fh.read()
        self.assertNotIn("<path", svg)
        self.assertIn("16-px-Plattenfugen", svg)
        metadata = svg.lower()
        for term in (
            "ribbed concrete 2", "firkin",
            "https://openclipart.org/detail/265264/ribbed-concrete2",
            "cc0 1.0", "scouser", "opengameart.org",
        ):
            self.assertIn(term, metadata)
        self.assertLess(os.path.getsize(svg_path), 20000)


class LobbyBannerTests(unittest.TestCase):
    def test_banner_texturen_ist_reproduzierbar(self):
        old_dir = gen_lobby_banner.TEX_DIR
        self.addCleanup(setattr, gen_lobby_banner, "TEX_DIR", old_dir)
        with tempfile.TemporaryDirectory() as tmp:
            gen_lobby_banner.TEX_DIR = Path(tmp)
            with contextlib.redirect_stdout(io.StringIO()):
                gen_lobby_banner.main()
            for name in ("agitator_lobby_banner_on.png",
                         "agitator_lobby_banner_off.png",
                         "agitator_banner_frame.png"):
                self.assertEqual((Path(tmp) / name).read_bytes(),
                                 (old_dir / name).read_bytes(), name)

    def test_banner_on_heller_als_off(self):
        on = Image.open(gen_lobby_banner.TEX_DIR / "agitator_lobby_banner_on.png").convert("RGBA")
        off = Image.open(gen_lobby_banner.TEX_DIR / "agitator_lobby_banner_off.png").convert("RGBA")
        self.assertEqual(on.size, gen_lobby_banner.SIZE)
        self.assertEqual(off.size, gen_lobby_banner.SIZE)
        def mean_lum(im):
            w, h = im.size
            px = [im.getpixel((x, y)) for y in range(h) for x in range(w) if im.getpixel((x, y))[3] > 0]
            return sum(0.299*p[0] + 0.587*p[1] + 0.114*p[2] for p in px) / len(px)
        self.assertGreater(mean_lum(on), mean_lum(off) * 2)


class SprayMistTests(unittest.TestCase):
    def test_nebeltextur_ist_reproduzierbar(self):
        old_dir = gen_spray_mist.TEX_DIR
        self.addCleanup(setattr, gen_spray_mist, "TEX_DIR", old_dir)
        with tempfile.TemporaryDirectory() as tmp:
            gen_spray_mist.TEX_DIR = Path(tmp)
            with contextlib.redirect_stdout(io.StringIO()):
                gen_spray_mist.main()
            self.assertEqual(
                (Path(tmp) / gen_spray_mist.TEXTURE).read_bytes(),
                (old_dir / gen_spray_mist.TEXTURE).read_bytes(),
            )

    def test_nebeltextur_ist_symmetrisch_weich_und_sichtbar(self):
        image = Image.open(gen_spray_mist.TEX_DIR / gen_spray_mist.TEXTURE)
        self.assertEqual(image.mode, "RGBA")
        self.assertEqual(image.size, (gen_spray_mist.SIZE, gen_spray_mist.SIZE))
        for x, y in ((0, 0), (31, 0), (0, 31), (31, 31)):
            self.assertEqual(image.getpixel((x, y))[3], 0)
        alphas = []
        for y in range(gen_spray_mist.SIZE):
            for x in range(gen_spray_mist.SIZE):
                pixel = image.getpixel((x, y))
                alphas.append(pixel[3])
                self.assertLessEqual(pixel[3], gen_spray_mist.MAX_ALPHA)
                if pixel[3] > 0:
                    self.assertEqual(pixel[:3], gen_spray_mist.COLOR)
                self.assertEqual(pixel, image.getpixel((31 - x, y)))
                self.assertEqual(pixel, image.getpixel((x, 31 - y)))
        center_alpha = image.getpixel((15, 15))[3]
        self.assertGreaterEqual(center_alpha, 224)
        mean_alpha = sum(alphas) / len(alphas)
        self.assertGreaterEqual(mean_alpha, 80)
        row = [image.getpixel((x, 15))[3] for x in range(16)]
        self.assertEqual(row, sorted(row))


class SprayViewmodelTests(unittest.TestCase):
    def test_viewmodel_texturen_sind_reproduzierbar(self):
        old_dir = gen_spray_viewmodel.TEX_DIR
        self.addCleanup(setattr, gen_spray_viewmodel, "TEX_DIR", old_dir)
        with tempfile.TemporaryDirectory() as tmp:
            gen_spray_viewmodel.TEX_DIR = Path(tmp)
            with contextlib.redirect_stdout(io.StringIO()):
                gen_spray_viewmodel.main()
            for name in gen_spray_viewmodel.TEXTURES:
                with self.subTest(name=name):
                    self.assertEqual(
                        (Path(tmp) / name).read_bytes(),
                        (old_dir / name).read_bytes(),
                    )

    def test_viewmodel_frames_haben_transparenz_und_bewegung(self):
        strip = Image.open(
            gen_spray_viewmodel.TEX_DIR / "spray_can_shake.png"
        ).convert("RGBA")
        width, height = gen_spray_viewmodel.FRAME_SIZE
        self.assertEqual(
            strip.size, (width, height * len(gen_spray_viewmodel.FRAMES))
        )
        images = [
            strip.crop((0, index * height, width, (index + 1) * height))
            for index in range(len(gen_spray_viewmodel.FRAMES))
        ]
        for image in images:
            self.assertEqual(image.getpixel((0, 0))[3], 0)
            bbox = image.getchannel("A").getbbox()
            self.assertIsNotNone(bbox)
            self.assertGreater(bbox[0], 0)
            self.assertGreater(bbox[1], 0)
            self.assertLess(bbox[2], width)
            self.assertLess(bbox[3], height)
        self.assertEqual(images[1].tobytes(), images[7].tobytes())
        self.assertEqual(images[2].tobytes(), images[6].tobytes())
        self.assertEqual(images[3].tobytes(), images[5].tobytes())
        self.assertNotEqual(images[0].tobytes(), images[4].tobytes())


class StadionGeneratorTests(CachedGeneratorTestCase):
    generator = stadion

    def assert_validation_error(self, grid, message):
        with self.assertRaises(AssertionError) as caught:
            stadion.validate(grid)
        self.assertIn(message, str(caught.exception))

    def test_karte_ist_reproduzierbar_und_valide(self):
        grid = self.base_grid()
        stadion.validate(grid)
        with open(os.path.join(LEVELS, "level8.txt"), encoding="ascii") as fh:
            self.assertEqual(stadion.make_map(grid), fh.read())
        self.assertEqual((len(grid), len(grid[0])), (192, 192))
        expected = {
            "P": 1, "C": 15, "N": 38, "n": 12, "S": 32,
            "L": 24, "l": 16, "Q": 608, "q": 20,
            ",": 14575, "-": 2267, "U": 1612, "G": 7300, "Z": 624,
            "1": 608, "2": 652, "3": 668, "4": 700,
            "5": 716, "6": 740, "7": 828, "8": 836,
            "9": 876, "a": 876, "b": 948, "c": 328,
            "d": 36, "e": 32, "f": 32, "g": 36, "i": 32, "j": 12,
        }
        for char, count in expected.items():
            self.assertEqual(sum(row.count(char) for row in grid), count, char)

    def test_stufen_tunnel_zaun_aussen_spawn_und_wege(self):
        grid = self.base_grid()
        guard = stadion.outer_guard_cells()
        solid_guard = {cell for cell in guard if not stadion.is_radial_gap(*cell)}
        covered_guard = guard - solid_guard
        self.assertEqual(len(guard), 628)
        outer_boundary = {cell for cell in stadion.rank_ring(12)
                          if any(not stadion.inside_ellipse(
                              cell[0] + dx, cell[1] + dz, 88, 70)
                              for dz in (-1, 0, 1) for dx in (-1, 0, 1) if dx or dz)}
        self.assertEqual(guard, outer_boundary)
        self.assertEqual(stadion.cells_with_char(grid, "Q"), solid_guard)
        self.assertEqual(stadion.cells_with_char(grid, "q"), covered_guard)
        remaining = set(guard)
        components = 0
        while remaining:
            components += 1
            stack = [remaining.pop()]
            while stack:
                x, z = stack.pop()
                neighbors = {(x + dx, z + dz) for dx, dz in
                             ((1, 0), (-1, 0), (0, 1), (0, -1))} & remaining
                remaining -= neighbors
                stack.extend(neighbors)
        self.assertEqual(components, 1)
        for char, height in stadion.RANK_HEIGHTS.items():
            cells = stadion.cells_with_char(grid, char)
            expected = {cell for cell in stadion.rank_ring(height)
                        if not stadion.is_radial_gap(*cell)} - solid_guard
            self.assertEqual(cells, expected, char)
            if height < 12:
                self.assertEqual(len(stadion.regions(grid, char)), 8, char)
            for x, z in cells:
                self.assertIn((191 - x, z), cells)
                self.assertIn((x, 191 - z), cells)
        for char, height in stadion.TUNNEL_HEIGHTS.items():
            cells = stadion.cells_with_char(grid, char)
            expected = {cell for cell in stadion.rank_ring(height)
                        if stadion.is_radial_gap(*cell)} - covered_guard
            self.assertEqual(cells, expected, char)
            if height < 12:
                self.assertEqual(len(stadion.regions(grid, char)), 8, char)
        civilians = (stadion.cells_with_char(grid, "N")
                     | stadion.cells_with_char(grid, "n"))
        tunnel_lanterns = stadion.cells_with_char(grid, "l")
        self.assertEqual(len(tunnel_lanterns), 16)
        for x, z in tunnel_lanterns:
            self.assertTrue(any(stadion.tunnel_wall_char(grid[z + dz][x + dx])
                                for dx, dz in stadion.DIRECTIONS), (x, z))
        self.assertEqual(stadion.cells_with_char(grid, "U"),
                         stadion.path_cells() - tunnel_lanterns - civilians)
        self.assertEqual(stadion.cells_with_char(grid, "Z"), stadion.fence_cells())
        self.assertEqual(stadion.cells_with_char(grid, "G"), stadion.field_cells())
        self.assertEqual(len(civilians), 50)
        self.assertEqual(sum(not stadion.inside_ellipse(*cell, 88, 70)
                             for cell in civilians), 30)
        self.assertEqual(sum(stadion.inside_ellipse(*cell, 88, 70)
                             for cell in civilians), 20)
        self.assertFalse(stadion.inside_ellipse(*stadion.SPAWN, 88, 70))
        seen = stadion.reachable(grid, stadion.SPAWN, stadion.WALKABLE)
        self.assertEqual(len(seen), 18736)
        self.assertTrue(all(cell in seen for cell in civilians))
        self.assertTrue(all(cell in seen for cell in tunnel_lanterns))
        self.assertFalse(any(grid[z][x] in "GZ" for x, z in seen))
        cops = stadion.cells_with_char(grid, "C")
        for cell in cops:
            self.assertFalse(stadion.inside_ellipse(*cell, 88, 70))
            self.assertGreater(stadion.distance_squared(cell, stadion.SPAWN),
                               stadion.COP_SPAWN_MIN_DISTANCE ** 2)
        ordered_cops = sorted(cops)
        for index, cell in enumerate(ordered_cops):
            for other in ordered_cops[index + 1:]:
                self.assertGreater(stadion.distance_squared(cell, other),
                                   stadion.COP_PAIR_MIN_DISTANCE ** 2)
        road_cells = set()
        for char in ",-CN":
            road_cells |= {(x, z) for x, z in stadion.cells_with_char(grid, char)
                           if not stadion.inside_ellipse(x, z, 88, 70)}
        cop_start = min(cops)
        self.assertEqual(stadion.reachable(grid, cop_start, stadion.ROAD), road_cells)
        for cell in stadion.cells_with_char(grid, "S"):
            self.assertFalse(stadion.inside_ellipse(*cell, 88, 70))

    def test_spruehflaeche_hat_abstand_und_reserve(self):
        grid = self.base_grid()
        seen = stadion.reachable(grid, stadion.SPAWN, stadion.WALKABLE)
        witness = stadion.spray_capacity_witness(grid, seen)
        self.assertEqual(len(witness), 16)
        ordered = sorted(witness)
        for index, (x, z) in enumerate(ordered):
            for ox, oz in ordered[index + 1:]:
                self.assertGreater((x - ox) ** 2 + (z - oz) ** 2,
                                   stadion.META["abstand"] ** 2)

    def test_validator_erkennt_stufe_zaun_und_markerzone(self):
        grid = self.base_grid()
        x, z = min(stadion.cells_with_char(grid, "1"))
        grid[z][x] = ","
        self.assert_validation_error(grid, "Stufe")
        grid = self.base_grid()
        x, z = min(stadion.cells_with_char(grid, "Z"))
        grid[z][x] = ","
        self.assert_validation_error(grid, "Zaun nicht durchgehend")
        grid = self.base_grid()
        x, z = min(stadion.cells_with_char(grid, "Q"))
        grid[z][x] = ","
        self.assert_validation_error(grid, "Aeusserer Rangschutz Q")
        grid = self.base_grid()
        x, z = min(stadion.cells_with_char(grid, "q"))
        grid[z][x] = ","
        self.assert_validation_error(grid, "Aeusserer Rangschutz q")
        grid = self.base_grid()
        x, z = min(stadion.cells_with_char(grid, "d"))
        grid[z][x] = ","
        self.assert_validation_error(grid, "Tunnelstufe")
        grid = self.base_grid()
        x, z = min(stadion.cells_with_char(grid, "U"))
        grid[z][x] = ","
        self.assert_validation_error(grid, "Tunnelweg nicht durchgehend")
        grid = self.base_grid()
        x, z = min(stadion.cells_with_char(grid, "l"))
        grid[z][x] = "U"
        self.assert_validation_error(grid, "Tunnel-Laternen Anzahl")
        grid = self.base_grid()
        x, z = min(stadion.cells_with_char(grid, "l"))
        grid[z][x] = "U"
        ix, iz = min(cell for cell in stadion.path_cells()
                     if grid[cell[1]][cell[0]] == "U"
                     and not any(stadion.tunnel_wall_char(
                         grid[cell[1] + dz][cell[0] + dx])
                         for dx, dz in stadion.DIRECTIONS))
        grid[iz][ix] = "l"
        self.assert_validation_error(grid, "Tunnel-Laterne nicht wandnah")
        grid = self.base_grid()
        x, z = min(stadion.cells_with_char(grid, "N"))
        grid[z][x] = ","
        self.assert_validation_error(grid, "Passanten Anzahl")
        grid = self.base_grid()
        x, z = min(stadion.cells_with_char(grid, "C"))
        grid[z][x + 1] = "#"
        self.assert_validation_error(grid, "Cop-Zone nicht frei")

    def test_validator_erkennt_meta_und_fehlende_reserve(self):
        grid = self.base_grid()
        old_skin = stadion.META["skin"]
        old_passants = stadion.META["passanten"]
        old_abstand = stadion.META["abstand"]
        self.addCleanup(stadion.META.__setitem__, "skin", old_skin)
        self.addCleanup(stadion.META.__setitem__, "passanten", old_passants)
        self.addCleanup(stadion.META.__setitem__, "abstand", old_abstand)
        stadion.META["skin"] = "default"
        self.assert_validation_error(grid, "Stadion-Skin")
        stadion.META["skin"] = old_skin
        stadion.META["passanten"] = 0
        self.assert_validation_error(grid, "Passanten")
        stadion.META["passanten"] = old_passants
        stadion.META["abstand"] = 1000
        self.assert_validation_error(grid, "Zu wenig verteilte Spruehflaeche")

    def test_produktiv_minimap_renderer_akzeptiert_level_8(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = os.path.join(tmp, "minimap.png")
            with contextlib.redirect_stdout(io.StringIO()):
                gen_minimap.render_map(
                    os.path.join(LEVELS, "level8.txt"), output)
            width, height, pixels = gen_textures.read_png(output)
        self.assertEqual((width, height), (576, 576))
        grid = self.base_grid()
        for char in ("P", "G", "Z", "Q", "q", "N", "n", "L", "l",
                     "1", "6", "7", "c", "U", "d", "j"):
            x, z = min(stadion.cells_with_char(grid, char))
            self.assertEqual(pixels[z * 3][x * 3][:3],
                             gen_minimap.STADION_PALETTE[char], char)
        for char in ("Q", "q"):
            for x, z in stadion.cells_with_char(grid, char):
                for dz in range(3):
                    for dx in range(3):
                        self.assertEqual(pixels[z * 3 + dz][x * 3 + dx][:3],
                                         gen_minimap.STADION_PALETTE[char], (x, z))


class StadionTextureTests(unittest.TestCase):
    def test_committed_zauntextur_ist_reproduzierbar(self):
        old_dir = gen_stadion_texturen.TEX_DIR
        self.addCleanup(setattr, gen_stadion_texturen, "TEX_DIR", old_dir)
        with tempfile.TemporaryDirectory() as tmp:
            for name in gen_stadion_texturen.TEXTUREN:
                shutil.copy(os.path.join(old_dir, name + ".svg"), tmp)
            gen_stadion_texturen.TEX_DIR = tmp
            with contextlib.redirect_stdout(io.StringIO()):
                gen_stadion_texturen.main()
            for name in gen_stadion_texturen.TEXTUREN:
                with open(os.path.join(old_dir, name + ".png"), "rb") as fh:
                    expected = fh.read()
                with open(os.path.join(tmp, name + ".png"), "rb") as fh:
                    self.assertEqual(fh.read(), expected, name)

    def test_zauntextur_hat_transparenz_und_eigene_quelle(self):
        name = gen_stadion_texturen.TEXTUREN[0]
        width, height, rows = gen_textures.read_png(os.path.join(
            gen_stadion_texturen.TEX_DIR, name + ".png"))
        self.assertEqual((width, height), (64, 64))
        pixels = {pixel for row in rows for pixel in row}
        self.assertTrue(any(pixel[3] == 0 for pixel in pixels))
        self.assertTrue(any(pixel[3] == 255 for pixel in pixels))
        svg_path = os.path.join(gen_stadion_texturen.TEX_DIR, name + ".svg")
        with open(svg_path, encoding="utf-8") as fh:
            svg = fh.read()
        self.assertNotIn("<path", svg)
        self.assertIn("Originaler Stadionzaun", svg)
        self.assertLess(os.path.getsize(svg_path), 2000)


class MallGeneratorTests(CachedGeneratorTestCase):
    generator = mall

    def assert_validation_error(self, grid, message):
        with self.assertRaises(AssertionError) as caught:
            mall.validate(grid)
        self.assertIn(message, str(caught.exception))

    def test_karte_ist_reproduzierbar_und_valide(self):
        grid = self.base_grid()
        mall.validate(grid)
        with open(os.path.join(LEVELS, "level9.txt"), encoding="ascii") as fh:
            self.assertEqual(mall.make_map(grid), fh.read())
        self.assertEqual((len(grid), len(grid[0])), (192, 192))
        expected = {
            "#": 764, "-": 13069, "A": 1750, "E": 350, "G": 72,
            "B": 30, "C": 10, "M": 18152, "N": 60, "O": 1644,
            "P": 1, "S": 32, "V": 548, "W": 274, "u": 108,
        }
        for char, count in expected.items():
            self.assertEqual(sum(row.count(char) for row in grid), count, char)
        self.assertTrue(set("IJrvmowx").isdisjoint(set("".join("".join(row)
                                                               for row in grid))))
        seen = mall.reachable(grid, mall.SPAWN, mall.WALKABLE)
        self.assertEqual(len(seen), 13248)
        self.assertEqual(len(mall.spray_capacity_witness(grid, seen)), 16)
        bridges = set().union(*(mall.cells_with_char(grid, char)
                                for char in mall.BRIDGE_CHARS))
        walkable_bridges = set().union(*(mall.cells_with_char(grid, char)
                                         for char in mall.BRIDGE_WALK_CHARS))
        water = set().union(*(mall.cells_with_char(grid, char)
                              for char in mall.WATER_CHARS))
        fences = set().union(*(mall.cells_with_char(grid, char)
                               for char in mall.FENCE_CHARS))
        self.assertEqual(len(bridges), 180)
        self.assertEqual(len(walkable_bridges), 108)
        self.assertEqual(len(water), 2100)
        self.assertEqual(len(fences), 422)

    def test_shops_glas_produkte_und_gaenge(self):
        grid = self.base_grid()
        self.assertEqual(len(mall.SHOP_SEGMENTS), 20)
        for row_index, z0, z1 in mall.SHOP_SEGMENTS:
            start, end = mall.SHOP_ROWS[row_index]
            for z in range(z0, z1 + 1):
                for x in range(start, end + 1):
                    self.assertIn(grid[z][x], mall.SHOP_CHARS)
        specs = mall.front_specs()
        self.assertEqual(len(specs), 32)
        self.assertEqual(len(mall.front_cells(specs)), 1022)
        glass = mall.cells_with_char(grid, "W") | mall.cells_with_char(grid, "V")
        self.assertEqual(len(glass), 822)
        self.assertEqual(len(mall.cells_with_char(grid, "V")), 548)
        self.assertEqual(len(mall.cells_with_char(grid, "O")), 1644)
        for spec in specs:
            spray = 0
            for cell in spec["front"]:
                x, z = cell
                ax, az = spec["aisle"][cell]
                self.assertIn(grid[az][ax], mall.WALKABLE)
                if grid[z][x] in "WV":
                    for px, pz in spec["behind"][cell]:
                        self.assertEqual(grid[pz][px], "O")
                if grid[z][x] == "S":
                    spray += 1
            self.assertEqual(spray, 1)
        for z0, z1 in mall.CROSS_Z:
            for z in range(z0, z1 + 1):
                for x in range(1, 191):
                    if 90 <= x <= 101 and z in (z0, z1):
                        self.assertEqual(grid[z][x], "G")
                    else:
                        self.assertIn(grid[z][x], mall.WALKABLE)
        for start, end in mall.VERTICAL:
            for z in range(1, 191):
                for x in range(start, end + 1):
                    self.assertTrue(grid[z][x] in mall.WALKABLE or grid[z][x] == "B")
        for z0, z1 in mall.CROSS_Z:
            for x in range(90, 102):
                self.assertEqual(grid[z0][x], "G")
                self.assertEqual(grid[z1][x], "G")
                for z in range(z0 + 1, z1):
                    self.assertIn(grid[z][x], mall.BRIDGE_WALK_CHARS)
        for z in range(1, 191):
            if not mall.in_cross(z):
                for x in range(90, 102):
                    expected = "E" if x in mall.WATER_X else "A"
                    self.assertEqual(grid[z][x], expected)
        self.assertEqual(set(mall.BENCH_CELLS), mall.cells_with_char(grid, "B"))

    def test_validator_erkennt_geometrie_und_marker(self):
        grid = self.base_grid()
        spec = next(spec for spec in mall.front_specs()
                    if any(grid[z][x] in "WV" for x, z in spec["front"]))
        cell = next(cell for cell in spec["front"] if grid[cell[1]][cell[0]] in "WV")
        px, pz = spec["behind"][cell][0]
        grid[pz][px] = "M"
        self.assert_validation_error(grid, "Produkte fehlen")
        grid = self.base_grid()
        x, z = min(mall.cells_with_char(grid, "B"))
        grid[z][x] = "-"
        self.assert_validation_error(grid, "'B', 29, 30")
        grid = self.base_grid()
        x, z = min(mall.cells_with_char(grid, "u"))
        grid[z][x] = "A"
        self.assert_validation_error(grid, "'Bruecken', 179, 180")
        grid = self.base_grid()
        x, z = min(mall.cells_with_char(grid, "A"))
        grid[z][x] = "-"
        self.assert_validation_error(grid, "'Wasser', 2099, 2100")
        grid = self.base_grid()
        x, z = min(mall.cells_with_char(grid, "E"))
        grid[z][x] = "A"
        self.assert_validation_error(grid, "Wasserzaun")
        grid = self.base_grid()
        x, z = min(mall.cells_with_char(grid, "G"))
        grid[z][x] = "u"
        self.assert_validation_error(grid, "'Bruecken begehbar', 109, 108")
        grid = self.base_grid()
        x, z = min(mall.cells_with_char(grid, "S"))
        grid[z][x] = "M"
        self.assert_validation_error(grid, "'S', 31, 32")
        grid = self.base_grid()
        x, z = min(mall.cells_with_char(grid, "-"))
        grid[z][x] = "I"
        self.assert_validation_error(grid, "Unbekanntes Zeichen")
        grid = self.base_grid()
        grid[32][4] = "M"
        self.assert_validation_error(grid, "Cop-Zone nicht frei")
        grid = self.base_grid()
        block_z = next(z for z in range(1, 191)
                       if all(grid[z][x] == "-" for start, end in mall.VERTICAL
                              for x in range(start, end + 1)))
        for start, end in mall.VERTICAL:
            for x in range(start, end + 1):
                grid[block_z][x] = "M"
        self.assert_validation_error(grid, "Wege nicht zusammenhaengend")

    def test_produktiv_minimap_ohne_deckenlampen(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = os.path.join(tmp, "minimap.png")
            with contextlib.redirect_stdout(io.StringIO()):
                gen_minimap.render_map(
                    os.path.join(LEVELS, "level9.txt"), output)
            width, height, pixels = gen_textures.read_png(output)
        self.assertEqual((width, height), (576, 576))
        self.assertNotIn("I", gen_minimap.MALL_PALETTE)
        self.assertNotIn("J", gen_minimap.MALL_PALETTE)
        grid = self.base_grid()
        for z, row in enumerate(grid):
            for x, char in enumerate(row):
                self.assertEqual(pixels[z * 3][x * 3][:3],
                                 gen_minimap.MALL_PALETTE[char], (x, z, char))


class MallTextureTests(unittest.TestCase):
    def test_committed_texturen_sind_reproduzierbar(self):
        old_dir = gen_mall_texturen.TEX_DIR
        self.addCleanup(setattr, gen_mall_texturen, "TEX_DIR", old_dir)
        with tempfile.TemporaryDirectory() as tmp:
            for name in gen_mall_texturen.TEXTUREN:
                shutil.copy(os.path.join(old_dir, name + ".svg"), tmp)
            gen_mall_texturen.TEX_DIR = tmp
            with contextlib.redirect_stdout(io.StringIO()):
                gen_mall_texturen.main()
            for name in gen_mall_texturen.TEXTUREN:
                with open(os.path.join(old_dir, name + ".png"), "rb") as fh:
                    expected = fh.read()
                with open(os.path.join(tmp, name + ".png"), "rb") as fh:
                    self.assertEqual(fh.read(), expected, name)
            for name in gen_mall_texturen.GLASS_SOURCES:
                with open(os.path.join(old_dir, name + ".svg"), "rb") as fh:
                    expected = fh.read()
                with open(os.path.join(tmp, name + ".svg"), "rb") as fh:
                    self.assertEqual(fh.read(), expected, name)

    def test_texturen_sind_reduziert_und_glas_transparent(self):
        for name in gen_mall_texturen.TEXTUREN:
            width, height, rows = gen_textures.read_png(os.path.join(
                gen_mall_texturen.TEX_DIR, name + ".png"))
            self.assertEqual((width, height), (64, 64), name)
            colors = {pixel for row in rows for pixel in row}
            self.assertLessEqual(len(colors), 16, name)
            svg_path = os.path.join(gen_mall_texturen.TEX_DIR, name + ".svg")
            with open(svg_path, encoding="utf-8") as fh:
                svg = fh.read()
            self.assertNotIn("<path", svg, name)
            self.assertIn("Originaere KUEKeN-Textur", svg, name)
            self.assertLess(os.path.getsize(svg_path), 2000, name)
            if "glass" in name:
                alphas = {pixel[3] for row in rows for pixel in row}
                self.assertGreater(min(alphas), 0, name)
                self.assertLess(max(alphas), 255, name)

    def test_glas_ist_rahmen_und_kreuzfrei(self):
        for name, base in gen_mall_texturen.GLASS_COLORS.items():
            _width, _height, rows = gen_textures.read_png(os.path.join(
                gen_mall_texturen.TEX_DIR, name + ".png"))
            pixels = [pixel for row in rows for pixel in row]
            self.assertEqual(set(pixels), {base}, name)
            self.assertLess(base[3], 255, name)
            for index in range(64):
                self.assertEqual(rows[0][index], base, (name, "oben", index))
                self.assertEqual(rows[63][index], base, (name, "unten", index))
                self.assertEqual(rows[index][0], base, (name, "links", index))
                self.assertEqual(rows[index][63], base, (name, "rechts", index))
                self.assertEqual(
                    sum(rows[index][x] != base for x in range(64)), 0,
                    (name, "Zeile", index))
                self.assertEqual(
                    sum(rows[y][index] != base for y in range(64)), 0,
                    (name, "Spalte", index))


class MallDisplayTests(unittest.TestCase):
    def test_committed_dateien_sind_reproduzierbar(self):
        old_dir = gen_mall_auslagen.TEX_DIR
        old_lua = gen_mall_auslagen.LUA_PATH
        self.addCleanup(setattr, gen_mall_auslagen, "TEX_DIR", old_dir)
        self.addCleanup(setattr, gen_mall_auslagen, "LUA_PATH", old_lua)
        with tempfile.TemporaryDirectory() as tmp:
            for name in gen_mall_auslagen.TEXTUREN:
                shutil.copy(os.path.join(old_dir, name + ".svg"), tmp)
            gen_mall_auslagen.TEX_DIR = tmp
            gen_mall_auslagen.LUA_PATH = os.path.join(tmp, "mall_auslagen.lua")
            with contextlib.redirect_stdout(io.StringIO()):
                gen_mall_auslagen.main()
            for name in gen_mall_auslagen.TEXTUREN:
                with open(os.path.join(old_dir, name + ".png"), "rb") as fh:
                    expected = fh.read()
                with open(os.path.join(tmp, name + ".png"), "rb") as fh:
                    self.assertEqual(fh.read(), expected, name)
            with open(old_lua, "rb") as fh:
                expected = fh.read()
            with open(gen_mall_auslagen.LUA_PATH, "rb") as fh:
                self.assertEqual(fh.read(), expected)

    def test_texturen_und_daten_sind_vollstaendig(self):
        gen_mall_auslagen.validate()
        self.assertEqual(len(gen_mall_auslagen.PRODUCTS), 5)
        self.assertEqual(len(gen_mall_auslagen.POSTERS), 5)
        self.assertEqual(len(gen_mall_auslagen.TEXTUREN), 10)
        self.assertEqual([item["label"] for item in gen_mall_auslagen.POSTERS], [
            "BÄCKEREI BRÜMMER", "ZUM ZERBROCHENEN RABEN",
            "DR. DEXTERS DROGERIE", "MALVINS MEISTERLAMPEN",
            "LOTTERIE LORENZ",
        ])
        for item in gen_mall_auslagen.PRODUCTS + gen_mall_auslagen.POSTERS:
            name = item["texture"][:-4]
            width, height, rows = gen_textures.read_png(os.path.join(
                gen_mall_auslagen.TEX_DIR, name + ".png"))
            self.assertEqual((width, height), gen_mall_auslagen.SIZES[name], name)
            pixels = [pixel for row in rows for pixel in row]
            limit = 64 if item in gen_mall_auslagen.PRODUCTS else 16
            self.assertLessEqual(len(set(pixels)), limit, name)
            self.assertEqual({pixel[3] for pixel in pixels}, {255}, name)
            with open(os.path.join(gen_mall_auslagen.TEX_DIR, name + ".svg"),
                      encoding="utf-8") as fh:
                svg = fh.read()
            self.assertIn("Eigene KUEKeN-Mall-Auslage nach User-Upload", svg, name)
            self.assertNotIn("<path", svg, name)


class MallSignTests(unittest.TestCase):
    def assert_validation_error(self, signs, message):
        with self.assertRaises(AssertionError) as caught:
            gen_mall_schilder.validate(signs)
        self.assertIn(message, str(caught.exception))

    def test_positionen_und_node_zahlen(self):
        signs = gen_mall_schilder.SIGNS
        gen_mall_schilder.validate(signs)
        self.assertEqual(len(signs), 21)
        self.assertEqual(sum(sign["tiles"] for sign in signs), 492)
        self.assertEqual(sum(sign["tiles"] * len(sign["states"])
                             for sign in signs), 582)
        self.assertEqual(len(gen_mall_schilder.atlas_specs(signs)), 25)
        self.assertEqual({sign["id"] for sign in signs
                          if sign["effect"] != "static"},
                         {"L01", "L03", "L06", "R02"})
        widths = {}
        for sign in signs:
            widths[sign["width"]] = widths.get(sign["width"], 0) + 1
        self.assertEqual(widths, {10: 2, 11: 2, 12: 17})
        expected = (
            ("L01", 59, 3, 10), ("L02", 59, 17, 11),
            ("L03", 59, 38, 12), ("L04", 59, 57, 12),
            ("L05", 59, 75, 12), ("L06", 59, 98, 12),
            ("L07", 59, 117, 12), ("L08", 59, 135, 12),
            ("L09", 59, 158, 12), ("L10", 59, 176, 12),
            ("R01", 132, 3, 10), ("R02", 132, 17, 11),
            ("R03", 132, 38, 12), ("R04", 132, 57, 12),
            ("R05", 132, 75, 12), ("R06", 132, 98, 12),
            ("R07", 132, 117, 12), ("R08", 132, 135, 12),
            ("R09", 132, 158, 12), ("R10", 132, 176, 12),
            ("R11", 132, 98, 12),
        )
        self.assertEqual(tuple((sign["id"], sign["x"], sign["z0"],
                                sign["width"]) for sign in signs), expected)

    def test_committed_dateien_sind_reproduzierbar(self):
        old_dir = gen_mall_schilder.TEX_DIR
        old_lua = gen_mall_schilder.LUA_PATH
        self.addCleanup(setattr, gen_mall_schilder, "TEX_DIR", old_dir)
        self.addCleanup(setattr, gen_mall_schilder, "LUA_PATH", old_lua)
        with tempfile.TemporaryDirectory() as tmp:
            gen_mall_schilder.TEX_DIR = os.path.join(tmp, "textures")
            gen_mall_schilder.LUA_PATH = os.path.join(tmp, "mall_schilder.lua")
            with contextlib.redirect_stdout(io.StringIO()):
                gen_mall_schilder.main()
            for sign, state in gen_mall_schilder.atlas_specs(gen_mall_schilder.SIGNS):
                name = sign["texture"] + "_" + state["suffix"]
                for extension in (".png", ".svg"):
                    with open(os.path.join(old_dir, name + extension), "rb") as fh:
                        expected = fh.read()
                    with open(os.path.join(gen_mall_schilder.TEX_DIR,
                                           name + extension), "rb") as fh:
                        self.assertEqual(fh.read(), expected, name + extension)
            with open(old_lua, "rb") as fh:
                expected = fh.read()
            with open(gen_mall_schilder.LUA_PATH, "rb") as fh:
                self.assertEqual(fh.read(), expected)

    def test_atlanten_sind_reduziert_und_texte_unterstuetzt(self):
        for sign, state in gen_mall_schilder.atlas_specs(gen_mall_schilder.SIGNS):
            name = sign["texture"] + "_" + state["suffix"]
            width, height, rows = gen_textures.read_png(os.path.join(
                gen_mall_schilder.TEX_DIR, name + ".png"))
            self.assertEqual((width, height),
                             (sign["width"] * 64, 128), name)
            colors = {pixel for row in rows for pixel in row}
            self.assertLessEqual(len(colors), 16, name)
            self.assertEqual({pixel[3] for row in rows for pixel in row},
                             {255}, name)
            with open(os.path.join(gen_mall_schilder.TEX_DIR,
                                   name + ".svg"), encoding="utf-8") as fh:
                svg = fh.read()
            self.assertIn("Eigene KUEKeN-Leuchtreklame", svg, name)
            self.assertNotIn("<path", svg, name)
        for sign in gen_mall_schilder.SIGNS:
            texts = list(sign["lines"]) + list(sign["alternate"] or ())
            self.assertTrue(all(gen_mall_schilder.supported_text(text)
                                for text in texts + [sign["label"]]), sign["id"])

    def test_umlaute_werden_als_punkte_gezeichnet(self):
        self.assertEqual(gen_mall_schilder.font_text("ÄÖÜäöü"), "AOUaou")
        expected = {
            "L06": "BÄCKEREI BRÜMMER",
            "L09": "STÖPSEL & SÖHNE",
            "R02": "PFEFFERMÜHLE",
            "R04": "KRAMLADEN KRÖNECK",
            "R06": "SCHUHMANS SCHNÜRSENKEL",
            "R08": "SALON SIEBENSCHÖN",
        }
        signs = {sign["id"]: sign for sign in gen_mall_schilder.SIGNS}
        for sign_id, label in expected.items():
            self.assertEqual(signs[sign_id]["label"], label)
        sign = signs["L06"]
        plain = copy.deepcopy(sign)
        plain["lines"] = tuple(gen_mall_schilder.font_text(line)
                               for line in sign["lines"])
        state = sign["states"][0]
        with_accents = gen_mall_schilder.pixels_of(
            gen_mall_schilder.render_atlas(sign, state))
        without_accents = gen_mall_schilder.pixels_of(
            gen_mall_schilder.render_atlas(plain, state))
        self.assertTrue(with_accents != without_accents)

    def test_helligkeit_und_gelbes_zusatzschild(self):
        self.assertEqual(gen_mall_schilder.BACKGROUND, (82, 90, 130, 255))
        self.assertEqual(gen_mall_schilder.states_for("static"),
                         ({"suffix": "base", "light": 7},))
        self.assertEqual(gen_mall_schilder.states_for("pulse"),
                         ({"suffix": "base", "light": 9},
                          {"suffix": "dim", "light": 6}))
        self.assertEqual(gen_mall_schilder.states_for("text"),
                         ({"suffix": "base", "light": 7},
                          {"suffix": "alternate", "light": 7}))
        signs = {sign["id"]: sign for sign in gen_mall_schilder.SIGNS}
        self.assertEqual(signs["R06"]["label"], "SCHUHMANS SCHNÜRSENKEL")
        self.assertEqual(signs["R06"]["y0"], 6)
        extra = signs["R11"]
        self.assertEqual(extra["label"], "Schuster - Schustar")
        self.assertEqual(extra["y0"], 8)
        self.assertEqual(extra["background"], (250, 198, 55, 255))
        self.assertEqual(extra["text"], (45, 35, 20, 255))
        self.assertEqual((extra["x"], extra["z0"], extra["width"]),
                         (signs["R06"]["x"], signs["R06"]["z0"],
                          signs["R06"]["width"]))
        image = gen_mall_schilder.render_atlas(extra, extra["states"][0])
        self.assertEqual(image.getpixel((0, 0)), (250, 198, 55, 255))
        mean = ImageStat.Stat(image.convert("RGB")).mean
        self.assertGreater(mean[0], 200)
        self.assertGreater(mean[1], 150)
        self.assertLess(mean[2], 100)
        pulse = signs["L01"]
        base = ImageStat.Stat(gen_mall_schilder.render_atlas(
            pulse, pulse["states"][0]).convert("RGB")).mean
        dim = ImageStat.Stat(gen_mall_schilder.render_atlas(
            pulse, pulse["states"][1]).convert("RGB")).mean
        for bright, dark in zip(base, dim):
            self.assertGreater(dark / bright, 0.77)
            self.assertLess(dark / bright, 0.83)

    def test_validator_erkennt_schilder_fehler(self):
        signs = copy.deepcopy(gen_mall_schilder.SIGNS)
        signs[1]["id"] = signs[0]["id"]
        self.assert_validation_error(signs, "Schilder-IDs eindeutig")
        signs = copy.deepcopy(gen_mall_schilder.SIGNS)
        signs[0]["width"] = 9
        self.assert_validation_error(signs, "Schildbreite")
        signs = copy.deepcopy(gen_mall_schilder.SIGNS)
        signs[0]["z0"] = 0
        self.assert_validation_error(signs, "Schild ausserhalb Front")
        signs = copy.deepcopy(gen_mall_schilder.SIGNS)
        signs[1]["effect"] = "pulse"
        self.assert_validation_error(signs, "Vier animierte Schilder")
        signs = copy.deepcopy(gen_mall_schilder.SIGNS)
        signs[0]["lines"] = ("DIES IST EIN SEHR LANGER LADENNAME DER NICHT MEHR PASST",)
        self.assert_validation_error(signs, "Schrift zu klein")
        signs = copy.deepcopy(gen_mall_schilder.SIGNS)
        signs[2]["alternate"] = None
        self.assert_validation_error(signs, "Alternativtext")
        signs = copy.deepcopy(gen_mall_schilder.SIGNS)
        signs[0]["lines"] = ("CAFÉ",)
        self.assert_validation_error(signs, "Nur ASCII und ÄÖÜäöü")


class RegierungGeneratorTests(CachedGeneratorTestCase):
    generator = regierung

    def test_karte_ist_reproduzierbar_und_valide(self):
        grid = self.base_grid()
        regierung.validate(grid)
        with open(os.path.join(LEVELS, "level10.txt"), encoding="ascii") as fh:
            self.assertEqual(regierung.make_map(grid), fh.read())
        expected = {
            "#": 1020, ",": 26085, "-": 20246, "A": 8, "B": 184,
            "C": 30, "G": 6231, "H": 8820, "I": 64, "K": 1950,
            "N": 40, "P": 1, "S": 24, "T": 8, "W": 613, "Z": 212,
        }
        for char, count in expected.items():
            self.assertEqual(sum(row.count(char) for row in grid), count, char)
        self.assertEqual(len(regierung.regions(grid, "K")), 1)
        self.assertEqual(len(regierung.regions(grid, "H")), 6)
        self.assertEqual(len(regierung.regions(grid, "I")), 4)
        self.assertEqual(len(regierung.regions(grid, "G")), 11)
        self.assertEqual(len(regierung.regions(grid, "A")), 4)
        self.assertEqual(len(regierung.regions(grid, "T")), 8)
        self.assertEqual(len(regierung.regions(grid, "Z")), 1)

    def test_wege_cops_warnschilder_und_spruehziele(self):
        grid = self.base_grid()
        seen = regierung.reachable(grid, regierung.SPAWN, regierung.OPEN)
        self.assertEqual(len(seen), 46402)
        player_seen = regierung.reachable(grid, regierung.SPAWN, regierung.PLAYER)
        self.assertEqual(len(player_seen), 52633)
        for x in range(120, 133):
            for z in range(144, 233):
                self.assertIn(grid[z][x], regierung.OPEN, (x, z, grid[z][x]))
        self.assertEqual(regierung.cells_with_char(grid, "T"), set(regierung.TREES))
        self.assertFalse((regierung.cells_with_char(grid, "G")
                          | regierung.cells_with_char(grid, "T"))
                         & regierung.ROAD_CELLS)
        cops = regierung.cells_with_char(grid, "C")
        self.assertEqual(len(cops), 30)
        ordered = sorted(cops)
        for index, cell in enumerate(ordered):
            self.assertGreater(
                regierung.distance_squared(cell, regierung.SPAWN),
                regierung.COP_SPAWN_MIN_DISTANCE ** 2)
            for other in ordered[index + 1:]:
                self.assertGreater(
                    regierung.distance_squared(cell, other),
                    regierung.COP_PAIR_MIN_DISTANCE ** 2)
        road_cells = regierung.cells_with_char(grid, "-")
        road_cells |= regierung.cells_with_char(grid, ",")
        road_cells |= cops
        road_cells |= regierung.cells_with_char(grid, "N")
        self.assertEqual(regierung.reachable(grid, min(cops), regierung.ROAD), road_cells)
        witness = regierung.spray_capacity_witness(grid, seen)
        self.assertEqual(len(witness), 24)
        self.assertGreater(len(witness), regierung.META["symbole"])
        for region in regierung.regions(grid, "A"):
            self.assertEqual(len(region), 2)
            for x, z in region:
                self.assertEqual(z, regierung.WARNING_Z)
                self.assertEqual(grid[z - 1][x], "G")
                self.assertIn((x, z + 1), seen)

    def test_validator_erkennt_geometrie_und_kapazitaetsfehler(self):
        original = self.base_grid()
        mutations = []
        bad = copy.deepcopy(original)
        bad[20][128] = "-"
        mutations.append(("Kubus", bad))
        bad = copy.deepcopy(original)
        bad[52][80] = "-"
        mutations.append(("Saeule", bad))
        bad = copy.deepcopy(original)
        x, z = min(regierung.cells_with_char(bad, "Z"))
        bad[z][x] = ","
        mutations.append(("Brunnenzaun", bad))
        bad = copy.deepcopy(original)
        bad[regierung.WARNING_Z][60] = ","
        mutations.append(("Warnschild", bad))
        bad = copy.deepcopy(original)
        bad[144][56] = ","
        mutations.append(("Rasen", bad))
        bad = copy.deepcopy(original)
        bad[166][62] = ","
        mutations.append(("Baum", bad))
        bad = copy.deepcopy(original)
        bad[160][128] = "G"
        mutations.append(("Mittlerer Weg", bad))
        bad = copy.deepcopy(original)
        bad[105][40] = "G"
        mutations.append(("Wegedurchgang", bad))
        bad = copy.deepcopy(original)
        x, z = min(regierung.cells_with_char(bad, "S"))
        bad[z][x] = ","
        mutations.append(("Spruehziel", bad))
        bad = copy.deepcopy(original)
        x, z = min(regierung.cells_with_char(bad, "C"))
        bad[z][x] = ","
        mutations.append(("Cop", bad))
        for name, grid in mutations:
            with self.subTest(name=name):
                with self.assertRaises(AssertionError):
                    regierung.validate(grid)

    def test_produktiv_minimap_akzeptiert_level_10_und_regierung_palette(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = os.path.join(tmp, "minimap.png")
            with contextlib.redirect_stdout(io.StringIO()):
                gen_minimap.render_map(
                    os.path.join(LEVELS, "level10.txt"), output)
            width, height, pixels = gen_textures.read_png(output)
        self.assertEqual((width, height), (768, 768))
        pal = gen_minimap.REGIERUNG_PALETTE
        self.assertEqual(pixels[0][0][:3], pal["#"])
        self.assertEqual(pixels[88 * 3 + 1][128 * 3 + 1][:3], pal["W"])
        self.assertEqual(pixels[233 * 3 + 1][60 * 3 + 1][:3], pal["A"])
        self.assertEqual(pixels[244 * 3 + 1][128 * 3 + 1][:3], pal["P"])
        self.assertEqual(pixels[166 * 3 + 1][62 * 3 + 1][:3], pal["T"])
        self.assertEqual(pixels[160 * 3 + 1][128 * 3 + 1][:3], pal["-"])
        self.assertIs(gen_minimap.palette_for("regierung"), pal)


class RegierungTextureTests(unittest.TestCase):
    def test_committed_dateien_sind_reproduzierbar(self):
        old_dir = gen_regierung_texturen.TEX_DIR
        self.addCleanup(setattr, gen_regierung_texturen, "TEX_DIR", old_dir)
        with tempfile.TemporaryDirectory() as tmp:
            gen_regierung_texturen.TEX_DIR = tmp
            with contextlib.redirect_stdout(io.StringIO()):
                gen_regierung_texturen.main()
            for name in gen_regierung_texturen.TEXTUREN:
                for extension in ("png", "svg"):
                    filename = name + "." + extension
                    with open(os.path.join(old_dir, filename), "rb") as fh:
                        expected = fh.read()
                    with open(os.path.join(tmp, filename), "rb") as fh:
                        self.assertEqual(fh.read(), expected, filename)

    def test_texturen_sind_reduziert_und_warntext_exakt(self):
        self.assertEqual(gen_regierung_texturen.WARNING_TEXT,
                         "RASEN BETRETEN, STRENGSTENS VERBOTEN")
        self.assertTrue(gen_regierung_texturen.WARNING_TEXT.isascii())
        for name in gen_regierung_texturen.TEXTUREN:
            with self.subTest(name=name):
                png_path = os.path.join(gen_regierung_texturen.TEX_DIR, name + ".png")
                width, height, rows = gen_textures.read_png(png_path)
                expected = gen_regierung_texturen.texture_size(name)
                self.assertEqual((width, height), expected)
                colors = {pixel for row in rows for pixel in row}
                self.assertGreater(len(colors), 1)
                self.assertLessEqual(len(colors), 16)
                with open(os.path.join(gen_regierung_texturen.TEX_DIR,
                                       name + ".svg"), encoding="utf-8") as fh:
                    svg = fh.read()
                self.assertIn("data:image/png;base64,", svg)
                self.assertNotIn("<path", svg)
                if name.endswith("warning"):
                    self.assertIn(gen_regierung_texturen.WARNING_TEXT, svg)

    def test_warnschrift_passiert_in_jede_zeile(self):
        image = Image.new("RGBA", (128, 128))
        draw = ImageDraw.Draw(image)
        font = gen_regierung_texturen.warning_font(draw)
        for line in ("RASEN", "BETRETEN,", "STRENGSTENS", "VERBOTEN"):
            self.assertLessEqual(draw.textlength(line, font=font), 110)

    def test_glas_und_fahnen_haben_eigene_materialien(self):
        base = os.path.join(gen_regierung_texturen.TEX_DIR)
        width, height, rows = gen_textures.read_png(
            os.path.join(base, "agitator_regierung_glass.png"))
        self.assertEqual((width, height), (64, 64))
        self.assertTrue(all(pixel[3] < 255 for row in rows for pixel in row))
        images = {}
        for color in ("blue", "black"):
            width, height, rows = gen_textures.read_png(os.path.join(
                base, "agitator_regierung_flag_" + color + ".png"))
            self.assertEqual((width, height), (128, 256))
            images[color] = rows
        self.assertTrue(any(b > 140 and b > r + 60 and b > g + 30
                            for row in images["blue"] for r, g, b, _a in row))
        self.assertTrue(any(r < 60 and g < 60 and b < 60
                            for row in images["black"] for r, g, b, _a in row))
        self.assertNotEqual(images["blue"], images["black"])


class MinimapGeneratorTests(unittest.TestCase):
    def test_committed_minimaps_sind_reproduzierbar(self):
        old_mapgen = gen_minimap.MAPGEN_TEX
        old_core = gen_minimap.CORE_TEX
        self.addCleanup(setattr, gen_minimap, "MAPGEN_TEX", old_mapgen)
        self.addCleanup(setattr, gen_minimap, "CORE_TEX", old_core)
        with tempfile.TemporaryDirectory() as tmp:
            gen_minimap.MAPGEN_TEX = os.path.join(tmp, "mapgen")
            gen_minimap.CORE_TEX = os.path.join(tmp, "core")
            with contextlib.redirect_stdout(io.StringIO()):
                gen_minimap.main()
            for level in range(1, 11):
                name = f"agitator_mapgen_minimap_level{level}.png"
                with open(os.path.join(old_mapgen, name), "rb") as fh:
                    expected = fh.read()
                with open(os.path.join(gen_minimap.MAPGEN_TEX, name), "rb") as fh:
                    self.assertEqual(fh.read(), expected, name)
            for name in ("self", "police", "player", "tag"):
                filename = f"agitator_core_minimap_dot_{name}.png"
                with open(os.path.join(old_core, filename), "rb") as fh:
                    expected = fh.read()
                with open(os.path.join(gen_minimap.CORE_TEX, filename), "rb") as fh:
                    self.assertEqual(fh.read(), expected, filename)


class HudIconGeneratorTests(unittest.TestCase):
    def test_committed_hud_icons_are_reproducible(self):
        # Issue #86 / Review PR #93 P3: PNG- und SVG-Exporte muessen aus
        # den committed Quellen byte-genau reproduzierbar sein.
        old_tag = make_hud_icons.TAG_DIR
        old_core = make_hud_icons.CORE_DIR
        self.addCleanup(setattr, make_hud_icons, "TAG_DIR", old_tag)
        self.addCleanup(setattr, make_hud_icons, "CORE_DIR", old_core)
        with tempfile.TemporaryDirectory() as tmp:
            make_hud_icons.TAG_DIR = tmp
            make_hud_icons.CORE_DIR = tmp
            with contextlib.redirect_stdout(io.StringIO()):
                make_hud_icons.main()
            for name, (size, shapes, kind) in make_hud_icons.ICONS.items():
                committed = old_tag if kind == "tag" else old_core
                for ext in (".png", ".svg"):
                    with open(os.path.join(committed, name + ext),
                              "rb") as fh:
                        expected = fh.read()
                    with open(os.path.join(tmp, name + ext), "rb") as fh:
                        self.assertEqual(fh.read(), expected, name + ext)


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

    def test_write_png_respects_width_and_preserves_pixel_bytes(self):
        rows = [[
            (1, 2, 3, 4), (5, 6, 7, 8), (9, 10, 11, 12),
        ]]
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "width.png")
            with contextlib.redirect_stdout(io.StringIO()):
                gen_textures.write_png(path, 2, 1, rows)
            width, height, pixels = gen_textures.read_png(path)
        self.assertEqual((width, height), (2, 1))
        self.assertEqual(pixels, [rows[0][:2]])


class SkinGeneratorTests(unittest.TestCase):
    def test_female_legs_have_no_pants_pixels(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "female.png")
            with contextlib.redirect_stdout(io.StringIO()):
                gen_textures.character_skin(
                    path, shirt=(80, 90, 100, 255), pants=(10, 20, 30, 255),
                    hair=(50, 40, 30, 255), mood="sad", seed=301, female=True)
            width, height, pixels = gen_textures.read_png(path)

        k = gen_textures.SCALE
        self.assertEqual((width, height), (64 * k, 64 * k))
        for y in range(26 * k, 29 * k):
            for x in range(16 * k):
                r, g, b, a = pixels[y][x]
                self.assertEqual(a, 255)
                self.assertGreater(r, 150, (x, y, pixels[y][x]))
                self.assertGreater(g, 120, (x, y, pixels[y][x]))
                self.assertGreater(b, 80, (x, y, pixels[y][x]))

        clothed = [pixels[y][x] for y in range(20 * k, 26 * k)
                   for x in range(16 * k)]
        self.assertTrue(any(r < 100 and g < 100 and b < 100
                            for r, g, b, a in clothed))

    def test_female_head_sides_have_hair(self):
        # Issue #26: die Kopf-Seitenflaechen (logisch x 0..7 und 16..23,
        # Zeilen 9..15) muessen Haarfarbe tragen, nicht Kopfhaut.
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "female.png")
            with contextlib.redirect_stdout(io.StringIO()):
                gen_textures.character_skin(
                    path, shirt=(80, 90, 100, 255), pants=(10, 20, 30, 255),
                    hair=(50, 40, 30, 255), mood="happy", seed=301,
                    female=True)
            width, height, pixels = gen_textures.read_png(path)

        k = gen_textures.SCALE
        for y in range(9 * k, 16 * k):
            for x in list(range(0, 8 * k)) + list(range(16 * k, 24 * k)):
                r, g, b, a = pixels[y][x]
                self.assertEqual(a, 255, (x, y, pixels[y][x]))
                self.assertLess(r, 150, (x, y, pixels[y][x]))

    def test_female_head_side_hair_confines_pixel_changes(self):
        # Issue #26, Review P2: die neuen Kopf-Seitenzeilen duerfen die
        # gemeinsame RNG-Sequenz nicht stoeren - Pixel auserhalb der
        # Zeilen 9..12 der Side-Streifen muessen unveraendert bleiben.
        real = gen_textures.female_head_side_hair

        def generate(female_hair=True):
            if not female_hair:
                gen_textures.female_head_side_hair = lambda *a, **k: None
            with tempfile.TemporaryDirectory() as tmp:
                path = os.path.join(tmp, "female.png")
                with contextlib.redirect_stdout(io.StringIO()):
                    gen_textures.character_skin(
                        path, shirt=(80, 90, 100, 255),
                        pants=(10, 20, 30, 255), hair=(50, 40, 30, 255),
                        mood="happy", seed=301, female=True)
                return gen_textures.read_png(path)

        try:
            _, _, baseline = generate(female_hair=False)
        finally:
            gen_textures.female_head_side_hair = real
        _, _, current = generate(female_hair=True)

        k = gen_textures.SCALE
        for y in range(len(current)):
            for x in range(len(current[y])):
                if baseline[y][x] != current[y][x]:
                    self.assertTrue(
                        9 * k <= y < 13 * k
                        and (x < 8 * k or 16 * k <= x < 24 * k),
                        ("Pixel ausserhalb der Kopf-Seitenzeilen 9..12 "
                         "veraendert: %s" % ((x, y, current[y][x]),)))

    def test_police_female_fallback_reproduces_committed_skin(self):
        base = os.path.join(ROOT, "mods", "agitator_tag", "textures",
                            "police_skin.png")
        committed = os.path.join(ROOT, "mods", "agitator_tag", "textures",
                                 "police_skin_f.png")
        old_loader = gen_textures._load_png_pixels
        gen_textures._load_png_pixels = lambda _path: None
        self.addCleanup(setattr, gen_textures, "_load_png_pixels", old_loader)

        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "police_female.png")
            with contextlib.redirect_stdout(io.StringIO()):
                gen_textures.police_female_skin(base, path)
            actual = gen_textures.read_png(path)

        expected = gen_textures.read_png(committed)
        self.assertEqual(actual, expected)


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


class IndustrieTextureTests(unittest.TestCase):
    def test_committed_industrie_textures_are_reproducible(self):
        # Issue #104: die fuenf Industrie-Texturen muessen aus ihren
        # SVG-Quellen byte-genau reproduzierbar sein (SVG->PNG-Tool).
        old_dir = gen_industrie_texturen.TEX_DIR
        self.addCleanup(setattr, gen_industrie_texturen, "TEX_DIR", old_dir)
        with tempfile.TemporaryDirectory() as tmp:
            for name in gen_industrie_texturen.TEXTUREN:
                shutil.copy(os.path.join(old_dir, name + ".svg"), tmp)
            gen_industrie_texturen.TEX_DIR = tmp
            with contextlib.redirect_stdout(io.StringIO()):
                gen_industrie_texturen.main()
            for name in gen_industrie_texturen.TEXTUREN:
                with open(os.path.join(old_dir, name + ".png"), "rb") as fh:
                    expected = fh.read()
                with open(os.path.join(tmp, name + ".png"), "rb") as fh:
                    self.assertEqual(fh.read(), expected, name)


    def test_rasterizer_erkennt_alle_formen(self):
        # Review PR #105 P2 + Self-Review PR #105: der Rasterizer darf
        # keine Formen still ueberspringen (negative Koordinaten an
        # Rand-Kacheln!). Gezaehlt wird mit demselben kombinierten
        # SHAPE-Regex, den render_vector tatsaechlich verwendet; <defs>-
        # Bloecke werden wie im Renderer vor dem Zaehlen entfernt, der
        # Warnstreifen-rect zaehlt ueber WARN_RECT mit.
        for name in gen_industrie_texturen.TEXTUREN:
            with open(os.path.join(gen_industrie_texturen.TEX_DIR,
                                   name + ".svg"), encoding="utf-8") as fh:
                svg = fh.read()
            if gen_industrie_texturen.EMBEDDED.search(svg):
                continue  # Beton-Wrapper: eingebettetes PNG, keine Vektorform
            svg = re.sub(r"<defs>.*?</defs>", "", svg, flags=re.S)
            gezeichnet = {"rect": 0, "circle": 0, "ellipse": 0}
            for m in gen_industrie_texturen.SHAPE.finditer(svg):
                for kind in gezeichnet:
                    if m.group(0).startswith("<" + kind):
                        gezeichnet[kind] += 1
            rects_quelle = len(re.findall(r"<rect ", svg))
            self.assertEqual(rects_quelle,
                             gezeichnet["rect"]
                             + len(gen_industrie_texturen.WARN_RECT.findall(svg)),
                             name + " rects")
            for kind in ("circle", "ellipse"):
                self.assertEqual(len(re.findall(r"<" + kind + " ", svg)),
                                 gezeichnet[kind], name + " " + kind + "s")

    def test_gate_metal_ecke_und_unterer_abschluss(self):
        _w, _h, px = gen_textures.read_png(os.path.join(
            gen_industrie_texturen.TEX_DIR, "agitator_gate_metal.png"))
        self.assertEqual(px[0][0], (67, 72, 80, 255))
        self.assertEqual(px[1][1], (70, 74, 82, 255))
        self.assertEqual(px[3][7], (87, 92, 100, 255))
        self.assertEqual(px[54][0], (116, 131, 144, 255))
        self.assertEqual(px[54][4], (130, 141, 150, 255))
        self.assertEqual(px[16][4], (52, 56, 62, 255))
        for y in range(52, 58):
            for x in range(64):
                self.assertNotEqual(px[y][x], (216, 177, 42, 255), (x, y))

    def test_embedded_wrapper_sind_pixelidentisch_zu_den_vorlagen(self):
        sources = {
            "agitator_concrete": "beton_v2/beispiel_boden_betonplatten_v2.png",
            "agitator_gravel": "schotter_v2/beispiel_boden_schotter_v2.png",
            "agitator_gate_metal": "hallentor_v2/beispiel_hallentor_v2.png",
            "agitator_roof_shed": "sheddach_v2/beispiel_dach_sheddach_v2.png",
        }
        for name, relative in sources.items():
            with self.subTest(name=name):
                productive = Image.open(os.path.join(
                    gen_industrie_texturen.TEX_DIR, name + ".png")).convert("RGBA")
                source = Image.open(os.path.join(
                    gen_industrie_texturen.ROOT, "docs", "textur-beispiele",
                    "industriebrache", relative)).convert("RGBA")
                self.assertEqual(productive.tobytes(), source.tobytes())

    def test_sqlquellenmetadaten_in_title_und_desc(self):
        sources = {
            "agitator_concrete": (
                "beton_v2/beispiel_boden_betonplatten_v2.svg",
                ("rejon", "https://openclipart.org/detail/182001/concrete-texture",
                 "public domain"),
            ),
            "agitator_gravel": (
                "schotter_v2/beispiel_boden_schotter_v2.svg",
                ("firkin", "https://openclipart.org/detail/264715/stones",
                 "scouser", "opengameart.org"),
            ),
            "agitator_gate_metal": (
                "hallentor_v2/beispiel_hallentor_v2.svg",
                ("firkin", "https://openclipart.org/detail/265263/ribbed-concrete",
                 "scouser", "opengameart.org"),
            ),
            "agitator_roof_shed": (
                "sheddach_v2/beispiel_dach_sheddach_v2.svg",
                ("firkin", "https://openclipart.org/detail/264812/corrugated-asbestos",
                 "scouser", "opengameart.org"),
            ),
            "agitator_perimeter_brick": (
                "alte_mauer/beispiel_mauer_alte_backsteine.svg",
                ("firkin", "https://openclipart.org/detail/264781/old-brick-wall-3",
                 "cc0"),
            ),
        }
        for name, (relative, terms) in sources.items():
            paths = (
                os.path.join(gen_industrie_texturen.TEX_DIR, name + ".svg"),
                os.path.join(gen_industrie_texturen.ROOT, "docs",
                             "textur-beispiele", "industriebrache", relative),
            )
            for path in paths:
                with self.subTest(name=name, path=path):
                    with open(path, encoding="utf-8") as fh:
                        svg = fh.read()
                    title = re.search(r"<title>(.*?)</title>", svg, flags=re.S)
                    desc = re.search(r"<desc>(.*?)</desc>", svg, flags=re.S)
                    self.assertIsNotNone(title, path)
                    self.assertIsNotNone(desc, path)
                    metadata = (title.group(1) + " " + desc.group(1)).lower()
                    for term in terms:
                        self.assertIn(term.lower(), metadata, path)

    def test_render_vector_dokumentreihenfolge(self):
        # Self-Review PR #105: Formen muessen in Dokumentreihenfolge
        # gezeichnet werden, nicht in Typ-Gruppen (erst alle Rects, dann
        # alle Kreise). Im synthetischen SVG liegt ein blaues Rect NACH
        # einem gruenen Kreis ueber demselben Pixel; unter der alten
        # Typ-Gruppen-Logik waere das Pixel gruen statt blau.
        svg = ('<rect width="64" height="64" fill="#ff0000"/>'
               '<circle cx="32" cy="32" r="10" fill="#00ff00"/>'
               '<rect x="28" y="28" width="8" height="8" fill="#0000ff"/>')
        img = gen_industrie_texturen.render_vector(svg)
        self.assertEqual(img.getpixel((32, 32)), (0, 0, 255))
        self.assertEqual(img.getpixel((32, 22)), (0, 255, 0))
        self.assertEqual(img.getpixel((2, 2)), (255, 0, 0))
        # <defs>-Formen sind keine sichtbaren Elemente. Das defs-Rect
        # steht absichtlich NACH dem sichtbaren Rect: ohne das
        # Ueberspringen der <defs> wuerde es das blaue Rect ueberdecken.
        svg_defs = ('<rect width="64" height="64" fill="#0000ff"/>'
                    '<defs><rect width="64" height="64" fill="#ff0000"/>'
                    '</defs>')
        img = gen_industrie_texturen.render_vector(svg_defs)
        self.assertEqual(img.getpixel((0, 0)), (0, 0, 255))

    def test_factory_wall_randpixel_aus_quelle(self):
        _w, _h, px = gen_textures.read_png(os.path.join(
            gen_industrie_texturen.TEX_DIR, "agitator_factory_wall.png"))
        self.assertEqual(px[9][0], (145, 79, 61, 255))
        with open(os.path.join(gen_industrie_texturen.TEX_DIR,
                               "agitator_factory_wall.svg"), encoding="utf-8") as fh:
            svg = fh.read()
        self.assertIn('x="-7" y="9" width="14" height="6" fill="#914f3d"', svg)

    def test_perimeter_brick_randpixel_aus_quelle(self):
        _w, _h, px = gen_textures.read_png(os.path.join(
            gen_industrie_texturen.TEX_DIR, "agitator_perimeter_brick.png"))
        self.assertEqual(px[0][0], (138, 75, 58, 255))
        with open(os.path.join(gen_industrie_texturen.TEX_DIR,
                               "agitator_perimeter_brick.svg"), encoding="utf-8") as fh:
            svg = fh.read()
        self.assertIn('x="0" y="0" width="15" height="7" fill="#8a4b3a"', svg)


class MinimapSkinTests(unittest.TestCase):
    def _write_level(self, tmp, meta, rows, name="level.txt"):
        path = os.path.join(tmp, name)
        with open(path, "w") as fh:
            fh.write(meta)
            fh.write("\n".join(rows) + "\n")
        return path

    def test_read_skin_und_palette_for(self):
        # Issue #104: Skin-Meta lesen; None/unbekannt -> Default-Palette.
        with tempfile.TemporaryDirectory() as tmp:
            p = self._write_level(tmp, "! skin: industrie\n", ["#.#"],
                                   "mit_skin.txt")
            self.assertEqual(gen_minimap.read_skin(p), "industrie")
            p2 = self._write_level(tmp, "! zeit: 300\n", ["#.#"],
                                   "ohne_skin.txt")
            self.assertIsNone(gen_minimap.read_skin(p2))
            # Self-Review PR #105: '! skin:' NACH der ersten Kartenzeile
            # ist im Spiel (parse_level_file) eine Anomalie, kein Meta -
            # die Minimap darf es dann auch nicht lesen.
            p3 = self._write_level(tmp, "#.#\n! skin: industrie\n", [],
                                   "spaetes_skin.txt")
            self.assertIsNone(gen_minimap.read_skin(p3))
            # Leerzeilen VOR dem Meta stoeren nicht (wie im Lua-Parser).
            p4 = self._write_level(tmp, "\n! skin: industrie\n", ["#.#"],
                                   "leerzeile_davor.txt")
            self.assertEqual(gen_minimap.read_skin(p4), "industrie")
            # Re-review PR #105: Wie meta[k] = v in parse_level_file
            # ueberschreibt der letzte doppelte Header den vorherigen.
            p5 = self._write_level(
                tmp, "! skin: default\n! skin: industrie\n", ["#.#"],
                "doppeltes_skin.txt")
            self.assertEqual(gen_minimap.read_skin(p5), "industrie")
            # Auch ein leerer letzter Wert ueberschreibt in Lua und faellt
            # danach ueber resolve_skin/palette_for auf Default zurueck.
            p6 = self._write_level(tmp, "! skin: industrie\n! skin:\n",
                                   ["#.#"], "leerers_doppeltes_skin.txt")
            self.assertEqual(gen_minimap.read_skin(p6), "")
            self.assertIs(gen_minimap.palette_for(gen_minimap.read_skin(p6)),
                          gen_minimap.PALETTE)
        self.assertIs(gen_minimap.palette_for(None), gen_minimap.PALETTE)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertIs(gen_minimap.palette_for("gibtsnicht"),
                          gen_minimap.PALETTE)
        self.assertIs(gen_minimap.palette_for("industrie"),
                      gen_minimap.INDUSTRIE_PALETTE)
        self.assertIs(gen_minimap.palette_for("altstadt"), gen_minimap.PALETTE)

    def test_render_map_nutzt_skin_farben(self):
        # Issue #104: '.' wird mit Skin "industrie" beton-grau, ohne
        # Skin buergersteig-grau gefaerbt; '-' bleibt in beiden Asphalt.
        rows = ["..hk", ".-..", ".P.."]
        with tempfile.TemporaryDirectory() as tmp:
            with_skin = self._write_level(tmp, "! skin: industrie\n", rows,
                                          "mit_skin.txt")
            ohne_skin = self._write_level(tmp, "", rows, "ohne_skin.txt")
            out_a = os.path.join(tmp, "a.png")
            out_b = os.path.join(tmp, "b.png")
            with contextlib.redirect_stdout(io.StringIO()):
                gen_minimap.render_map(with_skin, out_a)
                gen_minimap.render_map(ohne_skin, out_b)
            _wa, _ha, pa = gen_textures.read_png(out_a)
            _wb, _hb, pb = gen_textures.read_png(out_b)
        # PPN=3: Zelle (0,0) -> Pixel (0..2, 0..2), Zelle (1,1) -> (3..5)
        self.assertEqual(pa[0][0][:3], gen_minimap.INDUSTRIE_PALETTE["."])
        self.assertEqual(pb[0][0][:3], gen_minimap.PALETTE["."])
        self.assertEqual(pa[3][3][:3], gen_minimap.INDUSTRIE_PALETTE["-"])
        self.assertEqual(pb[3][3][:3], gen_minimap.PALETTE["-"])
        self.assertEqual(pa[3][3][:3], pb[3][3][:3])
        # P (1,2) -> Pixel (3..5, 6..8): funktionaler Spawn-Marker, muss
        # in BEIDEN Skins blau bleiben (Review PR #105 P3).
        self.assertEqual(pa[6][3][:3], gen_minimap.PALETTE["P"])
        self.assertEqual(pb[6][3][:3], gen_minimap.PALETTE["P"])
        self.assertEqual(pa[6][3][:3], (90, 150, 235))
        self.assertEqual(pa[0][6][:3], gen_minimap.INDUSTRIE_PALETTE["h"])
        self.assertEqual(pb[0][6][:3], gen_minimap.PALETTE["h"])
        self.assertEqual(pa[0][9][:3], gen_minimap.INDUSTRIE_PALETTE["k"])
        self.assertEqual(pb[0][9][:3], gen_minimap.PALETTE["k"])

    def test_render_map_factory_und_runder_schornstein(self):
        rows = [list("...........") for _ in range(11)]
        rows[2][2] = "F"
        rows[5][5] = "R"
        rows = ["".join(row) for row in rows]
        with tempfile.TemporaryDirectory() as tmp:
            source = self._write_level(tmp, "! skin: industrie\n", rows)
            output = os.path.join(tmp, "map.png")
            gen_minimap.render_map(source, output)
            _w, _h, pixels = gen_textures.read_png(output)
        pal = gen_minimap.INDUSTRIE_PALETTE
        self.assertEqual(pixels[6][6][:3], pal["F"])
        self.assertEqual(pixels[15][15][:3], pal["R"])
        self.assertEqual(pixels[15][27][:3], pal["R_rim"])
        self.assertEqual(pixels[15][30][:3], pal["."])
        self.assertEqual(pixels[24][24][:3], pal["."])
