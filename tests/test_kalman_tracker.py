import unittest

import numpy as np

from tello_edu.battle.common import Vec2
from tello_edu.battle.kalman import Kalman2D
from tello_edu.battle.tracker import OpponentTracker


class KalmanTrackerTests(unittest.TestCase):
    def test_kalman_update(self):
        k = Kalman2D()
        x, y = k.update(1.0, 2.0)
        self.assertAlmostEqual(x, 1.0)
        self.assertAlmostEqual(y, 2.0)

    def test_kalman_predict_moves(self):
        k = Kalman2D()
        k.update(0.0, 0.0)
        k.update(1.0, 0.0)
        px, py = k.predict()
        self.assertIsInstance(px, float)

    def test_tracker_confidence(self):
        t = OpponentTracker()
        t.update(Vec2(1, 1), True)
        st = t.update(Vec2(1.1, 1.1), True)
        self.assertGreater(st.confidence, 0)

    def test_tracker_lost_detection(self):
        t = OpponentTracker()
        t.update(Vec2(0, 0), True)
        st = t.update(None, False)
        self.assertLess(st.confidence, 1.0)

    def test_detector_on_synthetic_blob(self):
        from tello_edu.battle.detector import ColorDetector

        det = ColorDetector((0, 200, 200), (10, 255, 255))
        frame = np.zeros((100, 100, 3), dtype=np.uint8)
        frame[40:60, 40:60] = (0, 0, 255)
        d = det.detect(frame)
        self.assertIsNotNone(d)

    def test_detector_finds_green_marker(self):
        from tello_edu.battle.detector import ColorDetector

        det = ColorDetector.for_marker("green")
        frame = np.zeros((180, 240, 3), dtype=np.uint8)
        frame[70:110, 100:140] = (0, 220, 0)
        found = det.detect(frame)
        self.assertIsNotNone(found)
        assert found is not None
        self.assertGreater(found.area_ratio, 0.01)
        self.assertLess(abs(found.cx), 0.25)


if __name__ == "__main__":
    unittest.main()
