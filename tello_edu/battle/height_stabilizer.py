"""目標高度への縦軸補正。"""

from __future__ import annotations

from dataclasses import dataclass

from tello_edu.battle.common import clamp_int


@dataclass
class HeightStabilizer:
    target_cm: float = 80.0
    kp: float = 0.4
    max_vertical: int = 60

    def correction(self, height_cm: float | None) -> int:
        if height_cm is None:
            return 0
        err = self.target_cm - height_cm
        cmd = int(round(self.kp * err))
        return clamp_int(cmd, -self.max_vertical, self.max_vertical)
