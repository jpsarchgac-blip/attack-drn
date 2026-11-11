import unittest

from tello_edu.battle.arena import Arena
from tello_edu.battle.common import Vec2, clamp, clamp_int
from tello_edu.battle.navigation import rc_toward
from tello_edu.battle.player import PlayerState


class CommonNavigationTests(unittest.TestCase):
    def test_clamp(self):
        self.assertEqual(clamp(5, 0, 3), 3)

    def test_clamp_int(self):
        self.assertEqual(clamp_int(200, -100, 100), 100)

    def test_rc_toward(self):
        rc = rc_toward(Vec2(0, 0), Vec2(1, 1), max_speed=100)
        self.assertNotEqual(rc.forward_backward, 0)

    def test_player_center(self):
        a = Arena(2.0, 2.0)
        p = PlayerState.at_center(a)
        self.assertAlmostEqual(p.position.x, 1.0)

    def test_arena_clamp(self):
        a = Arena(1.0, 1.0)
        p = a.clamp_meters(Vec2(2, -1))
        self.assertEqual(p.x, 1.0)
        self.assertEqual(p.y, 0.0)


if __name__ == "__main__":
    unittest.main()
