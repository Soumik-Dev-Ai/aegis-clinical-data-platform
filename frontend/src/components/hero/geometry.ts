/** Shared by the poster and the 3D scene so the two silhouettes match. */
export const ARM_LENGTH = 2;
export const ARM_HALF_WIDTH = 0.27;
export const PLATE_DEPTH = 0.2;
export const BEVEL = 0.07;
export const GAP_JOINED = 0.3;
export const GAP_SEPARATED = 0.74;
export const LAYERS = ["patients", "conditions", "medications", "observations"] as const;

export function asteriskOutline(length = ARM_LENGTH, half = ARM_HALF_WIDTH): [number, number][] {
  const points: [number, number][] = [];
  const inner = half / Math.sin(Math.PI / 8);
  const polar = (radius: number, angle: number): [number, number] => [radius * Math.cos(angle), radius * Math.sin(angle)];
  for (let arm = 0; arm < 8; arm++) {
    const a = (arm * Math.PI) / 4;
    const [cos, sin] = [Math.cos(a), Math.sin(a)];
    const local = (x: number, y: number): [number, number] => [x * cos - y * sin, x * sin + y * cos];
    points.push(polar(inner, a - Math.PI / 8));
    points.push(local(length - half * 0.4, -half), local(length, -half * 0.55), local(length, half * 0.55), local(length - half * 0.4, half));
  }
  return points;
}

/** Half depth of the whole stack for a given gap between plate centres. */
export const halfStack = (gap: number) => (gap * (LAYERS.length - 1)) / 2 + PLATE_DEPTH / 2 + BEVEL;

/** Radius of a sphere that contains every corner in any orientation, separated included. */
export const BOUNDING_RADIUS = Math.hypot(Math.hypot(ARM_LENGTH, ARM_HALF_WIDTH) + BEVEL, halfStack(GAP_SEPARATED));
