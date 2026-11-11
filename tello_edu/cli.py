"""CLI: build, status, fly, battle."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from tello_edu import __version__
from tello_edu.battle.auto_battle import AutoBattleConfig, AutoBattleSession
from tello_edu.battle.calibration import calibrate_hsv_from_frames
from tello_edu.battle.profiles import profile_from_settings
from tello_edu.battle.settings import load_settings
from tello_edu.build import run_build
from tello_edu.gui.app import main as gui_main
from tello_edu.missions.hover import run_hover
from tello_edu.missions.square import run_square
from tello_edu.session.edu_drone import EduDrone

ROOT = Path(__file__).resolve().parents[1]


def _settings_path(args: argparse.Namespace) -> Path:
    if getattr(args, "config", None):
        return Path(args.config)
    return ROOT / "config" / "battle_settings.yaml"


def cmd_build(_: argparse.Namespace) -> int:
    return run_build()


def cmd_status(args: argparse.Namespace) -> int:
    settings = load_settings(_settings_path(args))
    print(f"tello_edu {__version__}")
    print(f"config: {_settings_path(args)}")
    print(f"competition.max_speed: {settings.competition.max_speed}")
    print(f"profile: {settings.battle.get('profile')}")
    return 0


def cmd_fly(args: argparse.Namespace) -> int:
    drone = EduDrone(simulate=not args.real, host=args.host)
    if args.mission == "hover":
        run_hover(drone, seconds=args.seconds)
    elif args.mission == "square":
        run_square(drone, leg_s=args.leg_seconds, speed=args.speed)
    return 0


def cmd_battle(args: argparse.Namespace) -> int:
    settings = load_settings(_settings_path(args))
    profile = profile_from_settings(settings)
    drone = EduDrone(simulate=not args.real, host=args.host)

    if args.mode == "calibrate":
        frames = _capture_frames(drone, args.real, seconds=args.seconds, preview=args.preview)
        result = calibrate_hsv_from_frames(frames)
        print("calibration:", result)
        print("マーカー既定を使う場合は --marker green|red|blue を battle auto に指定してください。")
        return 0

    if args.mode == "auto":
        if args.real and not args.accept_risk:
            print("実機の全速バトルは --accept-risk が必要です。")
            return 2
        session = AutoBattleSession(
            drone=drone,
            settings=settings,
            profile=profile,
            config=AutoBattleConfig(
                max_loops=args.max_loops,
                duration_s=None if args.max_loops is not None else args.duration,
                marker=args.marker,
                preview=args.preview,
            ),
        )
        print(session.run())
        return 0

    if args.mode == "player":
        print("player mode: 自機の手動操作は Tello アプリ側です。自動戦闘は battle auto を使ってください。")
        return 0

    if args.mode == "opponent":
        return _run_vision_preview(drone, args)

    return 1


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="tello_edu")
    p.add_argument("--config", help="battle_settings.yaml path")
    sub = p.add_subparsers(dest="command", required=True)

    sub.add_parser("build", help="verify project").set_defaults(func=cmd_build)

    st = sub.add_parser("status", help="show config summary")
    st.set_defaults(func=cmd_status)

    fly = sub.add_parser("fly", help="mission flight")
    fly.add_argument("mission", choices=["hover", "square"])
    fly.add_argument("--real", action="store_true", help="connect to Tello")
    fly.add_argument("--host", default="192.168.10.1")
    fly.add_argument("--seconds", type=float, default=3.0)
    fly.add_argument("--leg-seconds", type=float, default=1.0)
    fly.add_argument("--speed", type=int, default=40)
    fly.set_defaults(func=cmd_fly)

    battle = sub.add_parser("battle", help="battle modes")
    battle.add_argument("mode", choices=["auto", "player", "opponent", "calibrate"])
    battle.add_argument("--real", action="store_true")
    battle.add_argument("--host", default="192.168.10.1")
    battle.add_argument("--max-loops", type=int, default=None)
    battle.add_argument("--duration", type=float, default=45.0)
    battle.add_argument("--marker", choices=("green", "red", "blue"), default="green")
    battle.add_argument("--preview", action="store_true")
    battle.add_argument("--accept-risk", action="store_true")
    battle.add_argument("--seconds", type=float, default=3.0)
    battle.set_defaults(func=cmd_battle)

    gui = sub.add_parser("gui", help="接続と操縦のウィンドウを開く")
    gui.add_argument("--real", action="store_true", help="起動時から実機モード")
    gui.add_argument("--host", default="192.168.10.1")
    gui.set_defaults(func=cmd_gui)

    return p


def cmd_gui(args: argparse.Namespace) -> int:
    gui_main(host=args.host, simulate=not args.real)
    return 0


def _capture_frames(drone: EduDrone, real: bool, seconds: float, preview: bool) -> list:
    import time

    import numpy as np

    if not real:
        return [np.zeros((120, 160, 3), dtype=np.uint8) for _ in range(3)]
    drone.connect()
    drone.start_video()
    frames = []
    deadline = time.monotonic() + seconds
    try:
        while time.monotonic() < deadline:
            frame = drone.read_frame()
            if frame is not None:
                frames.append(frame.copy())
                if preview:
                    import cv2

                    cv2.imshow("calibrate", frame)
                    cv2.waitKey(1)
            time.sleep(0.08)
    finally:
        drone.stop_video()
        if preview:
            import cv2

            cv2.destroyAllWindows()
    if not frames:
        raise RuntimeError("カメラからフレームを受信できませんでした")
    return frames


def _run_vision_preview(drone: EduDrone, args: argparse.Namespace) -> int:
    import time

    from tello_edu.battle.detector import ColorDetector

    det = ColorDetector.for_marker(args.marker)
    if not args.real:
        print(f"シミュレーション: {args.marker} 検出器を準備しました", det.ranges)
        return 0
    drone.connect()
    drone.start_video()
    print("カメラ受信中。終了は Ctrl+C")
    try:
        while True:
            frame = drone.read_frame()
            if frame is None:
                print("フレーム待ち")
                time.sleep(0.1)
                continue
            found = det.detect(frame)
            if found is None:
                print("未検出")
            else:
                print(f"検出 cx={found.cx:+.2f} area={found.area_ratio:.3f}")
            if args.preview:
                import cv2

                cv2.imshow("opponent", frame)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break
            time.sleep(0.05)
    except KeyboardInterrupt:
        print("終了")
    finally:
        drone.stop_video()
        if args.preview:
            import cv2

            cv2.destroyAllWindows()
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
