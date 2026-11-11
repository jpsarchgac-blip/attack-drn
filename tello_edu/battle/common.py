"""バトル共通型。"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class BattleMode(str, Enum):
    AUTO = "auto"
    PLAYER = "player"
    OPPONENT = "opponent"
    CALIBRATE = "calibrate"


@dataclass
class Vec2:
    x: float
    y: float

    def distance_to(self, other: "Vec2") -> float:
        return ((self.x - other.x) ** 2 + (self.y - other.y) ** 2) ** 0.5


def clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


def clamp_int(value: int, lo: int, hi: int) -> int:
    return max(lo, min(hi, value))
