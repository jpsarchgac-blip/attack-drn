"""戦術 RC と安定化の合成。"""

from __future__ import annotations

from dataclasses import dataclass

from tello_edu.battle.common import clamp_int
from tello_edu.battle.height_stabilizer import HeightStabilizer
from tello_edu.battle.motion_budget import RcVector


@dataclass
class FlightMixer:
    max_speed: int = 100
    height_stabilizer: HeightStabilizer | None = None

    def mix(
        self,
        tactical: RcVector,
        height_cm: float | None,
        *,
        direct_vertical: bool = False,
    ) -> RcVector:
        hs = self.height_stabilizer or HeightStabilizer()
        if direct_vertical:
            # 相手が見えているときは 80cm への引き戻しを止め、カメラ上下角 cy による追従をそのまま通す
            ud = tactical.up_down
            if height_cm is not None and height_cm > 0:
                hs.lock_to_current(height_cm)
                # ただし安全上限・下限に近づいたら床/天井への激突を防ぐ
                if height_cm >= hs.max_safe_cm and ud > 0:
                    ud = 0
                elif height_cm <= hs.min_safe_cm and ud < 0:
                    ud = 0
        else:
            ud = tactical.up_down + hs.correction(height_cm)
        ud = clamp_int(ud, -hs.max_vertical, hs.max_vertical)
        return RcVector(
            clamp_int(tactical.left_right, -self.max_speed, self.max_speed),
            clamp_int(tactical.forward_backward, -self.max_speed, self.max_speed),
            ud,
            clamp_int(tactical.yaw, -self.max_speed, self.max_speed),
        )
