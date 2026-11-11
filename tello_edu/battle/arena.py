"""アリーナ座標。"""

from __future__ import annotations

from dataclasses import dataclass

from tello_edu.battle.common import Vec2, clamp


@dataclass(frozen=True)
class Arena:
    width_m: float
    depth_m: float

    def norm_to_meters(self, norm: Vec2) -> Vec2:
        return Vec2(norm.x * self.width_m, norm.y * self.depth_m)

    def clamp_meters(self, p: Vec2) -> Vec2:
        return Vec2(clamp(p.x, 0.0, self.width_m), clamp(p.y, 0.0, self.depth_m))
