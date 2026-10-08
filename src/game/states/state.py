"""Player and enemy states implement enter, tick, and exit."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

from ..geom import Rect

if TYPE_CHECKING:
    from ..actors.player import Player


class State(ABC):
    @abstractmethod
    def name(self, player: Player) -> str:
        """Debug and animation suffix: idle, run, jump, fall, wall, roll."""

    def enter(self, player: Player) -> None:
        return None

    def exit(self, player: Player) -> None:
        return None

    @abstractmethod
    def tick(self, player: Player, solids: list[Rect], dt: float) -> tuple[State | None, bool]:
        """Return (next state or None, whether this call already integrated the body)."""
