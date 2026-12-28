import { useEffect, useRef, useState, type KeyboardEvent } from "react";
import { isAbort } from "../service/errors";
import { Latest } from "../service/freshness";
import { rank, type Option } from "./rank";

interface Props<T extends Option> {
  id: string;
  label: string;
  value: T | null;
  /** Permitted vocabulary for a query; an empty query browses. */
  load: (query: string, signal: AbortSignal) => Promise<T[]>;
  onChange: (value: T | null) => void;
  debounceMs?: number;
  placeholder?: string;
  error?: string;
}

function Highlight({ text, query }: { text: string; query: string }) {
  const q = query.trim().toLowerCase();
  const at = q ? text.toLowerCase().indexOf(q) : -1;
  if (at < 0) return <>{text}</>;
  return (
    <>
      {text.slice(0, at)}
      <mark>{text.slice(at, at + q.length)}</mark>
      {text.slice(at + q.length)}
    </>
  );
}

const describe = (o: Option) => (o.system ? [`${o.system} ${o.code}`, o.unit].filter(Boolean).join(" · ") : "");

export function Combobox<T extends Option>({ id, label, value, load, onChange, debounceMs = 150, placeholder, error }: Props<T>) {
  const [open, setOpen] = useState(false);
  const [draft, setDraft] = useState<string | null>(null);
  const [items, setItems] = useState<T[]>([]);
  const [status, setStatus] = useState<"idle" | "loading" | "error">("idle");
  const [active, setActive] = useState(0);
  const [attempt, setAttempt] = useState(0);
  const latest = useRef(new Latest());
  const input = useRef<HTMLInputElement>(null);
  const loader = useRef(load);
  loader.current = load;

  const query = draft ?? "";
  const shown = rank(items, query);
  const listId = `${id}-list`;
  const activeIndex = Math.min(active, Math.max(shown.length - 1, 0));

  // Each field owns its own request sequence.
  useEffect(() => {
    const requests = latest.current;
    if (!open) {
      requests.cancel();
      return;
    }
    const request = requests.next();
    setStatus("loading");
    const timer = setTimeout(
      () => {
        loader
          .current(query, request.signal)
          .then((result) => {
            if (!request.isCurrent()) return;
            setItems(result);
            setStatus("idle");
          })
          .catch((problem) => {
            if (!request.isCurrent() || isAbort(problem)) return;
            setItems([]);
            setStatus("error");
          });
      },
      query ? debounceMs : 0,
    );
    return () => {
      clearTimeout(timer);
      requests.cancel();
    };
  }, [open, query, debounceMs, attempt]);

  useEffect(() => setDraft(null), [value]);
  useEffect(() => setActive(0), [query, open]);
  useEffect(() => {
    if (open) document.getElementById(`${id}-option-${activeIndex}`)?.scrollIntoView?.({ block: "nearest" });
  }, [activeIndex, open, id]);

  const close = () => {
    latest.current.cancel();
    setOpen(false);
    setDraft(null);
  };
  const commit = (option: T) => {
    close();
    onChange(option);
  };
  const clear = () => {
    latest.current.cancel();
    setDraft(null);
    setItems([]);
    setOpen(false);
    onChange(null);
    input.current?.focus();
  };

  const onKeyDown = (event: KeyboardEvent) => {
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      if (!open) return setOpen(true);
      const step = event.key === "ArrowDown" ? 1 : -1;
      setActive((activeIndex + step + shown.length) % Math.max(shown.length, 1));
    } else if (event.key === "Enter" && open) {
      event.preventDefault();
      if (shown[activeIndex]) commit(shown[activeIndex]);
    } else if (event.key === "Escape" && open) {
      event.preventDefault();
      close();
    }
  };

  const message = status === "error" ? "Options could not be loaded." : status === "loading" ? "Loading options…" : shown.length === 0 ? "No matching options." : `${shown.length} option${shown.length === 1 ? "" : "s"}`;

  return (
    <div className="field">
      <label className="label" htmlFor={id}>{label}</label>
      <div
        className="combo"
        onBlur={(event) => {
          if (!event.currentTarget.contains(event.relatedTarget as Node | null)) close();
        }}
      >
        <div className="combo-box" data-invalid={!!error}>
          <button
            type="button"
            className="icon-btn"
            aria-label={`Search ${label.toLowerCase()}`}
            onClick={() => {
              input.current?.focus();
              input.current?.select();
              setOpen(true);
            }}
          >
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true"><circle cx="11" cy="11" r="6.5" /><path d="m20 20-4.2-4.2" /></svg>
          </button>
          <input
            ref={input}
            id={id}
            role="combobox"
            aria-expanded={open}
            aria-controls={listId}
            aria-autocomplete="list"
            aria-activedescendant={open && shown.length ? `${id}-option-${activeIndex}` : undefined}
            aria-invalid={error ? true : undefined}
            aria-describedby={[value && describe(value) ? `${id}-code` : "", error ? `${id}-error` : ""].join(" ").trim() || undefined}
            autoComplete="off"
            spellCheck={false}
            placeholder={placeholder ?? "Search"}
            value={draft ?? value?.label ?? ""}
            onChange={(event) => {
              setDraft(event.target.value);
              setOpen(true);
            }}
            onClick={() => setOpen(true)}
            onKeyDown={onKeyDown}
          />
          {(value || draft) && (
            <button type="button" className="icon-btn" aria-label={`Clear ${label.toLowerCase()}`} onClick={clear}>
              <svg width="14" height="14" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2" aria-hidden="true"><path d="M5 5l14 14M19 5 5 19" /></svg>
            </button>
          )}
          <button
            type="button"
            className="icon-btn"
            aria-label={`Browse ${label.toLowerCase()} options`}
            aria-expanded={open}
            onClick={() => {
              if (open) return close();
              setDraft(null);
              input.current?.focus();
              setOpen(true);
            }}
          >
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true"><path d={open ? "m6 15 6-6 6 6" : "m6 9 6 6 6-6"} /></svg>
          </button>
        </div>
        <span className="sr-only" role="status">{open ? message : ""}</span>
        {open && (
          <div className="listbox" onMouseDown={(e) => e.preventDefault()}>
            <ul role="listbox" id={listId} aria-label={`${label} options`} style={{ listStyle: "none", margin: 0, padding: 0 }}>
              {shown.map((option, index) => (
                <li
                  key={`${option.system}:${option.code}`}
                  id={`${id}-option-${index}`}
                  role="option"
                  aria-selected={value?.code === option.code}
                  className="option"
                  data-active={index === activeIndex}
                  onPointerMove={() => setActive(index)}
                  onClick={() => commit(option)}
                >
                  <div><Highlight text={option.label} query={query} /></div>
                  {describe(option) && <div className="hint num">{describe(option)}</div>}
                </li>
              ))}
            </ul>
            {status === "loading" && <p className="hint" style={{ padding: ".6rem" }}>Loading options…</p>}
            {status === "idle" && shown.length === 0 && <p className="hint" style={{ padding: ".6rem" }}>No matching options.</p>}
            {status === "error" && (
              <div style={{ padding: ".6rem" }}>
                <p className="error-text">Options could not be loaded.</p>
                <button type="button" className="btn" onClick={() => setAttempt((n) => n + 1)}>Retry</button>
              </div>
            )}
          </div>
        )}
      </div>
      {value && describe(value) && <p className="hint num" id={`${id}-code`}>{describe(value)}</p>}
      {error && <p className="error-text" id={`${id}-error`}>{error}</p>}
    </div>
  );
}
