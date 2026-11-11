"""個別 getter の戻り値を Reading へ写す（drokatu v2 adapter/codec.py 由来）。"""

from __future__ import annotations

import time

from tello_edu.battle.tello_sensors import (
    Reading,
    height_m_from_tello_cm,
    position_cm_ok,
    quantize_cm,
    tof_m_from_tello_cm,
)


def monotonic_time_s() -> float:
    return time.monotonic()


def reading_from_tello_parts(
    time_s: float,
    previous_time_s: float | None,
    x_m: float | None,
    y_m: float | None,
    height_cm: float | None,
    yaw_deg: float | None,
    tof_cm: float | None,
    airborne: bool,
) -> Reading:
    fresh = previous_time_s is None or time_s > previous_time_s
    x_out = y_out = None
    position_fresh = False
    if x_m is not None and y_m is not None:
        xq, yq = quantize_cm(x_m), quantize_cm(y_m)
        if position_cm_ok(xq, yq):
            x_out = xq / 100.0
            y_out = yq / 100.0
            position_fresh = fresh
    height = None if height_cm is None else height_m_from_tello_cm(height_cm, airborne)
    tof = None if tof_cm is None else tof_m_from_tello_cm(tof_cm)
    return Reading(
        time_s=time_s,
        x_m=x_out,
        y_m=y_out,
        height_m=height,
        yaw_deg=None if yaw_deg is None else float(round(yaw_deg)),
        tof_m=tof,
        position_fresh=position_fresh,
        height_fresh=fresh and height is not None,
    )


def effective_height_cm_from_state(state: dict, default_cm: float = 0.0) -> float:
    """気圧高度 h が 0 以下のときは、有効範囲の tof (cm) を高度として使う。"""
    raw_h = state.get("h", state.get("height", None))
    h_cm = float(raw_h) if raw_h is not None else 0.0
    if h_cm > 0:
        return h_cm
    raw_tof = state.get("tof", None)
    if raw_tof is not None:
        tof_cm = float(raw_tof)
        if 20.0 <= tof_cm < 500.0:
            return tof_cm
    if raw_h is not None:
        return h_cm
    return float(default_cm)


def reading_from_drone_state(
    state: dict,
    *,
    previous_time_s: float | None = None,
    vision_xy_m: tuple[float, float] | None = None,
    airborne: bool = True,
    time_s: float | None = None,
) -> Reading:
    """djitellopy get_current_state 風 dict + 任意の vision 位置。"""
    ts = monotonic_time_s() if time_s is None else time_s
    x_m = y_m = None
    if vision_xy_m is not None:
        x_m, y_m = vision_xy_m
    height_cm = effective_height_cm_from_state(state, 0.0)
    yaw_deg = float(state.get("yaw", 0))
    tof_cm = float(state.get("tof", state.get("barometer", 0)))
    return reading_from_tello_parts(
        ts,
        previous_time_s,
        x_m,
        y_m,
        height_cm,
        yaw_deg,
        tof_cm if tof_cm > 0 else None,
        airborne,
    )
