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

    def test_direct_vertical_does_not_pull_back_to_80cm_when_chasing_high_target(self):
        hs = HeightStabilizer(target_cm=80, kp=0.8, max_vertical=60)
        m = FlightMixer(max_speed=100, height_stabilizer=hs)
        # すでに 115cm にいて、さらに画面上方 (up_down=+45) の相手を追うとき、80cm に引き戻されず上昇できる
        out = m.mix(RcVector(0, 100, 45, 0), 115, direct_vertical=True)
        self.assertEqual(out.up_down, 45)
        self.assertEqual(hs.target_cm, 115.0)
        # 天井安全高度 (135cm) に達したらそれ以上の上昇は止める
        capped = m.mix(RcVector(0, 100, 45, 0), 136, direct_vertical=True)
        self.assertEqual(capped.up_down, 0)

    def test_height_scan_sweeps_up_and_down_while_searching(self):
        hs = HeightStabilizer(scan_amplitude_cm=35.0, scan_period_s=4.0)
        high = hs.scan_target_cm(1.0, center_cm=85.0)
        low = hs.scan_target_cm(3.0, center_cm=85.0)
        self.assertGreater(high, 105.0)
        self.assertLess(low, 65.0)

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
