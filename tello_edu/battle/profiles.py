"""バトルプロファイル。"""

from __future__ import annotations

from dataclasses import dataclass

from tello_edu.battle.settings import BattleSettings


@dataclass(frozen=True)
class BattleProfile:
    name: str
    max_speed: int
    auto_vision: bool


def profile_from_settings(settings: BattleSettings) -> BattleProfile:
    name = str(settings.battle.get("profile", "competition"))
    auto = bool(settings.battle.get("auto_enable_vision", True))
    return BattleProfile(name=name, max_speed=settings.max_speed, auto_vision=auto)
