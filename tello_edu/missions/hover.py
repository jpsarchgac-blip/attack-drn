"""ホバリングミッション。"""

from __future__ import annotations

import time

from tello_edu.session.edu_drone import EduDrone


def run_hover(drone: EduDrone, seconds: float = 3.0) -> None:
    drone.connect()
    drone.arm()
    drone.takeoff()
    end = time.time() + seconds
    while time.time() < end:
        drone.send_rc(0, 0, 0, 0)
        time.sleep(0.05)
    drone.land()
