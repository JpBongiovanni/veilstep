"""One tick of polled input. States never read the keyboard themselves."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class InputFrame:
    move_x: int = 0
    jump_pressed: bool = False
    jump_held: bool = False
    roll_pressed: bool = False
    debug_pressed: bool = False
    reset_pressed: bool = False
