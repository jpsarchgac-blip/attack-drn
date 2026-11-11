"""RC 変化量の予算（drokatu v2 model/closed_loop.py の v²/L 由来）。"""

from __future__ import annotations

from dataclasses import dataclass


def accel_of_stop(speed_mps: float, length_m: float) -> float:
    if length_m <= 0.0:
        raise ValueError("区切り長さが 0")
    return speed_mps**2 / length_m


def speed_fits(length_m: float, speed_mps: float, accel_max: float) -> bool:
    if length_m <= 0.0:
        return False
    return accel_of_stop(speed_mps, length_m) <= accel_max + 1e-9


@dataclass(frozen=True)
class RcVector:
    left_right: int = 0
    forward_backward: int = 0
    up_down: int = 0
    yaw: int = 0

    def as_tuple(self) -> tuple[int, int, int, int]:
        return (self.left_right, self.forward_backward, self.up_down, self.yaw)


def rc_speed_to_mps(rc_axis: int, max_speed: int, scale_mps: float = 1.0) -> float:
    """競技 max_speed=100 を m/s スケールへ。"""
    if max_speed <= 0:
        return 0.0
    unit = abs(rc_axis) / float(max_speed)
    return unit * scale_mps


def max_rc_delta_from_segment(
    rc_axis: int,
    segment_length_m: float,
    *,
    max_speed: int = 100,
    command_accel_max_mps2: float = 2.0,
    scale_mps: float = 1.0,
) -> int:
    """停留間移動で加速度上限に収まる RC 1 ステップ最大変化。"""
    speed_mps = rc_speed_to_mps(rc_axis, max_speed, scale_mps)
    if speed_mps <= 0.0 or segment_length_m <= 0.0:
        return max_speed
    a = accel_of_stop(speed_mps, segment_length_m)
    if a <= command_accel_max_mps2:
        return max_speed
    ratio = (command_accel_max_mps2 / a) ** 0.5
    return max(1, int(round(abs(rc_axis) * ratio)))


def clamp_rc_step(
    previous: RcVector,
    target: RcVector,
    max_delta: int,
) -> RcVector:
    def clamp_axis(prev: int, nxt: int) -> int:
        delta = nxt - prev
        if delta > max_delta:
            return prev + max_delta
        if delta < -max_delta:
            return prev - max_delta
        return nxt

    return RcVector(
        clamp_axis(previous.left_right, target.left_right),
        clamp_axis(previous.forward_backward, target.forward_backward),
        clamp_axis(previous.up_down, target.up_down),
        clamp_axis(previous.yaw, target.yaw),
    )


def apply_motion_budget(
    previous: RcVector,
    target: RcVector,
    *,
    segment_length_m: float,
    max_speed: int,
    command_accel_max_mps2: float = 2.0,
) -> RcVector:
    """各軸の目標に対し、セグメント長から導いた delta 上限でクリップ。"""
    axes_prev = previous.as_tuple()
    axes_tgt = target.as_tuple()
    out: list[int] = []
    for prev, tgt in zip(axes_prev, axes_tgt):
        # 減速（0へ戻す）または逆方向ブレーキ時は加速度予算で縛らず即座に制動を通す
        if (prev != 0 and abs(tgt) < abs(prev)) or (prev * tgt < 0):
            out.append(tgt)
            continue
        md = max_rc_delta_from_segment(
            tgt,
            segment_length_m,
            max_speed=max_speed,
            command_accel_max_mps2=command_accel_max_mps2,
        )
        md = min(md, max_speed)
        if tgt > prev + md:
            out.append(prev + md)
        elif tgt < prev - md:
            out.append(prev - md)
        else:
            out.append(tgt)
    return RcVector(*out)
