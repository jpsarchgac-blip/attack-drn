"""前方カメラの HSV 色マーカー検出。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import cv2
import numpy as np

from tello_edu.battle.common import Vec2


MARKER_RANGES: dict[str, tuple[tuple[tuple[int, int, int], tuple[int, int, int]], ...]] = {
    "red": (
        ((0, 90, 60), (12, 255, 255)),
        ((168, 90, 60), (179, 255, 255)),
    ),
    "green": (((35, 60, 50), (90, 255, 255)),),
    "blue": (((95, 80, 50), (135, 255, 255)),),
}


@dataclass
class Detection:
    center_norm: Vec2
    area: float
    area_ratio: float
    cx: float
    cy: float
    bbox: tuple[int, int, int, int]


class ColorDetector:
    def __init__(
        self,
        ranges: tuple[tuple[tuple[int, int, int], tuple[int, int, int]], ...] | tuple[int, int, int],
        upper: tuple[int, int, int] | None = None,
    ) -> None:
        if upper is not None:
            ranges = ((ranges, upper),)  # type: ignore[assignment]
        if not ranges:
            raise ValueError("HSV 範囲が空です")
        self.ranges = ranges  # type: ignore[assignment]
        self.lower = np.array(ranges[0][0], dtype=np.uint8)
        self.upper = np.array(ranges[0][1], dtype=np.uint8)
        self.min_area_ratio = 0.002

    @classmethod
    def for_marker(cls, marker: str) -> "ColorDetector":
        key = marker.strip().lower()
        if key not in MARKER_RANGES:
            raise ValueError(f"マーカーは {', '.join(MARKER_RANGES)} のいずれかです")
        return cls(MARKER_RANGES[key])

    @classmethod
    def from_settings(cls, battle: dict[str, Any]) -> "ColorDetector":
        marker = str(battle.get("marker", "green")).strip().lower()
        hsv = battle.get("opponent_color_hsv") or {}
        if "lower" in hsv and "upper" in hsv and not battle.get("use_marker_presets", True):
            return cls((((int(hsv["lower"][0]), int(hsv["lower"][1]), int(hsv["lower"][2])),
                         (int(hsv["upper"][0]), int(hsv["upper"][1]), int(hsv["upper"][2]))),))
        if marker in MARKER_RANGES:
            return cls.for_marker(marker)
        lower = tuple(int(v) for v in hsv.get("lower", [35, 60, 50]))
        upper = tuple(int(v) for v in hsv.get("upper", [90, 255, 255]))
        return cls(((lower, upper),))

    def detect(self, frame_bgr: np.ndarray) -> Detection | None:
        if frame_bgr is None or getattr(frame_bgr, "size", 0) == 0:
            return None
        h, w = frame_bgr.shape[:2]
        hsv = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2HSV)
        mask = np.zeros(hsv.shape[:2], dtype=np.uint8)
        for lower, upper in self.ranges:
            mask = cv2.bitwise_or(
                mask,
                cv2.inRange(hsv, np.array(lower, dtype=np.uint8), np.array(upper, dtype=np.uint8)),
            )
        mask = cv2.erode(mask, None, iterations=1)
        mask = cv2.dilate(mask, None, iterations=2)
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not contours:
            return None
        frame_area = float(h * w)
        best = None
        best_area = 0.0
        for contour in contours:
            area = float(cv2.contourArea(contour))
            if area / frame_area < self.min_area_ratio:
                continue
            if area > best_area:
                best = contour
                best_area = area
        if best is None:
            return None
        x, y, bw, bh = cv2.boundingRect(best)
        cx_px = x + bw / 2.0
        cy_px = y + bh / 2.0
        return Detection(
            center_norm=Vec2(cx_px / w, cy_px / h),
            area=best_area,
            area_ratio=best_area / frame_area,
            cx=(cx_px / w - 0.5) * 2.0,
            cy=(cy_px / h - 0.5) * 2.0,
            bbox=(x, y, bw, bh),
        )
