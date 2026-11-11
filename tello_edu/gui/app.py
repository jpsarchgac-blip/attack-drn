"""Tello の接続と操縦ウィンドウ。"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from tello_edu.gui.battle_ctl import BattleController
from tello_edu.gui.pilot import PilotSession

KEY_MAP = {
    "w": "forward",
    "s": "back",
    "a": "left",
    "d": "right",
    "Up": "forward",
    "Down": "back",
    "Left": "left",
    "Right": "right",
    "r": "up",
    "f": "down",
    "q": "yaw_left",
    "e": "yaw_right",
}


class PilotApp:
    def __init__(self, host: str = "192.168.10.1", simulate: bool = True) -> None:
        self.session = PilotSession(host=host or "192.168.10.1", simulate=simulate)
        self.battle = BattleController(self.session)
        self.root = tk.Tk()
        self.root.title("Tello EDU 操縦")
        self.root.geometry("980x700")
        self.root.minsize(860, 620)
        self._keys: set[str] = set()
        self._photo = None
        self._build()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.after(100, self._refresh)

    def _build(self) -> None:
        self.root.columnconfigure(1, weight=1)
        self.root.rowconfigure(0, weight=1)

        side = ttk.Frame(self.root, padding=12)
        side.grid(row=0, column=0, sticky="nsw")
        video = ttk.Frame(self.root, padding=12)
        video.grid(row=0, column=1, sticky="nsew")
        video.rowconfigure(0, weight=1)
        video.columnconfigure(0, weight=1)

        ttk.Label(side, text="接続", font=("", 12, "bold")).grid(row=0, column=0, columnspan=2, sticky="w")
        ttk.Label(side, text="直接接続").grid(row=1, column=0, sticky="w", pady=4)
        self.host_var = tk.StringVar(value="192.168.10.1")
        ttk.Entry(side, textvariable=self.host_var, width=18).grid(row=1, column=1, sticky="ew")
        ttk.Label(side, text="PC を TELLO-xxxxxx の Wi-Fi に接続してから押します", wraplength=280).grid(
            row=2, column=0, columnspan=2, sticky="w"
        )
        self.real_var = tk.BooleanVar(value=not self.session.simulate)
        ttk.Checkbutton(side, text="実機に接続する", variable=self.real_var).grid(
            row=3, column=0, columnspan=2, sticky="w", pady=4
        )
        buttons = ttk.Frame(side)
        buttons.grid(row=4, column=0, columnspan=2, sticky="ew", pady=6)
        ttk.Button(buttons, text="接続", command=self._connect).pack(side="left", padx=(0, 6))
        ttk.Button(buttons, text="切断", command=self._disconnect).pack(side="left")

        self.status_var = tk.StringVar(value="未接続")
        ttk.Label(side, textvariable=self.status_var, wraplength=280).grid(
            row=5, column=0, columnspan=2, sticky="w", pady=4
        )

        ttk.Separator(side).grid(row=6, column=0, columnspan=2, sticky="ew", pady=8)
        ttk.Label(side, text="飛行", font=("", 12, "bold")).grid(row=7, column=0, columnspan=2, sticky="w")
        flight = ttk.Frame(side)
        flight.grid(row=8, column=0, columnspan=2, sticky="ew", pady=6)
        ttk.Button(flight, text="離陸", command=self._takeoff).pack(side="left", padx=(0, 6))
        ttk.Button(flight, text="着陸", command=self._land).pack(side="left", padx=(0, 6))
        ttk.Button(flight, text="停止", command=self._hover).pack(side="left")

        ttk.Label(side, text="速度").grid(row=9, column=0, sticky="w", pady=(8, 0))
        self.speed_var = tk.IntVar(value=self.session.speed)
        speed = ttk.Scale(
            side,
            from_=10,
            to=100,
            orient="horizontal",
            variable=self.speed_var,
            command=self._on_speed,
        )
        speed.grid(row=9, column=1, sticky="ew")
        self.speed_label = ttk.Label(side, text="40")
        self.speed_label.grid(row=10, column=1, sticky="w")

        pad = ttk.Frame(side)
        pad.grid(row=11, column=0, columnspan=2, pady=10)
        self._hold_button(pad, "前進", "forward").grid(row=0, column=1, padx=3, pady=3)
        self._hold_button(pad, "左", "left").grid(row=1, column=0, padx=3, pady=3)
        self._hold_button(pad, "後退", "back").grid(row=1, column=1, padx=3, pady=3)
        self._hold_button(pad, "右", "right").grid(row=1, column=2, padx=3, pady=3)
        self._hold_button(pad, "上昇", "up").grid(row=2, column=0, padx=3, pady=3)
        self._hold_button(pad, "下降", "down").grid(row=2, column=1, padx=3, pady=3)
        self._hold_button(pad, "左旋回", "yaw_left").grid(row=3, column=0, padx=3, pady=3)
        self._hold_button(pad, "右旋回", "yaw_right").grid(row=3, column=2, padx=3, pady=3)

        ttk.Label(
            side,
            text="キー: WASD / 矢印 移動、R/F 上下、Q/E 旋回、Space 停止、T 離陸、L 着陸",
            wraplength=280,
        ).grid(row=12, column=0, columnspan=2, sticky="w", pady=8)

        self.video_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(side, text="カメラを表示", variable=self.video_var, command=self._toggle_video).grid(
            row=13, column=0, columnspan=2, sticky="w"
        )

        ttk.Separator(side).grid(row=14, column=0, columnspan=2, sticky="ew", pady=8)
        ttk.Label(side, text="単独バトル", font=("", 12, "bold")).grid(row=15, column=0, columnspan=2, sticky="w")
        ttk.Label(side, text="このPCのカメラだけで相手色を追います", wraplength=280).grid(
            row=16, column=0, columnspan=2, sticky="w"
        )
        ttk.Label(side, text="マーカー").grid(row=17, column=0, sticky="w")
        self.marker_var = tk.StringVar(value="green")
        ttk.Combobox(side, textvariable=self.marker_var, values=("green", "red", "blue"), width=8, state="readonly").grid(
            row=17, column=1, sticky="w"
        )
        ttk.Label(side, text="秒数").grid(row=18, column=0, sticky="w")
        self.duration_var = tk.StringVar(value="45")
        ttk.Entry(side, textvariable=self.duration_var, width=8).grid(row=18, column=1, sticky="w")
        self.risk_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(side, text="危険を了解して実機バトルする", variable=self.risk_var).grid(
            row=19, column=0, columnspan=2, sticky="w"
        )
        fight = ttk.Frame(side)
        fight.grid(row=20, column=0, columnspan=2, sticky="ew", pady=6)
        ttk.Button(fight, text="バトル開始", command=self._start_battle).pack(side="left", padx=(0, 6))
        ttk.Button(fight, text="バトル停止", command=self._stop_battle).pack(side="left")
        self.battle_var = tk.StringVar(value="接続後に開始できます")
        ttk.Label(side, textvariable=self.battle_var, wraplength=280).grid(
            row=21, column=0, columnspan=2, sticky="w"
        )

        self.video_label = ttk.Label(video, text="映像は接続後に表示できます", anchor="center")
        self.video_label.grid(row=0, column=0, sticky="nsew")

        self.root.bind("<KeyPress>", self._key_press)
        self.root.bind("<KeyRelease>", self._key_release)

    def _hold_button(self, parent: ttk.Frame, text: str, name: str) -> ttk.Button:
        button = ttk.Button(parent, text=text)
        button.bind("<ButtonPress-1>", lambda _e: self.session.press(name, True))
        button.bind("<ButtonRelease-1>", lambda _e: self.session.press(name, False))
        return button

    def _connect(self) -> None:
        self.session.host = self.host_var.get().strip() or "192.168.10.1"
        self.host_var.set(self.session.host)
        self.session.simulate = not self.real_var.get()
        self.session.drone.host = self.session.host
        self.session.drone.simulate = self.session.simulate
        self.session.status = "接続しています…"
        self.session.request("connect")

    def _disconnect(self) -> None:
        self.session.request("disconnect")

    def _takeoff(self) -> None:
        self.session.request("takeoff")

    def _land(self) -> None:
        self.session.request("land")

    def _hover(self) -> None:
        self.session.pressed.clear()
        self._keys.clear()
        try:
            self.session.flush()
        except Exception as exc:
            self.session.error = str(exc)

    def _on_speed(self, _value: str) -> None:
        speed = int(float(self.speed_var.get()))
        self.session.set_speed(speed)
        self.speed_label.configure(text=str(speed))

    def _toggle_video(self) -> None:
        self.session.request("video_on" if self.video_var.get() else "video_off")

    def _key_press(self, event: tk.Event) -> None:
        if event.keysym == "space":
            self._hover()
            return
        if event.keysym in ("t", "T"):
            self._takeoff()
            return
        if event.keysym in ("l", "L"):
            self._land()
            return
        if event.keysym in ("b", "B"):
            self._start_battle()
            return
        name = KEY_MAP.get(event.keysym)
        if name is None or event.keysym in self._keys:
            return
        self._keys.add(event.keysym)
        self.session.press(name, True)

    def _key_release(self, event: tk.Event) -> None:
        name = KEY_MAP.get(event.keysym)
        if name is None:
            return
        self._keys.discard(event.keysym)
        self.session.press(name, False)

    def _refresh(self) -> None:
        text = self.session.status
        if self.session.battery is not None:
            text += f"\nバッテリー {self.session.battery:.0f}%"
        if self.session.height_cm is not None:
            text += f"  高度 {self.session.height_cm:.0f} cm"
        rc = self.session.command()
        text += f"\nRC 左右{rc[0]} 前後{rc[1]} 上下{rc[2]} 旋回{rc[3]}"
        if self.session.error and self.session.error not in text:
            text += f"\n{self.session.error}"
        self.status_var.set(text)
        if self.battle.running:
            self.battle_var.set("単独バトル実行中")
        elif self.battle.result:
            status = self.battle.result.get("status")
            reason = self.battle.result.get("reason") or ""
            self.battle_var.set(f"終了: {status}" + (f"（{reason}）" if reason else ""))
        self._draw_frame()
        if self.root.winfo_exists():
            self.root.after(100, self._refresh)

    def _draw_frame(self) -> None:
        frame = self.session.latest_frame()
        if frame is None:
            return
        try:
            import cv2
            from PIL import Image, ImageTk
        except Exception:
            return
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        rgb = cv2.resize(rgb, (640, 480))
        image = Image.fromarray(rgb)
        self._photo = ImageTk.PhotoImage(image=image)
        self.video_label.configure(image=self._photo, text="")

    def _start_battle(self) -> None:
        error = self.battle.start(self.marker_var.get(), self._duration(), self.risk_var.get())
        if error:
            self.session.error = error
            self.session.status = error
            self.battle_var.set(error)
        else:
            self.video_var.set(True)
            self.battle_var.set("単独バトルを開始しました")

    def _stop_battle(self) -> None:
        self.battle.stop()
        self.battle_var.set("停止しています")

    def _duration(self) -> float:
        try:
            return max(15.0, min(120.0, float(self.duration_var.get())))
        except ValueError:
            return 45.0

    def _on_close(self) -> None:
        try:
            self.battle.stop()
            self.session.shutdown()
        finally:
            self.root.destroy()

    def run(self) -> None:
        self.root.mainloop()


def main(host: str = "192.168.10.1", simulate: bool = True) -> None:
    PilotApp(host=host, simulate=simulate).run()
