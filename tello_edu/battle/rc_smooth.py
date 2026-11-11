"""RC 指令の慣性スムージング。"""

from __future__ import annotations

from dataclasses import dataclass

from tello_edu.battle.common import clamp_int
from tello_edu.battle.motion_budget import RcVector


@dataclass
class RcSmoother:
    inertia: float = 0.35
    max_step: int = 15
    max_speed: int = 100
    _state: RcVector | None = None

    def reset(self) -> None:
        self._state = None

    def snap(self, current: RcVector) -> RcVector:
        """ブレーキ時など、スムージング遅延なしで現在値を即座に更新する。"""
        self._state = current
        return current

    def smooth(self, target: RcVector) -> RcVector:
        if self._state is None:
            self._state = RcVector()
        prev = self._state
        alpha = 1.0 - self.inertia

        def blend(p: int, t: int) -> int:
            # 減速（絶対値が小さくなる）または逆方向への制動時は慣性遅延を外して素早く追従させる
            if (p != 0 and abs(t) < abs(p)) or (p * t < 0):
                fast_step = max(self.max_step * 4, 60)
                delta = t - p
                if delta > fast_step:
                    return clamp_int(p + fast_step, -self.max_speed, self.max_speed)
                if delta < -fast_step:
                    return clamp_int(p - fast_step, -self.max_speed, self.max_speed)
                return clamp_int(t, -self.max_speed, self.max_speed)
            blended = int(round(p + alpha * (t - p)))
            delta = blended - p
            if delta > self.max_step:
                blended = p + self.max_step
            elif delta < -self.max_step:
                blended = p - self.max_step
            return clamp_int(blended, -self.max_speed, self.max_speed)

        out = RcVector(
            blend(prev.left_right, target.left_right),
            blend(prev.forward_backward, target.forward_backward),
            blend(prev.up_down, target.up_down),
            blend(prev.yaw, target.yaw),
        )
        self._state = out
        return out
