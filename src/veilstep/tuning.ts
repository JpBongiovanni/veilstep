/** Mirrors src/game/tuning.py. Change the Python file first, then this copy. */

export const STEP = 1 / 60;
export const INTERNAL_W = 960;
export const INTERNAL_H = 540;
export const MAX_FRAME_STEPS = 5;

export const RUN_SPEED = 220;
export const GROUND_ACCEL = 1800;
export const AIR_ACCEL = 1400;
export const JUMP_VELOCITY = -460;
export const GRAVITY = 1600;
export const JUMP_CUT = 0.5;
export const COYOTE_FRAMES = 6;
export const JUMP_BUFFER_FRAMES = 6;
export const ROLL_FRAMES = 18;
export const ROLL_IFRAME_START = 2;
export const ROLL_IFRAMES = 8;
export const ROLL_SPEED = 320;
export const WALL_CLING_FRAMES = 24;
export const WALL_JUMP_HORIZONTAL = 260;
export const WALL_SLIDE_SPEED = 120;
export const TERMINAL_VY = 780;

export const CAM_DEADZONE_X = 40;
export const CAM_DEADZONE_Y = 24;
export const CAM_LOOKAHEAD = 48;
export const CAM_LOOKAHEAD_RESPONSE = 9;

export const PLAYER_HURT_W = 18;
export const PLAYER_HURT_H = 36;

export const MUSIC_ID = "music.court";

export type Rect = { x: number; y: number; w: number; h: number };

export const ROOM = {
  bounds: { x: 0, y: 0, w: 1920, h: 540 } satisfies Rect,
  spawn: { x: 148, y: 424 },
  solids: [
    { x: 0, y: 460, w: 1920, h: 80 },
    { x: 1040, y: 160, w: 42, h: 300 },
  ] satisfies Rect[],
};
