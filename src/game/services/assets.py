"""Asset catalog. The only module that reads the manifest or a file path."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from pathlib import Path

import pygame

from ..world.room import Room

log = logging.getLogger("veilstep")


@dataclass
class Clip:
    fps: float
    loop: bool
    count: int
    row: int
    rects: list[tuple[int, int, int, int]] | None


@dataclass
class AudioClip:
    id: str
    path: Path | None
    loop: bool
    volume: float


class SpriteSheet:
    def __init__(
        self,
        image: pygame.Surface,
        frame_w: int,
        frame_h: int,
        clips: dict[str, Clip],
    ) -> None:
        self.image = image
        self.frame_w = frame_w
        self.frame_h = frame_h
        self.clips = clips

    def frame(self, clip_name: str, index: int) -> pygame.Surface | None:
        clip = self.clips.get(clip_name)
        if clip is None or clip.count <= 0:
            return None
        index = max(0, min(index, clip.count - 1))
        if clip.rects is not None:
            x, y, w, h = clip.rects[index]
            rect = pygame.Rect(x, y, w, h)
        else:
            rect = pygame.Rect(index * self.frame_w, clip.row * self.frame_h, self.frame_w, self.frame_h)
        if rect.right > self.image.get_width() or rect.bottom > self.image.get_height():
            return None
        return self.image.subsurface(rect).copy()


def _parse_clip(raw: dict) -> Clip:
    fps = float(raw.get("fps", 8))
    loop = bool(raw.get("loop", True))
    frames = raw.get("frames", 1)
    row = int(raw.get("row", 0))
    if isinstance(frames, list):
        rects = [
            (int(item["x"]), int(item["y"]), int(item["w"]), int(item["h"])) for item in frames
        ]
        return Clip(fps=fps, loop=loop, count=len(rects), row=row, rects=rects)
    return Clip(fps=fps, loop=loop, count=int(frames), row=row, rects=None)


class AssetCatalog:
    def __init__(self, root: Path | None = None) -> None:
        self.root = root if root is not None else Path(__file__).resolve().parents[3] / "assets"
        manifest_path = self.root / "manifest.json"
        if not manifest_path.is_file():
            raise RuntimeError(f"asset manifest missing at {manifest_path}")
        self._manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self._logged: set[str] = set()
        self._clips: dict[str, Clip] = {}
        self._sheets: dict[str, SpriteSheet | None] = {}
        self._images: dict[str, pygame.Surface | None] = {}
        self._index_sprites()

    def _once(self, key: str, message: str) -> None:
        if key in self._logged:
            return
        self._logged.add(key)
        log.warning(message)

    def _load_image(self, path: Path, alpha: bool) -> pygame.Surface:
        image = pygame.image.load(str(path))
        if pygame.display.get_surface() is None:
            return image
        return image.convert_alpha() if alpha else image.convert()

    def _index_sprites(self) -> None:
        for key, spec in self._manifest.get("sprites", {}).items():
            definition = spec
            sheet_rel = str(spec.get("sheet", ""))
            image_rel = sheet_rel
            if sheet_rel.endswith(".json"):
                side = self.root / sheet_rel
                if not side.is_file():
                    self._once(
                        f"sheet:{key}",
                        f"missing sidecar for '{key}' ({sheet_rel}); using placeholder",
                    )
                    image_rel = ""
                else:
                    definition = json.loads(side.read_text(encoding="utf-8"))
                    image_rel = str(definition.get("image", ""))
            animations = definition.get("animations", spec.get("animations", {}))
            clips: dict[str, Clip] = {}
            for name, raw in animations.items():
                clip = _parse_clip(raw)
                clips[name] = clip
                self._clips[f"{key}.{name}"] = clip
            image: pygame.Surface | None = None
            if image_rel:
                path = self.root / image_rel
                if path.is_file():
                    image = self._load_image(path, alpha=True)
                else:
                    self._once(
                        f"sheet:{key}",
                        f"missing sprite sheet for '{key}' ({image_rel}); using placeholder",
                    )
            self._sheets[key] = SpriteSheet(image, int(definition.get("frame_width", 48)), int(definition.get("frame_height", 48)), clips) if image is not None else None

    def clip(self, anim_id: str) -> Clip | None:
        return self._clips.get(anim_id)

    def frame_surface(self, anim_id: str, index: int) -> pygame.Surface | None:
        if "." not in anim_id:
            return None
        key, name = anim_id.split(".", 1)
        sheet = self._sheets.get(key)
        if sheet is None:
            return None
        return sheet.frame(name, index)

    def audio(self, audio_id: str) -> AudioClip:
        entry = self._manifest.get("audio", {}).get(audio_id)
        if entry is None:
            self._once(f"audio:{audio_id}", f"missing audio id '{audio_id}'; continuing silent")
            return AudioClip(audio_id, None, True, 1.0)
        rel = str(entry.get("path", ""))
        path = self.root / rel
        resolved = path if path.is_file() else None
        if resolved is None:
            self._once(
                f"audio:{audio_id}",
                f"missing audio '{audio_id}' ({rel}); continuing silent",
            )
        return AudioClip(
            id=audio_id,
            path=resolved,
            loop=bool(entry.get("loop", False)),
            volume=float(entry.get("volume", 1.0)),
        )

    def background(self, bg_id: str) -> pygame.Surface | None:
        entry = self._manifest.get("backgrounds", {}).get(bg_id)
        if entry is None:
            self._once(f"bg:{bg_id}", f"missing background id '{bg_id}'; using placeholder")
            return None
        rel = str(entry.get("path", ""))
        path = self.root / rel
        if not path.is_file():
            self._once(f"bg:{bg_id}", f"missing background '{bg_id}' ({rel}); using placeholder")
            return None
        cached = self._images.get(bg_id)
        if cached is None:
            cached = self._load_image(path, alpha=False)
            self._images[bg_id] = cached
        return cached

    def room(self, room_id: str) -> Room:
        entry = self._manifest.get("rooms", {}).get(room_id)
        if not entry or "path" not in entry:
            raise RuntimeError(f"room '{room_id}' is not in the manifest")
        path = self.root / str(entry["path"])
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"room '{room_id}' failed to load: {exc}") from exc
        try:
            return Room.from_dict(room_id, data)
        except (KeyError, TypeError, ValueError) as exc:
            raise RuntimeError(f"room '{room_id}' failed to load: {exc}") from exc
