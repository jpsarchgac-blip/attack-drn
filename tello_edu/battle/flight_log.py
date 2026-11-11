"""飛行ログ（メモリバッファ）。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class FlightLog:
    entries: list[dict[str, Any]] = field(default_factory=list)
    max_entries: int = 5000

    def append(self, **fields: Any) -> None:
        self.entries.append(fields)
        if len(self.entries) > self.max_entries:
            self.entries = self.entries[-self.max_entries :]

    def clear(self) -> None:
        self.entries.clear()
