/** Fixed-step blade-bearer. A line-for-line feel port of src/game. */

import {
  AIR_ACCEL,
  CAM_DEADZONE_X,
  CAM_DEADZONE_Y,
  CAM_LOOKAHEAD,
  CAM_LOOKAHEAD_RESPONSE,
  COYOTE_FRAMES,
  GRAVITY,
  GROUND_ACCEL,
  INTERNAL_H,
  INTERNAL_W,
  JUMP_BUFFER_FRAMES,
  JUMP_CUT,
  JUMP_VELOCITY,
  PLAYER_HURT_H,
  PLAYER_HURT_W,
  ROLL_FRAMES,
  ROLL_IFRAMES,
  ROLL_IFRAME_START,
  ROLL_SPEED,
  ROOM,
  RUN_SPEED,
  STEP,
  TERMINAL_VY,
  WALL_CLING_FRAMES,
  WALL_JUMP_HORIZONTAL,
  WALL_SLIDE_SPEED,
  type Rect,
} from "./tuning";

export type InputFrame = {
  moveX: number;
  jumpPressed: boolean;
  jumpHeld: boolean;
  rollPressed: boolean;
  debugPressed: boolean;
  resetPressed: boolean;
};

export const EMPTY_INPUT: InputFrame = {
  moveX: 0,
  jumpPressed: false,
  jumpHeld: false,
  rollPressed: false,
  debugPressed: false,
  resetPressed: false,
};

export function overlaps(a: Rect, b: Rect): boolean {
  return a.x < b.x + b.w && a.x + a.w > b.x && a.y < b.y + b.h && a.y + a.h > b.y;
}

function approach(current: number, target: number, accel: number, dt: number): number {
  const delta = target - current;
  const maxStep = accel * dt;
  if (Math.abs(delta) <= maxStep) return target;
  return current + Math.sign(delta) * maxStep;
}

export type Body = {
  x: number;
  y: number;
  w: number;
  h: number;
  vx: number;
  vy: number;
  facing: number;
  onGround: boolean;
  onWall: number;
  prevX: number;
  prevY: number;
};

function makeBody(x: number, y: number, w: number, h: number): Body {
  return {
    x,
    y,
    w,
    h,
    vx: 0,
    vy: 0,
    facing: 1,
    onGround: false,
    onWall: 0,
    prevX: x,
    prevY: y,
  };
}

function rectOf(b: Body): Rect {
  return { x: b.x, y: b.y, w: b.w, h: b.h };
}

function integrate(body: Body, solids: Rect[], dt: number): void {
  body.prevX = body.x;
  body.prevY = body.y;
  body.onGround = false;
  body.onWall = 0;

  body.x += body.vx * dt;
  for (const solid of solids) {
    if (body.y + body.h <= solid.y + 2 && body.vy >= 0) continue;
    if (!overlaps(rectOf(body), solid)) continue;
    if (body.vx > 0) {
      body.x = solid.x - body.w;
      body.onWall = 1;
      body.vx = 0;
    } else if (body.vx < 0) {
      body.x = solid.x + solid.w;
      body.onWall = -1;
      body.vx = 0;
    }
  }

  body.y += body.vy * dt;
  for (const solid of solids) {
    if (!overlaps(rectOf(body), solid)) continue;
    if (body.vy > 0 || body.prevY + body.h <= solid.y + 0.5) {
      body.y = solid.y - body.h;
      body.vy = 0;
      body.onGround = true;
    } else if (body.vy < 0) {
      body.y = solid.y + solid.h;
      body.vy = 0;
    }
  }

  probeGround(body, solids);
  probeWalls(body, solids);
}

function probeGround(body: Body, solids: Rect[]): void {
  const probe: Rect = {
    x: body.x + 1,
    y: body.y + body.h,
    w: Math.max(1, body.w - 2),
    h: 1.5,
  };
  let best: Rect | null = null;
  for (const solid of solids) {
    if (!overlaps(probe, solid)) continue;
    if (solid.y < body.y + body.h - 2) continue;
    if (best === null || solid.y < best.y) best = solid;
  }
  if (!best) return;
  body.onGround = true;
  if (body.vy >= 0) {
    body.vy = 0;
    body.y = best.y - body.h;
  }
}

function probeWalls(body: Body, solids: Rect[]): void {
  const inset = 4;
  const height = body.h - inset * 2;
  if (height <= 1) return;
  const left: Rect = { x: body.x - 1, y: body.y + inset, w: 1, h: height };
  const right: Rect = { x: body.x + body.w, y: body.y + inset, w: 1, h: height };
  const hitLeft = solids.some((solid) => overlaps(left, solid));
  const hitRight = solids.some((solid) => overlaps(right, solid));
  if (hitRight && !hitLeft) body.onWall = 1;
  else if (hitLeft && !hitRight) body.onWall = -1;
  else if (hitLeft && hitRight && body.onWall === 0) body.onWall = body.facing;
}

type State = {
  name: (player: Player) => string;
  enter: (player: Player) => void;
  exit: (player: Player) => void;
  tick: (player: Player, solids: Rect[], dt: number) => { next: State | null; moved: boolean };
};

function groundState(): State {
  return {
    name: (player) => (player.input.moveX !== 0 ? "run" : "idle"),
    enter: () => {},
    exit: () => {},
    tick: (player, solids, dt) => {
      if (player.jumpBuffer > 0 && player.body.onGround) {
        move(player, solids, dt, GROUND_ACCEL, null, true, true);
        return { next: airState(), moved: true };
      }
      if (player.input.rollPressed && player.body.onGround) {
        return { next: rollState(), moved: false };
      }
      move(player, solids, dt, GROUND_ACCEL, null, false, true);
      if (!player.body.onGround) return { next: airState(), moved: true };
      return { next: null, moved: true };
    },
  };
}

function airState(): State {
  return {
    name: (player) => (player.body.vy < 0 ? "jump" : "fall"),
    enter: () => {},
    exit: () => {},
    tick: (player, solids, dt) => {
      const coyoteJump = player.jumpBuffer > 0 && player.coyote > 0;
      if (player.canCut && !player.input.jumpHeld && player.body.vy < 0 && !coyoteJump) {
        player.body.vy *= player.jumpCut;
        player.canCut = false;
      }
      move(player, solids, dt, AIR_ACCEL, null, coyoteJump, true);
      if (player.body.onGround) return { next: groundState(), moved: true };
      if (
        player.body.onWall !== 0 &&
        player.input.moveX === player.body.onWall &&
        player.body.vy >= 0
      ) {
        return { next: wallState(), moved: true };
      }
      return { next: null, moved: true };
    },
  };
}

function wallState(): State {
  let dir = 0;
  let timer = WALL_CLING_FRAMES;
  return {
    name: () => "wall",
    enter: (player) => {
      dir = player.body.onWall || player.body.facing;
      timer = WALL_CLING_FRAMES;
      player.body.vx = 0;
      player.body.vy = 0;
      player.canCut = false;
    },
    exit: () => {},
    tick: (player, solids, dt) => {
      if (player.jumpBuffer > 0) {
        const away = -dir;
        move(player, solids, dt, AIR_ACCEL, away * WALL_JUMP_HORIZONTAL, true, true);
        return { next: airState(), moved: true };
      }
      if (player.input.moveX !== dir) return { next: airState(), moved: false };
      if (timer > 0) {
        player.body.vy = 0;
        timer -= 1;
      } else {
        player.body.vy = WALL_SLIDE_SPEED;
      }
      player.body.vx = 0;
      player.body.facing = dir;
      integrate(player.body, solids, dt);
      if (player.body.onGround) return { next: groundState(), moved: true };
      if (player.body.onWall !== dir) return { next: airState(), moved: true };
      return { next: null, moved: true };
    },
  };
}

function rollState(): State {
  let frame = 0;
  return {
    name: () => "roll",
    enter: (player) => {
      frame = 0;
      player.canCut = false;
    },
    exit: (player) => {
      player.invulnerable = false;
    },
    tick: (player, solids, dt) => {
      if (frame >= ROLL_FRAMES) {
        return {
          next: player.body.onGround ? groundState() : airState(),
          moved: false,
        };
      }
      frame += 1;
      const iframeEnd = ROLL_IFRAME_START + ROLL_IFRAMES - 1;
      const inRecovery = frame >= iframeEnd + 1;
      const cancel =
        inRecovery && player.jumpBuffer > 0 && (player.body.onGround || player.coyote > 0);
      player.invulnerable = ROLL_IFRAME_START <= frame && frame <= iframeEnd;
      move(player, solids, dt, GROUND_ACCEL, player.body.facing * ROLL_SPEED, cancel, true);
      if (cancel) return { next: airState(), moved: true };
      return { next: null, moved: true };
    },
  };
}

export type Player = {
  body: Body;
  state: State;
  input: InputFrame;
  coyote: number;
  jumpBuffer: number;
  canCut: boolean;
  invulnerable: boolean;
  jumpCut: number;
};

function move(
  player: Player,
  solids: Rect[],
  dt: number,
  accel: number,
  vxLock: number | null,
  impulse: boolean,
  gravity: boolean,
): void {
  const body = player.body;
  if (vxLock === null) {
    if (player.input.moveX !== 0) body.facing = player.input.moveX;
    body.vx = approach(body.vx, player.input.moveX * RUN_SPEED, accel, dt);
  } else {
    body.vx = vxLock;
  }
  if (gravity) body.vy = Math.min(TERMINAL_VY, body.vy + GRAVITY * dt);
  if (impulse) {
    body.vy = JUMP_VELOCITY;
    body.onGround = false;
    player.canCut = true;
    player.coyote = 0;
    player.jumpBuffer = 0;
  }
  integrate(body, solids, dt);
}

export function createPlayer(x: number, y: number): Player {
  const player: Player = {
    body: makeBody(x, y, PLAYER_HURT_W, PLAYER_HURT_H),
    state: groundState(),
    input: EMPTY_INPUT,
    coyote: COYOTE_FRAMES,
    jumpBuffer: 0,
    canCut: false,
    invulnerable: false,
    jumpCut: JUMP_CUT,
  };
  player.body.onGround = true;
  return player;
}

export function poseName(player: Player): string {
  return player.state.name(player);
}

export function spawnPlayer(player: Player, x: number, y: number): void {
  const body = player.body;
  body.x = x;
  body.y = y;
  body.prevX = x;
  body.prevY = y;
  body.vx = 0;
  body.vy = 0;
  body.facing = 1;
  body.onGround = true;
  body.onWall = 0;
  player.state.exit(player);
  player.state = groundState();
  player.state.enter(player);
  player.coyote = COYOTE_FRAMES;
  player.jumpBuffer = 0;
  player.canCut = false;
  player.invulnerable = false;
  player.input = EMPTY_INPUT;
}

export function tickPlayer(player: Player, frame: InputFrame, solids: Rect[], dt: number): void {
  player.input = frame;
  const startedOnGround = player.body.onGround;
  if (frame.jumpPressed) player.jumpBuffer = JUMP_BUFFER_FRAMES;
  for (let i = 0; i < 3; i += 1) {
    const { next, moved } = player.state.tick(player, solids, dt);
    if (!next) break;
    player.state.exit(player);
    player.state = next;
    player.state.enter(player);
    if (moved) break;
  }
  if (player.jumpBuffer > 0 && !(player.body.onGround && !startedOnGround)) {
    player.jumpBuffer -= 1;
  }
  if (player.body.onGround) {
    player.coyote = COYOTE_FRAMES;
    player.canCut = false;
  } else if (startedOnGround && !player.canCut) {
    player.coyote = COYOTE_FRAMES;
  } else if (player.coyote > 0) {
    player.coyote -= 1;
  }
}

export type Camera = {
  x: number;
  y: number;
  prevX: number;
  prevY: number;
  look: number;
};

export function createCamera(): Camera {
  return { x: 0, y: 0, prevX: 0, prevY: 0, look: 0 };
}

function clampCamera(cam: Camera, bounds: Rect): void {
  const maxX = Math.max(bounds.x, bounds.x + bounds.w - INTERNAL_W);
  const maxY = Math.max(bounds.y, bounds.y + bounds.h - INTERNAL_H);
  cam.x = Math.min(Math.max(cam.x, bounds.x), maxX);
  cam.y = Math.min(Math.max(cam.y, bounds.y), maxY);
}

export function snapCamera(cam: Camera, focusX: number, focusY: number, facing: number): void {
  cam.look = facing * CAM_LOOKAHEAD;
  cam.x = focusX + cam.look - INTERNAL_W / 2;
  cam.y = focusY - INTERNAL_H / 2;
  clampCamera(cam, ROOM.bounds);
  cam.prevX = cam.x;
  cam.prevY = cam.y;
}

export function tickCamera(
  cam: Camera,
  focusX: number,
  focusY: number,
  facing: number,
  dt: number,
): void {
  cam.prevX = cam.x;
  cam.prevY = cam.y;
  const target = facing * CAM_LOOKAHEAD;
  const blend = 1 - Math.exp(-CAM_LOOKAHEAD_RESPONSE * dt);
  cam.look += (target - cam.look) * blend;
  const centerX = cam.x + INTERNAL_W / 2;
  const centerY = cam.y + INTERNAL_H / 2;
  const dx = focusX + cam.look - centerX;
  const dy = focusY - centerY;
  if (Math.abs(dx) > CAM_DEADZONE_X) cam.x += dx - Math.sign(dx) * CAM_DEADZONE_X;
  if (Math.abs(dy) > CAM_DEADZONE_Y) cam.y += dy - Math.sign(dy) * CAM_DEADZONE_Y;
  clampCamera(cam, ROOM.bounds);
}

export function cameraOrigin(cam: Camera, alpha: number): { x: number; y: number } {
  return {
    x: Math.round(cam.prevX + (cam.x - cam.prevX) * alpha),
    y: Math.round(cam.prevY + (cam.y - cam.prevY) * alpha),
  };
}

export type Session = {
  player: Player;
  camera: Camera;
  debug: boolean;
  musicId: string;
};

export function createSession(): Session {
  const player = createPlayer(ROOM.spawn.x, ROOM.spawn.y);
  const camera = createCamera();
  snapCamera(camera, player.body.x + player.body.w / 2, player.body.y + player.body.h / 2, 1);
  return { player, camera, debug: false, musicId: "music.court" };
}

function keepInRoom(player: Player): void {
  const body = player.body;
  const bounds = ROOM.bounds;
  if (body.x < bounds.x) {
    body.x = bounds.x;
    if (body.vx < 0) body.vx = 0;
  }
  if (body.x + body.w > bounds.x + bounds.w) {
    body.x = bounds.x + bounds.w - body.w;
    if (body.vx > 0) body.vx = 0;
  }
  if (body.y > bounds.y + bounds.h) {
    body.y = ROOM.spawn.y;
    body.vy = 0;
  }
}

export function tickSession(session: Session, frame: InputFrame, dt = STEP): void {
  if (frame.debugPressed) session.debug = !session.debug;
  if (frame.resetPressed) {
    spawnPlayer(session.player, ROOM.spawn.x, ROOM.spawn.y);
    const body = session.player.body;
    snapCamera(session.camera, body.x + body.w / 2, body.y + body.h / 2, body.facing);
  }
  tickPlayer(session.player, frame, ROOM.solids, dt);
  keepInRoom(session.player);
  const body = session.player.body;
  tickCamera(session.camera, body.x + body.w / 2, body.y + body.h / 2, body.facing, dt);
}

function frame(
  moveX = 0,
  jumpPressed = false,
  jumpHeld = false,
  rollPressed = false,
): InputFrame {
  return { ...EMPTY_INPUT, moveX, jumpPressed, jumpHeld, rollPressed };
}

function grounded(x: number, floorY: number, floorW = 400): { player: Player; solids: Rect[] } {
  const solids = [{ x: 0, y: floorY, w: floorW, h: 80 }];
  const player = createPlayer(x, floorY - PLAYER_HURT_H);
  for (let i = 0; i < 3; i += 1) tickPlayer(player, frame(), solids, STEP);
  return { player, solids };
}

function holdJumpHeight(holdFrames: number): number {
  const { player, solids } = grounded(40, 400);
  const start = player.body.y;
  let peak = start;
  for (let i = 0; i < 90; i += 1) {
    const pressed = i === 0;
    const held = i < holdFrames;
    tickPlayer(player, frame(0, pressed, held), solids, STEP);
    peak = Math.min(peak, player.body.y);
  }
  return start - peak;
}

/** Throws if the port drifts from the Python feel checks. Safe to call at import. */
export function assertMovement(): void {
  const full = holdJumpHeight(40);
  const short = holdJumpHeight(1);
  if (full < 50 || full > 90) throw new Error(`full jump height ${full.toFixed(2)}px`);
  if (short >= full * 0.75) throw new Error(`short hop ${short.toFixed(2)} not discernable`);

  const run = grounded(80, 400);
  const startX = run.player.body.x;
  for (let i = 0; i < 20; i += 1) tickPlayer(run.player, frame(1), run.solids, STEP);
  if (run.player.body.x <= startX + 10) throw new Error("D did not move right");
  if (run.player.body.facing !== 1) throw new Error("facing did not follow D");
  const right = run.player.body.x;
  for (let i = 0; i < 20; i += 1) tickPlayer(run.player, frame(-1), run.solids, STEP);
  if (run.player.body.x >= right - 10) throw new Error("A did not move left");
  const facingLeft = Number(run.player.body.facing);
  if (facingLeft !== -1) throw new Error("facing did not follow A");

  const floorW = 90;
  const solids: Rect[] = [{ x: 0, y: 400, w: floorW, h: 40 }];
  const trial = (pressOn: number): boolean => {
    const player = createPlayer(20, 400 - PLAYER_HURT_H);
    for (let i = 0; i < 4; i += 1) tickPlayer(player, frame(), solids, STEP);
    let airTicks = 0;
    for (let n = 0; n < 60; n += 1) {
      if (!player.body.onGround) {
        const press = airTicks === pressOn;
        tickPlayer(player, frame(1, press, press), solids, STEP);
        if (press) return player.body.vy < -100;
        airTicks += 1;
      } else {
        tickPlayer(player, frame(1), solids, STEP);
      }
    }
    throw new Error(`never reached coyote frame ${pressOn}`);
  };
  for (let i = 0; i < COYOTE_FRAMES; i += 1) {
    if (!trial(i)) throw new Error(`coyote failed on airborne frame ${i}`);
  }
  if (trial(COYOTE_FRAMES)) throw new Error("coyote succeeded one frame too late");

  const floor: Rect[] = [{ x: 0, y: 500, w: 400, h: 40 }];
  const spent = (extraAir: number): boolean => {
    const player = createPlayer(40, 40);
    player.body.onGround = false;
    player.coyote = 0;
    player.state = airState();
    tickPlayer(player, frame(0, true, true), [], STEP);
    for (let i = 0; i < extraAir; i += 1) tickPlayer(player, frame(), [], STEP);
    player.body.y = 500 - PLAYER_HURT_H - 0.5;
    player.body.vy = 80;
    tickPlayer(player, frame(), floor, STEP);
    if (!player.body.onGround) throw new Error("buffer trial did not land");
    tickPlayer(player, frame(), floor, STEP);
    return player.body.vy < -100;
  };
  if (!spent(JUMP_BUFFER_FRAMES - 2)) throw new Error("jump buffer failed inside the window");
  if (spent(JUMP_BUFFER_FRAMES - 1)) throw new Error("jump buffer survived past the window");

  const armed = createPlayer(40, 40);
  armed.body.onGround = false;
  armed.coyote = 0;
  armed.state = airState();
  tickPlayer(armed, frame(0, true, true), [], STEP);
  const seen = [armed.jumpBuffer];
  for (let i = 0; i < JUMP_BUFFER_FRAMES; i += 1) {
    tickPlayer(armed, frame(), [], STEP);
    seen.push(armed.jumpBuffer);
  }
  const expect = [5, 4, 3, 2, 1, 0, 0];
  if (seen.length !== expect.length || seen.some((n, i) => n !== expect[i])) {
    throw new Error(`jump buffer decay ${seen.join(",")}`);
  }

  const rolled = grounded(40, 400);
  const flags: boolean[] = [];
  const names: string[] = [];
  for (let i = 0; i < ROLL_FRAMES + 2; i += 1) {
    tickPlayer(rolled.player, frame(0, false, false, i === 0), rolled.solids, STEP);
    names.push(poseName(rolled.player));
    flags.push(rolled.player.invulnerable);
  }
  if (names[0] !== "roll") throw new Error("roll did not start on the press frame");
  if (names.slice(0, ROLL_FRAMES).some((name) => name !== "roll")) {
    throw new Error("roll length drifted");
  }
  const iframeEnd = ROLL_IFRAME_START + ROLL_IFRAMES - 1;
  flags.slice(0, ROLL_FRAMES).forEach((active, index) => {
    const frameNo = index + 1;
    const wanted = ROLL_IFRAME_START <= frameNo && frameNo <= iframeEnd;
    if (active !== wanted) throw new Error(`i-frame frame ${frameNo}`);
  });

  const cancel = grounded(40, 400);
  for (let i = 0; i < iframeEnd; i += 1) {
    tickPlayer(cancel.player, frame(0, false, false, i === 0), cancel.solids, STEP);
  }
  tickPlayer(cancel.player, frame(0, true, true), cancel.solids, STEP);
  const cancelPose = poseName(cancel.player);
  if (cancelPose !== "jump" && cancelPose !== "fall") {
    throw new Error(`recovery did not cancel into a jump (${cancelPose})`);
  }
  const early = grounded(40, 400);
  tickPlayer(early.player, frame(0, false, false, true), early.solids, STEP);
  tickPlayer(early.player, frame(0, true, true), early.solids, STEP);
  if (poseName(early.player) !== "roll") throw new Error("jump cancelled the roll during i-frames");

  const floorY = 460;
  const wallSolids: Rect[] = [
    { x: 0, y: floorY, w: 800, h: 80 },
    { x: 300, y: floorY - 300, w: 42, h: 300 },
  ];
  const climber = createPlayer(300 - PLAYER_HURT_H - 8, floorY - PLAYER_HURT_H - 180);
  climber.body.onGround = false;
  climber.coyote = 0;
  climber.state = airState();
  let clung = 0;
  let slid = false;
  for (let i = 0; i < 90; i += 1) {
    tickPlayer(climber, frame(1), wallSolids, STEP);
    if (poseName(climber) === "wall" && climber.body.vy === 0) clung += 1;
    if (poseName(climber) === "wall" && climber.body.vy > 0) {
      slid = true;
      break;
    }
  }
  if (clung < WALL_CLING_FRAMES) throw new Error(`cling held for ${clung} frames`);
  if (!slid) throw new Error("wall did not start sliding");
  const before = climber.body.x;
  tickPlayer(climber, frame(1, true, true), wallSolids, STEP);
  if (climber.body.vx > -WALL_JUMP_HORIZONTAL + 30) {
    throw new Error(`wall jump vx ${climber.body.vx.toFixed(1)}`);
  }
  if (climber.body.x >= before) throw new Error("wall jump did not move off the wall");
}

assertMovement();
