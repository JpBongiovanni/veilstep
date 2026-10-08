"""Polls the keyboard and the first gamepad into one InputFrame per tick."""

from __future__ import annotations

import pygame

from ..input_frame import InputFrame


class Input:
    def __init__(self) -> None:
        self.quit = False
        self.resize: tuple[int, int] | None = None
        self.frame = InputFrame()
        self._jump = False
        self._roll = False
        self._debug = False
        self._reset = False
        self._pad: pygame.joystick.Joystick | None = None
        pygame.joystick.init()
        if pygame.joystick.get_count() > 0:
            self._bind_pad(0)

    def _bind_pad(self, index: int) -> None:
        pad = pygame.joystick.Joystick(index)
        pad.init()
        self._pad = pad

    def poll(self) -> InputFrame:
        self.resize = None
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.quit = True
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                self.quit = True
            elif event.type == pygame.VIDEORESIZE:
                self.resize = (event.w, event.h)
            elif event.type == pygame.JOYDEVICEADDED:
                self._bind_pad(event.device_index)
        keys = pygame.key.get_pressed()
        move = 0
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            move -= 1
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            move += 1
        jump = bool(keys[pygame.K_SPACE])
        roll = bool(keys[pygame.K_k])
        debug = bool(keys[pygame.K_F1])
        reset = bool(keys[pygame.K_r])
        pad = self._pad
        if pad is not None:
            if pad.get_numaxes() > 0:
                axis = pad.get_axis(0)
                if axis <= -0.4:
                    move -= 1
                elif axis >= 0.4:
                    move += 1
            if pad.get_numbuttons() > 0 and pad.get_button(0):
                jump = True
            if pad.get_numbuttons() > 1 and pad.get_button(1):
                roll = True
        if move > 1:
            move = 1
        elif move < -1:
            move = -1
        frame = InputFrame(
            move_x=move,
            jump_pressed=jump and not self._jump,
            jump_held=jump,
            roll_pressed=roll and not self._roll,
            debug_pressed=debug and not self._debug,
            reset_pressed=reset and not self._reset,
        )
        self._jump = jump
        self._roll = roll
        self._debug = debug
        self._reset = reset
        self.frame = frame
        return frame
