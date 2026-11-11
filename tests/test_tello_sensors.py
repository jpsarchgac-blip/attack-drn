import unittest

from tello_edu.battle.tello_sensors import (
    Reading,
    attitude_translation_blocked,
    height_m_from_tello_cm,
    position_cm_ok,
    quantize_cm,
    tof_m_from_tello_cm,
    yaw_delta_deg,
)


class TelloSensorsTests(unittest.TestCase):
    def test_quantize_cm(self):
        self.assertEqual(quantize_cm(1.234), 123)

    def test_position_ok(self):
        self.assertTrue(position_cm_ok(100, 200))
        self.assertFalse(position_cm_ok(2000, 0))

    def test_height_ground_zero(self):
        self.assertEqual(height_m_from_tello_cm(0, False), 0.0)
        self.assertIsNone(height_m_from_tello_cm(0, True))

    def test_height_valid(self):
        self.assertAlmostEqual(height_m_from_tello_cm(80, True), 0.8)

    def test_height_error(self):
        self.assertIsNone(height_m_from_tello_cm(-1, True))

    def test_height_too_low(self):
        self.assertIsNone(height_m_from_tello_cm(5, True))

    def test_tof_valid(self):
        self.assertAlmostEqual(tof_m_from_tello_cm(100, ), 1.0)

    def test_tof_invalid(self):
        self.assertIsNone(tof_m_from_tello_cm(10))
        self.assertIsNone(tof_m_from_tello_cm(-1))

    def test_yaw_delta(self):
        self.assertAlmostEqual(yaw_delta_deg(10, 350), 20.0)
        self.assertAlmostEqual(yaw_delta_deg(350, 10), -20.0)

    def test_attitude_block(self):
        self.assertTrue(attitude_translation_blocked(30, 0, 25))
        self.assertFalse(attitude_translation_blocked(10, 10, 25))

    def test_reading_frozen(self):
        r = Reading(0.0, None, None, 0.8, 0.0, 1.0, False, True)
        self.assertIsNone(r.x_m)


if __name__ == "__main__":
    unittest.main()
