"""追跡戦術。"""

from __future__ import annotations

from dataclasses import dataclass

from tello_edu.battle.common import Vec2, clamp_int
from tello_edu.battle.motion_budget import RcVector
from tello_edu.battle.navigation import pursuit_heading_error


@dataclass
class PursuitController:
    max_speed: int = 100
    yaw_gain: float = 1.2
    forward_gain: float = 70.0

    def command(self, self_pos: Vec2, target: Vec2) -> RcVector:
        err = pursuit_heading_error(self_pos, target)
        yaw = clamp_int(int(round(self.yaw_gain * err)), -self.max_speed, self.max_speed)
        fb = clamp_int(int(round(self.forward_gain * 0.01 * target.distance_to(self_pos))), -self.max_speed, self.max_speed)
        return RcVector(0, fb, 0, yaw)
