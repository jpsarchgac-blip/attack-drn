"""画像座標からアリーナ座標への写像。"""

from __future__ import annotations

from dataclasses import dataclass

from tello_edu.battle.arena import Arena
from tello_edu.battle.common import Vec2


@dataclass
class ArenaMapper:
    arena: Arena

    def opponent_meters(self, norm: Vec2) -> Vec2:
        # カメラ下向き想定: x 右, y 奥
        return self.arena.norm_to_meters(norm)
