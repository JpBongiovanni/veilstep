"""Follow camera. Deadzone, eased look-ahead, then clamp to the room."""

from __future__ import annotations

import math

from ..geom import Rect
from ..tuning import CAM_DEADZONE_X, CAM_DEADZONE_Y, CAM_LOOKAHEAD, CAM_LOOKAHEAD_RESPONSE


class Camera:
    def __init__(self) -> None:
        self.x = 0.0
        self.y = 0.0
        self.prev_x = 0.0
        self.prev_y = 0.0
        self.look = 0.0

    def snap(self, focus_x: float, focus_y: float, facing: int, bounds: Rect, view_w: int, view_h: int) -> None:
        self.look = facing * CAM_LOOKAHEAD
        self.x = focus_x + self.look - view_w / 2
        self.y = focus_y - view_h / 2
        self._clamp(bounds, view_w, view_h)
        self.prev_x = self.x
        self.prev_y = self.y

    def tick(
        self,
        focus_x: float,
        focus_y: float,
        facing: int,
        bounds: Rect,
        view_w: int,
        view_h: int,
        dt: float,
    ) -> None:
        self.prev_x = self.x
        self.prev_y = self.y
        target = facing * CAM_LOOKAHEAD
        blend = 1.0 - math.exp(-CAM_LOOKAHEAD_RESPONSE * dt)
        self.look += (target - self.look) * blend
        center_x = self.x + view_w / 2
        center_y = self.y + view_h / 2
        dx = (focus_x + self.look) - center_x
        dy = focus_y - center_y
        if abs(dx) > CAM_DEADZONE_X:
            self.x += dx - math.copysign(CAM_DEADZONE_X, dx)
        if abs(dy) > CAM_DEADZONE_Y:
            self.y += dy - math.copysign(CAM_DEADZONE_Y, dy)
        self._clamp(bounds, view_w, view_h)

    def _clamp(self, bounds: Rect, view_w: int, view_h: int) -> None:
        max_x = max(bounds.x, bounds.right - view_w)
        max_y = max(bounds.y, bounds.bottom - view_h)
        self.x = min(max(self.x, bounds.x), max_x)
        self.y = min(max(self.y, bounds.y), max_y)

    def origin(self, alpha: float) -> tuple[int, int]:
        x = self.prev_x + (self.x - self.prev_x) * alpha
        y = self.prev_y + (self.y - self.prev_y) * alpha
        return round(x), round(y)
