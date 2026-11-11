"""単純ナビゲーション。"""

from __future__ import annotations

import math

from tello_edu.battle.common import Vec2, clamp_int
from tello_edu.battle.motion_budget import RcVector


def rc_toward(
    self_pos: Vec2,
    target: Vec2,
    *,
    max_speed: int = 100,
    gain: float = 80.0,
) -> RcVector:
    dx = target.x - self_pos.x
    dy = target.y - self_pos.y
    fb = clamp_int(int(round(gain * dy)), -max_speed, max_speed)
    lr = clamp_int(int(round(gain * dx)), -max_speed, max_speed)
    return RcVector(lr, fb, 0, 0)


def pursuit_heading_error(self_pos: Vec2, target: Vec2) -> float:
    dx = target.x - self_pos.x
    dy = target.y - self_pos.y
    return math.degrees(math.atan2(dx, dy))
