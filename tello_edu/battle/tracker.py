"""検出結果の追跡。"""

from __future__ import annotations

from dataclasses import dataclass

from tello_edu.battle.common import Vec2
from tello_edu.battle.kalman import Kalman2D


@dataclass
class TrackState:
    position: Vec2
    velocity: Vec2
    confidence: float
    cx: float = 0.0
    cy: float = 0.0
    area_ratio: float = 0.0
    visible: bool = False


class OpponentTracker:
    def __init__(self) -> None:
        self._kf = Kalman2D()
        self.confidence = 0.0

    def predict(self) -> TrackState:
        x, y = self._kf.predict()
        vx, vy = self._kf.velocity
        return TrackState(Vec2(x, y), Vec2(vx, vy), self.confidence)

    def update(self, detection: Vec2 | None, seen: bool) -> TrackState:
        if seen and detection is not None:
            x, y = self._kf.update(detection.x, detection.y)
            self.confidence = min(1.0, self.confidence + 0.2)
        else:
            x, y = self._kf.predict()
            self.confidence = max(0.0, self.confidence - 0.1)
        vx, vy = self._kf.velocity
        return TrackState(Vec2(x, y), Vec2(vx, vy), self.confidence)
