"""Lädt Stub, produktive Mods und Behavior-Domänen in ihrer Originalreihenfolge."""

import os
import re

from .manifest import ENVIRONMENTS, STEPS
from .mod_files import MODS


class BehaviorLoader:
    def __init__(self, lua, game_root, coverage=False):
        self.lua = lua
        self.game_root = game_root
        self.coverage = coverage
        self.root = os.path.join(game_root, "tools", "ltest")
        load_loader = lua.eval(
            "(function(path) return assert(loadfile(path))() end)"
        )
        self.loader = load_loader(os.path.join(self.root, "loader.lua"))
        self.environments = {}

    def load_file(self, relative_path, env=None):
        path = os.path.join(self.game_root, relative_path)
        return self.loader.load_file(path, env or self.lua.globals())

    def load_ltest_file(self, relative_path, env=None):
        return self.load_file(os.path.join("tools", "ltest", relative_path), env)

    def environment(self, name):
        if name in self.environments:
            return self.environments[name]
        spec = ENVIRONMENTS[name]
        parent_name = spec["parent"]
        parent = (self.lua.globals() if parent_name is None
                  else self.environment(parent_name))
        names = self.lua.table(*spec["locals"])
        env = self.loader.new_env(names, parent)
        self.environments[name] = env
        return env

    def load_mods(self):
        for mod, files in MODS:
            self.lua.globals()["current_modname"] = mod
            for relative_path in files:
                path = os.path.join(self.game_root, relative_path)
                with open(path, encoding="utf-8") as handle:
                    code = handle.read()
                self.loader.load_code(code, "@" + relative_path,
                                      self.lua.globals())
            print(f"LOAD {mod}: OK")

    def set_captured_texture_metadata(self):
        captured_path = os.path.join(
            self.game_root, "mods", "tag_agitator", "src", "captured.lua"
        )
        with open(captured_path, encoding="utf-8") as handle:
            captured_src = handle.read()
        names = sorted(set(re.findall(r'"([A-Za-z0-9_]+\.png)"', captured_src)))
        texture_dirs = [
            os.path.join(self.game_root, "mods", "agitator_npcs", "textures"),
            os.path.join(self.game_root, "mods", "agitator_core", "textures"),
            os.path.join(self.game_root, "mods", "tag_agitator", "textures"),
        ]
        missing = [
            name for name in names
            if not any(os.path.exists(os.path.join(directory, name))
                       for directory in texture_dirs)
        ]
        self.lua.globals()["captured_tex_missing"] = self.lua.table(*missing)
        self.lua.globals()["captured_tex_count"] = len(names)

    def read_golden(self, filename):
        with open(os.path.join(self.root, filename), encoding="utf-8") as handle:
            return handle.read().splitlines()

    def verify_sequence(self, label, golden_file, actual):
        expected = self.read_golden(golden_file)
        if actual == expected:
            print(f"{label} OK: {len(actual)}")
            return
        for index, (expected_item, actual_item) in enumerate(
                zip(expected, actual), 1):
            if expected_item != actual_item:
                raise RuntimeError(
                    f"{label} abweichend bei Eintrag {index}: "
                    f"erwartet {expected_item!r}, erhalten {actual_item!r}"
                )
        raise RuntimeError(
            f"{label}: erwartet {len(expected)} Einträge, "
            f"erhalten {len(actual)}"
        )

    def verify_check_sequence(self):
        results = self.lua.globals()["results"]
        checks = [results[index].name for index in range(1, len(results) + 1)]
        self.verify_sequence("CHECK-SEQUENCE", "expected_checks.txt", checks)

    def run(self):
        if self.coverage:
            self.lua.globals()["__cov_mask"] = os.environ.get(
                "KUEKEN_COVERAGE_MASK", "cl"
            )
            self.load_ltest_file("coverage_hook.lua")
        self.load_ltest_file("stub.lua")
        self.load_mods()
        self.load_ltest_file("helpers.lua")
        self.set_captured_texture_metadata()
        for environment_name, relative_path in STEPS:
            self.load_ltest_file(relative_path, self.environment(environment_name))
        self.verify_check_sequence()
        if self.coverage:
            self.lua.globals()["cov_out_path"] = os.environ.get(
                "KUEKEN_COVERAGE_OUT", "coverage_calls.txt"
            )
            self.lua.globals()["cov_lines_out_path"] = os.environ.get(
                "KUEKEN_COVERAGE_LINES_OUT", "coverage_lines.txt"
            )
            self.lua.globals()["cov_active_out_path"] = os.environ.get(
                "KUEKEN_COVERAGE_ACTIVE_OUT", "coverage_active.txt"
            )
            self.load_ltest_file("coverage_dump.lua")


def run(lua, game_root, coverage=False):
    BehaviorLoader(lua, game_root, coverage).run()
