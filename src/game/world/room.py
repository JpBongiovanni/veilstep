"""A hand-authored room. Solids are data. This milestone has one test ground."""

from __future__ import annotations

from dataclasses import dataclass

from ..geom import Rect


@dataclass
class Room:
    id: str
    music_id: str
    background_id: str
    bounds: Rect
    spawn: tuple[float, float]
    solids: list[Rect]

    @classmethod
    def from_dict(cls, room_id: str, data: dict) -> Room:
        bounds = data["bounds"]
        spawn = data["spawn"]
        solids = [
            Rect(float(solid["x"]), float(solid["y"]), float(solid["w"]), float(solid["h"]))
            for solid in data["solids"]
        ]
        return cls(
            id=room_id,
            music_id=str(data["music_id"]),
            background_id=str(data.get("background_id", "")),
            bounds=Rect(float(bounds[0]), float(bounds[1]), float(bounds[2]), float(bounds[3])),
            spawn=(float(spawn[0]), float(spawn[1])),
            solids=solids,
        )
