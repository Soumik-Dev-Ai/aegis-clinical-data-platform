import { useCallback, useEffect, useRef, useState, type DependencyList } from "react";
import { describeError, isAbort, type Problem } from "../service/errors";
import { Latest } from "../service/freshness";
import { useSession } from "./session";

export interface Resource<T> {
  data?: T;
  problem?: Problem;
  loading: boolean;
  /** `quiet` keeps current data on screen (polling); otherwise it is cleared first. */
  reload: (quiet?: boolean) => void;
}

export function useResource<T>(load: (signal: AbortSignal) => Promise<T>, deps: DependencyList): Resource<T> {
  const { expire } = useSession();
  const [state, setState] = useState<{ data?: T; problem?: Problem; loading: boolean; key: number }>({ loading: true, key: 0 });
  const [tick, setTick] = useState({ n: 0, quiet: false });
  const latest = useRef(new Latest());
  const loader = useRef(load);
  loader.current = load;

  // Clear synchronously when the identity of the resource changes, so old data never flashes.
  const [identity, setIdentity] = useState<DependencyList>(deps);
  if (identity.length !== deps.length || identity.some((d, i) => !Object.is(d, deps[i]))) {
    setIdentity(deps);
    setState((s) => ({ loading: true, key: s.key + 1 }));
  }

  useEffect(() => {
    const request = latest.current.next();
    setState((s) => (tick.quiet ? s : { loading: true, key: s.key }));
    loader
      .current(request.signal)
      .then((data) => {
        if (request.isCurrent()) setState((s) => ({ data, loading: false, key: s.key }));
      })
      .catch((error) => {
        if (!request.isCurrent() || isAbort(error)) return;
        const problem = describeError(error);
        // Any failure drops earlier private content, including after revocation.
        setState((s) => ({ problem, loading: false, key: s.key }));
        if (problem.kind === "auth") expire();
      });
    const current = latest.current;
    return () => current.cancel();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...identity, tick]);

  const reload = useCallback((quiet = false) => setTick((t) => ({ n: t.n + 1, quiet })), []);
  return { data: state.data, problem: state.problem, loading: state.loading, reload };
}
