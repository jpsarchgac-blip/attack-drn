"""自機状態（アリーナ内位置は vision / 固定原点）。"""

from __future__ import annotations

from dataclasses import dataclass

from tello_edu.battle.arena import Arena
from tello_edu.battle.common import Vec2


@dataclass
class PlayerState:
    arena: Arena
    position: Vec2

    @classmethod
    def at_center(cls, arena: Arena) -> "PlayerState":
        return cls(arena, Vec2(arena.width_m / 2, arena.depth_m / 2))

    def update_from_vision_offset(self, offset_m: Vec2) -> None:
        self.position = self.arena.clamp_meters(
            Vec2(self.position.x + offset_m.x, self.position.y + offset_m.y)
        )
