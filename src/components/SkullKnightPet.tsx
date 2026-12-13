"use client";

import { useEffect, useRef } from "react";

// Sprite sheet is drawn by scripts/generate-skull-knight.py
const SHEET = "/skull-knight.png";
const CELL = 56;
const COLUMNS = 8;
const ROWS = 10;
const LIGHT_ROW = 9;

const WALK_SPEED = 46; // px per second
const GRAVITY = 2400; // px per second²
const HARD_FALL = 0.4; // share of the viewport height that hurts
const RUB_TURNS = 3; // direction changes that count as a tickle
const RUB_WINDOW = 1200; // ms
const RUB_DISTANCE = 10; // px

type Pose = "idle" | "walk" | "held" | "fall" | "sit" | "sleep" | "wave" | "happy" | "sulk";

const POSES: Record<Pose, { row: number; frames: number; ms: number }> = {
  idle: { row: 0, frames: 6, ms: 190 },
  walk: { row: 1, frames: 8, ms: 95 },
  held: { row: 2, frames: 4, ms: 130 },
  fall: { row: 3, frames: 5, ms: 260 },
  sit: { row: 4, frames: 6, ms: 320 },
  sleep: { row: 5, frames: 6, ms: 380 },
  wave: { row: 6, frames: 4, ms: 170 },
  happy: { row: 7, frames: 6, ms: 120 },
  sulk: { row: 8, frames: 8, ms: 170 },
};

const LINES: Partial<Record<Pose, string>> = {
  wave: "the night is quiet. for now.",
  happy: "...stop that. heh.",
  held: "put. me. down.",
  sulk: "...i meant to do that.",
  sleep: "zzz",
};

const between = (min: number, max: number) => min + Math.random() * (max - min);
const clamp = (value: number, max: number) => Math.min(Math.max(0, value), Math.max(0, max));

export default function SkullKnightPet({ scale = 2 }: { scale?: number }) {
  const rootRef = useRef<HTMLDivElement>(null);
  const spriteRef = useRef<HTMLDivElement>(null);
  const lightRef = useRef<HTMLDivElement>(null);
  const bubbleRef = useRef<HTMLDivElement>(null);
  const size = CELL * scale;

  useEffect(() => {
    const root = rootRef.current;
    const sprite = spriteRef.current;
    const light = lightRef.current;
    const bubble = bubbleRef.current;
    if (!root || !sprite || !light || !bubble) return;

    const calm = window.matchMedia("(prefers-reduced-motion: reduce)");
    let x = 0;
    let height = 0; // distance above the floor
    let facingLeft = false;
    let airborne = false;
    let frameTimer = 0;
    let nextTimer = 0;
    let raf = 0;

    const maxX = () => document.documentElement.clientWidth - size;
    const maxHeight = () => window.innerHeight - size;

    const place = () => {
      root.style.transform = `translate3d(${Math.round(x)}px, ${-Math.round(height)}px, 0)`;
      sprite.style.transform = facingLeft ? "scaleX(-1)" : "none";
      // The soul-light stays on the floor and shrinks as the knight rises.
      const step = Math.min(3, Math.floor(height / 90));
      light.style.transform = `translateY(${Math.round(height)}px)`;
      light.style.backgroundPosition = `${-step * size}px ${-LIGHT_ROW * size}px`;
      // Keep the bubble on screen at both edges.
      const overflow = Math.max(0, bubble.offsetWidth / 2 - size / 2 + 8);
      const nudge = Math.max(0, overflow - x) - Math.max(0, overflow - (maxX() - x));
      bubble.style.marginLeft = `${nudge}px`;
    };

    const stop = () => {
      window.clearTimeout(frameTimer);
      window.clearTimeout(nextTimer);
      window.cancelAnimationFrame(raf);
    };

    const say = (pose: Pose) => {
      const line = LINES[pose];
      if (line) bubble.textContent = line;
      bubble.dataset.open = line ? "true" : "false";
    };

    /** Plays frames from..to, `loops` times (forever if omitted), then calls done. */
    const play = (
      pose: Pose,
      { from = 0, to, loops, done }: { from?: number; to?: number; loops?: number; done?: () => void } = {},
    ) => {
      window.clearTimeout(frameTimer);
      const { row, frames, ms } = POSES[pose];
      const last = to ?? frames - 1;
      let frame = from;
      let left = loops ?? Infinity;
      root.dataset.pose = pose;
      say(pose);
      place();
      const tick = () => {
        sprite.style.backgroundPosition = `${-frame * size}px ${-row * size}px`;
        frameTimer = window.setTimeout(() => {
          if (frame < last) frame += 1;
          else {
            left -= 1;
            if (left <= 0) {
              done?.();
              return;
            }
            frame = from;
          }
          tick();
        }, ms);
      };
      tick();
    };

    const rest = () => {
      stop();
      airborne = false;
      height = 0;
      play("idle");
      nextTimer = window.setTimeout(decide, between(2200, 5200));
    };

    const decide = () => {
      const roll = Math.random();
      if (!calm.matches && roll < 0.55) stroll();
      else if (roll < 0.85) settle();
      else rest();
    };

    const settle = () => {
      stop();
      play("sit");
      nextTimer = window.setTimeout(() => {
        if (Math.random() < 0.5) return rest();
        play("sleep");
        nextTimer = window.setTimeout(rest, between(7000, 13000));
      }, between(4000, 8000));
    };

    const stroll = () => {
      const roomRight = maxX() - x;
      let direction = roomRight > x ? 1 : -1;
      if (Math.random() < 0.3) direction *= -1;
      const distance = Math.min(between(80, 320), direction > 0 ? roomRight : x);
      if (distance < 24) return rest();
      stop();
      const target = x + direction * distance;
      facingLeft = direction < 0;
      play("walk");
      let before = performance.now();
      const step = (now: number) => {
        const travel = (WALK_SPEED * Math.min(50, now - before)) / 1000;
        before = now;
        x = direction > 0 ? Math.min(target, x + travel) : Math.max(target, x - travel);
        place();
        if (x === target) rest();
        else raf = window.requestAnimationFrame(step);
      };
      raf = window.requestAnimationFrame(step);
    };

    const react = (pose: Pose, loops: number) => {
      stop();
      facingLeft = false;
      play(pose, { loops, done: rest });
    };

    const drop = () => {
      stop();
      if (height < 6) return rest();
      const hurt = height > window.innerHeight * HARD_FALL;
      airborne = true;
      play("fall", { to: 1 });
      let speed = 0;
      let before = performance.now();
      const step = (now: number) => {
        const seconds = Math.min(0.05, (now - before) / 1000);
        before = now;
        speed += GRAVITY * seconds;
        height = Math.max(0, height - speed * seconds);
        place();
        if (height > 0) {
          raf = window.requestAnimationFrame(step);
          return;
        }
        airborne = false;
        play("fall", { from: 2, loops: 1, done: () => (hurt ? react("sulk", 2) : rest()) });
      };
      raf = window.requestAnimationFrame(step);
    };

    // Rubbing the cursor back and forth over the knight tickles.
    let rub: { x: number; direction: number; turns: number[] } | null = null;
    const tickle = (event: PointerEvent) => {
      if (event.pointerType === "touch" || airborne || root.dataset.pose === "happy") {
        rub = null;
        return;
      }
      if (!rub) {
        rub = { x: event.clientX, direction: 0, turns: [] };
        return;
      }
      const moved = event.clientX - rub.x;
      if (Math.abs(moved) < RUB_DISTANCE) return;
      const direction = Math.sign(moved);
      const now = performance.now();
      if (rub.direction && direction !== rub.direction) rub.turns.push(now);
      rub.turns = rub.turns.filter((time) => now - time < RUB_WINDOW);
      rub.direction = direction;
      rub.x = event.clientX;
      if (rub.turns.length >= RUB_TURNS) {
        rub = null;
        react("happy", 2);
      }
    };

    let grab: { id: number; dx: number; dy: number; startX: number; startY: number; lifted: boolean } | null = null;

    const onDown = (event: PointerEvent) => {
      if (event.button !== 0 || grab) return;
      const box = root.getBoundingClientRect();
      root.setPointerCapture(event.pointerId);
      grab = {
        id: event.pointerId,
        dx: event.clientX - box.left,
        dy: box.bottom - event.clientY,
        startX: event.clientX,
        startY: event.clientY,
        lifted: false,
      };
    };

    const onMove = (event: PointerEvent) => {
      if (!grab) return tickle(event);
      if (event.pointerId !== grab.id) return;
      if (!grab.lifted) {
        if (Math.hypot(event.clientX - grab.startX, event.clientY - grab.startY) < 5) return;
        grab.lifted = true;
        airborne = true;
        facingLeft = false;
        stop();
        root.dataset.held = "true";
        play("held");
      }
      x = clamp(event.clientX - grab.dx, maxX());
      height = clamp(window.innerHeight - event.clientY - grab.dy, maxHeight());
      place();
    };

    const onUp = (event: PointerEvent) => {
      if (!grab || event.pointerId !== grab.id) return;
      const { lifted } = grab;
      grab = null;
      rub = null;
      delete root.dataset.held;
      if (lifted) drop();
      else if (event.type === "pointerup" && !airborne) react("wave", 2);
    };

    const onLeave = () => {
      rub = null;
    };

    const onResize = () => {
      x = clamp(x, maxX());
      height = clamp(height, maxHeight());
      place();
    };

    x = between(0.08, 0.3) * Math.max(0, maxX());
    rest();
    root.style.visibility = "visible";

    root.addEventListener("pointerdown", onDown);
    root.addEventListener("pointermove", onMove);
    root.addEventListener("pointerup", onUp);
    root.addEventListener("pointercancel", onUp);
    root.addEventListener("pointerleave", onLeave);
    window.addEventListener("resize", onResize);
    return () => {
      stop();
      root.removeEventListener("pointerdown", onDown);
      root.removeEventListener("pointermove", onMove);
      root.removeEventListener("pointerup", onUp);
      root.removeEventListener("pointercancel", onUp);
      root.removeEventListener("pointerleave", onLeave);
      window.removeEventListener("resize", onResize);
    };
  }, [size]);

  const layer: React.CSSProperties = {
    position: "absolute",
    inset: 0,
    backgroundImage: `url(${SHEET})`,
    backgroundSize: `${COLUMNS * size}px ${ROWS * size}px`,
    backgroundRepeat: "no-repeat",
    imageRendering: "pixelated",
  };

  return (
    <div
      ref={rootRef}
      aria-hidden="true"
      className="fixed bottom-0 left-0 z-40 cursor-grab touch-none select-none data-[held=true]:cursor-grabbing print:hidden"
      style={{ width: size, height: size, visibility: "hidden", willChange: "transform" }}
    >
      <div ref={lightRef} className="pointer-events-none opacity-40" style={layer} />
      <div ref={spriteRef} style={layer} />
      <div
        ref={bubbleRef}
        data-open="false"
        className="pointer-events-none absolute bottom-full left-1/2 mb-1 w-max -translate-x-1/2 rounded-md border border-zinc-200 bg-white px-2.5 py-1 font-mono text-[11px] font-medium text-zinc-700 opacity-0 shadow-sm transition-opacity duration-200 data-[open=true]:opacity-100 dark:border-zinc-800 dark:bg-zinc-900 dark:text-zinc-200"
      />
    </div>
  );
}
