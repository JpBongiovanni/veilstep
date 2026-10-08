"""Services a scene is allowed to touch. Built once, next to the loop."""

from __future__ import annotations

from dataclasses import dataclass

import pygame

from .services.assets import AssetCatalog
from .services.audio import AudioBank
from .services.input import Input
from .session import Session


@dataclass
class Context:
    assets: AssetCatalog
    audio: AudioBank
    input: Input
    session: Session
    internal: pygame.Surface
