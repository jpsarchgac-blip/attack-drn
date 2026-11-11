"""HSV キャリブレーション。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import cv2
import numpy as np


@dataclass
class CalibrationResult:
    lower: tuple[int, int, int]
    upper: tuple[int, int, int]
    sample_count: int


def calibrate_hsv_from_frames(frames: list[np.ndarray]) -> CalibrationResult:
    if not frames:
        return CalibrationResult((0, 120, 70), (10, 255, 255), 0)
    h_vals: list[int] = []
    s_vals: list[int] = []
    v_vals: list[int] = []
    for frame in frames:
        if frame is None or getattr(frame, "size", 0) == 0:
            continue
        fh, fw = frame.shape[:2]
        y0, y1 = max(0, fh // 4), max(1, (fh * 3) // 4)
        x0, x1 = max(0, fw // 4), max(1, (fw * 3) // 4)
        roi = frame[y0:y1, x0:x1]
        hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
        h, s, v = cv2.split(hsv)
        step = max(1, h.size // 500)
        h_vals.extend(h.flatten()[::step].tolist()[:500])
        s_vals.extend(s.flatten()[::step].tolist()[:500])
        v_vals.extend(v.flatten()[::step].tolist()[:500])
    if not h_vals:
        return CalibrationResult((0, 120, 70), (10, 255, 255), 0)
    def pct(arr: list[int], lo: float, hi: float) -> int:
        a = np.array(arr, dtype=np.uint8)
        return int(np.percentile(a, lo)), int(np.percentile(a, hi))

    h0, h1 = pct(h_vals, 5, 95)
    s0, s1 = pct(s_vals, 10, 90)
    v0, v1 = pct(v_vals, 10, 90)
    return CalibrationResult((h0, max(40, s0), max(40, v0)), (min(179, h1 + 5), min(255, s1), min(255, v1)), len(frames))


def calibration_to_yaml_dict(result: CalibrationResult) -> dict[str, Any]:
    return {"opponent_color_hsv": {"lower": list(result.lower), "upper": list(result.upper)}}
