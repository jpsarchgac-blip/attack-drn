import unittest

from tello_edu.battle.flight_guard import (
    GuardLimits,
    GuardObservation,
    decide_flight,
    takeoff_height_accepted,
)


def obs(**kw) -> GuardObservation:
    base = dict(
        time_s=1.0,
        height_m=0.8,
        yaw_deg=0.0,
        pitch_deg=0.0,
        roll_deg=0.0,
        position_fresh=True,
        height_fresh=True,
        battery_percent=90.0,
        armed=True,
        airborne=True,
    )
    base.update(kw)
    return GuardObservation(**base)


class FlightGuardTests(unittest.TestCase):
    def test_fly_when_healthy(self):
        d = decide_flight(obs())
        self.assertEqual(d.kind, "fly")

    def test_land_low_battery(self):
        d = decide_flight(obs(battery_percent=10.0))
        self.assertEqual(d.kind, "land")

    def test_land_stale_height(self):
        d = decide_flight(obs(height_fresh=False))
        self.assertEqual(d.kind, "land")

    def test_land_invalid_height_none(self):
        d = decide_flight(obs(height_m=None))
        self.assertEqual(d.kind, "land")

    def test_land_height_too_low(self):
        d = decide_flight(obs(height_m=0.1))
        self.assertEqual(d.kind, "land")

    def test_land_height_too_high(self):
        d = decide_flight(obs(height_m=2.0))
        self.assertEqual(d.kind, "land")

    def test_hover_large_pitch(self):
        d = decide_flight(obs(pitch_deg=30.0))
        self.assertEqual(d.kind, "hover")
        self.assertTrue(d.block_translation)

    def test_yaw_hold_large_yaw(self):
        d = decide_flight(obs(yaw_deg=90.0))
        self.assertEqual(d.kind, "yaw_hold")

    def test_hover_when_not_armed(self):
        d = decide_flight(obs(armed=False, airborne=False))
        self.assertEqual(d.kind, "hover")

    def test_takeoff_height_ok(self):
        ok, msg = takeoff_height_accepted(80, 80, 15)
        self.assertTrue(ok)
        self.assertIn("OK", msg)

    def test_takeoff_height_low(self):
        ok, _ = takeoff_height_accepted(50, 80, 15)
        self.assertFalse(ok)

    def test_takeoff_height_high(self):
        ok, _ = takeoff_height_accepted(110, 80, 15)
        self.assertFalse(ok)

    def test_custom_limits(self):
        lim = GuardLimits(height_min_m=0.5, height_max_m=1.0)
        d = decide_flight(obs(height_m=0.8), lim)
        self.assertEqual(d.kind, "fly")


if __name__ == "__main__":
    unittest.main()
