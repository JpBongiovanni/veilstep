"""Kinematic body. X is resolved before Y. Speeds are pixels per second."""

from __future__ import annotations

import math

from ..geom import Rect, overlaps


def approach(current: float, target: float, accel: float, dt: float) -> float:
    delta = target - current
    max_step = accel * dt
    if abs(delta) <= max_step:
        return target
    return current + math.copysign(max_step, delta)


class Body:
    def __init__(self, x: float, y: float, w: float, h: float) -> None:
        self.x = x
        self.y = y
        self.w = w
        self.h = h
        self.vx = 0.0
        self.vy = 0.0
        self.facing = 1
        self.on_ground = False
        self.on_wall = 0
        self.prev_x = x
        self.prev_y = y

    @property
    def rect(self) -> Rect:
        return Rect(self.x, self.y, self.w, self.h)

    @property
    def bottom(self) -> float:
        return self.y + self.h

    @property
    def right(self) -> float:
        return self.x + self.w

    def snap_previous(self) -> None:
        self.prev_x = self.x
        self.prev_y = self.y

    def integrate(self, solids: list[Rect], dt: float) -> None:
        self.prev_x = self.x
        self.prev_y = self.y
        self.on_ground = False
        self.on_wall = 0

        self.x += self.vx * dt
        for solid in solids:
            if self.bottom <= solid.y + 2.0 and self.vy >= 0:
                continue
            if not overlaps(self.rect, solid):
                continue
            if self.vx > 0:
                self.x = solid.x - self.w
                self.on_wall = 1
                self.vx = 0.0
            elif self.vx < 0:
                self.x = solid.right
                self.on_wall = -1
                self.vx = 0.0

        self.y += self.vy * dt
        for solid in solids:
            if not overlaps(self.rect, solid):
                continue
            if self.vy > 0 or self.prev_y + self.h <= solid.y + 0.5:
                self.y = solid.y - self.h
                self.vy = 0.0
                self.on_ground = True
            elif self.vy < 0:
                self.y = solid.bottom
                self.vy = 0.0

        self._probe_ground(solids)
        self._probe_walls(solids)

    def _probe_ground(self, solids: list[Rect]) -> None:
        probe = Rect(self.x + 1.0, self.y + self.h, max(1.0, self.w - 2.0), 1.5)
        best: Rect | None = None
        for solid in solids:
            if not overlaps(probe, solid):
                continue
            if solid.y < self.y + self.h - 2.0:
                continue
            if best is None or solid.y < best.y:
                best = solid
        if best is None:
            return
        self.on_ground = True
        if self.vy >= 0:
            self.vy = 0.0
            self.y = best.y - self.h

    def _probe_walls(self, solids: list[Rect]) -> None:
        inset = 4.0
        height = self.h - inset * 2
        if height <= 1:
            return
        left = Rect(self.x - 1.0, self.y + inset, 1.0, height)
        right = Rect(self.x + self.w, self.y + inset, 1.0, height)
        hit_left = any(overlaps(left, solid) for solid in solids)
        hit_right = any(overlaps(right, solid) for solid in solids)
        if hit_right and not hit_left:
            self.on_wall = 1
        elif hit_left and not hit_right:
            self.on_wall = -1
        elif hit_left and hit_right and self.on_wall == 0:
            self.on_wall = self.facing
