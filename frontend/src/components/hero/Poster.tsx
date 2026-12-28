/** Lightweight still of the sculpture, projected from the same outline as the 3D model. */
import { asteriskOutline, GAP_JOINED, LAYERS, PLATE_DEPTH } from "./geometry";
import { BASE_POSE } from "./motion";

function project(x: number, y: number, z: number): [number, number] {
  const { x: rx, y: ry, z: rz } = BASE_POSE;
  // Same XYZ Euler order as three.js.
  const [x1, y1] = [x * Math.cos(rz) - y * Math.sin(rz), x * Math.sin(rz) + y * Math.cos(rz)];
  const [x2, z2] = [x1 * Math.cos(ry) + z * Math.sin(ry), -x1 * Math.sin(ry) + z * Math.cos(ry)];
  const y3 = y1 * Math.cos(rx) - z2 * Math.sin(rx);
  return [x2, -y3];
}

const outline = asteriskOutline();
const path = (z: number) => "M" + outline.map(([x, y]) => project(x, y, z).map((n) => n.toFixed(3)).join(" ")).join("L") + "Z";

const plates = LAYERS.map((name, i) => {
  const z = (i - (LAYERS.length - 1) / 2) * GAP_JOINED;
  return { name, back: path(z - PLATE_DEPTH / 2), mid: path(z), front: path(z + PLATE_DEPTH / 2) };
});

export function Poster() {
  return (
    <svg className="stage-layer" viewBox="-2.85 -2.85 5.7 5.7" role="img" aria-label="Eight-arm glass sculpture made of four stacked plates">
      <defs>
        <linearGradient id="plate" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="var(--glass-a)" />
          <stop offset=".55" stopColor="var(--glass-b)" />
          <stop offset="1" stopColor="var(--glass-c)" />
        </linearGradient>
      </defs>
      {plates.map((plate, i) => (
        <g key={plate.name}>
          <path d={plate.back} fill="var(--glass-c)" fillOpacity={0.45} />
          <path d={plate.mid} fill="var(--glass-c)" fillOpacity={0.35} />
          <path d={plate.front} fill="url(#plate)" fillOpacity={0.6 + i * 0.1} stroke="var(--glass-edge)" strokeWidth={0.022} strokeOpacity={0.75} strokeLinejoin="round" />
        </g>
      ))}
    </svg>
  );
}
