"""飛行ループ毎の安全判断（drokatu v2 control/step.py 由来）。"""

from __future__ import annotations

from dataclasses import dataclass

from tello_edu.battle.tello_sensors import attitude_translation_blocked, yaw_delta_deg


@dataclass(frozen=True)
class GuardObservation:
    time_s: float
    height_m: float | None
    yaw_deg: float | None
    pitch_deg: float
    roll_deg: float
    position_fresh: bool
    height_fresh: bool
    battery_percent: float
    armed: bool
    airborne: bool


@dataclass(frozen=True)
class GuardLimits:
    height_min_m: float = 0.30
    height_max_m: float = 1.50
    min_battery_percent: float = 20.0
    max_attitude_deg: float = 25.0
    max_yaw_error_deg: float = 45.0
    require_fresh_sensors: bool = True


@dataclass(frozen=True)
class GuardDecision:
    kind: str  # fly | hover | land | yaw_hold
    reason: str
    block_translation: bool = False


def decide_flight(obs: GuardObservation, limits: GuardLimits | None = None) -> GuardDecision:
    lim = limits or GuardLimits()
    if not obs.armed:
        return GuardDecision("hover", "未アーム", block_translation=True)
    if obs.battery_percent < lim.min_battery_percent:
        return GuardDecision("land", "バッテリー低下")
    if lim.require_fresh_sensors and obs.airborne:
        if not obs.height_fresh:
            return GuardDecision("land", "高度計測が更新されていない")
    if obs.height_m is None and obs.airborne:
        return GuardDecision("land", "高度が無効")
    if obs.height_m is not None and obs.airborne:
        if obs.height_m < lim.height_min_m or obs.height_m > lim.height_max_m:
            return GuardDecision("land", "高度が許容帯域外")
    blocked = attitude_translation_blocked(obs.pitch_deg, obs.roll_deg, lim.max_attitude_deg)
    if blocked:
        return GuardDecision("hover", "ピッチ/ロールが大きすぎる", block_translation=True)
    if obs.yaw_deg is not None and abs(yaw_delta_deg(obs.yaw_deg, 0.0)) > lim.max_yaw_error_deg:
        return GuardDecision("yaw_hold", "機首角が大きい", block_translation=True)
    return GuardDecision("fly", "通常飛行")


def takeoff_height_accepted(
    height_cm: float,
    target_cm: float,
    tolerance_cm: float,
) -> tuple[bool, str]:
    """離陸直後の高度確認（v2 離陸高度チェック相当）。"""
    if height_cm <= 0:
        return False, "高度が 0"
    low = target_cm - tolerance_cm
    high = target_cm + tolerance_cm
    if height_cm < low:
        return False, f"離陸高度不足 ({height_cm} < {low})"
    if height_cm > high:
        return False, f"離陸高度過多 ({height_cm} > {high})"
    return True, "離陸高度 OK"
