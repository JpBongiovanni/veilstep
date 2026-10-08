"""Loop, clock, display, and the scene stack. Nothing else."""

from __future__ import annotations

import pygame

from .clock import FixedClock
from .context import Context
from .render import palette as P
from .scenes.boot import Boot
from .scenes.scene import Scene
from .services.assets import AssetCatalog
from .services.audio import AudioBank
from .services.input import Input
from .session import Session
from .tuning import INTERNAL_H, INTERNAL_W


class SceneStack:
    def __init__(self) -> None:
        self._scenes: list[Scene] = []

    @property
    def current(self) -> Scene:
        return self._scenes[-1]

    def push(self, scene: Scene) -> None:
        self._scenes.append(scene)
        scene.enter()

    def switch(self, scene: Scene) -> None:
        if self._scenes:
            previous = self._scenes.pop()
            previous.exit()
        self._scenes.append(scene)
        scene.enter()


class Game:
    def __init__(self) -> None:
        self.running = True
        self.clock = FixedClock()
        self.pace = pygame.time.Clock()
        self.scale = 1
        self.window = self._open_window()
        self.internal = pygame.Surface((INTERNAL_W, INTERNAL_H)).convert()
        self.assets = AssetCatalog()
        self.audio = AudioBank(self.assets)
        self.input = Input()
        self.session = Session()
        self.ctx = Context(self.assets, self.audio, self.input, self.session, self.internal)
        self.stack = SceneStack()
        self.stack.push(Boot(self.ctx, self.stack))

    def _open_window(self) -> pygame.Surface:
        pygame.display.set_caption("VEIL STEP")
        info = pygame.display.Info()
        scale = 2
        if info.current_w and info.current_h:
            if info.current_w < INTERNAL_W * 2 or info.current_h < INTERNAL_H * 2:
                scale = 1
        self.scale = scale
        return pygame.display.set_mode((INTERNAL_W * scale, INTERNAL_H * scale), pygame.RESIZABLE)

    def _fit(self, size: tuple[int, int]) -> None:
        self.window = pygame.display.set_mode(size, pygame.RESIZABLE)
        width, height = self.window.get_size()
        self.scale = max(1, min(width // INTERNAL_W, height // INTERNAL_H))

    def _present(self) -> None:
        width = INTERNAL_W * self.scale
        height = INTERNAL_H * self.scale
        frame = self.internal if self.scale == 1 else pygame.transform.scale(self.internal, (width, height))
        self.window.fill(P.LETTER)
        ox = (self.window.get_width() - width) // 2
        oy = (self.window.get_height() - height) // 2
        self.window.blit(frame, (ox, oy))
        pygame.display.flip()

    def run(self) -> None:
        while self.running:
            self.pace.tick(60)
            steps = self.clock.begin_frame()
            polls = steps if steps > 0 else 1
            for index in range(polls):
                self.input.poll()
                if self.input.quit:
                    self.running = False
                    break
                if self.input.resize:
                    self._fit(self.input.resize)
                if index < steps:
                    self.stack.current.tick(self.clock.step)
            if not self.running or not self.stack._scenes:
                break
            self.stack.current.draw(self.clock.alpha)
            self._present()
        pygame.quit()
