"""battle_settings.yaml 読み込み。"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

DEFAULT_CONFIG = Path(__file__).resolve().parents[2] / "config" / "battle_settings.yaml"


@dataclass
class CompetitionSettings:
    max_speed: int = 100
    max_vertical_speed: int = 60
    max_yaw_rate: int = 50
    arena_width_m: float = 2.4
    arena_depth_m: float = 1.8
    takeoff_height_cm: int = 80
    takeoff_height_tolerance_cm: int = 15
    min_battery_percent: float = 20.0
    height_band_min_cm: int = 30
    height_band_max_cm: int = 150
    max_attitude_deg: float = 25.0
    sensor_stale_s: float = 0.5
    motion_budget: dict[str, float] = field(default_factory=dict)


@dataclass
class BattleSettings:
    competition: CompetitionSettings
    battle: dict[str, Any]
    rc_smooth: dict[str, float]
    height_stabilizer: dict[str, float]
    raw: dict[str, Any]

    @property
    def max_speed(self) -> int:
        return self.competition.max_speed


def _competition_from_dict(data: dict[str, Any]) -> CompetitionSettings:
    mb = data.get("motion_budget") or {}
    return CompetitionSettings(
        max_speed=int(data.get("max_speed", 100)),
        max_vertical_speed=int(data.get("max_vertical_speed", 60)),
        max_yaw_rate=int(data.get("max_yaw_rate", 50)),
        arena_width_m=float(data.get("arena_width_m", 2.4)),
        arena_depth_m=float(data.get("arena_depth_m", 1.8)),
        takeoff_height_cm=int(data.get("takeoff_height_cm", 80)),
        takeoff_height_tolerance_cm=int(data.get("takeoff_height_tolerance_cm", 15)),
        min_battery_percent=float(data.get("min_battery_percent", 20)),
        height_band_min_cm=int(data.get("height_band_min_cm", 30)),
        height_band_max_cm=int(data.get("height_band_max_cm", 150)),
        max_attitude_deg=float(data.get("max_attitude_deg", 25)),
        sensor_stale_s=float(data.get("sensor_stale_s", 0.5)),
        motion_budget=dict(mb),
    )


def load_settings(path: Path | None = None) -> BattleSettings:
    cfg_path = path or DEFAULT_CONFIG
    with cfg_path.open(encoding="utf-8") as f:
        raw = yaml.safe_load(f) or {}
    comp = _competition_from_dict(raw.get("competition") or {})
    return BattleSettings(
        competition=comp,
        battle=dict(raw.get("battle") or {}),
        rc_smooth=dict(raw.get("rc_smooth") or {}),
        height_stabilizer=dict(raw.get("height_stabilizer") or {}),
        raw=raw,
    )
