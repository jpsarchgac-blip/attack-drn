"""相手モデル。"""

from __future__ import annotations

from dataclasses import dataclass, field

from tello_edu.battle.common import Vec2
from tello_edu.battle.detector import ColorDetector, Detection
from tello_edu.battle.mapping import ArenaMapper
from tello_edu.battle.tracker import OpponentTracker, TrackState


@dataclass
class OpponentPipeline:
    detector: ColorDetector
    mapper: ArenaMapper
    tracker: OpponentTracker = field(default_factory=OpponentTracker)
    last_detection: Detection | None = None

    def process_frame(self, frame) -> TrackState:
        det = self.detector.detect(frame)
        self.last_detection = det
        if det is None:
            state = self.tracker.update(None, False)
            state.visible = False
            return state
        meters = self.mapper.opponent_meters(det.center_norm)
        state = self.tracker.update(meters, True)
        state.cx = det.cx
        state.cy = det.cy
        state.area_ratio = det.area_ratio
        state.visible = True
        return state

    @property
    def position(self) -> Vec2 | None:
        if self.last_detection is None:
            return None
        return self.mapper.opponent_meters(self.last_detection.center_norm)
