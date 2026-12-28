import { useEffect, useRef, useState, type KeyboardEvent, type PointerEvent } from "react";
import { usePreferences } from "../../state/preferences";
import { Poster } from "./Poster";
import type { SceneHandle } from "./scene";

export function AsteriskStage({ seed }: { seed?: number }) {
  const { theme, reducedMotion } = usePreferences();
  const host = useRef<HTMLDivElement>(null);
  const scene = useRef<SceneHandle | null>(null);
  const pointer = useRef<{ x: number; y: number; t: number } | null>(null);
  const [mode, setMode] = useState<"loading" | "live" | "still">("loading");
  const [playing, setPlaying] = useState(!reducedMotion);
  const [separated, setSeparated] = useState(false);

  // Reduced motion defaults to still artwork; explicit play remains available.
  useEffect(() => setPlaying(!reducedMotion), [reducedMotion]);

  useEffect(() => {
    let cancelled = false;
    const fail = () => {
      scene.current?.dispose();
      scene.current = null;
      setMode("still");
    };
    const probe = typeof window.WebGL2RenderingContext !== "undefined" && typeof ResizeObserver !== "undefined" && typeof IntersectionObserver !== "undefined";
    if (!probe) {
      setMode("still");
      return;
    }
    import("./scene")
      .then(({ createScene }) => {
        if (cancelled || !host.current) return;
        scene.current = createScene(host.current, { seed: seed ?? Date.now() % 100000, onFail: fail });
        setMode("live");
      })
      .catch(() => !cancelled && setMode("still"));
    return () => {
      cancelled = true;
      scene.current?.dispose();
      scene.current = null;
    };
  }, [seed]);

  useEffect(() => scene.current?.setTheme(theme), [theme, mode]);
  useEffect(() => scene.current?.setSeparated(separated), [separated, mode]);
  useEffect(() => scene.current?.setPlaying(playing), [playing, mode]);

  const live = mode === "live";
  const resetPose = () => {
    setSeparated(false);
    scene.current?.reset();
  };

  const onKeyDown = (event: KeyboardEvent) => {
    const step = 0.14;
    const moves: Record<string, [number, number]> = { ArrowLeft: [-step, 0], ArrowRight: [step, 0], ArrowUp: [0, -step], ArrowDown: [0, step] };
    if (moves[event.key]) {
      event.preventDefault();
      scene.current?.drag(...moves[event.key], 0);
    } else if (event.key === "Home") {
      event.preventDefault();
      resetPose();
    }
  };

  const onPointerDown = (event: PointerEvent) => {
    if (!live || event.button !== 0) return;
    pointer.current = { x: event.clientX, y: event.clientY, t: event.timeStamp };
    event.currentTarget.setPointerCapture(event.pointerId);
    scene.current?.dragStart();
  };
  const onPointerMove = (event: PointerEvent) => {
    const from = pointer.current;
    if (!from) return;
    const dt = Math.max((event.timeStamp - from.t) / 1000, 1 / 120);
    scene.current?.drag((event.clientX - from.x) * 0.008, (event.clientY - from.y) * 0.008, dt);
    pointer.current = { x: event.clientX, y: event.clientY, t: event.timeStamp };
  };
  const release = () => {
    if (!pointer.current) return;
    pointer.current = null;
    scene.current?.dragEnd();
  };

  return (
    <div className="stage-wrap">
      <div
        className="stage"
        data-interactive={live}
        data-mode={mode}
        {...(live
          ? { tabIndex: 0, role: "group", "aria-label": "Rotatable glass sculpture", "aria-describedby": "stage-help", onKeyDown }
          : {})}
        onPointerDown={onPointerDown}
        onPointerMove={onPointerMove}
        onPointerUp={release}
        onPointerCancel={release}
        onLostPointerCapture={release}
      >
        <svg className="stage-layer" viewBox="0 0 100 100" aria-hidden="true" fill="none" stroke="var(--field-line)" strokeWidth=".18" opacity=".55">
          <ellipse cx="50" cy="50" rx="47" ry="17" transform="rotate(-18 50 50)" />
          <ellipse cx="50" cy="50" rx="44" ry="29" transform="rotate(32 50 50)" strokeDasharray=".6 1.8" />
          <circle cx="94.7" cy="35.5" r=".9" fill="var(--accent)" stroke="none" />
          <circle cx="11" cy="68" r=".6" fill="var(--accent)" stroke="none" />
        </svg>
        <div className="stage-shadow" />
        <div ref={host} className="stage-layer" style={{ visibility: live ? "visible" : "hidden" }} />
        {!live && <Poster />}
      </div>
      {/* The controls' height is reserved so that loading or fallback never shifts the page. */}
      <div style={{ minHeight: "6rem" }}>
      {live && (
        <>
          <p className="hint" style={{ textAlign: "center", marginBottom: ".5rem" }} aria-hidden="true">Drag to rotate</p>
          <p id="stage-help" className="sr-only">Drag, or focus the sculpture and use the arrow keys to rotate it. Press Home to restore the starting pose.</p>
          <div className="stage-controls">
            <button type="button" className="btn btn-quiet" onClick={() => setPlaying((p) => !p)}>{playing ? "Pause motion" : "Play motion"}</button>
            <button type="button" className="btn btn-quiet" onClick={() => setSeparated((s) => !s)}>{separated ? "Reassemble layers" : "Separate layers"}</button>
            <button type="button" className="btn btn-quiet" onClick={resetPose}>Reset</button>
          </div>
          {separated && <p className="hint" style={{ textAlign: "center", marginTop: ".5rem" }}>Four layers: patients, conditions, medications, observations.</p>}
        </>
      )}
      </div>
    </div>
  );
}
