"""Statische Regressionsschutz-Tests gegen Drift zwischen Code und Doku."""

import os
import re
import sys
import unittest

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)
LEVELS = os.path.join(ROOT, "mods", "agitator_mapgen", "levels")
sys.path.insert(0, TOOLS)

import gen_minimap


SPEC_PATTERNS = {
    "STUCK_SKIP_TIME": (
        r"gibt er zusaetzlich auf, wenn er ([0-9]+,[0-9]+) s feststeckt",
        r"Festhaengen: nach ([0-9]+,[0-9]+) s Stuck-Timer",
    ),
    "SUSPICION_TIME": (
        r"\*\*([0-9]+,[0-9]+) s\*\* \(`SUSPICION_TIME`\)",
        r"\| `SUSPICION_TIME` \| ([0-9]+,[0-9]+) s \|",
    ),
    "CHASE_GIVE_UP_DIST": (
        r"Bei Distanz > \*\*([0-9]+)\*\*\s*\(`CHASE_GIVE_UP_DIST`\)",
        r"\| `CHASE_GIVE_UP_DIST` \| ([0-9]+) \|",
    ),
    "ALARM_GRACE": (
        r"\+([0-9]+) s `ALARM_GRACE`",
    ),
    "PERCEPTION_INTERVAL": (
        r"alle \*\*([0-9]+,[0-9]+) s\*\*\s*\(`PERCEPTION_INTERVAL`\)",
        r"PERCEPTION_INTERVAL = ([0-9]+,[0-9]+) s",
    ),
    "PAINTER_CHECK_INTERVAL": (
        r"alle ([0-9]+,[0-9]+) s\s*\(`PAINTER_CHECK_INTERVAL`\)",
    ),
    "SEARCH_STAND_DIST": (
        r"bis auf ([0-9]+) Nodes erreicht\s*\(`SEARCH_STAND_DIST`\)",
    ),
    "SEARCH_WANDER_RADIUS": (
        r"`SEARCH_WANDER_RADIUS`\s*\(([0-9]+) Nodes\)",
    ),
    "SEARCH_REPICK_TIME": (
        r"alle `SEARCH_REPICK_TIME` \(([0-9]+) s\)",
    ),
}


class DocumentationDriftTests(unittest.TestCase):
    def read(self, path):
        with open(os.path.join(ROOT, path), encoding="utf-8") as handle:
            return handle.read()

    def normalize_default(self, kind, value):
        value = value.strip()
        if kind == "string":
            if value.startswith('"') and value.endswith('"'):
                return value[1:-1]
            return value
        if kind == "bool":
            return value == "true"
        return float(value)

    def test_level_count_matches_files_readme_and_game(self):
        level_numbers = []
        for filename in os.listdir(LEVELS):
            match = re.fullmatch(r"level(\d+)\.txt", filename)
            if match:
                level_numbers.append(int(match.group(1)))
        level_numbers.sort()
        self.assertEqual(
            level_numbers, list(range(1, len(level_numbers) + 1))
        )
        readme = self.read("README.md")
        self.assertIn("| Level | Zeitlimit |", readme)
        table = readme.split("| Level | Zeitlimit |", 1)[1].split("\n\n", 1)[0]
        readme_numbers = [
            int(value) for value in re.findall(r"^\| (\d+)", table, re.MULTILINE)
        ]
        self.assertEqual(readme_numbers, level_numbers)
        description = self.read("game.conf")
        self.assertIn("Multiple levels, bystanders, hiding spots.", description)
        self.assertNotRegex(description, r"\b(?:\d+|Drei|Neun|Zehn) [Ll]evel\b")

    def test_setting_defaults_match_config_settingtypes_and_readme(self):
        config = self.read("mods/agitator_tag/src/config.lua")
        call_pattern = re.compile(
            r'get_(int|float|bool|string)\(\s*"([^"]+)"\s*,\s*'
            r'("(?:[^"\\]|\\.)*"|true|false|-?\d+(?:\.\d+)?)\s*\)',
            re.DOTALL,
        )
        calls = {}
        for kind, key, default in call_pattern.findall(config):
            self.assertNotIn(key, calls)
            calls[key] = (kind, self.normalize_default(kind, default))
        assignments = re.findall(r"^\s*c\.\w+\s*=", config, re.MULTILINE)
        self.assertEqual(len(calls), len(assignments))
        self.assertGreater(len(calls), 0)

        settingtypes = {}
        for line in self.read("mods/agitator_tag/settingtypes.txt").splitlines():
            parts = line.split()
            if not parts or not parts[0].startswith("agitator_tag."):
                continue
            kind = next(
                part for part in parts[1:]
                if part in {"int", "float", "bool", "string"}
            )
            default = parts[parts.index(kind) + 1]
            settingtypes[parts[0]] = (
                kind, self.normalize_default(kind, default)
            )

        readme = {}
        table_pattern = re.compile(
            r"^\| `([^`]+)` \| (int|float|bool|string) \| ([^|]+?) \|"
        )
        for line in self.read("mods/agitator_tag/README.md").splitlines():
            match = table_pattern.match(line)
            if match:
                key, kind, default = match.groups()
                readme[key] = (kind, self.normalize_default(kind, default))

        self.assertEqual(set(calls), set(settingtypes))
        self.assertEqual(set(calls), set(readme))
        for key, expected in calls.items():
            with self.subTest(setting=key):
                self.assertEqual(settingtypes[key], expected)
                self.assertEqual(readme[key], expected)

    def test_spec_constants_match_code(self):
        spec = self.read("docs/TECHNISCHES_SPEC.md")
        code = self.read("mods/agitator_tag/src/police.lua")
        code += self.read("mods/agitator_tag/src/police_perception.lua")
        for name, patterns in SPEC_PATTERNS.items():
            with self.subTest(constant=name):
                match = re.search(
                    rf"^local {name} = ([0-9.]+)$", code, re.MULTILINE
                )
                self.assertIsNotNone(match, f"Code-Konstante fehlt: {name}")
                actual = float(match.group(1))
                for pattern in patterns:
                    values = re.findall(pattern, spec)
                    self.assertTrue(values, f"Spec-Wert fehlt: {name}: {pattern}")
                    for value in values:
                        documented = float(value.replace(",", "."))
                        self.assertEqual(
                            documented, actual,
                            f"{name}: Spec {value} != Code {actual}",
                        )

    def test_mapgen_legend_covers_all_meta_keys(self):
        code = self.read("mods/agitator_mapgen/init.lua")
        legend = code.split("agitator_mapgen = {}", 1)[0]
        load_levels = code.split("local function load_levels()", 1)[1].split(
            "agitator_mapgen.LEVELS = load_levels()", 1
        )[0]
        read_keys = set(re.findall(r'num\("([a-z_]+)"', load_levels))
        read_keys.update(re.findall(r'parsed\.meta\["([a-z_]+)"\]', load_levels))
        legend_keys = set(re.findall(r"--\s*!\s*([a-z_]+)\s*:", legend))
        expected_keys = {
            "zeit", "symbole", "cops", "passanten", "abstand",
            "spieler_min", "spieler_max", "seed", "tageszeit",
            "polizei_tempo", "skin", "house_floors", "house_doors",
        }
        self.assertTrue(expected_keys <= read_keys)
        self.assertEqual(read_keys - legend_keys, set())
        self.assertRegex(
            legend,
            r"--\s*! tageszeit: 0\.5\s+Tageszeit in Engine-Skala "
            r"0\.\.1 \(0\.5 = Mittag;",
        )
        self.assertIn("0/1 = Mitternacht, Default 0.5", legend)
        self.assertIn('num("tageszeit", 0.5)', load_levels)

    def test_skin_keys_and_ground_chars_match_minimap_palettes(self):
        code = self.read("mods/agitator_mapgen/init.lua")
        block = code.split("local SKINS = {", 1)[1].split(
            "\n}\n\n-- Name", 1
        )[0]
        starts = list(re.finditer(r"^\t([a-z]+) = \{\s*$", block, re.MULTILINE))
        lua_skins = {}
        for index, match in enumerate(starts):
            end = starts[index + 1].start() if index + 1 < len(starts) else len(block)
            content = block[match.end():end]
            ground = re.search(r"\t\tground = \{\n(.*?)\n\t\t\},", content, re.DOTALL)
            self.assertIsNotNone(ground, match.group(1))
            lua_skins[match.group(1)] = set(
                re.findall(r'\["([^"]+)"\]', ground.group(1))
            )
        self.assertEqual(set(lua_skins), set(gen_minimap.SKIN_PALETTES))
        for name, characters in lua_skins.items():
            with self.subTest(skin=name):
                self.assertTrue(characters)
                missing = characters - set(gen_minimap.SKIN_PALETTES[name])
                self.assertEqual(missing, set())


if __name__ == "__main__":
    unittest.main()
