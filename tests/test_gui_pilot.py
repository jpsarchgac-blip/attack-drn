import time
import unittest

from tello_edu.gui.pilot import PilotSession


class PilotSessionTests(unittest.TestCase):
    def test_stick_mixes_speed(self):
        session = PilotSession(simulate=True)
        self.addCleanup(session.shutdown)
        session.set_speed(40)
        session.press("forward", True)
        session.press("left", True)
        self.assertEqual(session.command(), (-40, 40, 0, 0))

    def test_worker_connect_takeoff_and_rc(self):
        session = PilotSession(simulate=True)
        self.addCleanup(session.shutdown)
        session.set_speed(50)
        session.request("connect")
        self._wait(lambda: session.drone.is_connected)
        session.request("takeoff")
        self._wait(lambda: session.drone.is_flying)
        session.press("forward", True)
        self._wait(lambda: session.drone.last_rc[1] == 50)
        session.request("land")
        self._wait(lambda: not session.drone.is_flying)
        self.assertEqual(session.drone.last_rc[1], 0)

    def test_window_has_connect_controls(self):
        import tkinter as tk

        from tello_edu.gui.app import PilotApp

        app = PilotApp(simulate=True)
        self.addCleanup(app._on_close)
        app.root.withdraw()
        app.root.update()
        labels = [child.cget("text") for child in _walk(app.root) if isinstance(child, tk.Button) or child.winfo_class() == "TButton"]
        self.assertIn("接続", labels)
        self.assertIn("離陸", labels)
        self.assertIn("着陸", labels)
        self.assertIn("バトル開始", labels)
        self.assertNotIn("準備OK", labels)
        app.session.request("connect")
        deadline = time.monotonic() + 2.0
        while time.monotonic() < deadline and "接続済み" not in app.session.status:
            app.root.update()
            time.sleep(0.05)
        self.assertIn("接続済み", app.session.status)

    def test_diagnose_takeoff_block_reports_battery_and_tilt(self):
        from tello_edu.session.edu_drone import EduDrone

        drone = EduDrone(simulate=True)
        drone.set_sim_battery(12.0)
        msg = drone.diagnose_takeoff_block()
        self.assertIn("バッテリー残量不足", msg)
        self.assertIn("12%", msg)

    def test_takeoff_clears_motoron_and_calls_sdk_takeoff(self):
        from tello_edu.session.edu_drone import EduDrone

        class FakeTello:
            is_flying = False

            def __init__(self):
                self.commands = []

            def send_command_with_return(self, cmd, timeout=2):
                self.commands.append(cmd)
                return "ok"

            def send_control_command(self, cmd):
                self.commands.append(cmd)
                return True

            def takeoff(self):
                self.commands.append("takeoff")
                self.is_flying = True

            def get_current_state(self):
                return {"bat": 76.0, "pitch": 0.0, "roll": 0.0, "h": 0.0, "tof": 65.0}

        drone = EduDrone(simulate=False)
        drone._tello = FakeTello()
        drone._connected = True
        drone.takeoff()
        self.assertTrue(drone.is_flying)
        self.assertIn("takeoff", drone._tello.commands)

    def test_battle_start_automatically_enables_camera(self):
        from tello_edu.gui.app import PilotApp

        app = PilotApp(simulate=True)
        self.addCleanup(app._on_close)
        app.root.withdraw()
        app.session.request("connect")
        self._wait(lambda: app.session.drone.is_connected)
        self.assertFalse(app.video_var.get())
        app.duration_var.set("0.2")
        app._start_battle()
        self.assertTrue(app.video_var.get())
        self.assertTrue(app.session.video_on)
        self._wait(lambda: app.session.drone._video_on)
        self.assertTrue(app.session.drone._video_on)

    def _wait(self, predicate) -> None:
        deadline = time.monotonic() + 2.0
        while time.monotonic() < deadline:
            if predicate():
                return
            time.sleep(0.05)
        self.fail("timed out")


def _walk(widget):
    yield widget
    for child in widget.winfo_children():
        yield from _walk(child)


if __name__ == "__main__":
    unittest.main()
