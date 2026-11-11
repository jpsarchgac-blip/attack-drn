import unittest
from pathlib import Path

from tello_edu.battle.settings import load_settings


class SettingsTests(unittest.TestCase):
    def test_load_default_config(self):
        root = Path(__file__).resolve().parents[1]
        s = load_settings(root / "config" / "battle_settings.yaml")
        self.assertEqual(s.competition.max_speed, 100)

    def test_motion_budget_nested(self):
        root = Path(__file__).resolve().parents[1]
        s = load_settings(root / "config" / "battle_settings.yaml")
        self.assertIn("command_accel_max_mps2", s.competition.motion_budget)


if __name__ == "__main__":
    unittest.main()
