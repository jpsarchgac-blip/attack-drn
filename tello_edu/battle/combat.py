"""戦闘ロジック。"""

from __future__ import annotations

from dataclasses import dataclass

from tello_edu.battle.common import Vec2, clamp_int
from tello_edu.battle.motion_budget import RcVector
from tello_edu.battle.pursuit import PursuitController
from tello_edu.battle.tracker import TrackState


@dataclass
class CombatBrain:
    pursuit: PursuitController
    engage_distance_m: float = 0.35

    def tactical_rc(self, self_pos: Vec2, track: TrackState) -> RcVector:
        if track.visible:
            return self.ram_rc(track)
        if track.confidence < 0.2:
            return RcVector(0, 0, 0, 0)
        dist = self_pos.distance_to(track.position)
        if dist > self.engage_distance_m:
            return self.pursuit.command(self_pos, track.position)
        return self.ram_rc(track)

    def ram_rc(self, track: TrackState) -> RcVector:
        """見えている相手へ、前後は常にプロファイル最大速度。上下ズレ cy にも素早く高さを合わせる。"""
        speed = self.pursuit.max_speed
        yaw = clamp_int(int(round(track.cx * speed)), -speed, speed)
        strafe = clamp_int(int(round(track.cx * speed * 0.5)), -speed, speed)
        # cy < 0 は画面上方に相手がいる → 上昇 (up_down > 0)
        up_down = clamp_int(int(round(-track.cy * speed * 0.75)), -60, 60)
        return RcVector(strafe, speed, up_down, yaw)
