import unittest

from tello_edu.battle.tello_codec import reading_from_drone_state, reading_from_tello_parts


class TelloCodecTests(unittest.TestCase):
    def test_freshness_on_new_time(self):
        r1 = reading_from_tello_parts(1.0, None, 0.5, 0.5, 80, 0, 100, True)
        self.assertTrue(r1.height_fresh)
        r2 = reading_from_tello_parts(1.0, 1.0, 0.5, 0.5, 80, 0, 100, True)
        self.assertFalse(r2.height_fresh)

    def test_position_fresh_with_vision(self):
        r = reading_from_tello_parts(2.0, 1.0, 1.0, 1.0, 80, 0, 100, True)
        self.assertTrue(r.position_fresh)
        self.assertAlmostEqual(r.x_m, 1.0)

    def test_drone_state_dict(self):
        r = reading_from_drone_state({"h": 80, "yaw": 15, "tof": 100}, airborne=True, time_s=1.0)
        self.assertAlmostEqual(r.height_m or 0, 0.8)
        self.assertEqual(r.yaw_deg, 15.0)

    def test_invalid_height_not_fresh_height(self):
        r = reading_from_tello_parts(1.0, None, None, None, -1, 0, None, True)
        self.assertFalse(r.height_fresh)

    def test_zero_baro_height_falls_back_to_tof(self):
        r = reading_from_drone_state({"h": 0, "yaw": 0, "tof": 85}, airborne=True, time_s=1.0)
        self.assertTrue(r.height_fresh)
        self.assertAlmostEqual(r.height_m or 0, 0.85)


if __name__ == "__main__":
    unittest.main()
