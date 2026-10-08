"""Session flags. Wall cling stays available until the shrine gate exists."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Session:
    wall_cling_unlocked: bool = True
    rooms_cleared: int = 0
