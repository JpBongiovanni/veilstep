"""Plays audio ids. Filenames stay inside the catalog."""

from __future__ import annotations

import logging

import pygame

from .assets import AssetCatalog

log = logging.getLogger("veilstep")


class AudioBank:
    def __init__(self, catalog: AssetCatalog) -> None:
        self.catalog = catalog
        self.current_id: str | None = None
        self._ready = pygame.mixer.get_init() is not None

    def play_music(self, music_id: str) -> None:
        if music_id == self.current_id:
            return
        self.current_id = music_id
        clip = self.catalog.audio(music_id)
        if clip.path is None or not self._ready:
            return
        try:
            pygame.mixer.music.load(str(clip.path))
            pygame.mixer.music.set_volume(clip.volume)
            pygame.mixer.music.play(-1 if clip.loop else 0)
        except pygame.error as exc:
            log.warning("could not play '%s': %s", music_id, exc)
