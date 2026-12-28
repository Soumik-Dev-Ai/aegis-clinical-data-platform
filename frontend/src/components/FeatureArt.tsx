/** Static glass-like illustrations; depth comes from CSS transforms on hover and focus. */
import type { ReactNode } from "react";

function Art({ id, children }: { id: string; children: ReactNode }) {
  return (
    <svg viewBox="0 0 200 170" aria-hidden="true" focusable="false">
      <defs>
        <linearGradient id={`${id}-g`} x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="var(--glass-a)" />
          <stop offset=".6" stopColor="var(--glass-b)" />
          <stop offset="1" stopColor="var(--glass-c)" />
        </linearGradient>
        <radialGradient id={`${id}-s`}>
          <stop offset="0" stopColor="rgb(var(--shadow))" stopOpacity=".22" />
          <stop offset="1" stopColor="rgb(var(--shadow))" stopOpacity="0" />
        </radialGradient>
      </defs>
      <ellipse cx="100" cy="155" rx="78" ry="12" fill={`url(#${id}-s)`} />
      {children}
    </svg>
  );
}

const edge = { stroke: "var(--glass-edge)", strokeWidth: 1.4, strokeOpacity: 0.8 };

export function DisksArt() {
  return (
    <Art id="disks">
      {[112, 82, 52].map((y, i) => (
        <g key={y} opacity={0.72 + i * 0.12}>
          <path d={`M38 ${y}v16c0 13 28 23 62 23s62-10 62-23V${y}`} fill="var(--glass-c)" fillOpacity=".8" {...edge} />
          <ellipse cx="100" cy={y} rx="62" ry="23" fill="url(#disks-g)" {...edge} />
          <ellipse cx="100" cy={y} rx="44" ry="15" fill="none" {...edge} strokeOpacity=".35" />
        </g>
      ))}
    </Art>
  );
}

export function ShieldArt() {
  return (
    <Art id="shield">
      <path d="M108 16 166 36v42c0 36-24 62-58 76-34-14-58-40-58-76V36Z" fill="var(--glass-c)" fillOpacity=".35" />
      <path d="M96 12 154 32v42c0 36-24 62-58 76-34-14-58-40-58-76V32Z" fill="url(#shield-g)" fillOpacity=".55" {...edge} />
      <path d="M96 28 140 43v31c0 27-17 47-44 59-27-12-44-32-44-59V43Z" fill="none" {...edge} strokeOpacity=".5" />
      <path d="m70 78 19 19 35-37" fill="none" stroke="var(--glass-edge)" strokeWidth="11" strokeLinecap="round" strokeLinejoin="round" />
    </Art>
  );
}

export function LensArt() {
  return (
    <Art id="lens">
      <path d="m122 106 40 38" stroke="var(--glass-c)" strokeWidth="21" strokeLinecap="round" />
      <path d="m120 102 38 37" stroke="url(#lens-g)" strokeWidth="14" strokeLinecap="round" />
      <circle cx="88" cy="72" r="58" fill="var(--glass-c)" fillOpacity=".45" />
      <circle cx="82" cy="68" r="58" fill="url(#lens-g)" {...edge} />
      <circle cx="82" cy="68" r="43" fill="var(--surface)" fillOpacity=".78" {...edge} />
      <path d="M54 56a32 32 0 0 1 28-21" fill="none" stroke="var(--glass-a)" strokeWidth="6" strokeLinecap="round" />
      <path d="M62 86h10V74h10V62h10v24h10" fill="none" stroke="var(--glass-b)" strokeWidth="3" />
    </Art>
  );
}

export function StopwatchArt() {
  return (
    <Art id="watch">
      <rect x="90" y="8" width="24" height="18" rx="4" fill="url(#watch-g)" {...edge} />
      <path d="m146 40 12-12" stroke="var(--glass-b)" strokeWidth="10" strokeLinecap="round" />
      <circle cx="108" cy="90" r="60" fill="var(--glass-c)" fillOpacity=".55" />
      <circle cx="100" cy="86" r="60" fill="url(#watch-g)" {...edge} />
      <circle cx="100" cy="86" r="46" fill="var(--surface)" fillOpacity=".86" {...edge} />
      {Array.from({ length: 12 }, (_, i) => (
        <path key={i} d="M100 45v7" stroke="var(--glass-b)" strokeWidth="2.5" transform={`rotate(${i * 30} 100 86)`} />
      ))}
      <path d="M100 86V55M100 86l22 13" stroke="var(--glass-b)" strokeWidth="5" strokeLinecap="round" />
      <circle cx="100" cy="86" r="6" fill="var(--glass-c)" />
    </Art>
  );
}

export function ReportArt() {
  return (
    <Art id="report">
      <rect x="66" y="12" width="96" height="124" rx="8" fill="var(--glass-c)" fillOpacity=".35" transform="rotate(8 114 74)" />
      <rect x="52" y="16" width="96" height="130" rx="8" fill="url(#report-g)" fillOpacity=".5" {...edge} />
      <rect x="38" y="24" width="96" height="128" rx="8" fill="var(--surface)" fillOpacity=".9" stroke="var(--glass-b)" strokeWidth="1.5" />
      <path d="M52 44h54M52 57h68M52 68h40" stroke="var(--glass-b)" strokeOpacity=".5" strokeWidth="4" strokeLinecap="round" />
      {[[54, 30], [78, 52], [102, 40]].map(([x, h]) => (
        <rect key={x} x={x} y={136 - h} width="16" height={h} rx="3" fill="url(#report-g)" {...edge} />
      ))}
    </Art>
  );
}
