"""GUI から自動バトルを起動・停止する。"""

from __future__ import annotations

import threading
import time
from pathlib import Path

from tello_edu.battle.auto_battle import AutoBattleConfig, AutoBattleSession
from tello_edu.battle.profiles import profile_from_settings
from tello_edu.battle.settings import DEFAULT_CONFIG, load_settings
from tello_edu.gui.pilot import PilotSession


class BattleController:
    def __init__(self, session: PilotSession, config_path: Path | None = None) -> None:
        self.session = session
        self.settings = load_settings(config_path or DEFAULT_CONFIG)
        self.stop_event = threading.Event()
        self.running = False
        self.result: dict | None = None
        self._thread: threading.Thread | None = None

    def start(self, marker: str, duration_s: float, accept_risk: bool) -> str | None:
        if self.running:
            return "バトルはすでに動いています"
        if not self.session.simulate and not accept_risk:
            return "実機バトルには「危険を了解」が必要です"
        if not self.session.drone.is_connected:
            return "先にドローンへ接続してください"
        self.stop_event = threading.Event()
        self.result = None
        self.running = True
        self.session.video_on = True
        self.session.status = "バトルを起動しています"
        self.session.request("battle", lambda: self._run(marker, duration_s))
        return None

    def stop(self) -> None:
        self.stop_event.set()
        self.session.status = "バトルを停止しています"

    def _run(self, marker: str, duration_s: float) -> None:
        time.sleep(0.2)
        if self.session.simulate and self.session.drone.read_frame() is None:
            import numpy as np

            blank = np.zeros((480, 640, 3), dtype=np.uint8)
            blank[:] = (32, 32, 32)
            self.session.drone.set_sim_frame(blank)
        profile = profile_from_settings(self.settings)
        battle = AutoBattleSession(
            drone=self.session.drone,
            settings=self.settings,
            profile=profile,
            config=AutoBattleConfig(
                duration_s=duration_s,
                marker=marker,
                preview=False,
                stop_event=self.stop_event,
            ),
            frame_source=self.session.drone.read_frame,
            frame_sink=self._store_frame,
            keep_video_alive=True,
        )
        try:
            self.session.status = "バトル中"
            self.result = battle.run()
            status = str(self.result.get("status"))
            reason = str(self.result.get("reason") or "")
            detail = f"（{reason}）" if reason else ""
            if status == "failed":
                self.session.error = reason
                self.session.status = f"バトルに失敗しました: {reason}"
            else:
                self.session.error = ""
                self.session.status = f"バトル終了: {status}{detail}"
        except Exception as exc:
            self.session.error = str(exc)
            self.session.status = f"バトルに失敗しました: {exc}"
        finally:
            self.running = False
            self.session.video_on = bool(self.session.drone._video_on)
            self.session.stick_paused = False

    def _store_frame(self, frame) -> None:
        if frame is not None:
            with self.session._lock:
                self.session.frame = frame.copy()
