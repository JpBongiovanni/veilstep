"""Scene interface. The stack owns lifetime; a scene does not own the loop."""

from __future__ import annotations

from abc import ABC, abstractmethod


class Scene(ABC):
    def enter(self) -> None:
        return None

    def exit(self) -> None:
        return None

    @abstractmethod
    def tick(self, step: float) -> None:
        """Advance one fixed step. Step is 1/60, not a variable delta."""

    @abstractmethod
    def draw(self, alpha: float) -> None:
        """Draw the interpolated frame. Alpha is the leftover fraction of a step."""
