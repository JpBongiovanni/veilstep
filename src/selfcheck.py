"""Headless checks for coyote time, jump buffer, roll i-frames, and wall cling.

Run with: python -m src.main --selfcheck
"""

from __future__ import annotations

from .game.actors.player import Player
from .game.geom import Rect
from .game.input_frame import InputFrame
from .game.tuning import (
    COYOTE_FRAMES,
    JUMP_BUFFER_FRAMES,
    PLAYER_HURT_H,
    ROLL_FRAMES,
    ROLL_IFRAME_START,
    ROLL_IFRAMES,
    STEP,
    WALL_CLING_FRAMES,
    WALL_JUMP_HORIZONTAL,
)


def _frame(
    move_x: int = 0,
    jump_pressed: bool = False,
    jump_held: bool = False,
    roll_pressed: bool = False,
) -> InputFrame:
    return InputFrame(
        move_x=move_x,
        jump_pressed=jump_pressed,
        jump_held=jump_held,
        roll_pressed=roll_pressed,
    )


def _grounded(x: float, floor_y: float, floor_w: float = 400.0) -> tuple[Player, list[Rect]]:
    solids = [Rect(0.0, floor_y, floor_w, 80.0)]
    player = Player(x, floor_y - PLAYER_HURT_H)
    # Settle onto the floor so probes agree with on_ground.
    for _ in range(3):
        player.tick(_frame(), solids, STEP)
    return player, solids


def _hold_jump_height(hold_frames: int) -> float:
    player, solids = _grounded(40.0, 400.0)
    start = player.body.y
    peak = start
    for i in range(90):
        pressed = i == 0
        held = i < hold_frames
        player.tick(_frame(jump_pressed=pressed, jump_held=held), solids, STEP)
        peak = min(peak, player.body.y)
    return start - peak


def _check_heights() -> tuple[float, float]:
    full = _hold_jump_height(hold_frames=40)
    short = _hold_jump_height(hold_frames=1)
    if full < 50 or full > 90:
        raise AssertionError(f"full jump height {full:.2f}px is outside the spec band")
    if short >= full * 0.75:
        raise AssertionError(f"short hop {short:.2f}px is not discernably shorter than {full:.2f}")
    return full, short


def _check_coyote() -> None:
    """Six ticks that begin in the air still jump. The next one does not."""
    floor_w = 90.0
    solids = [Rect(0.0, 400.0, floor_w, 40.0)]

    def trial(press_on: int) -> bool:
        player = Player(20.0, 400.0 - PLAYER_HURT_H)
        for _ in range(4):
            player.tick(_frame(), solids, STEP)
        air_ticks = 0
        for _ in range(60):
            if not player.body.on_ground:
                press = air_ticks == press_on
                player.tick(
                    _frame(move_x=1, jump_pressed=press, jump_held=press),
                    solids,
                    STEP,
                )
                if press:
                    return player.body.vy < -100
                air_ticks += 1
            else:
                player.tick(_frame(move_x=1), solids, STEP)
        raise AssertionError(f"never reached coyote frame {press_on}")

    for frame in range(COYOTE_FRAMES):
        if not trial(frame):
            raise AssertionError(f"coyote jump failed on airborne frame {frame}")
    if trial(COYOTE_FRAMES):
        raise AssertionError("coyote jump succeeded one frame too late")


def _check_buffer() -> None:
    """A jump pressed in the air is spent on the grounded tick after landing, for 6 frames."""
    from .game.states.player_states import AirState

    floor = [Rect(0.0, 500.0, 400.0, 40.0)]

    def spent(extra_air_ticks: int) -> bool:
        player = Player(40.0, 40.0)
        player.body.on_ground = False
        player.coyote = 0
        player.state = AirState()
        player.tick(_frame(jump_pressed=True, jump_held=True), [], STEP)
        for _ in range(extra_air_ticks):
            player.tick(_frame(), [], STEP)
        player.body.y = 500.0 - PLAYER_HURT_H - 0.5
        player.body.vy = 80.0
        player.tick(_frame(), floor, STEP)
        if not player.body.on_ground:
            raise AssertionError("buffer trial did not land")
        player.tick(_frame(), floor, STEP)
        return player.body.vy < -100

    # The press tick is frame 1 of the buffer. Four further air ticks still arm
    # the landing; the fifth has already expired.
    if not spent(JUMP_BUFFER_FRAMES - 2):
        raise AssertionError("jump buffer failed inside the window")
    if spent(JUMP_BUFFER_FRAMES - 1):
        raise AssertionError("jump buffer survived past the window")
    armed = Player(40.0, 40.0)
    armed.body.on_ground = False
    armed.coyote = 0
    armed.state = AirState()
    armed.tick(_frame(jump_pressed=True, jump_held=True), [], STEP)
    seen = [armed.jump_buffer]
    for _ in range(JUMP_BUFFER_FRAMES):
        armed.tick(_frame(), [], STEP)
        seen.append(armed.jump_buffer)
    if seen != [5, 4, 3, 2, 1, 0, 0]:
        raise AssertionError(f"jump buffer decay {seen}")


def _check_roll() -> None:
    player, solids = _grounded(40.0, 400.0)
    flags: list[bool] = []
    names: list[str] = []
    for i in range(ROLL_FRAMES + 2):
        player.tick(_frame(roll_pressed=(i == 0)), solids, STEP)
        names.append(player.state.name(player))
        flags.append(player.invulnerable)
    roll_flags = flags[:ROLL_FRAMES]
    if names[0] != "roll":
        raise AssertionError(f"roll did not start on the press frame: {names[:4]}")
    if any(name != "roll" for name in names[:ROLL_FRAMES]):
        raise AssertionError(f"roll did not last {ROLL_FRAMES} frames: {names}")
    iframe_end = ROLL_IFRAME_START + ROLL_IFRAMES - 1
    for index, active in enumerate(roll_flags, start=1):
        expect = ROLL_IFRAME_START <= index <= iframe_end
        if active != expect:
            raise AssertionError(f"i-frame frame {index}: got {active}, expected {expect}")
    # Recovery cancel: jump on the first recovery frame leaves the roll.
    player, solids = _grounded(40.0, 400.0)
    recovery = iframe_end  # press as this frame completes, so the next tick is recovery
    for i in range(recovery):
        player.tick(_frame(roll_pressed=(i == 0)), solids, STEP)
    player.tick(_frame(jump_pressed=True, jump_held=True), solids, STEP)
    if player.state.name(player) not in {"jump", "fall"}:
        raise AssertionError(f"recovery did not cancel into a jump ({player.state.name(player)})")
    # Early press during i-frames does not cancel yet.
    player, solids = _grounded(40.0, 400.0)
    player.tick(_frame(roll_pressed=True), solids, STEP)
    player.tick(_frame(jump_pressed=True, jump_held=True), solids, STEP)
    if player.state.name(player) != "roll":
        raise AssertionError("jump cancelled the roll during i-frames")


def _check_wall() -> None:
    floor_y = 460.0
    wall = Rect(300.0, floor_y - 300.0, 42.0, 300.0)
    floor = Rect(0.0, floor_y, 800.0, 80.0)
    solids = [floor, wall]
    player = Player(300.0 - PLAYER_HURT_H - 8.0, floor_y - PLAYER_HURT_H - 180.0)
    player.body.on_ground = False
    player.coyote = 0
    from .game.states.player_states import AirState

    player.state = AirState()
    clung = 0
    slid = False
    for _ in range(90):
        player.tick(_frame(move_x=1), solids, STEP)
        if player.state.name(player) == "wall" and player.body.vy == 0:
            clung += 1
        if player.state.name(player) == "wall" and player.body.vy > 0:
            slid = True
            break
    if clung < WALL_CLING_FRAMES:
        raise AssertionError(f"cling held for {clung} frames, expected {WALL_CLING_FRAMES}")
    if not slid:
        raise AssertionError("wall did not start sliding after the cling")
    # Jump away from the wall.
    before = player.body.x
    player.tick(_frame(move_x=1, jump_pressed=True, jump_held=True), solids, STEP)
    if player.body.vx > -WALL_JUMP_HORIZONTAL + 30:
        raise AssertionError(f"wall jump vx {player.body.vx:.1f} did not kick away")
    if player.body.x >= before:
        raise AssertionError("wall jump did not move off the wall")


def _check_facing_and_run() -> None:
    player, solids = _grounded(80.0, 400.0)
    start = player.body.x
    for _ in range(20):
        player.tick(_frame(move_x=1), solids, STEP)
    if player.body.x <= start + 10:
        raise AssertionError("D/right did not move the body right")
    if player.body.facing != 1:
        raise AssertionError("facing did not follow input")
    right = player.body.x
    for _ in range(20):
        player.tick(_frame(move_x=-1), solids, STEP)
    if player.body.x >= right - 10:
        raise AssertionError("A/left did not move the body left")
    if player.body.facing != -1:
        raise AssertionError("facing did not flip on input")


def run() -> None:
    full, short = _check_heights()
    _check_facing_and_run()
    _check_coyote()
    _check_buffer()
    _check_roll()
    _check_wall()
    print(f"selfcheck ok  full_jump={full:.2f}px  short_hop={short:.2f}px")


if __name__ == "__main__":
    run()
