"""Locomotion states. A tick either moves the body or hands off so the next state can."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ..geom import Rect
from ..tuning import (
    AIR_ACCEL,
    GROUND_ACCEL,
    ROLL_FRAMES,
    ROLL_IFRAME_START,
    ROLL_IFRAMES,
    ROLL_SPEED,
    WALL_CLING_FRAMES,
    WALL_JUMP_HORIZONTAL,
    WALL_SLIDE_SPEED,
)
from .state import State

if TYPE_CHECKING:
    from ..actors.player import Player


class GroundState(State):
    def name(self, player: Player) -> str:
        if player.input.move_x != 0:
            return "run"
        return "idle"

    def tick(self, player: Player, solids: list[Rect], dt: float) -> tuple[State | None, bool]:
        if player.wants_jump() and player.body.on_ground:
            player.move(solids, dt, accel=GROUND_ACCEL, impulse=True)
            return AirState(), True
        # Same-frame roll: do not move here. Player.tick runs RollState immediately.
        if player.input.roll_pressed and player.body.on_ground:
            return RollState(), False
        player.move(solids, dt, accel=GROUND_ACCEL)
        if not player.body.on_ground:
            return AirState(), True
        return None, True


class AirState(State):
    def name(self, player: Player) -> str:
        if player.body.vy < 0:
            return "jump"
        return "fall"

    def tick(self, player: Player, solids: list[Rect], dt: float) -> tuple[State | None, bool]:
        coyote_jump = player.wants_jump() and player.coyote > 0
        if player.can_cut and not player.input.jump_held and player.body.vy < 0 and not coyote_jump:
            player.body.vy *= player.jump_cut
            player.can_cut = False
        player.move(solids, dt, accel=AIR_ACCEL, impulse=coyote_jump)
        if player.body.on_ground:
            return GroundState(), True
        if (
            player.body.on_wall != 0
            and player.input.move_x == player.body.on_wall
            and player.body.vy >= 0
        ):
            return WallClingState(), True
        return None, True


class WallClingState(State):
    def __init__(self) -> None:
        self.dir = 0
        self.timer = WALL_CLING_FRAMES

    def name(self, player: Player) -> str:
        return "wall"

    def enter(self, player: Player) -> None:
        self.dir = player.body.on_wall or player.body.facing
        self.timer = WALL_CLING_FRAMES
        player.body.vx = 0.0
        player.body.vy = 0.0
        player.can_cut = False

    def tick(self, player: Player, solids: list[Rect], dt: float) -> tuple[State | None, bool]:
        if player.wants_jump():
            away = -self.dir
            player.move(
                solids,
                dt,
                accel=AIR_ACCEL,
                vx_lock=away * WALL_JUMP_HORIZONTAL,
                impulse=True,
            )
            return AirState(), True
        # Releasing the wall, or pressing away from it, falls through Air this frame.
        if player.input.move_x != self.dir:
            return AirState(), False
        if self.timer > 0:
            player.body.vy = 0.0
            self.timer -= 1
        else:
            player.body.vy = WALL_SLIDE_SPEED
        player.body.vx = 0.0
        player.body.facing = self.dir
        player.body.integrate(solids, dt)
        if player.body.on_ground:
            return GroundState(), True
        if player.body.on_wall != self.dir:
            return AirState(), True
        return None, True


class RollState(State):
    def __init__(self) -> None:
        self.frame = 0

    def name(self, player: Player) -> str:
        return "roll"

    def enter(self, player: Player) -> None:
        self.frame = 0
        player.can_cut = False

    def exit(self, player: Player) -> None:
        player.invulnerable = False

    def tick(self, player: Player, solids: list[Rect], dt: float) -> tuple[State | None, bool]:
        if self.frame >= ROLL_FRAMES:
            if player.body.on_ground:
                return GroundState(), False
            return AirState(), False
        self.frame += 1
        iframe_end = ROLL_IFRAME_START + ROLL_IFRAMES - 1
        in_recovery = self.frame >= iframe_end + 1
        cancel = in_recovery and player.wants_jump() and (
            player.body.on_ground or player.coyote > 0
        )
        player.invulnerable = ROLL_IFRAME_START <= self.frame <= iframe_end
        player.move(
            solids,
            dt,
            accel=GROUND_ACCEL,
            vx_lock=player.body.facing * ROLL_SPEED,
            impulse=cancel,
        )
        if cancel:
            return AirState(), True
        return None, True
