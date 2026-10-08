"""Fixed timestep accumulator. Render alpha is the leftover fraction of a step."""

from __future__ import annotations

import time

from .tuning import MAX_FRAME_STEPS, STEP


class FixedClock:
    def __init__(self, step: float = STEP) -> None:
        self.step = step
        self.accumulator = 0.0
        self.alpha = 0.0
        self._last = time.perf_counter()

    def begin_frame(self) -> int:
        now = time.perf_counter()
        frame = min(0.25, now - self._last)
        self._last = now
        self.accumulator += frame
        steps = 0
        while self.accumulator >= self.step and steps < MAX_FRAME_STEPS:
            steps += 1
            self.accumulator -= self.step
        if steps == MAX_FRAME_STEPS:
            self.accumulator = 0.0
        self.alpha = 0.0 if self.step <= 0 else self.accumulator / self.step
        return steps

    def reset(self) -> None:
        self.accumulator = 0.0
        self.alpha = 0.0
        self._last = time.perf_counter()
