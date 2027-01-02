import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class CopSoundTests(unittest.TestCase):
    def read(self, relative_path):
        with open(os.path.join(ROOT, relative_path), encoding="utf-8") as handle:
            return handle.read()

    def test_player_cop_uses_shared_sound_machinery(self):
        cop_ai = self.read("mods/agitator_tag/src/cop_ai.lua")
        police = self.read("mods/agitator_tag/src/police.lua")
        self.assertNotIn("local function cop_sound", cop_ai)
        self.assertNotIn("COP_SOUND_DIR", cop_ai)
        self.assertNotIn("minetest.sound_play", cop_ai)
        self.assertIn("TagAgitator.police.play_state_sound = play_state_sound", police)
        self.assertEqual(cop_ai.count("TagAgitator.police.play_state_sound("), 4)
        self.assertEqual(cop_ai.count('play_state_sound("police_chase_sound"'), 2)
        self.assertIn('play_state_sound("police_suspicion_sound"', cop_ai)
        self.assertIn('play_state_sound("police_call_sound"', cop_ai)
        self.assertIn('agitator.player_gender(player) == "f"', cop_ai)

    def test_player_cop_defaults_preserve_previous_sounds(self):
        cop_ai = self.read("mods/agitator_tag/src/cop_ai.lua")
        calls = re.findall(
            r'TagAgitator\.police\.play_state_sound\("([^"]+)",\s*"([^"]*)"',
            cop_ai,
        )
        self.assertEqual(calls, [
            ("police_suspicion_sound", "was_ist_da"),
            ("police_chase_sound", "halt_stehen_bleiben"),
            ("police_chase_sound", "wir_kriegen_dich"),
            ("police_call_sound", "ich_rufe_meine_kollegen"),
        ])


if __name__ == "__main__":
    unittest.main()
