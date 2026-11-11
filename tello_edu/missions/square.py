"""正方形飛行ミッション（チャンク移動）。"""

from __future__ import annotations

import time

from tello_edu.session.edu_drone import EduDrone


def _leg(drone: EduDrone, fb: int, lr: int, duration: float, speed: int = 40) -> None:
    fb = max(-speed, min(speed, fb))
    lr = max(-speed, min(speed, lr))
    end = time.time() + duration
    while time.time() < end:
        drone.send_rc(lr, fb, 0, 0)
        time.sleep(0.05)
    drone.send_rc(0, 0, 0, 0)
    time.sleep(0.3)


def run_square(drone: EduDrone, leg_s: float = 1.0, speed: int = 40) -> None:
    drone.connect()
    drone.arm()
    drone.takeoff()
    time.sleep(1.0)
    for fb, lr in [(speed, 0), (0, speed), (-speed, 0), (0, -speed)]:
        _leg(drone, fb, lr, leg_s, speed)
    drone.land()
