import unittest

from tello_edu.battle.motion_budget import RcVector
from tello_edu.battle.rc_smooth import RcSmoother


class RcSmoothTests(unittest.TestCase):
    def test_smooth_moves_toward_target(self):
        s = RcSmoother(inertia=0.5, max_step=100, max_speed=100)
        out = s.smooth(RcVector(100, 0, 0, 0))
        self.assertGreater(out.left_right, 0)
        self.assertLess(out.left_right, 100)

    def test_max_step(self):
        s = RcSmoother(inertia=0.0, max_step=5, max_speed=100)
        s.smooth(RcVector(0, 0, 0, 0))
        out = s.smooth(RcVector(100, 0, 0, 0))
        self.assertLessEqual(out.left_right, 5)

    def test_reset(self):
        s = RcSmoother()
        s.smooth(RcVector(50, 0, 0, 0))
        s.reset()
        out = s.smooth(RcVector(50, 0, 0, 0))
        self.assertGreater(out.left_right, 0)


if __name__ == "__main__":
    unittest.main()
