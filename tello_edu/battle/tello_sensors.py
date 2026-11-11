"""Tello 計測の量子化と無効値（drokatu v2 model/sensors.py 由来）。"""

from __future__ import annotations

from dataclasses import dataclass

# Tello get_height / get_distance_tof は cm 整数が多い
POSITION_LIMIT_CM = 1000
HEIGHT_MIN_CM = 10
HEIGHT_MAX_CM = 500
TOF_MIN_CM = 20
TOF_MAX_CM = 1200
HEIGHT_OUT_OF_RANGE = 9999
HEIGHT_SENSOR_ERROR = -1
TOF_OUT_OF_RANGE = 9999
TOF_SENSOR_ERROR = -1


@dataclass(frozen=True)
class Reading:
    """飛行ループが信頼してよい計測。加速度積分位置は含めない。"""

    time_s: float
    x_m: float | None
    y_m: float | None
    height_m: float | None
    yaw_deg: float | None
    tof_m: float | None
    position_fresh: bool
    height_fresh: bool


def quantize_cm(meters: float) -> int:
    return int(round(meters * 100.0))


def meters_from_cm(cm: int | float) -> float:
    return float(cm) / 100.0


def position_cm_ok(x_cm: float, y_cm: float) -> bool:
    return abs(x_cm) < POSITION_LIMIT_CM and abs(y_cm) < POSITION_LIMIT_CM


def height_m_from_tello_cm(cm: float, airborne: bool) -> float | None:
    """get_height() の cm。接地中 0 は高さとして使わない。"""

    if cm == HEIGHT_SENSOR_ERROR or cm >= HEIGHT_OUT_OF_RANGE:
        return None
    if cm >= HEIGHT_MAX_CM:
        return None
    if airborne and cm == 0:
        return None
    if not airborne and cm == 0:
        return 0.0
    if cm < HEIGHT_MIN_CM:
        return None
    return cm / 100.0


def tof_m_from_tello_cm(cm: float) -> float | None:
    if cm == TOF_SENSOR_ERROR or cm >= TOF_OUT_OF_RANGE:
        return None
    if cm < TOF_MIN_CM or cm > TOF_MAX_CM:
        return None
    return cm / 100.0


def yaw_delta_deg(current: float, target: float) -> float:
    delta = (current - target + 180.0) % 360.0 - 180.0
    return delta


def attitude_translation_blocked(pitch_deg: float, roll_deg: float, max_deg: float) -> bool:
    return abs(pitch_deg) > max_deg or abs(roll_deg) > max_deg
