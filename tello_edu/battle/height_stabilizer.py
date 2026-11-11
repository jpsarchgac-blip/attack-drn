"""目標高度への縦軸補正と3D上下スキャン。"""

from __future__ import annotations

import math
from dataclasses import dataclass

from tello_edu.battle.common import clamp_int


@dataclass
class HeightStabilizer:
    target_cm: float = 80.0
    kp: float = 0.55
    max_vertical: int = 60
    min_safe_cm: float = 45.0
    max_safe_cm: float = 135.0
    scan_amplitude_cm: float = 35.0
    scan_period_s: float = 5.0

    def lock_to_current(self, height_cm: float | None) -> None:
        """相手を捕捉している間、その時点の安全高度を新しい基準高度として記憶する。"""
        if height_cm is None or height_cm <= 0:
            return
        self.target_cm = max(self.min_safe_cm, min(self.max_safe_cm, float(height_cm)))

    def scan_target_cm(self, elapsed_search_s: float, center_cm: float = 85.0) -> float:
        """見失っている間、50cm〜120cm付近をサイン波で上下スイープして立体探索する。"""
        if self.scan_period_s <= 0:
            return center_cm
        omega = 2.0 * math.pi / self.scan_period_s
        target = center_cm + self.scan_amplitude_cm * math.sin(omega * elapsed_search_s)
        self.target_cm = max(self.min_safe_cm, min(self.max_safe_cm, target))
        return self.target_cm

    def correction(self, height_cm: float | None) -> int:
        if height_cm is None:
            return 0
        err = self.target_cm - height_cm
        cmd = int(round(self.kp * err))
        return clamp_int(cmd, -self.max_vertical, self.max_vertical)
