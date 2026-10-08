"""Debug readout and the one-line control legend. Not a menu."""

from __future__ import annotations

import pygame

from . import palette as P


def draw_overlay(
    surf: pygame.Surface,
    font: pygame.font.Font,
    *,
    fps: float,
    state: str,
    music_id: str,
    debug: bool,
) -> None:
    legend = "A/D move    Space jump    K roll    F1 hitboxes    R reset"
    label = font.render(legend, True, P.FOG)
    surf.blit(label, (16, surf.get_height() - 28))
    if not debug:
        return
    lines = [
        f"{fps:5.1f} fps",
        f"state  {state}",
        f"music  {music_id}",
    ]
    y = 12
    for line in lines:
        shadow = font.render(line, True, P.INK_DEEP)
        text = font.render(line, True, P.PAPER)
        surf.blit(shadow, (17, y + 1))
        surf.blit(text, (16, y))
        y += font.get_linesize() + 2


def draw_hitbox(
    surf: pygame.Surface,
    x: float,
    y: float,
    w: float,
    h: float,
    cam_x: int,
    cam_y: int,
    invulnerable: bool,
) -> None:
    color = P.SEAL if invulnerable else P.CUT
    rect = pygame.Rect(round(x - cam_x), round(y - cam_y), round(w), round(h))
    pygame.draw.rect(surf, color, rect, 1)
