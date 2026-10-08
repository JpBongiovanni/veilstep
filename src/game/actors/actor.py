"""Actor base. Not a pygame sprite."""

from __future__ import annotations

from abc import ABC, abstractmethod


class Actor(ABC):
    @abstractmethod
    def anim_id(self) -> str:
        """Catalog animation id, such as player.idle."""
