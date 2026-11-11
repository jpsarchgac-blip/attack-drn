"""2D 定数速度カルマンフィルタ。"""

from __future__ import annotations

import numpy as np


class Kalman2D:
    def __init__(self) -> None:
        self.x = np.zeros((4, 1), dtype=float)
        self.P = np.eye(4) * 500.0
        self.F = np.array(
            [[1, 0, 1, 0], [0, 1, 0, 1], [0, 0, 1, 0], [0, 0, 0, 1]], dtype=float
        )
        self.H = np.array([[1, 0, 0, 0], [0, 1, 0, 0]], dtype=float)
        self.R = np.eye(2) * 10.0
        self.Q = np.eye(4) * 0.05
        self.initialized = False

    def predict(self) -> tuple[float, float]:
        self.x = self.F @ self.x
        self.P = self.F @ self.P @ self.F.T + self.Q
        return float(self.x[0, 0]), float(self.x[1, 0])

    def update(self, zx: float, zy: float) -> tuple[float, float]:
        z = np.array([[zx], [zy]], dtype=float)
        if not self.initialized:
            self.x[0, 0] = zx
            self.x[1, 0] = zy
            self.initialized = True
        y = z - self.H @ self.x
        S = self.H @ self.P @ self.H.T + self.R
        K = self.P @ self.H.T @ np.linalg.inv(S)
        self.x = self.x + K @ y
        self.P = (np.eye(4) - K @ self.H) @ self.P
        return float(self.x[0, 0]), float(self.x[1, 0])

    @property
    def velocity(self) -> tuple[float, float]:
        return float(self.x[2, 0]), float(self.x[3, 0])
