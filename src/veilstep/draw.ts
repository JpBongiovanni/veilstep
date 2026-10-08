/** Placeholder highland and blade-bearer. A real sheet replaces the pose. */

import { ROOM } from "./tuning";
import { cameraOrigin, poseName, type Session } from "./sim";

const INK = "#14171c";
const INK_DEEP = "#0c0e12";
const STONE = "#3c4654";
const STONE_DARK = "#2a313c";
const FOG = "rgba(127, 147, 168, 0.16)";
const PAPER = "#e6e1d6";
const BLADE = "#d7d2c8";
const CUT = "#e23d3d";
const SEAL = "#7dcea0";
const GOLD = "#e0a045";
const VIOLET = "#6e5b8a";

export type Sheet = {
  image: CanvasImageSource;
  frameW: number;
  frameH: number;
};

type Clip = { row: number; frames: number; loop: boolean };

const CLIPS: Record<string, Clip> = {
  idle: { row: 0, frames: 4, loop: true },
  run: { row: 1, frames: 6, loop: true },
  jump: { row: 2, frames: 2, loop: false },
  fall: { row: 3, frames: 2, loop: true },
  wall: { row: 4, frames: 2, loop: true },
  roll: { row: 5, frames: 6, loop: false },
};

export type Anim = { id: string; frame: number; time: number };

export function createAnim(): Anim {
  return { id: "", frame: 0, time: 0 };
}

const FPS: Record<string, number> = {
  idle: 6,
  run: 12,
  jump: 8,
  fall: 8,
  wall: 6,
  roll: 20,
};

export function tickAnim(anim: Anim, id: string, step: number): void {
  if (anim.id !== id) {
    anim.id = id;
    anim.frame = 0;
    anim.time = 0;
  }
  const pose = id.split(".")[1] ?? "idle";
  const clip = CLIPS[pose];
  const fps = FPS[pose] ?? 8;
  if (!clip || fps <= 0) return;
  anim.time += step;
  const duration = 1 / fps;
  while (anim.time >= duration) {
    anim.time -= duration;
    const next = anim.frame + 1;
    if (next >= clip.frames) {
      if (clip.loop) anim.frame = 0;
      else {
        anim.frame = clip.frames - 1;
        anim.time = 0;
        break;
      }
    } else {
      anim.frame = next;
    }
  }
}

function px(left: number, local: number, facing: number): number {
  if (facing >= 0) return left + local;
  return left + 48 - local;
}

function poly(
  ctx: CanvasRenderingContext2D,
  left: number,
  top: number,
  facing: number,
  pts: Array<[number, number]>,
): void {
  ctx.beginPath();
  pts.forEach(([lx, ly], i) => {
    const x = px(left, lx, facing);
    const y = top + ly;
    if (i === 0) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  });
  ctx.closePath();
  ctx.fill();
}

function drawBearer(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  w: number,
  h: number,
  facing: number,
  pose: string,
  frame: number,
  invulnerable: boolean,
): void {
  const cx = Math.round(x + w / 2);
  const feet = Math.round(y + h);
  const left = cx - 24;
  const top = feet - 48;
  const sign = facing >= 0 ? 1 : -1;

  if (pose === "roll") {
    const spin = (frame % 6) * 2;
    ctx.fillStyle = invulnerable && frame % 2 === 0 ? SEAL : INK;
    ctx.beginPath();
    ctx.ellipse(px(left, 24, sign), top + 36 + (spin % 3), 18, 10, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = STONE_DARK;
    ctx.beginPath();
    ctx.ellipse(px(left, 23, sign), top + 36, 11, 6, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = BLADE;
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(px(left, 30, sign), top + 34);
    ctx.lineTo(px(left, 46, sign), top + 28 - spin / 2);
    ctx.stroke();
    ctx.fillStyle = GOLD;
    ctx.beginPath();
    ctx.arc(px(left, 22, sign), top + 36, 2, 0, Math.PI * 2);
    ctx.fill();
    return;
  }

  if (pose === "wall") {
    const press = frame % 2 === 0 ? 2 : 0;
    ctx.fillStyle = invulnerable ? SEAL : INK;
    poly(ctx, left, top, sign, [
      [26 + press, 10],
      [34 + press, 18],
      [36 + press, 44],
      [18 + press, 44],
      [20 + press, 16],
    ]);
    ctx.strokeStyle = GOLD;
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(px(left, 28 + press, sign), top + 22);
    ctx.lineTo(px(left, 30 + press, sign), top + 32);
    ctx.stroke();
    ctx.strokeStyle = BLADE;
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(px(left, 24, sign), top + 30);
    ctx.lineTo(px(left, 24, sign), top + 46);
    ctx.stroke();
    ctx.fillStyle = PAPER;
    ctx.beginPath();
    ctx.arc(px(left, 30 + press, sign), top + 16, 2, 0, Math.PI * 2);
    ctx.fill();
    return;
  }

  let bob = pose === "idle" ? (frame % 4) - 1 : 0;
  let tuck = 0;
  let hem = 44;
  let hoodY = 14;
  if (pose === "jump") {
    tuck = 8;
    hem = 36;
    hoodY = 16;
  } else if (pose === "fall") {
    hem = 46;
    hoodY = 12;
    tuck = -2;
  }
  let step = 0;
  if (pose === "run") {
    step = (frame % 6) - 2;
    bob = frame % 2 === 0 ? -1 : 0;
  }

  ctx.fillStyle = "rgba(8, 9, 12, 0.45)";
  ctx.beginPath();
  ctx.ellipse(cx, feet - 2, 14, 3, 0, 0, Math.PI * 2);
  ctx.fill();

  if (invulnerable) {
    ctx.fillStyle = SEAL;
    const ghost = 6 * sign;
    poly(ctx, left, top, sign, [
      [16 + ghost, 12],
      [8 + ghost, hem],
      [30 + ghost, hem],
      [28 + ghost, 18],
    ]);
  }

  ctx.fillStyle = STONE;
  poly(ctx, left, top, sign, [
    [20, 6 + bob],
    [8, hem + 1 + bob],
    [36, hem + 1 + bob],
    [32, 14 + bob],
  ]);
  ctx.strokeStyle = PAPER;
  ctx.lineWidth = 1;
  ctx.stroke();
  ctx.fillStyle = INK;
  poly(ctx, left, top, sign, [
    [20, 8 + bob],
    [12, hem - 1 + bob],
    [32, hem - 1 + bob],
    [28, 16 + bob],
  ]);
  ctx.fillStyle = STONE_DARK;
  poly(ctx, left, top, sign, [
    [20, 12 + bob],
    [14, hem - 2 + bob],
    [30, hem - 2 + bob],
    [27, 18 + bob],
  ]);
  ctx.fillStyle = INK;
  poly(ctx, left, top, sign, [
    [14, hoodY + bob],
    [24, hoodY - 2 + bob],
    [28, hoodY + 6 + bob],
    [18, hoodY + 8 + bob],
  ]);
  ctx.strokeStyle = PAPER;
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(px(left, 18, sign), top + hoodY + bob);
  ctx.lineTo(px(left, 23, sign), top + hoodY + bob);
  ctx.stroke();
  ctx.strokeStyle = GOLD;
  ctx.beginPath();
  ctx.moveTo(px(left, 22, sign), top + 20 + bob);
  ctx.lineTo(px(left, 20, sign), top + 26 + bob);
  ctx.lineTo(px(left, 23, sign), top + 30 + bob);
  ctx.stroke();

  const leg = 4 + step;
  ctx.strokeStyle = STONE;
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(px(left, 18, sign), top + hem - 6);
  ctx.lineTo(px(left, 16 + leg, sign), top + 47);
  ctx.stroke();
  ctx.beginPath();
  ctx.moveTo(px(left, 24, sign), top + hem - 6);
  ctx.lineTo(px(left, 26 - leg, sign), top + 47 - tuck);
  ctx.stroke();

  ctx.fillStyle = BLADE;
  poly(ctx, left, top, sign, [
    [30, 28 + bob],
    [44, 20 + bob - tuck / 2],
    [46, 23 + bob - tuck / 2],
    [32, 32 + bob],
  ]);
  ctx.strokeStyle = GOLD;
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(px(left, 30, sign), top + 30 + bob);
  ctx.lineTo(px(left, 33, sign), top + 30 + bob);
  ctx.stroke();
}

function ridge(
  ctx: CanvasRenderingContext2D,
  color: string,
  camX: number,
  factor: number,
  points: Array<[number, number]>,
): void {
  const ox = -camX * factor;
  ctx.fillStyle = color;
  ctx.beginPath();
  points.forEach(([x, y], i) => {
    const pxn = Math.round(x + ox);
    if (i === 0) ctx.moveTo(pxn, y);
    else ctx.lineTo(pxn, y);
  });
  ctx.lineTo(1040, 540);
  ctx.lineTo(-80, 540);
  ctx.closePath();
  ctx.fill();
}

export function drawWorld(
  ctx: CanvasRenderingContext2D,
  session: Session,
  alpha: number,
  anim: Anim,
  sheet: Sheet | null,
): void {
  const { x: camX, y: camY } = cameraOrigin(session.camera, alpha);
  ctx.fillStyle = INK;
  ctx.fillRect(0, 0, 960, 540);
  for (let band = 0; band < 540; band += 4) {
    const t = band / 540;
    const r = Math.round(20 + (28 - 20) * t);
    const g = Math.round(23 + (40 - 23) * t);
    const b = Math.round(28 + (54 - 28) * t);
    ctx.fillStyle = `rgb(${r},${g},${b})`;
    ctx.fillRect(0, band, 960, 4);
  }

  ridge(ctx, STONE_DARK, camX, 0.22, [
    [0, 390],
    [140, 300],
    [280, 340],
    [460, 250],
    [620, 310],
    [860, 220],
    [1040, 280],
    [1280, 240],
    [1500, 320],
    [1760, 270],
    [2000, 340],
  ]);
  const peakX = Math.round(860 - camX * 0.22);
  ctx.strokeStyle = GOLD;
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(peakX, 220);
  ctx.lineTo(peakX + 10, 236);
  ctx.stroke();

  ridge(ctx, STONE, camX, 0.45, [
    [0, 430],
    [200, 380],
    [420, 410],
    [700, 360],
    [980, 400],
    [1300, 370],
    [1680, 420],
    [2000, 390],
  ]);

  ctx.fillStyle = FOG;
  ctx.fillRect(0, 360 - Math.floor(camY / 6), 960, 70);

  for (const solid of ROOM.solids) {
    const sx = Math.round(solid.x - camX);
    const sy = Math.round(solid.y - camY);
    const tall = solid.h > solid.w * 2;
    if (tall) {
      ctx.fillStyle = STONE_DARK;
      ctx.fillRect(sx, sy, solid.w, solid.h);
      ctx.fillStyle = STONE;
      ctx.fillRect(sx + 4, sy + 8, Math.max(1, solid.w - 10), solid.h - 8);
      ctx.strokeStyle = GOLD;
      ctx.beginPath();
      ctx.moveTo(sx + solid.w / 2, sy + 16);
      ctx.lineTo(sx + solid.w / 2 - 4, sy + solid.h / 2);
      ctx.lineTo(sx + solid.w / 2 + 2, sy + solid.h - 24);
      ctx.stroke();
      ctx.fillStyle = VIOLET;
      ctx.fillRect(sx, sy + solid.h / 3, 4, 18);
      ctx.strokeStyle = INK;
      for (let course = sy + 18; course < sy + solid.h; course += 22) {
        ctx.beginPath();
        ctx.moveTo(sx + 4, course);
        ctx.lineTo(sx + solid.w - 4, course);
        ctx.stroke();
      }
    } else {
      ctx.fillStyle = INK;
      ctx.fillRect(sx, sy, solid.w, solid.h);
      ctx.fillStyle = STONE;
      ctx.fillRect(sx, sy, solid.w, 22);
      ctx.strokeStyle = SEAL;
      ctx.beginPath();
      ctx.moveTo(sx, sy + 1);
      ctx.lineTo(sx + solid.w, sy + 1);
      ctx.stroke();
      ctx.strokeStyle = INK_DEEP;
      for (let course = sy + 16; course < sy + solid.h; course += 14) {
        ctx.beginPath();
        ctx.moveTo(sx, course);
        ctx.lineTo(sx + solid.w, course);
        ctx.stroke();
      }
    }
  }

  const body = session.player.body;
  const x = body.prevX + (body.x - body.prevX) * alpha;
  const y = body.prevY + (body.y - body.prevY) * alpha;
  const pose = poseName(session.player);
  const clip = CLIPS[pose];
  if (sheet && clip) {
    const col = Math.min(anim.frame, clip.frames - 1);
    const sw = sheet.frameW;
    const sh = sheet.frameH;
    const left = Math.round(x + body.w / 2 - sw / 2) - camX;
    const top = Math.round(y + body.h - sh) - camY;
    ctx.save();
    if (body.facing < 0) {
      ctx.translate(left + sw, top);
      ctx.scale(-1, 1);
      ctx.drawImage(sheet.image, col * sw, clip.row * sh, sw, sh, 0, 0, sw, sh);
    } else {
      ctx.drawImage(sheet.image, col * sw, clip.row * sh, sw, sh, left, top, sw, sh);
    }
    ctx.restore();
  } else {
    drawBearer(ctx, x - camX, y - camY, body.w, body.h, body.facing, pose, anim.frame, session.player.invulnerable);
  }

  if (session.debug) {
    ctx.strokeStyle = session.player.invulnerable ? SEAL : CUT;
    ctx.lineWidth = 1;
    ctx.strokeRect(Math.round(x - camX), Math.round(y - camY), body.w, body.h);
  }

  ctx.fillStyle = "rgba(230, 225, 214, 0.72)";
  ctx.font = "13px Outfit, sans-serif";
  ctx.fillText("Highland path", 16, 28);
}
