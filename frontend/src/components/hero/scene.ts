/** Loaded dynamically, on Landing only. Encodes no user data. */
import {
  ACESFilmicToneMapping,
  AmbientLight,
  DirectionalLight,
  EdgesGeometry,
  ExtrudeGeometry,
  Group,
  LineBasicMaterial,
  LineSegments,
  Mesh,
  MeshPhysicalMaterial,
  PerspectiveCamera,
  PMREMGenerator,
  Scene,
  Shape,
  Vector2,
  WebGLRenderer,
} from "three";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";
import { asteriskOutline, BEVEL, GAP_JOINED, GAP_SEPARATED, LAYERS, PLATE_DEPTH } from "./geometry";
import { fitDistance, FOV, initialState, nudge, reset, retarget, seeded, step } from "./motion";

export interface SceneHandle {
  setPlaying(playing: boolean): void;
  setSeparated(separated: boolean): void;
  setTheme(theme: "light" | "dark"): void;
  reset(): void;
  dragStart(): void;
  drag(yaw: number, pitch: number, dt: number): void;
  dragEnd(): void;
  dispose(): void;
}

const PALETTE = {
  light: { plates: [0x6b0a1f, 0x900d2b, 0xb01c3b, 0xd2415c], edge: 0xffdde2, exposure: 1.0 },
  dark: { plates: [0x10307f, 0x1b45bd, 0x2f62e0, 0x6e99f5], edge: 0xdbe7ff, exposure: 1.1 },
};

export function createScene(container: HTMLElement, options: { seed: number; onFail: () => void }): SceneHandle {
  const nav = navigator as Navigator & { deviceMemory?: number };
  const low = (nav.hardwareConcurrency || 4) <= 4 || (nav.deviceMemory ?? 8) <= 4 || matchMedia("(pointer: coarse)").matches;

  const renderer = new WebGLRenderer({ antialias: !low, alpha: true, powerPreference: "low-power" });
  renderer.setPixelRatio(Math.min(devicePixelRatio || 1, low ? 1.25 : 2));
  renderer.toneMapping = ACESFilmicToneMapping;
  const canvas = renderer.domElement;
  canvas.setAttribute("aria-hidden", "true");
  container.appendChild(canvas);

  const scene = new Scene();
  const camera = new PerspectiveCamera(FOV, 1, 0.1, 100);
  const pmrem = new PMREMGenerator(renderer);
  const environment = pmrem.fromScene(new RoomEnvironment(), 0.04);
  scene.environment = environment.texture;
  scene.environmentIntensity = low ? 0.7 : 0.85;
  const key = new DirectionalLight(0xffffff, 1.6);
  key.position.set(-3, 5, 6);
  const rim = new DirectionalLight(0xffffff, 1.1);
  rim.position.set(5, -2, 2);
  scene.add(key, rim, new AmbientLight(0xffffff, 0.25));

  const shape = new Shape(asteriskOutline().map(([x, y]) => new Vector2(x, y)));
  const geometry = new ExtrudeGeometry(shape, { depth: PLATE_DEPTH, bevelEnabled: true, bevelThickness: BEVEL, bevelSize: BEVEL, bevelOffset: -BEVEL, bevelSegments: low ? 2 : 4, curveSegments: 1 });
  geometry.translate(0, 0, -PLATE_DEPTH / 2);
  const edges = new EdgesGeometry(geometry, 25);
  const edgeMaterial = new LineBasicMaterial({ transparent: true, opacity: 0.24 });
  const materials = LAYERS.map(
    (_, i) =>
      new MeshPhysicalMaterial({
        transparent: true,
        opacity: 0.66 + i * 0.07,
        roughness: 0.12,
        metalness: 0.05,
        clearcoat: 1,
        clearcoatRoughness: 0.08,
        ior: 1.45,
        reflectivity: 0.6,
        depthWrite: false,
      }),
  );
  const assembly = new Group();
  const plates = materials.map((material, i) => {
    const plate = new Mesh(geometry, material);
    plate.renderOrder = i;
    plate.add(new LineSegments(edges, edgeMaterial));
    assembly.add(plate);
    return plate;
  });
  scene.add(assembly);

  const random = seeded(options.seed);
  const state = initialState();
  retarget(state, random);

  let playing = false;
  let dragging = false;
  let visible = true;
  let disposed = false;
  let gap = GAP_JOINED;
  let gapTarget = GAP_JOINED;
  let frame = 0;
  let last = 0;
  let slow = 0;
  let measured = 0;
  let windowTime = 0;
  const minInterval = low ? 1000 / 32 : 0;

  function draw() {
    assembly.rotation.set(state.rx, state.ry, state.rz);
    assembly.position.set(state.dx, state.dy, 0);
    plates.forEach((plate, i) => (plate.position.z = (i - (plates.length - 1) / 2) * gap));
    renderer.render(scene, camera);
  }

  const animating = () => playing || Math.abs(gap - gapTarget) > 0.001;

  function tick(now: number) {
    frame = 0;
    if (disposed || !visible || document.hidden) return;
    if (last && now - last < minInterval - 2) return schedule();
    const elapsed = last ? (now - last) / 1000 : 0;
    last = now;
    if (elapsed > 0 && playing) {
      // Sustained slow frames, judged over about three seconds of rendering.
      measured += 1;
      windowTime += elapsed;
      if (elapsed > 0.07) slow += 1;
      if (windowTime >= 3) {
        if (slow > measured * 0.66) {
          // First give up resolution; only then give up motion.
          if (renderer.getPixelRatio() <= 0.6) return options.onFail();
          renderer.setPixelRatio(0.6);
          resize();
        }
        measured = slow = windowTime = 0;
      }
    }
    gap += (gapTarget - gap) * (1 - Math.exp(-Math.min(elapsed || 0.016, 0.05) * 7));
    if (playing && !dragging) step(state, elapsed, random);
    draw();
    if (animating()) schedule();
    else last = 0;
  }

  function schedule() {
    if (!frame && !disposed && visible && !document.hidden) frame = requestAnimationFrame(tick);
  }

  function stop() {
    cancelAnimationFrame(frame);
    frame = 0;
    last = 0; // reset the frame clock
  }

  function resize() {
    const { width, height } = container.getBoundingClientRect();
    if (!width || !height) return;
    renderer.setSize(width, height, false);
    camera.aspect = width / height;
    camera.position.set(0, 0, fitDistance(camera.aspect));
    camera.updateProjectionMatrix();
    draw();
  }

  const resizer = new ResizeObserver(resize);
  resizer.observe(container);
  const intersection = new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting;
    if (visible) {
      draw();
      if (animating()) schedule();
    } else stop();
  });
  intersection.observe(container);
  const visibility = () => {
    if (document.hidden) stop();
    else if (animating()) schedule();
  };
  document.addEventListener("visibilitychange", visibility);
  const lost = (event: Event) => {
    event.preventDefault();
    options.onFail();
  };
  canvas.addEventListener("webglcontextlost", lost);

  return {
    setPlaying(next) {
      playing = next;
      stop();
      if (next) schedule();
      else draw();
    },
    setSeparated(separated) {
      gapTarget = separated ? GAP_SEPARATED : GAP_JOINED;
      schedule();
    },
    setTheme(theme) {
      const palette = PALETTE[theme];
      materials.forEach((m, i) => m.color.setHex(palette.plates[i]));
      edgeMaterial.color.setHex(palette.edge);
      renderer.toneMappingExposure = palette.exposure;
      schedule(); // draw after the interaction has painted
    },
    reset() {
      reset(state);
      gap = gapTarget = GAP_JOINED;
      retarget(state, random);
      schedule();
    },
    dragStart() {
      dragging = true;
    },
    drag(yaw, pitch, dt) {
      nudge(state, yaw, pitch, dt);
      if (!playing) {
        state.vx = state.vy = 0;
        schedule();
      }
    },
    dragEnd() {
      dragging = false;
    },
    dispose() {
      disposed = true;
      stop();
      resizer.disconnect();
      intersection.disconnect();
      document.removeEventListener("visibilitychange", visibility);
      canvas.removeEventListener("webglcontextlost", lost);
      geometry.dispose();
      edges.dispose();
      edgeMaterial.dispose();
      materials.forEach((m) => m.dispose());
      environment.dispose();
      pmrem.dispose();
      renderer.dispose();
      renderer.forceContextLoss();
      canvas.remove();
    },
  };
}
