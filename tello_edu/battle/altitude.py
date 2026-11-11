"""高度ヘルパ。"""

from __future__ import annotations

from tello_edu.battle.tello_sensors import height_m_from_tello_cm


def height_m_from_drone_cm(cm: float, airborne: bool = True) -> float | None:
    return height_m_from_tello_cm(cm, airborne)
