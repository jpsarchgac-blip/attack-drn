"""GUI から使う接続・スティック状態。描画は持たない。"""

from __future__ import annotations

import queue
import threading
import time
from dataclasses import dataclass, field

from tello_edu.session.edu_drone import EduDrone

AXES = {
    "forward": ("fb", 1),
    "back": ("fb", -1),
    "left": ("lr", -1),
    "right": ("lr", 1),
    "up": ("ud", 1),
    "down": ("ud", -1),
    "yaw_left": ("yaw", -1),
    "yaw_right": ("yaw", 1),
}


@dataclass
class PilotSession:
    host: str = "192.168.10.1"
    simulate: bool = True
    speed: int = 40
    drone: EduDrone = field(init=False)
    pressed: set[str] = field(default_factory=set)
    status: str = "未接続"
    error: str = ""
    battery: float | None = None
    height_cm: float | None = None
    video_on: bool = False
    stick_paused: bool = False
    frame: object | None = None
    _lock: threading.Lock = field(default_factory=threading.Lock)
    _worker: threading.Thread | None = field(default=None, init=False)
    _jobs: queue.Queue = field(default_factory=queue.Queue)
    _stop: threading.Event = field(default_factory=threading.Event)

    def __post_init__(self) -> None:
        self.drone = EduDrone(host=self.host, simulate=self.simulate)
        self._worker = threading.Thread(target=self._loop, name="tello-pilot", daemon=True)
        self._worker.start()

    def request(self, action: str, payload=None) -> None:
        self._jobs.put((action, payload))

    def connect(self) -> None:
        self.error = ""
        self.drone.host = self.host
        self.drone.simulate = self.simulate
        self.drone.connect()
        self.drone.arm()
        self.status = "接続済み（シミュレーション）" if self.simulate else "接続済み"

    def disconnect(self) -> None:
        self.pressed.clear()
        try:
            self.flush()
        except Exception:
            pass
        self.drone.close()
        self.video_on = False
        with self._lock:
            self.frame = None
        self.status = "切断しました"

    def shutdown(self) -> None:
        self.request("disconnect")
        self._stop.set()
        worker = self._worker
        if worker is not None and worker.is_alive() and threading.current_thread() is not worker:
            worker.join(timeout=2.0)

    def takeoff(self) -> None:
        self._require()
        want_video = self.video_on
        self.drone.takeoff()
        self.error = ""
        self.status = "飛行中"
        if want_video:
            try:
                self.set_video(True)
            except Exception as exc:
                self.video_on = False
                self.error = str(exc)
                self.status = f"飛行中（カメラ失敗: {exc}）"

    def land(self) -> None:
        self.pressed.clear()
        self.flush()
        self.drone.land()
        self.status = "着陸しました" if self.drone.is_connected else "切断しました"

    def set_speed(self, value: int) -> None:
        self.speed = max(10, min(100, int(value)))

    def press(self, name: str, down: bool) -> None:
        if name not in AXES:
            return
        if down:
            self.pressed.add(name)
        else:
            self.pressed.discard(name)

    def command(self) -> tuple[int, int, int, int]:
        acc = {"lr": 0, "fb": 0, "ud": 0, "yaw": 0}
        for name in self.pressed:
            axis, sign = AXES[name]
            acc[axis] += sign
        speed = self.speed
        return (
            _clip(acc["lr"] * speed),
            _clip(acc["fb"] * speed),
            _clip(acc["ud"] * speed),
            _clip(acc["yaw"] * speed),
        )

    def flush(self) -> tuple[int, int, int, int]:
        rc = self.command()
        if self.drone.is_connected and self.drone.is_flying and not self.stick_paused:
            self.drone.send_rc(*rc)
        return rc

    def set_video(self, enabled: bool) -> None:
        self._require()
        if enabled:
            self.drone.start_video()
            if self.simulate and self.drone.read_frame() is None:
                import numpy as np

                blank = np.zeros((480, 640, 3), dtype=np.uint8)
                blank[:] = (32, 32, 32)
                self.drone.set_sim_frame(blank)
            self.video_on = True
            self.status = "カメラ ON"
        else:
            self.drone.stop_video()
            self.video_on = False
            self.frame = None
            self.status = "カメラ OFF"

    def poll(self) -> None:
        if not self.drone.is_connected:
            return
        state = self.drone.get_state()
        self.battery = float(state.get("bat", self.drone.get_battery()))
        self.height_cm = float(state.get("h", self.drone.get_height_cm()))
        if not self.video_on:
            return
        frame = self.drone.read_frame()
        with self._lock:
            self.frame = None if frame is None else frame.copy()

    def latest_frame(self):
        with self._lock:
            frame = self.frame
            return None if frame is None else frame.copy()

    def _require(self) -> None:
        if not self.drone.is_connected:
            raise RuntimeError("先に接続してください")

    def _loop(self) -> None:
        next_poll = 0.0
        while not self._stop.is_set():
            try:
                self._drain()
                if self.drone.is_connected and not self.stick_paused:
                    self.flush()
                    now = time.monotonic()
                    if now >= next_poll:
                        self.poll()
                        next_poll = now + 0.35
            except Exception as exc:
                self.error = str(exc)
                self.status = f"エラー: {exc}"
            self._stop.wait(0.08)
        self._drain()

    def _drain(self) -> None:
        while True:
            try:
                action, payload = self._jobs.get_nowait()
            except queue.Empty:
                return
            self._run_action(action, payload)

    def _run_action(self, action: str, payload=None) -> None:
        if action == "connect":
            self.connect()
        elif action == "disconnect":
            self.disconnect()
        elif action == "takeoff":
            try:
                self.takeoff()
            except Exception as exc:
                self.error = str(exc)
                self.status = f"離陸できません: {exc}"
                return
        elif action == "land":
            self.land()
        elif action == "video_on":
            self.set_video(True)
        elif action == "video_off":
            self.set_video(False)
        elif action == "battle" and payload is not None:
            self.stick_paused = True
            self.pressed.clear()
            try:
                payload()
            finally:
                self.stick_paused = False


def _clip(value: int) -> int:
    return max(-100, min(100, int(value)))
