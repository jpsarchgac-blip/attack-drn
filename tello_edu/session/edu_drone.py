"""Tello EDU セッション（djitellopy ラッパ + シミュレーション）。"""

from __future__ import annotations

import socket
import time
from dataclasses import dataclass, field
from typing import Any


def _local_ip_for_host(host: str) -> str:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect((host, 8889))
        return str(s.getsockname()[0])
    except Exception:
        return ""
    finally:
        s.close()


@dataclass
class EduDrone:
    host: str = "192.168.10.1"
    simulate: bool = True
    _armed: bool = field(default=False, init=False)
    _flying: bool = field(default=False, init=False)
    _battery: float = field(default=100.0, init=False)
    _height_cm: int = field(default=0, init=False)
    _tello: Any = field(default=None, init=False)
    _reader: Any = field(default=None, init=False)
    _video_on: bool = field(default=False, init=False)
    _sim_frame: Any = field(default=None, init=False)
    _connected: bool = field(default=False, init=False)
    last_rc: tuple[int, int, int, int] = field(default=(0, 0, 0, 0), init=False)

    @property
    def is_armed(self) -> bool:
        return self._armed

    @property
    def is_connected(self) -> bool:
        return self._connected

    @property
    def is_flying(self) -> bool:
        return self._flying

    def connect(self) -> None:
        if self.simulate:
            self._connected = True
            return
        if self.host == "192.168.10.1":
            local_ip = _local_ip_for_host(self.host)
            if local_ip and not local_ip.startswith("192.168.10."):
                raise RuntimeError(
                    f"PCのWi-FiがTello(TELLO-xxxxxx)につながっていません（現在のPC IP: {local_ip}）。"
                    "WindowsのWi-Fi設定からTELLO-xxxxxxを選び直してください"
                )
        from djitellopy import Tello

        if self._tello is None:
            self._tello = Tello(self.host, retry_count=1)
        else:
            self._tello.address = (self.host, Tello.CONTROL_UDP_PORT)
        old_timeout = Tello.RESPONSE_TIMEOUT
        Tello.RESPONSE_TIMEOUT = 3
        try:
            self._tello.connect()
        except Exception as exc:
            raise RuntimeError(
                f"Tello({self.host})から応答がありません。Telloの電源が入っているか、"
                f"PCのWi-FiがTELLO-xxxxxxに接続されているか確認してください ({exc})"
            ) from exc
        finally:
            Tello.RESPONSE_TIMEOUT = old_timeout
        self._connected = True

    def close(self) -> None:
        try:
            if self._flying:
                self.land()
        except Exception:
            self._flying = False
        self.stop_video()
        if not self.simulate and self._tello is not None:
            try:
                self._tello.end()
            except Exception:
                pass
        self._tello = None
        self._armed = False
        self._connected = False

    def arm(self) -> None:
        self._armed = True

    def diagnose_takeoff_block(self) -> str:
        """離陸拒否時に機体ステータスから原因を診断する。"""
        state = self.get_state()
        reasons: list[str] = []
        bat = state.get("bat")
        if bat is not None:
            bat_f = float(bat)
            if bat_f <= 20:
                reasons.append(f"バッテリー残量不足({bat_f:.0f}%: 充電してください)")
        pitch = float(state.get("pitch", 0.0))
        roll = float(state.get("roll", 0.0))
        if abs(pitch) >= 10.0 or abs(roll) >= 10.0:
            reasons.append(f"機体が傾いています(pitch={pitch:.0f}°, roll={roll:.0f}°: 平らな床に置いてください)")
        templ = state.get("templ")
        temph = state.get("temph")
        temp = float(temph if temph is not None else (templ if templ is not None else 0.0))
        if temp >= 75.0:
            reasons.append(f"機体が高温です({temp:.0f}℃: 一度電源を切って2〜3分冷ますかプロペラで送風してください)")
        summary = f"bat={bat}% pitch={pitch:.0f}° roll={roll:.0f}°"
        if temp > 0:
            summary += f" temp={temp:.0f}℃"
        if reasons:
            return f"{' / '.join(reasons)} [{summary}]"
        return (
            f"機体側が離陸を拒否しました [{summary}] — "
            "プロペラの向き(A/B配置)・ガード干渉・床の明るさを確認してください"
        )

    def takeoff(self) -> None:
        if self._flying:
            return
        if not self.simulate and self._tello is not None:
            state = self.get_state()
            bat = state.get("bat")
            if bat is not None and 0 < float(bat) <= 15:
                raise RuntimeError(self.diagnose_takeoff_block())
            # streamon や motoron が残っていると takeoff が error になるため確実に解除する
            if self._video_on:
                try:
                    self.stop_video()
                except Exception:
                    self._video_on = False
                    self._reader = None
                time.sleep(0.3)
            try:
                self._tello.send_command_with_return("motoroff", timeout=2)
            except Exception:
                pass
            time.sleep(0.3)
            try:
                self._tello.send_control_command("command")
            except Exception:
                pass
            time.sleep(0.3)
            try:
                self._tello.takeoff()
            except Exception as first_exc:
                diag = self.diagnose_takeoff_block()
                raise RuntimeError(f"{diag} ({first_exc})") from first_exc
        self._flying = True
        self._height_cm = 80

    def set_sdk_speed(self, cm_s: int) -> None:
        if not self.simulate and self._tello is not None:
            self._tello.set_speed(int(cm_s))

    def land(self) -> None:
        if not self._flying:
            return
        self.send_rc(0, 0, 0, 0)
        if not self.simulate and self._tello is not None and self._flying:
            self._tello.land()
        self._flying = False
        self._height_cm = 0

    def start_video(self) -> None:
        """前方カメラを開始する。未接続の実機では例外になる。"""
        if self.simulate:
            self._video_on = True
            return
        if self._tello is None:
            raise RuntimeError("カメラを使う前に connect してください")
        try:
            self._tello.streamon()
        except Exception:
            time.sleep(0.3)
            self._tello.streamon()
        self._reader = self._tello.get_frame_read()
        self._video_on = True

    def read_frame(self):
        if self.simulate:
            return self._sim_frame
        if not self._video_on or self._reader is None:
            return None
        frame = self._reader.frame
        if frame is None:
            return None
        return frame

    def set_sim_frame(self, frame) -> None:
        self._sim_frame = frame

    def stop_video(self) -> None:
        self._video_on = False
        self._reader = None
        if not self.simulate and self._tello is not None:
            try:
                self._tello.streamoff()
            except Exception:
                pass

    def send_rc(self, lr: int, fb: int, ud: int, yaw: int) -> None:
        self.last_rc = (int(lr), int(fb), int(ud), int(yaw))
        if not self.simulate and self._tello is not None:
            self._tello.send_rc_control(*self.last_rc)

    def get_height_cm(self) -> int:
        if not self.simulate and self._tello is not None:
            from tello_edu.battle.tello_codec import effective_height_cm_from_state

            state = self.get_state()
            return int(round(effective_height_cm_from_state(state, float(self._height_cm))))
        return self._height_cm

    def get_battery(self) -> float:
        if not self.simulate and self._tello is not None:
            return float(self._tello.get_battery())
        return self._battery

    def get_state(self) -> dict[str, float]:
        if not self.simulate and self._tello is not None:
            return dict(self._tello.get_current_state())
        return {
            "pitch": 0.0,
            "roll": 0.0,
            "yaw": 0.0,
            "h": float(self._height_cm),
            "tof": 80.0,
            "bat": float(self._battery),
        }

    def set_sim_battery(self, pct: float) -> None:
        self._battery = pct

    def set_sim_height_cm(self, cm: int) -> None:
        self._height_cm = cm
