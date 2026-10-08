"""Loads the catalog's first room by switching to gameplay. No title menu."""

from __future__ import annotations

from ..context import Context
from .gameplay import Gameplay
from .scene import Scene


class Boot(Scene):
    def __init__(self, ctx: Context, stack: object) -> None:
        self.ctx = ctx
        self.stack = stack

    def enter(self) -> None:
        self.stack.switch(Gameplay(self.ctx, self.stack))

    def tick(self, step: float) -> None:
        return None

    def draw(self, alpha: float) -> None:
        return None
