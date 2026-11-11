"""プロジェクト整合性チェック（実機不要）。"""

from __future__ import annotations

import sys
import unittest
from importlib import import_module
from pathlib import Path

from tello_edu.battle.settings import load_settings

ROOT = Path(__file__).resolve().parents[1]

MODULES = [
    "tello_edu.cli",
    "tello_edu.session.edu_drone",
    "tello_edu.battle.auto_battle",
    "tello_edu.battle.flight_guard",
    "tello_edu.battle.tello_sensors",
    "tello_edu.battle.tello_codec",
    "tello_edu.battle.motion_budget",
    "tello_edu.battle.detector",
    "tello_edu.battle.tracker",
    "tello_edu.battle.kalman",
    "tello_edu.battle.combat",
    "tello_edu.battle.calibration",
]


def run_build() -> int:
    print("tello_edu build: imports")
    for mod in MODULES:
        import_module(mod)
        print(f"  ok {mod}")

    print("tello_edu build: config")
    settings = load_settings(ROOT / "config" / "battle_settings.yaml")
    if settings.competition.max_speed != 100:
        print("ERROR: competition.max_speed must be 100", file=sys.stderr)
        return 1
    print(f"  max_speed={settings.competition.max_speed}")

    print("tello_edu build: auto_battle dry-run")
    from tello_edu.battle.auto_battle import AutoBattleConfig, AutoBattleSession
    from tello_edu.battle.profiles import profile_from_settings
    from tello_edu.session.edu_drone import EduDrone

    drone = EduDrone(simulate=True)
    session = AutoBattleSession(
        drone=drone,
        settings=settings,
        profile=profile_from_settings(settings),
        config=AutoBattleConfig(max_loops=3, loop_hz=50.0),
    )
    result = session.run()
    if result.get("status") not in ("completed", "landed", "aborted"):
        print(f"ERROR: unexpected auto_battle result {result}", file=sys.stderr)
        return 1
    print(f"  auto_battle {result}")

    print("tello_edu build: unittest discover")
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"), pattern="test_*.py")
    runner = unittest.TextTestRunner(verbosity=1)
    out = runner.run(suite)
    if not out.wasSuccessful():
        return 1

    print("tello_edu build: OK")
    return 0


def main() -> int:
    return run_build()


if __name__ == "__main__":
    raise SystemExit(main())
