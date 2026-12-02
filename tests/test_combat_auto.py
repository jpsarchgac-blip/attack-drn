import unittest
from pathlib import Path

from tello_edu.battle.auto_battle import AutoBattleConfig, AutoBattleSession
from tello_edu.battle.combat import CombatBrain
from tello_edu.battle.common import Vec2
from tello_edu.battle.profiles import profile_from_settings
from tello_edu.battle.pursuit import PursuitController
from tello_edu.battle.settings import load_settings
from tello_edu.battle.tracker import TrackState
from tello_edu.session.edu_drone import EduDrone


class CombatAutoTests(unittest.TestCase):
    def test_combat_low_confidence_hovers(self):
        brain = CombatBrain(PursuitController())
        rc = brain.tactical_rc(Vec2(0, 0), TrackState(Vec2(1, 1), Vec2(0, 0), 0.0))
        self.assertEqual(rc.as_tuple(), (0, 0, 0, 0))

    def test_visible_target_uses_max_forward(self):
        brain = CombatBrain(PursuitController(max_speed=100))
        track = TrackState(Vec2(0, 0), Vec2(0, 0), 0.1, cx=0.0, cy=-0.5, visible=True, area_ratio=0.05)
        rc = brain.tactical_rc(Vec2(1, 1), track)
        self.assertEqual(rc.forward_backward, 100)
        self.assertGreater(rc.up_down, 0)

    def test_auto_battle_searches_toward_last_seen_side(self):
        import numpy as np

        root = Path(__file__).resolve().parents[1]
        settings = load_settings(root / "config" / "battle_settings.yaml")
        drone = EduDrone(simulate=True)
        left_blob = np.zeros((180, 240, 3), dtype=np.uint8)
        left_blob[60:120, 10:60] = (0, 220, 0)
        blank = np.zeros((180, 240, 3), dtype=np.uint8)
        frames = [left_blob, blank, blank]

        def next_frame():
            return frames.pop(0) if frames else blank

        sink_frames = []
        session = AutoBattleSession(
            drone=drone,
            settings=settings,
            profile=profile_from_settings(settings),
            config=AutoBattleConfig(max_loops=3, loop_hz=100.0, marker="green"),
            frame_source=next_frame,
            frame_sink=sink_frames.append,
        )
        session.run()
        self.assertEqual(len(sink_frames), 3)
        last_rc = session.log.entries[-1]["rc"]
        self.assertLess(last_rc[3], 0)

    def test_auto_battle_applies_counter_pitch_brake_on_target_loss(self):
        import numpy as np

        root = Path(__file__).resolve().parents[1]
        settings = load_settings(root / "config" / "battle_settings.yaml")
        drone = EduDrone(simulate=True)
        green = np.zeros((180, 240, 3), dtype=np.uint8)
        green[40:140, 70:170] = (0, 220, 0)
        blank = np.zeros((180, 240, 3), dtype=np.uint8)
        # 5フレーム緑を見せて前進加速させた後、見失わせる
        seq = [green, green, green, green, green, blank, blank, blank, blank, blank, blank]

        def next_frame():
            return seq.pop(0) if seq else blank

        session = AutoBattleSession(
            drone=drone,
            settings=settings,
            profile=profile_from_settings(settings),
            config=AutoBattleConfig(max_loops=11, loop_hz=100.0, marker="green"),
            frame_source=next_frame,
        )
        session.run()
        fbs = [entry["forward"] for entry in session.log.entries]
        # 見えている間は正の前進、見失った直後(index 5)は即座に負のカウンターピッチ制動になり、最後は 0 に戻る
        self.assertGreaterEqual(fbs[4], 50)
        self.assertLess(fbs[5], 0)
        self.assertEqual(fbs[-1], 0)

    def test_two_stage_search_switches_from_fast_turn_to_precision_scan(self):
        root = Path(__file__).resolve().parents[1]
        settings = load_settings(root / "config" / "battle_settings.yaml")
        drone = EduDrone(simulate=True)
        session = AutoBattleSession(
            drone=drone,
            settings=settings,
            profile=profile_from_settings(settings),
            config=AutoBattleConfig(fast_search_window_s=1.0, precision_search_yaw_ratio=0.65),
        )
        # 見失い直後 (0.3秒) は最高速 100、1.0秒経過後 (1.5秒) は精密スキャン 65
        self.assertEqual(session._search_yaw_command(1, 0.3), 100)
        self.assertEqual(session._search_yaw_command(-1, 0.3), -100)
        self.assertEqual(session._search_yaw_command(1, 1.5), 65)
        self.assertEqual(session._search_yaw_command(-1, 1.5), -65)

    def test_auto_battle_camera_ram(self):
        import numpy as np

        root = Path(__file__).resolve().parents[1]
        settings = load_settings(root / "config" / "battle_settings.yaml")
        drone = EduDrone(simulate=True)
        frame = np.zeros((180, 240, 3), dtype=np.uint8)
        frame[60:120, 90:150] = (0, 220, 0)
        drone.set_sim_frame(frame)
        session = AutoBattleSession(
            drone=drone,
            settings=settings,
            profile=profile_from_settings(settings),
            config=AutoBattleConfig(max_loops=10, loop_hz=100.0, marker="green"),
        )
        result = session.run()
        self.assertTrue(result.get("saw_frame"))
        forwards = [entry["forward"] for entry in session.log.entries]
        self.assertTrue(any(value >= 90 for value in forwards))

    def test_auto_battle_simulation(self):
        root = Path(__file__).resolve().parents[1]
        settings = load_settings(root / "config" / "battle_settings.yaml")
        drone = EduDrone(simulate=True)
        session = AutoBattleSession(
            drone=drone,
            settings=settings,
            profile=profile_from_settings(settings),
            config=AutoBattleConfig(max_loops=2, loop_hz=100.0),
        )
        result = session.run()
        self.assertIn(result["status"], ("completed", "landed", "aborted"))

    def test_auto_battle_land_on_bad_battery(self):
        root = Path(__file__).resolve().parents[1]
        settings = load_settings(root / "config" / "battle_settings.yaml")
        drone = EduDrone(simulate=True)
        drone.set_sim_battery(5.0)
        session = AutoBattleSession(
            drone=drone,
            settings=settings,
            profile=profile_from_settings(settings),
            config=AutoBattleConfig(max_loops=5, loop_hz=100.0),
        )
        result = session.run()
        self.assertEqual(result["status"], "landed")


if __name__ == "__main__":
    unittest.main()
