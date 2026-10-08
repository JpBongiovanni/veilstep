"""Feel and body numbers. Change movement here, not in states or scenes.

Spec values are from 02_COMBAT_SPEC.md. Values marked CHOSEN are not in that
table; they exist so a named constant covers every feel decision.
"""

from __future__ import annotations

# Time and view
STEP = 1.0 / 60.0
INTERNAL_W = 960
INTERNAL_H = 540
MAX_FRAME_STEPS = 5

# Locomotion — spec table
RUN_SPEED = 220.0
GROUND_ACCEL = 1800.0
AIR_ACCEL = 1400.0
JUMP_VELOCITY = -460.0
GRAVITY = 1600.0
COYOTE_FRAMES = 6
JUMP_BUFFER_FRAMES = 6
ROLL_FRAMES = 18
ROLL_IFRAME_START = 2  # 1-indexed, inclusive
ROLL_IFRAMES = 8
ROLL_SPEED = 320.0
WALL_CLING_FRAMES = 24
WALL_JUMP_HORIZONTAL = 260.0

# CHOSEN — spec says a short hop on early release, but not the multiplier.
# 0.5 makes a tap clearly shorter than a hold (Rules of Play, discernability).
JUMP_CUT = 0.5

# CHOSEN — spec says cling, then slide, but not the slide speed.
WALL_SLIDE_SPEED = 120.0

# CHOSEN — keeps a long fall inside the fixed step so the floor cannot be skipped.
TERMINAL_VY = 780.0

# Camera — 03_LEVELS_AND_CAMERA.md. Response rate is CHOSEN (the spec says "eased").
CAM_DEADZONE_X = 40.0
CAM_DEADZONE_Y = 24.0
CAM_LOOKAHEAD = 48.0
CAM_LOOKAHEAD_RESPONSE = 9.0

# CHOSEN placeholder body until actor-definition JSON arrives with combat.
# Hurtbox is smaller than the 48px visual.
PLAYER_HURT_W = 18.0
PLAYER_HURT_H = 36.0
