import { useEffect, useRef, useState, type PointerEvent as ReactPointerEvent, type ReactNode } from "react";
import { ChevronLeft, ChevronRight, RotateCw } from "lucide-react";
import { INTERNAL_H, INTERNAL_W, MAX_FRAME_STEPS, STEP } from "@/veilstep/tuning";
import {
  createSession,
  poseName,
  tickSession,
  type InputFrame,
  type Session,
} from "@/veilstep/sim";
import { createAnim, drawWorld, tickAnim, type Sheet } from "@/veilstep/draw";

type TouchHeld = { left: boolean; right: boolean; jump: boolean; roll: boolean };

type Probe = {
  setKeys: (codes: string[]) => void;
  getX: () => number;
  getSpeed: () => number;
  getFacing: () => number;
};

declare global {
  interface Window {
    __controlsTest?: Probe;
  }
}

const assetUrls = import.meta.glob("../../assets/**/*", {
  query: "?url",
  import: "default",
  eager: true,
}) as Record<string, string>;

function bundledAsset(relPath: string): string | null {
  return assetUrls[`../../assets/${relPath}`] ?? null;
}

const EMPTY_TOUCH: TouchHeld = { left: false, right: false, jump: false, roll: false };

let touchBridge: { set: (partial: Partial<TouchHeld>) => void } | null = null;

function CourtDrone() {
  let ctx: AudioContext | null = null;
  return {
    async start(src: string | null): Promise<() => void> {
      if (src) {
        const audio = new Audio(src);
        audio.loop = true;
        audio.volume = 0.55;
        try {
          await audio.play();
          return () => {
            audio.pause();
          };
        } catch {
          /* missing file: a quiet stand-in keeps the music id audible */
        }
      }
      const AudioCtx = window.AudioContext;
      ctx = new AudioCtx();
      await ctx.resume();
      const master = ctx.createGain();
      master.gain.value = 0.045;
      master.connect(ctx.destination);
      const oscillators: OscillatorNode[] = [];
      for (const hz of [73, 110, 164]) {
        const osc = ctx.createOscillator();
        osc.type = "sine";
        osc.frequency.value = hz;
        const gain = ctx.createGain();
        gain.gain.value = hz === 73 ? 0.7 : 0.25;
        osc.connect(gain);
        gain.connect(master);
        osc.start();
        oscillators.push(osc);
      }
      return () => {
        oscillators.forEach((osc) => osc.stop());
        void ctx?.close();
      };
    },
  };
}

export function VeilstepStage() {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [live, setLive] = useState(false);
  const [pose, setPose] = useState("idle");
  const [debug, setDebug] = useState(false);
  const [fps, setFps] = useState(0);
  const liveRef = useRef(false);
  const debugShown = useRef(false);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.imageSmoothingEnabled = false;

    const session: Session = createSession();
    const anim = createAnim();
    let sheet: Sheet | null = null;
    let musicSrc: string | null = null;
    let stopAudio: (() => void) | null = null;
    let loggedMissing = false;

    const real = new Set<string>();
    let injected: Set<string> | null = null;
    const touch: TouchHeld = { ...EMPTY_TOUCH };
    let prevJump = false;
    let prevRoll = false;
    let prevDebug = false;
    let prevReset = false;

    const probe: Probe = {
      setKeys(codes) {
        injected = new Set(codes);
        liveRef.current = true;
        setLive(true);
      },
      getX: () => session.player.body.x,
      getSpeed: () => Math.abs(session.player.body.vx),
      getFacing: () => session.player.body.facing,
    };
    window.__controlsTest = probe;

    const poll = (): InputFrame => {
      const codes = injected ?? real;
      const down = (code: string) => codes.has(code);
      const touchOn = injected === null;
      const right = down("KeyD") || down("ArrowRight") || (touchOn && touch.right);
      const left = down("KeyA") || down("ArrowLeft") || (touchOn && touch.left);
      let moveX = 0;
      if (right && !left) moveX = 1;
      else if (left && !right) moveX = -1;
      const jumpHeld =
        down("Space") || down("KeyW") || down("ArrowUp") || (touchOn && touch.jump);
      const rollHeld =
        down("KeyK") || down("ShiftLeft") || down("ShiftRight") || (touchOn && touch.roll);
      const debugDown = down("F1");
      const resetDown = down("KeyR");
      const frame: InputFrame = {
        moveX,
        jumpPressed: jumpHeld && !prevJump,
        jumpHeld,
        rollPressed: rollHeld && !prevRoll,
        debugPressed: debugDown && !prevDebug,
        resetPressed: resetDown && !prevReset,
      };
      prevJump = jumpHeld;
      prevRoll = rollHeld;
      prevDebug = debugDown;
      prevReset = resetDown;
      return frame;
    };

    const paint = (alpha: number) => {
      drawWorld(ctx, session, alpha, anim, sheet);
    };

    paint(1);
    let raf = 0;
    let acc = 0;
    let last = performance.now();
    let fpsFrames = 0;
    let fpsStamp = last;
    let poseStamp = "";

    const loop = (now: number) => {
      const delta = Math.min(0.1, (now - last) / 1000);
      last = now;
      if (liveRef.current) {
        acc += delta;
        let steps = 0;
        while (acc >= STEP && steps < MAX_FRAME_STEPS) {
          tickSession(session, poll(), STEP);
          tickAnim(anim, `player.${poseName(session.player)}`, STEP);
          acc -= STEP;
          steps += 1;
        }
        if (steps === MAX_FRAME_STEPS) acc = 0;
      } else {
        tickAnim(anim, "player.idle", delta);
        acc = 0;
      }
      const alpha = liveRef.current ? acc / STEP : 1;
      paint(alpha);
      fpsFrames += 1;
      if (now - fpsStamp >= 400) {
        setFps(fpsFrames / ((now - fpsStamp) / 1000));
        fpsFrames = 0;
        fpsStamp = now;
        if (session.debug !== debugShown.current) {
          debugShown.current = session.debug;
          setDebug(session.debug);
        }
        const nextPose = poseName(session.player);
        if (nextPose !== poseStamp) {
          poseStamp = nextPose;
          setPose(nextPose);
        }
      }
      raf = requestAnimationFrame(loop);
    };
    raf = requestAnimationFrame(loop);

    const onKeyDown = (event: KeyboardEvent) => {
      if (event.repeat) return;
      real.add(event.code);
      const gameKey =
        event.code === "Space" ||
        event.code.startsWith("Arrow") ||
        event.code === "KeyA" ||
        event.code === "KeyD" ||
        event.code === "KeyW" ||
        event.code === "KeyK" ||
        event.code === "KeyR" ||
        event.code.startsWith("Shift");
      if (gameKey) event.preventDefault();
      if (event.code !== "F1" && event.code !== "KeyR") {
        liveRef.current = true;
        setLive(true);
      }
    };
    const onKeyUp = (event: KeyboardEvent) => {
      real.delete(event.code);
    };
    const clearReal = () => real.clear();
    window.addEventListener("keydown", onKeyDown);
    window.addEventListener("keyup", onKeyUp);
    window.addEventListener("blur", clearReal);

    const touchApi = {
      set(partial: Partial<TouchHeld>) {
        Object.assign(touch, partial);
        if (partial.left || partial.right || partial.jump || partial.roll) {
          liveRef.current = true;
          setLive(true);
        }
      },
    };
    (canvas as HTMLCanvasElement & { __touch?: typeof touchApi }).__touch = touchApi;
    touchBridge = touchApi;

    let cancelled = false;
    void (async () => {
      try {
        const manifest = (await fetch("/veil-assets/manifest.json").then((res) => {
          if (!res.ok) throw new Error("manifest");
          return res.json();
        })) as {
          audio?: Record<string, { path?: string }>;
          sprites?: { player?: { sheet?: string } };
        };
        const musicPath = manifest.audio?.["music.court"]?.path;
        const music = musicPath ? bundledAsset(musicPath) : null;
        if (music) musicSrc = music;
        const sheetPath = manifest.sprites?.player?.sheet;
        const sheetUrl = sheetPath ? bundledAsset(sheetPath) : null;
        if (sheetUrl) {
          const image = new Image();
          image.src = sheetUrl;
          await image.decode();
          if (!cancelled) sheet = { image, frameW: 48, frameH: 48 };
        } else if (!loggedMissing) {
          console.info("veilstep: placeholder art, music.court has no file");
          loggedMissing = true;
        }
      } catch {
        if (!loggedMissing) {
          console.info("veilstep: placeholder art, music.court has no file");
          loggedMissing = true;
        }
      }
    })();

    const beginAudio = () => {
      if (stopAudio) return;
      const drone = CourtDrone();
      void drone.start(musicSrc).then((stop) => {
        stopAudio = stop;
      });
    };
    window.addEventListener("pointerdown", beginAudio, { once: true });
    window.addEventListener("keydown", beginAudio, { once: true });

    return () => {
      cancelled = true;
      cancelAnimationFrame(raf);
      window.removeEventListener("keydown", onKeyDown);
      window.removeEventListener("keyup", onKeyUp);
      window.removeEventListener("blur", clearReal);
      if (window.__controlsTest === probe) delete window.__controlsTest;
      if (touchBridge === touchApi) touchBridge = null;
      stopAudio?.();
    };
  }, []);

  return (
    <main className="flex h-dvh flex-col overflow-hidden bg-ink-deep text-paper">
      <header className="flex shrink-0 items-end justify-between gap-4 px-4 pt-3 sm:px-6 sm:pt-4">
        <div>
          <p className="font-display text-lg tracking-widest text-gold">VEIL STEP</p>
          <p className="text-sm text-fog">Under Hermon, before the oath breaks.</p>
        </div>
        <p className="text-right text-xs tracking-wide text-fog uppercase">
          {pose}
          {debug ? ` · ${fps.toFixed(0)} fps · music.court` : ""}
        </p>
      </header>

      <div className="fit-stage relative w-full px-3 py-2">
        <div className="relative max-h-full max-w-full">
          <canvas
            ref={canvasRef}
            width={INTERNAL_W}
            height={INTERNAL_H}
            className="pixel-view block border border-stone bg-ink"
            aria-label="Highland path. A hooded blade-bearer stands on the stone."
          />
          {!live ? (
            <div className="absolute inset-0 flex items-center justify-center">
              <button
                type="button"
                onClick={() => {
                  liveRef.current = true;
                  setLive(true);
                }}
                className="border border-gold bg-ink/90 px-6 py-3 font-display text-sm tracking-widest text-paper"
              >
                Step in
              </button>
            </div>
          ) : null}
        </div>
      </div>

      <p className="shrink-0 px-4 pb-2 text-center text-xs text-fog sm:px-6 sm:text-sm">
        A D move · Space jump · K roll · hold jump for height · F1 hitboxes · R reset
      </p>

      <div className="grid shrink-0 grid-cols-[auto_1fr_auto] items-end gap-3 px-3 pb-3 sm:hidden">
        <div className="flex gap-2">
          <TouchButton label="Move left" code="left">
            <ChevronLeft aria-hidden />
          </TouchButton>
          <TouchButton label="Move right" code="right">
            <ChevronRight aria-hidden />
          </TouchButton>
        </div>
        <span />
        <div className="flex gap-2">
          <TouchButton label="Roll" code="roll">
            <RotateCw aria-hidden />
          </TouchButton>
          <TouchButton label="Jump" code="jump" prominent>
            Jump
          </TouchButton>
        </div>
      </div>
    </main>
  );
}

function TouchButton({
  label,
  code,
  prominent,
  children,
}: {
  label: string;
  code: keyof TouchHeld;
  prominent?: boolean;
  children: ReactNode;
}) {
  const hold = (down: boolean) => (event: ReactPointerEvent<HTMLButtonElement>) => {
    event.preventDefault();
    const api = touchBridge;
    api?.set({ [code]: down });
  };
  return (
    <button
      type="button"
      aria-label={label}
      className={`flex h-12 min-w-12 items-center justify-center border border-stone bg-ink text-paper select-none ${
        prominent ? "min-w-16 border-gold text-gold" : ""
      }`}
      onPointerDown={hold(true)}
      onPointerUp={hold(false)}
      onPointerCancel={hold(false)}
      onPointerLeave={hold(false)}
    >
      {children}
    </button>
  );
}
