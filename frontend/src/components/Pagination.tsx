import { useState } from "react";

export function useCursor(resetKey: string) {
  const [state, setState] = useState<{ key: string; stack: string[] }>({ key: resetKey, stack: [] });
  const stack = state.key === resetKey ? state.stack : [];
  return {
    cursor: stack[stack.length - 1],
    page: stack.length + 1,
    forward: (next: string) => setState({ key: resetKey, stack: [...stack, next] }),
    back: () => setState({ key: resetKey, stack: stack.slice(0, -1) }),
  };
}

export function Pagination({ paging, next }: { paging: ReturnType<typeof useCursor>; next: string | null }) {
  if (paging.page === 1 && !next) return null;
  return (
    <nav className="row between" style={{ marginTop: "1rem" }} aria-label="Pagination">
      <button type="button" className="btn" disabled={paging.page === 1} onClick={paging.back}>Previous</button>
      <span className="small muted num" role="status">Page {paging.page}</span>
      <button type="button" className="btn" disabled={!next} onClick={() => next && paging.forward(next)}>Next</button>
    </nav>
  );
}
