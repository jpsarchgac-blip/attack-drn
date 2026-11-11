import unittest

import numpy as np

from tello_edu.battle.calibration import calibrate_hsv_from_frames, calibration_to_yaml_dict
from tello_edu.battle.flight_mixer import FlightMixer
from tello_edu.battle.height_stabilizer import HeightStabilizer
from tello_edu.battle.motion_budget import RcVector
from tello_edu.battle.profiles import profile_from_settings
from tello_edu.battle.settings import load_settings
from pathlib import Path


class CalibrationMixerTests(unittest.TestCase):
    def test_calibrate_empty(self):
        r = calibrate_hsv_from_frames([])
        self.assertEqual(r.sample_count, 0)

    def test_calibrate_samples_center_roi(self):
        frame = np.zeros((100, 100, 3), dtype=np.uint8)
        frame[25:75, 25:75] = (0, 220, 0)
        r = calibrate_hsv_from_frames([frame])
        self.assertEqual(r.sample_count, 1)
        self.assertTrue(40 <= r.lower[0] <= 75)

    def test_calibrate_to_yaml(self):
        from tello_edu.battle.calibration import CalibrationResult

        d = calibration_to_yaml_dict(CalibrationResult((0, 1, 2), (3, 4, 5), 1))
        self.assertIn("opponent_color_hsv", d)

    def test_height_stabilizer(self):
        hs = HeightStabilizer(target_cm=80, kp=1.0)
        self.assertGreater(hs.correction(60), 0)

    def test_mixer_clamps(self):
        m = FlightMixer(max_speed=100, height_stabilizer=HeightStabilizer(max_vertical=30))
        out = m.mix(RcVector(200, 0, 0, 0), 80)
        self.assertLessEqual(abs(out.left_right), 100)

    def test_profile_from_settings(self):
        root = Path(__file__).resolve().parents[1]
        p = profile_from_settings(load_settings(root / "config" / "battle_settings.yaml"))
        self.assertEqual(p.max_speed, 100)


if __name__ == "__main__":
    unittest.main()
