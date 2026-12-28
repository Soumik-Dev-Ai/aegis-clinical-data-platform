/** Autonomous motion: damped springs toward targets that change every 3–7 seconds. */
import { ARM_LENGTH, BOUNDING_RADIUS } from "./geometry";

export const BASE_POSE = { x: -0.5, y: 0.52, z: 0.16 } as const;
export const TILT = (15 * Math.PI) / 180;
export const DRIFT = 0.03 * ARM_LENGTH * 2;
export const FOV = 30;

export interface MotionState {
  rx: number; ry: number; rz: number; dx: number; dy: number;
  vx: number; vy: number; vz: number; vdx: number; vdy: number;
  target: { x: number; y: number; spin: number; dx: number; dy: number };
  nextRetarget: number;
}

export function seeded(seed: number) {
  let s = seed >>> 0;
  return () => {
    s = (s + 0x6d2b79f5) >>> 0;
    let t = Math.imul(s ^ (s >>> 15), 1 | s);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export function initialState(): MotionState {
  return {
    rx: BASE_POSE.x, ry: BASE_POSE.y, rz: BASE_POSE.z, dx: 0, dy: 0,
    vx: 0, vy: 0, vz: 0, vdx: 0, vdy: 0,
    target: { x: BASE_POSE.x, y: BASE_POSE.y, spin: 0.12, dx: 0, dy: 0 },
    nextRetarget: 0,
  };
}

export function retarget(state: MotionState, random: () => number) {
  const spread = () => random() * 2 - 1;
  const direction = random() < 0.5 ? -1 : 1;
  state.target = {
    x: BASE_POSE.x + spread() * TILT,
    y: BASE_POSE.y + spread() * TILT,
    spin: direction * (0.05 + random() * 0.17),
    dx: spread() * DRIFT,
    dy: spread() * DRIFT,
  };
  state.nextRetarget = 3 + random() * 4;
}

const clamp = (v: number, limit: number) => Math.max(-limit, Math.min(limit, v));

/** Critically damped spring (semi-implicit Euler): position and velocity stay continuous. */
function spring(position: number, velocity: number, target: number, omega: number, dt: number): [number, number] {
  const v = velocity + (omega * omega * (target - position) - 2 * omega * velocity) * dt;
  return [position + v * dt, v];
}

export function step(state: MotionState, elapsed: number, random: () => number) {
  // A long gap (hidden tab, offscreen) never produces a jump.
  const dt = Math.min(Math.max(elapsed, 0), 1 / 20);
  state.nextRetarget -= dt;
  if (state.nextRetarget <= 0) retarget(state, random);
  const t = state.target;
  [state.rx, state.vx] = spring(state.rx, state.vx, t.x, 1.1, dt);
  // After a long drag, settle on the nearest equivalent yaw instead of unwinding whole turns.
  const turn = Math.PI * 2;
  const yaw = t.y + turn * Math.round((state.ry - t.y) / turn);
  [state.ry, state.vy] = spring(state.ry, state.vy, yaw, 1.1, dt);
  state.vz += (t.spin - state.vz) * (1 - Math.exp(-dt * 0.9));
  state.rz += state.vz * dt;
  [state.dx, state.vdx] = spring(state.dx, state.vdx, t.dx, 0.8, dt);
  [state.dy, state.vdy] = spring(state.dy, state.vdy, t.dy, 0.8, dt);
  state.dx = clamp(state.dx, DRIFT);
  state.dy = clamp(state.dy, DRIFT);
}

/** Manual rotation from pointer or keyboard; the release velocity carries into the spring. */
export function nudge(state: MotionState, yaw: number, pitch: number, dt = 0) {
  state.ry += yaw;
  state.rx = clamp(state.rx + pitch, 1.35);
  if (dt > 0) {
    state.vy = clamp(yaw / dt, 2);
    state.vx = clamp(pitch / dt, 2);
    state.vz *= 0.9;
  }
}

export function reset(state: MotionState) {
  Object.assign(state, initialState());
}

/** Camera distance at which the bounding sphere (plus drift) always fits the frustum. */
export function fitDistance(aspect: number, fov = FOV) {
  const vertical = (fov * Math.PI) / 360;
  const horizontal = Math.atan(Math.tan(vertical) * aspect);
  const radius = BOUNDING_RADIUS + Math.hypot(DRIFT, DRIFT);
  return (radius / Math.sin(Math.min(vertical, horizontal))) * 1.03;
}
