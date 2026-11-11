"""姿勢角の正規化とカウンターピッチ制動（アクティブブレーキ）。"""

from __future__ import annotations

from dataclasses import dataclass

from tello_edu.battle.common import clamp_int
from tello_edu.battle.motion_budget import RcVector


@dataclass(frozen=True)
class Attitude:
    pitch: float = 0.0
    roll: float = 0.0
    yaw: float = 0.0

    @classmethod
    def from_state(cls, state: dict) -> "Attitude":
        return cls(
            pitch=float(state.get("pitch", 0)),
            roll=float(state.get("roll", 0)),
            yaw=float(state.get("yaw", 0)),
        )


@dataclass
class PitchBrakeController:
    """前進突撃から目標を見失った直後に、逆ピッチ・逆ロールで前進慣性を打ち消す。"""

    brake_steps: int = 5
    brake_gain: float = 0.65
    pitch_kp: float = 1.8
    max_brake_rc: int = 75
    min_trigger_fb: int = 35
    _remaining: int = 0
    _entry_fb: int = 0
    _entry_lr: int = 0
    _was_visible: bool = False

    @property
    def active(self) -> bool:
        return self._remaining > 0

    def reset(self) -> None:
        self._remaining = 0
        self._entry_fb = 0
        self._entry_lr = 0
        self._was_visible = False

    def step(
        self,
        *,
        visible: bool,
        last_sent_rc: RcVector,
        attitude: Attitude,
        search_yaw: int,
    ) -> RcVector | None:
        """制動中ならブレーキ用 RcVector を返し、通常時は None を返す。"""
        if visible:
            self._was_visible = True
            self._remaining = 0
            self._entry_fb = last_sent_rc.forward_backward
            self._entry_lr = last_sent_rc.left_right
            return None

        # 見えていた状態から見失った瞬間に、直前の前進速度が十分大きければブレーキ開始
        if self._was_visible:
            self._was_visible = False
            trigger_fb = max(self._entry_fb, last_sent_rc.forward_backward)
            trigger_lr = self._entry_lr if abs(self._entry_lr) >= abs(last_sent_rc.left_right) else last_sent_rc.left_right
            if trigger_fb >= self.min_trigger_fb:
                self._remaining = self.brake_steps
                self._entry_fb = trigger_fb
                self._entry_lr = trigger_lr

        if self._remaining <= 0:
            return None

        # ステップが進むごとに逆ピッチ量を減衰させ、揺り返し（後ろへの暴走）を防ぐ
        decay = self._remaining / float(max(1, self.brake_steps))
        self._remaining -= 1

        # 機体がまだ前傾（pitch < 0 または > 0）している場合は姿勢角比例項も加味しつつ安全上限でクリップ
        pitch_term = int(round(-abs(attitude.pitch) * self.pitch_kp)) if abs(attitude.pitch) <= 25.0 else 0
        fb_brake = -int(round(self._entry_fb * self.brake_gain * decay)) + int(round(pitch_term * decay))
        fb_brake = clamp_int(fb_brake, -self.max_brake_rc, 0)

        lr_brake = -int(round(self._entry_lr * 0.45 * decay))
        lr_brake = clamp_int(lr_brake, -self.max_brake_rc, self.max_brake_rc)

        # ブレーキ初期（最初の2ステップ）は旋回を抑えて水平制動に集中し、その後すぐ探索旋回へ繋ぐ
        yaw_cmd = int(round(search_yaw * 0.4)) if self._remaining >= self.brake_steps - 1 else search_yaw
        return RcVector(lr_brake, fb_brake, 0, yaw_cmd)
