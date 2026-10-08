"""Test-ground backdrop. Collision rects stay exact; decoration is drawn inside them."""

from __future__ import annotations

import pygame

from ..tuning import INTERNAL_H, INTERNAL_W
from ..world.room import Room
from . import palette as P


def draw_backdrop(surf: pygame.Surface, room: Room, cam_x: int, cam_y: int) -> None:
    surf.fill(P.INK)
    for band in range(0, INTERNAL_H, 4):
        t = band / INTERNAL_H
        color = (
            int(P.INK[0] + (28 - P.INK[0]) * t),
            int(P.INK[1] + (40 - P.INK[1]) * t),
            int(P.INK[2] + (54 - P.INK[2]) * t),
        )
        pygame.draw.rect(surf, color, (0, band, INTERNAL_W, 4))

    _ridge(
        surf,
        P.STONE_DARK,
        cam_x,
        0.22,
        [(0, 390), (140, 300), (280, 340), (460, 250), (620, 310), (860, 220), (1040, 280), (1280, 240), (1500, 320), (1760, 270), (2000, 340)],
    )
    # A thin broken seal on the far summit, not a star.
    peak_x = round(860 - cam_x * 0.22)
    pygame.draw.line(surf, P.GOLD, (peak_x, 220), (peak_x + 10, 236), 1)

    _ridge(
        surf,
        P.STONE,
        cam_x,
        0.45,
        [(0, 430), (200, 380), (420, 410), (700, 360), (980, 400), (1300, 370), (1680, 420), (2000, 390)],
    )

    fog = pygame.Surface((INTERNAL_W, 70), pygame.SRCALPHA)
    fog.fill((*P.FOG, 36))
    surf.blit(fog, (0, 360 - cam_y // 6))

    for solid in room.solids:
        sx = round(solid.x - cam_x)
        sy = round(solid.y - cam_y)
        sw = round(solid.w)
        sh = round(solid.h)
        tall = solid.h > solid.w * 2
        if tall:
            pygame.draw.rect(surf, P.STONE_DARK, (sx, sy, sw, sh))
            pygame.draw.rect(surf, P.STONE, (sx + 4, sy + 8, max(1, sw - 10), sh - 8))
            pygame.draw.line(surf, P.GOLD, (sx + sw // 2, sy + 16), (sx + sw // 2 - 4, sy + sh // 2), 1)
            pygame.draw.line(surf, P.GOLD, (sx + sw // 2 - 4, sy + sh // 2), (sx + sw // 2 + 2, sy + sh - 24), 1)
            pygame.draw.rect(surf, P.VIOLET, (sx, sy + sh // 3, 4, 18))
            for course in range(sy + 18, sy + sh, 22):
                pygame.draw.line(surf, P.INK, (sx + 4, course), (sx + sw - 4, course), 1)
        else:
            pygame.draw.rect(surf, P.STONE_DARK, (sx, sy, sw, sh))
            pygame.draw.rect(surf, P.STONE, (sx, sy, sw, 18))
            pygame.draw.line(surf, P.SEAL, (sx, sy + 1), (sx + sw, sy + 1), 1)
            for course in range(sy + 16, sy + sh, 14):
                pygame.draw.line(surf, P.INK_DEEP, (sx, course), (sx + sw, course), 1)


def _ridge(surf: pygame.Surface, color: tuple[int, int, int], cam_x: int, factor: float, points: list[tuple[int, int]]) -> None:
    ox = -cam_x * factor
    poly = [(round(x + ox), y) for x, y in points]
    poly.append((INTERNAL_W + 80, INTERNAL_H))
    poly.append((-80, INTERNAL_H))
    pygame.draw.polygon(surf, color, poly)
