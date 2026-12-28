/** Inlined fonts decode almost at once; wait briefly so headlines do not re-wrap, never longer. */
export function fontsReady(limitMs = 120) {
  if (!document.fonts?.load) return Promise.resolve();
  const faces = ['1em "DM Sans"', '500 1em "DM Sans"', '700 1em "DM Sans"', '1em "Instrument Serif"', 'italic 1em "Instrument Serif"'];
  return Promise.race([
    Promise.all(faces.map((face) => document.fonts.load(face))).then(() => undefined, () => undefined),
    new Promise<void>((resolve) => setTimeout(resolve, limitMs)),
  ]);
}
