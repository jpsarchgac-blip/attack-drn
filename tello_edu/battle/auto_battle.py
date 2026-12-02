"""自動バトルループ（flight_guard / motion_budget 統合）。"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from typing import Callable

from tello_edu.battle.arena import Arena
from tello_edu.battle.attitude import Attitude, PitchBrakeController
from tello_edu.battle.combat import CombatBrain
from tello_edu.battle.detector import ColorDetector
from tello_edu.battle.flight_guard import (
    GuardDecision,
    GuardLimits,
    GuardObservation,
    decide_flight,
    takeoff_height_accepted,
)
from tello_edu.battle.flight_log import FlightLog
from tello_edu.battle.flight_mixer import FlightMixer
from tello_edu.battle.height_stabilizer import HeightStabilizer
from tello_edu.battle.mapping import ArenaMapper
from tello_edu.battle.motion_budget import RcVector, apply_motion_budget
from tello_edu.battle.opponent import OpponentPipeline
from tello_edu.battle.player import PlayerState
from tello_edu.battle.profiles import BattleProfile
from tello_edu.battle.pursuit import PursuitController
from tello_edu.battle.rc_smooth import RcSmoother
from tello_edu.battle.settings import BattleSettings
from tello_edu.battle.tello_codec import monotonic_time_s, reading_from_drone_state
from tello_edu.session.edu_drone import EduDrone


@dataclass
class AutoBattleConfig:
    loop_hz: float = 20.0
    segment_length_m: float = 0.15
    max_loops: int | None = None
    duration_s: float | None = None
    marker: str = "green"
    preview: bool = False
    stop_event: threading.Event | None = None
    fast_search_window_s: float = 1.0
    precision_search_yaw_ratio: float = 0.65


@dataclass
class AutoBattleSession:
    drone: EduDrone
    settings: BattleSettings
    profile: BattleProfile
    config: AutoBattleConfig = field(default_factory=AutoBattleConfig)
    log: FlightLog = field(default_factory=FlightLog)
    frame_source: Callable[[], object | None] | None = None
    frame_sink: Callable[[object], None] | None = None
    keep_video_alive: bool = False

    def _build_pipeline(self) -> tuple[OpponentPipeline, CombatBrain, PlayerState]:
        comp = self.settings.competition
        arena = Arena(comp.arena_width_m, comp.arena_depth_m)
        battle = dict(self.settings.battle)
        battle["marker"] = self.config.marker
        detector = ColorDetector.from_settings(battle)
        mapper = ArenaMapper(arena)
        pipeline = OpponentPipeline(detector, mapper)
        pursuit = PursuitController(max_speed=self.profile.max_speed)
        brain = CombatBrain(pursuit)
        player = PlayerState.at_center(arena)
        return pipeline, brain, player

    def run(self) -> dict:
        comp = self.settings.competition
        mb = comp.motion_budget or {}
        accel_max = float(mb.get("command_accel_max_mps2", 2.0))
        guard_limits = GuardLimits(
            height_min_m=comp.height_band_min_cm / 100.0,
            height_max_m=comp.height_band_max_cm / 100.0,
            min_battery_percent=comp.min_battery_percent,
            max_attitude_deg=comp.max_attitude_deg,
            max_yaw_error_deg=180.0,
        )
        smoother = RcSmoother(
            inertia=float(self.settings.rc_smooth.get("inertia", 0.35)),
            max_step=int(self.settings.rc_smooth.get("max_step", 15)),
            max_speed=self.profile.max_speed,
        )
        hs = HeightStabilizer(
            target_cm=float(self.settings.height_stabilizer.get("target_cm", 80)),
            kp=float(self.settings.height_stabilizer.get("kp", 0.4)),
            max_vertical=comp.max_vertical_speed,
        )
        mixer = FlightMixer(max_speed=self.profile.max_speed, height_stabilizer=hs)
        pitch_brake = PitchBrakeController()
        pipeline, brain, player = self._build_pipeline()

        if not self.drone.is_connected:
            self.drone.connect()
        self.drone.arm()
        if not self.drone.is_flying:
            self.drone.takeoff()
        try:
            self.drone.set_sdk_speed(self.profile.max_speed)
        except Exception:
            pass
        if not self.drone._video_on:
            try:
                self.drone.start_video()
            except Exception:
                pass
        # バトル中はカメラ未取得フレームでもループ内で再試行できるようにする
        self._wait_for_height(comp.takeoff_height_cm, comp.takeoff_height_tolerance_cm)

        prev_reading_time: float | None = None
        prev_rc = RcVector()
        loops = 0
        dt = 1.0 / self.config.loop_hz
        started = time.monotonic()
        airborne_at = started
        lost_since = started
        saw_frame = False
        search_dir = 1
        last_ky = 0.0

        try:
            while True:
                if self.config.max_loops is not None and loops >= self.config.max_loops:
                    break
                if self.config.duration_s is not None and time.monotonic() - started >= self.config.duration_s:
                    break
                if self.config.stop_event is not None and self.config.stop_event.is_set():
                    break
                loops += 1
                t = monotonic_time_s()
                state = self.drone.get_state()
                att = Attitude.from_state(state)
                reading = reading_from_drone_state(
                    state,
                    previous_time_s=prev_reading_time,
                    airborne=True,
                    time_s=t,
                )
                prev_reading_time = reading.time_s

                obs = GuardObservation(
                    time_s=t,
                    height_m=reading.height_m,
                    yaw_deg=reading.yaw_deg,
                    pitch_deg=att.pitch,
                    roll_deg=att.roll,
                    position_fresh=reading.position_fresh,
                    height_fresh=reading.height_fresh,
                    battery_percent=float(state.get("bat", self.drone.get_battery())),
                    armed=self.drone.is_armed,
                    airborne=True,
                )
                decision = self._during_climb(
                    decide_flight(obs, guard_limits),
                    time.monotonic() - airborne_at,
                )
                if decision.kind == "land":
                    self.drone.send_rc(0, 0, 0, 0)
                    self.drone.land()
                    return {"status": "landed", "reason": decision.reason, "loops": loops}

                if not self.drone._video_on and loops in (1, 10, 30):
                    try:
                        self.drone.start_video()
                    except Exception:
                        pass
                if self.frame_source is not None:
                    frame = self.frame_source()
                else:
                    frame = self.drone.read_frame()
                if frame is not None:
                    saw_frame = True
                    track = pipeline.process_frame(frame)
                    if track.visible:
                        lost_since = time.monotonic()
                        last_ky = track.cy
                        if abs(track.cx) >= 0.05:
                            search_dir = -1 if track.cx < 0 else 1
                else:
                    track = pipeline.tracker.predict()
                    track.visible = False

                tactical = brain.tactical_rc(player.position, track)
                lost_elapsed = time.monotonic() - lost_since
                search_yaw = self._search_yaw_command(search_dir, lost_elapsed)
                braking_rc = pitch_brake.step(
                    visible=track.visible,
                    last_sent_rc=prev_rc,
                    attitude=att,
                    search_yaw=search_yaw,
                )
                if braking_rc is not None:
                    tactical = braking_rc
                elif not track.visible:
                    # 見失ってから少し経ったら、最後に見た上下方向を基点に 50〜120cm を上下スイープ探索する
                    scan_center = 95.0 if last_ky < -0.15 else (70.0 if last_ky > 0.15 else 85.0)
                    hs.scan_target_cm(lost_elapsed, center_cm=scan_center)
                    tactical = RcVector(0, 0, 0, search_yaw)
                if decision.block_translation or decision.kind in ("hover", "yaw_hold"):
                    tactical = RcVector(0, 0, tactical.up_down, tactical.yaw if decision.kind == "yaw_hold" else 0)

                current_height_cm = self.drone.get_height_cm()
                mixed = mixer.mix(
                    tactical,
                    current_height_cm,
                    direct_vertical=bool(track.visible and decision.kind == "fly"),
                )
                smoothed = smoother.snap(mixed) if braking_rc is not None else smoother.smooth(mixed)
                budgeted = apply_motion_budget(
                    prev_rc,
                    smoothed,
                    segment_length_m=self.config.segment_length_m,
                    max_speed=self.profile.max_speed,
                    command_accel_max_mps2=accel_max,
                )
                prev_rc = budgeted

                # flight_guard を send_rc 直前で毎ループ
                decision2 = self._during_climb(
                    decide_flight(obs, guard_limits),
                    time.monotonic() - airborne_at,
                )
                if decision2.kind == "land":
                    self.drone.send_rc(0, 0, 0, 0)
                    self.drone.land()
                    return {"status": "landed", "reason": decision2.reason, "loops": loops}

                lr, fb, ud, yaw = budgeted.as_tuple()
                self.drone.send_rc(lr, fb, ud, yaw)
                if frame is not None and (self.config.preview or self.frame_sink is not None):
                    annotated = self._annotate_frame(frame, pipeline.last_detection, track, budgeted)
                    if self.frame_sink is not None:
                        self.frame_sink(annotated)
                    if self.config.preview:
                        self._show_preview(annotated)
                self.log.append(
                    loop=loops,
                    decision=decision.kind,
                    rc=budgeted.as_tuple(),
                    height_cm=float(current_height_cm),
                    visible=bool(track.visible),
                    cx=float(track.cx),
                    forward=budgeted.forward_backward,
                )
                time.sleep(dt)
        except KeyboardInterrupt:
            return {"status": "landed", "reason": "中断", "loops": loops, "saw_frame": saw_frame}
        except Exception as exc:
            return {"status": "failed", "reason": str(exc), "loops": loops, "saw_frame": saw_frame}
        finally:
            self._shutdown()

        return {"status": "completed", "loops": loops, "saw_frame": saw_frame}

    def _annotate_frame(self, frame, detection, track, rc: RcVector):
        import cv2

        shown = frame.copy()
        if detection is not None and getattr(detection, "bbox", None):
            x, y, bw, bh = detection.bbox
            cv2.rectangle(shown, (x, y), (x + bw, y + bh), (0, 255, 0), 2)
        label = f"vis={int(track.visible)} cx={track.cx:+.2f} cy={track.cy:+.2f} fb={rc.forward_backward} ud={rc.up_down}"
        cv2.putText(shown, label, (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        return shown

    def _show_preview(self, shown) -> None:
        import cv2

        cv2.imshow("tello-battle", shown)
        cv2.waitKey(1)

    def _search_yaw_command(self, search_dir: int, lost_elapsed_s: float) -> int:
        """2段階スピード索敵: 見失った直後は最高速で振り向き、以降はカメラブレを抑えた精密スキャンにする。"""
        sign = -1 if search_dir < 0 else 1
        if lost_elapsed_s <= self.config.fast_search_window_s:
            return sign * int(self.profile.max_speed)
        precision_speed = max(35, int(round(self.profile.max_speed * self.config.precision_search_yaw_ratio)))
        return sign * precision_speed

    def _during_climb(self, decision: GuardDecision, elapsed_s: float) -> GuardDecision:
        """離陸直後は高度 0 や未更新で即着陸しない。バッテリー低下はそのまま着陸する。"""
        if elapsed_s >= 6.0 or decision.kind != "land":
            return decision
        if decision.reason in ("高度計測が更新されていない", "高度が無効", "高度が許容帯域外"):
            return GuardDecision("hover", "離陸上昇中", block_translation=True)
        return decision

    def _wait_for_height(self, target_cm: int, tolerance_cm: int) -> None:
        """離陸コマンド成功後は、高度が遅れて来ても着陸しない。"""
        deadline = time.monotonic() + 4.0
        while time.monotonic() < deadline:
            try:
                height = self.drone.get_height_cm()
            except Exception:
                height = 0
            ok, _msg = takeoff_height_accepted(height, target_cm, max(tolerance_cm, 40))
            if ok:
                return
            time.sleep(0.25)

    def _shutdown(self) -> None:
        try:
            self.drone.send_rc(0, 0, 0, 0)
        except Exception:
            pass
        if not self.keep_video_alive:
            try:
                self.drone.stop_video()
            except Exception:
                pass
        try:
            self.drone.land()
        except Exception:
            pass
        if self.config.preview:
            try:
                import cv2

                cv2.destroyAllWindows()
            except Exception:
                pass
