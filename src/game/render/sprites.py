"""Animation player plus the placeholder blade-bearer. A real sheet replaces the pose."""

from __future__ import annotations

import pygame

from ..services.assets import AssetCatalog
from . import palette as P


class AnimationPlayer:
    def __init__(self, catalog: AssetCatalog) -> None:
        self.catalog = catalog
        self.anim_id = ""
        self.frame = 0
        self.time = 0.0

    def set(self, anim_id: str) -> None:
        if anim_id != self.anim_id:
            self.anim_id = anim_id
            self.frame = 0
            self.time = 0.0

    def tick(self, step: float) -> None:
        clip = self.catalog.clip(self.anim_id)
        if clip is None or clip.fps <= 0 or clip.count <= 0:
            return
        self.time += step
        duration = 1.0 / clip.fps
        while self.time >= duration:
            self.time -= duration
            nxt = self.frame + 1
            if nxt >= clip.count:
                if clip.loop:
                    self.frame = 0
                else:
                    self.frame = clip.count - 1
                    self.time = 0.0
                    break
            else:
                self.frame = nxt

    def surface(self) -> pygame.Surface | None:
        return self.catalog.frame_surface(self.anim_id, self.frame)


def _px(left: int, local: int, facing: int) -> int:
    if facing >= 0:
        return left + local
    return left + 48 - local


def draw_bearer(
    surf: pygame.Surface,
    x: float,
    y: float,
    w: float,
    h: float,
    facing: int,
    pose: str,
    frame: int,
    invulnerable: bool,
) -> None:
    """Draw a 48px mortal: cloak, short leaf-blade, cracked gold seal. Facing follows input."""
    cx = round(x + w / 2)
    feet = round(y + h)
    left = cx - 24
    top = feet - 48
    sign = 1 if facing >= 0 else -1

    def X(local: float) -> int:
        return _px(left, int(local), sign)

    def poly(color: tuple[int, int, int], pts: list[tuple[float, float]]) -> None:
        pygame.draw.polygon(surf, color, [(X(px_), top + int(py)) for px_, py in pts])

    bob = (frame % 4) - 1 if pose == "idle" else 0
    tuck = 0
    hem = 44
    hood_y = 14
    if pose == "jump":
        tuck = 8
        hem = 36
        hood_y = 16
    elif pose == "fall":
        hem = 46
        hood_y = 12
        tuck = -2
    elif pose == "roll":
        roll_poly(surf, left, top, sign, frame, invulnerable)
        return
    elif pose == "wall":
        wall_pose(surf, left, top, sign, frame, invulnerable)
        return

    step = 0
    if pose == "run":
        step = (frame % 6) - 2
        bob = -1 if frame % 2 == 0 else 0

    # Shadow, then cloak, hood, seal, blade.
    shadow = pygame.Surface((28, 6), pygame.SRCALPHA)
    shadow.fill((0, 0, 0, 0))
    pygame.draw.ellipse(shadow, (8, 9, 12, 90), shadow.get_rect())
    surf.blit(shadow, (cx - 14, feet - 3))

    if invulnerable:
        ghost = 6 * sign
        poly(P.SEAL, [(16 + ghost, 12), (8 + ghost, hem), (30 + ghost, hem), (28 + ghost, 18)])

    # Stone rim so the cloak reads against the night ground.
    poly(P.STONE, [(20, 6 + bob), (8, hem + 1 + bob), (36, hem + 1 + bob), (32, 14 + bob)])
    poly(P.INK, [(20, 8 + bob), (12, hem - 1 + bob), (32, hem - 1 + bob), (28, 16 + bob)])
    poly(P.STONE_DARK, [(20, 12 + bob), (14, hem - 2 + bob), (30, hem - 2 + bob), (27, 18 + bob)])
    poly(P.INK, [(14, hood_y + bob), (24, hood_y - 2 + bob), (28, hood_y + 6 + bob), (18, hood_y + 8 + bob)])
    pygame.draw.line(surf, P.PAPER, (X(18), top + hood_y + bob), (X(23), top + hood_y + bob), 1)
    pygame.draw.lines(
        surf,
        P.GOLD,
        False,
        [(X(22), top + 20 + bob), (X(20), top + 26 + bob), (X(23), top + 30 + bob)],
        1,
    )
    # Legs.
    leg = 4 + step
    pygame.draw.line(surf, P.STONE, (X(18), top + hem - 6), (X(16 + leg), top + 47), 2)
    pygame.draw.line(surf, P.STONE, (X(24), top + hem - 6), (X(26 - leg), top + 47 - tuck), 2)
    # Leaf blade, short and straight, not a curved stolen silhouette.
    blade = [
        (30, 28 + bob),
        (44, 20 + bob - tuck // 2),
        (46, 23 + bob - tuck // 2),
        (32, 32 + bob),
    ]
    poly(P.BLADE, blade)
    pygame.draw.line(surf, P.GOLD, (X(30), top + 30 + bob), (X(33), top + 30 + bob), 2)


def roll_poly(
    surf: pygame.Surface,
    left: int,
    top: int,
    sign: int,
    frame: int,
    invulnerable: bool,
) -> None:
    def X(local: float) -> int:
        return _px(left, int(local), sign)

    spin = (frame % 6) * 2
    color = P.SEAL if invulnerable and frame % 2 == 0 else P.INK
    pygame.draw.ellipse(surf, color, (X(6), top + 26 + (spin % 3), 36, 20))
    pygame.draw.ellipse(surf, P.STONE_DARK, (X(12), top + 30, 22, 12))
    pygame.draw.line(surf, P.BLADE, (X(30), top + 34), (X(46), top + 28 - spin // 2), 2)
    pygame.draw.circle(surf, P.GOLD, (X(22), top + 36), 2)


def wall_pose(
    surf: pygame.Surface,
    left: int,
    top: int,
    sign: int,
    frame: int,
    invulnerable: bool,
) -> None:
    def X(local: float) -> int:
        return _px(left, int(local), sign)

    press = 2 if frame % 2 == 0 else 0
    body = P.SEAL if invulnerable else P.INK
    pygame.draw.polygon(
        surf,
        body,
        [
            (X(26 + press), top + 10),
            (X(34 + press), top + 18),
            (X(36 + press), top + 44),
            (X(18 + press), top + 44),
            (X(20 + press), top + 16),
        ],
    )
    pygame.draw.line(surf, P.GOLD, (X(28 + press), top + 22), (X(30 + press), top + 32), 1)
    pygame.draw.line(surf, P.BLADE, (X(24), top + 30), (X(24), top + 46), 2)
    pygame.draw.circle(surf, P.PAPER, (X(30 + press), top + 16), 2)
