"""Test ground: one floor, one stele. No enemies and no attacks."""

from __future__ import annotations

import time

import pygame

from ..actors.player import Player
from ..render.backdrop import draw_backdrop
from ..render.overlay import draw_hitbox, draw_overlay
from ..render.sprites import AnimationPlayer, draw_bearer
from ..tuning import INTERNAL_H, INTERNAL_W
from ..world.camera import Camera
from ..world.room import Room
from .scene import Scene


class Gameplay(Scene):
    def __init__(self, ctx: object, stack: object) -> None:
        self.ctx = ctx
        self.stack = stack
        self.room: Room | None = None
        self.player: Player | None = None
        self.camera = Camera()
        self.anim: AnimationPlayer | None = None
        self.debug = False
        self.fps = 0.0
        self._fps_time = 0.0
        self._fps_frames = 0
        self._font = pygame.font.SysFont("DejaVu Sans", 15)

    def enter(self) -> None:
        room = self.ctx.assets.room("room.test")
        self.room = room
        self.player = Player(room.spawn[0], room.spawn[1])
        self.anim = AnimationPlayer(self.ctx.assets)
        self.ctx.audio.play_music(room.music_id)
        self._snap_camera()

    def tick(self, step: float) -> None:
        player = self.player
        room = self.room
        if player is None or room is None or self.anim is None:
            return
        frame = self.ctx.input.frame
        if frame.debug_pressed:
            self.debug = not self.debug
        if frame.reset_pressed:
            player.spawn(room.spawn[0], room.spawn[1])
            self._snap_camera()
        player.tick(frame, room.solids, step)
        self._keep_in_room(player, room)
        focus_x = player.body.x + player.body.w / 2
        focus_y = player.body.y + player.body.h / 2
        self.camera.tick(focus_x, focus_y, player.body.facing, room.bounds, INTERNAL_W, INTERNAL_H, step)
        self.anim.set(player.anim_id())
        self.anim.tick(step)

    def draw(self, alpha: float) -> None:
        player = self.player
        room = self.room
        if player is None or room is None or self.anim is None:
            return
        now = time.perf_counter()
        if self._fps_time == 0.0:
            self._fps_time = now
        self._fps_frames += 1
        elapsed = now - self._fps_time
        if elapsed >= 0.4:
            self.fps = self._fps_frames / elapsed
            self._fps_frames = 0
            self._fps_time = now
        surf = self.ctx.internal
        cam_x, cam_y = self.camera.origin(alpha)
        background = self.ctx.assets.background(room.background_id) if room.background_id else None
        if background is None:
            draw_backdrop(surf, room, cam_x, cam_y)
        else:
            scaled = pygame.transform.scale(
                background, (round(room.bounds.w), round(room.bounds.h))
            )
            surf.blit(scaled, (round(room.bounds.x - cam_x), round(room.bounds.y - cam_y)))
        body = player.body
        x = body.prev_x + (body.x - body.prev_x) * alpha
        y = body.prev_y + (body.y - body.prev_y) * alpha
        pose = player.state.name(player)
        sheet = self.anim.surface()
        if sheet is not None:
            if body.facing < 0:
                sheet = pygame.transform.flip(sheet, True, False)
            left = round(x + body.w / 2 - sheet.get_width() / 2) - cam_x
            top = round(y + body.h - sheet.get_height()) - cam_y
            surf.blit(sheet, (left, top))
        else:
            draw_bearer(
                surf,
                x - cam_x,
                y - cam_y,
                body.w,
                body.h,
                body.facing,
                pose,
                self.anim.frame,
                player.invulnerable,
            )
        if self.debug:
            draw_hitbox(surf, x, y, body.w, body.h, cam_x, cam_y, player.invulnerable)
        music = self.ctx.audio.current_id or "—"
        draw_overlay(surf, self._font, fps=self.fps, state=pose, music_id=music, debug=self.debug)

    def _snap_camera(self) -> None:
        player = self.player
        room = self.room
        if player is None or room is None:
            return
        self.camera.snap(
            player.body.x + player.body.w / 2,
            player.body.y + player.body.h / 2,
            player.body.facing,
            room.bounds,
            INTERNAL_W,
            INTERNAL_H,
        )

    def _keep_in_room(self, player: Player, room: Room) -> None:
        body = player.body
        bounds = room.bounds
        if body.x < bounds.x:
            body.x = bounds.x
            if body.vx < 0:
                body.vx = 0.0
        if body.right > bounds.right:
            body.x = bounds.right - body.w
            if body.vx > 0:
                body.vx = 0.0
        if body.y > bounds.bottom:
            body.y = room.spawn[1]
            body.vy = 0.0
