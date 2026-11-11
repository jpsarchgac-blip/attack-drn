import unittest

from tello_edu.battle.motion_budget import (
    RcVector,
    accel_of_stop,
    apply_motion_budget,
    clamp_rc_step,
    max_rc_delta_from_segment,
    speed_fits,
)


class MotionBudgetTests(unittest.TestCase):
    def test_accel_of_stop(self):
        self.assertAlmostEqual(accel_of_stop(1.0, 0.5), 2.0)

    def test_speed_fits(self):
        self.assertTrue(speed_fits(1.0, 1.0, 2.0))
        self.assertFalse(speed_fits(0.1, 1.0, 2.0))

    def test_max_delta_short_segment(self):
        md = max_rc_delta_from_segment(100, 0.05, max_speed=100, command_accel_max_mps2=2.0)
        self.assertLess(md, 100)
        self.assertGreaterEqual(md, 1)

    def test_clamp_rc_step(self):
        prev = RcVector(0, 0, 0, 0)
        tgt = RcVector(50, 0, 0, 0)
        out = clamp_rc_step(prev, tgt, 10)
        self.assertEqual(out.left_right, 10)

    def test_apply_motion_budget_limits_jump(self):
        prev = RcVector(0, 0, 0, 0)
        tgt = RcVector(100, 100, 0, 0)
        out = apply_motion_budget(
            prev,
            tgt,
            segment_length_m=0.05,
            max_speed=100,
            command_accel_max_mps2=2.0,
        )
        self.assertLess(abs(out.left_right), 100)
        self.assertLess(abs(out.forward_backward), 100)

    def test_apply_no_change_small_target(self):
        prev = RcVector(10, -5, 0, 3)
        tgt = RcVector(12, -4, 0, 4)
        out = apply_motion_budget(
            prev,
            tgt,
            segment_length_m=1.0,
            max_speed=100,
            command_accel_max_mps2=2.0,
        )
        self.assertEqual(out.as_tuple(), tgt.as_tuple())

    def test_rc_vector_tuple(self):
        v = RcVector(1, 2, 3, 4)
        self.assertEqual(v.as_tuple(), (1, 2, 3, 4))

    def test_zero_speed_delta(self):
        md = max_rc_delta_from_segment(0, 0.2, max_speed=100)
        self.assertEqual(md, 100)


if __name__ == "__main__":
    unittest.main()
