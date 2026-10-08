"""Blade-bearer. States decide what happens; this object applies the shared move."""

from __future__ import annotations

from ..geom import Rect
from ..input_frame import InputFrame
from ..states.player_states import GroundState
from ..states.state import State
from ..tuning import (
    COYOTE_FRAMES,
    GRAVITY,
    JUMP_BUFFER_FRAMES,
    JUMP_CUT,
    JUMP_VELOCITY,
    PLAYER_HURT_H,
    PLAYER_HURT_W,
    RUN_SPEED,
    TERMINAL_VY,
)
from .actor import Actor
from .body import Body, approach


class Player(Actor):
    def __init__(self, x: float, y: float) -> None:
        self.body = Body(x, y, PLAYER_HURT_W, PLAYER_HURT_H)
        self.body.on_ground = True
        self.state: State = GroundState()
        self.input = InputFrame()
        self.coyote = COYOTE_FRAMES
        self.jump_buffer = 0
        self.can_cut = False
        self.invulnerable = False
        self.jump_cut = JUMP_CUT

    def anim_id(self) -> str:
        return f"player.{self.state.name(self)}"

    def wants_jump(self) -> bool:
        return self.jump_buffer > 0

    def spawn(self, x: float, y: float) -> None:
        self.body.x = x
        self.body.y = y
        self.body.snap_previous()
        self.body.vx = 0.0
        self.body.vy = 0.0
        self.body.facing = 1
        self.body.on_ground = True
        self.body.on_wall = 0
        self.state.exit(self)
        self.state = GroundState()
        self.state.enter(self)
        self.coyote = COYOTE_FRAMES
        self.jump_buffer = 0
        self.can_cut = False
        self.invulnerable = False
        self.input = InputFrame()

    def move(
        self,
        solids: list[Rect],
        dt: float,
        *,
        accel: float,
        vx_lock: float | None = None,
        impulse: bool = False,
        gravity: bool = True,
    ) -> None:
        body = self.body
        if vx_lock is None:
            if self.input.move_x != 0:
                body.facing = self.input.move_x
            body.vx = approach(body.vx, self.input.move_x * RUN_SPEED, accel, dt)
        else:
            body.vx = vx_lock
        if gravity:
            body.vy = min(TERMINAL_VY, body.vy + GRAVITY * dt)
        if impulse:
            body.vy = JUMP_VELOCITY
            body.on_ground = False
            self.can_cut = True
            self.coyote = 0
            self.jump_buffer = 0
        body.integrate(solids, dt)

    def tick(self, frame: InputFrame, solids: list[Rect], dt: float) -> None:
        self.input = frame
        started_on_ground = self.body.on_ground
        if frame.jump_pressed:
            self.jump_buffer = JUMP_BUFFER_FRAMES
        for _ in range(3):
            nxt, moved = self.state.tick(self, solids, dt)
            if nxt is None:
                break
            self.state.exit(self)
            self.state = nxt
            self.state.enter(self)
            if moved:
                break
        if self.jump_buffer > 0 and not (self.body.on_ground and not started_on_ground):
            self.jump_buffer -= 1
        if self.body.on_ground:
            self.coyote = COYOTE_FRAMES
            self.can_cut = False
        elif started_on_ground and not self.can_cut:
            # The step that leaves a ledge still grants the full coyote window.
            self.coyote = COYOTE_FRAMES
        elif self.coyote > 0:
            self.coyote -= 1
