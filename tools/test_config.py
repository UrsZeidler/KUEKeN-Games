import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PREFIX = "tag_agitator."
ZERO_KEYS = {
    "tag_agitator.spray_duration",
    "tag_agitator.spray_shake_duration",
    "tag_agitator.spray_cooldown",
    "tag_agitator.police_sound_gain",
    "tag_agitator.police_hearing_radius",
    "tag_agitator.police_reinforce_radius",
    "tag_agitator.police_reinforce_spread",
    "tag_agitator.police_call_cooldown",
}


class ConfigAccessTests(unittest.TestCase):
    def read(self, relative_path):
        with open(os.path.join(ROOT, relative_path), encoding="utf-8") as handle:
            return handle.read()

    def lua_sources(self):
        mods = os.path.join(ROOT, "mods")
        for directory, _, filenames in os.walk(mods):
            for filename in filenames:
                if not filename.endswith(".lua"):
                    continue
                path = os.path.join(directory, filename)
                relative = os.path.relpath(path, ROOT)
                if relative == "mods/tag_agitator/src/config.lua":
                    continue
                yield relative, self.read(relative)

    def test_reads_use_central_config_get(self):
        direct = re.compile(r"TagAgitator\.config\.([A-Za-z_]+)")
        failures = []
        for relative, source in self.lua_sources():
            for line_number, line in enumerate(source.splitlines(), 1):
                code = line.split("--", 1)[0]
                if re.search(r"TagAgitator\.config\s*\[", code):
                    failures.append(f"{relative}:{line_number}: bracket access")
                for match in direct.finditer(code):
                    field = match.group(1)
                    if field in {"get", "reload"}:
                        continue
                    remainder = code[match.end():]
                    if re.match(r"\s*=\s*", remainder) and not re.match(
                            r"\s*==", remainder):
                        continue
                    failures.append(f"{relative}:{line_number}: {field}")
        self.assertEqual(failures, [])

    def test_zero_minimum_settings_document_zero_semantics(self):
        comments = []
        zero_keys = set()
        for line in self.read("mods/tag_agitator/settingtypes.txt").splitlines():
            if line.startswith("#"):
                comments.append(line)
                continue
            parts = line.split()
            if not parts or not parts[0].startswith(PREFIX):
                comments = []
                continue
            kind = next(
                (part for part in parts[1:]
                 if part in {"int", "float", "bool", "string"}),
                None,
            )
            if kind in {"int", "float"}:
                index = parts.index(kind)
                if float(parts[index + 2]) == 0:
                    key = parts[0]
                    zero_keys.add(key)
                    self.assertIn("0 =", "\n".join(comments), key)
                    row = next(
                        row for row in self.read(
                            "mods/tag_agitator/README.md").splitlines()
                        if row.startswith(f"| `{key}` |")
                    )
                    self.assertIn("0 =", row, key)
            comments = []
        self.assertEqual(zero_keys, ZERO_KEYS)

    def test_zero_opt_ins_match_settingtypes(self):
        call_pattern = re.compile(
            r"(?:\bTagAgitator\.config\.get|\bcfg)"
            r"\(\s*\"([^\"]+)\"([^)]*)\)",
            re.DOTALL,
        )
        opt_ins = set()
        for _, source in self.lua_sources():
            for match in call_pattern.finditer(source):
                key, remainder = match.groups()
                if re.search(r"allow_zero\s*=\s*true", remainder):
                    opt_ins.add(PREFIX + key)
        self.assertEqual(opt_ins, ZERO_KEYS)


if __name__ == "__main__":
    unittest.main()
