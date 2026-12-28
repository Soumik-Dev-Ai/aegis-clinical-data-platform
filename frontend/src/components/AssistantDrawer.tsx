import { useEffect, useRef, useState, type FormEvent } from "react";
import { describeError } from "../service/errors";
import { useSession } from "../state/session";

interface Message {
  role: "user" | "assistant";
  text: string;
  meta?: string;
}

const PROMPTS = [
  "Summarize why records were held or rejected",
  "How many diabetes patients in the cohort?",
  "Why is a count censored for privacy?",
];

export function AssistantDrawer() {
  const { api, session, expire } = useSession();
  const [open, setOpen] = useState(false);
  const [language, setLanguage] = useState("auto");
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [messages, setMessages] = useState<Message[]>([]);
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false);
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [open]);

  useEffect(() => {
    endRef.current?.scrollIntoView?.({ block: "end" });
  }, [messages, open]);

  if (!session || !api.askAssistant) return null;

  const ask = async (text: string) => {
    const trimmed = text.trim();
    if (!trimmed || busy || !api.askAssistant) return;
    setMessages((m) => [...m, { role: "user", text: trimmed }]);
    setInput("");
    setBusy(true);
    try {
      const res = await api.askAssistant({ message: trimmed, language });
      const tag = res.verified ? `Verified aggregate · ${res.source}${res.model ? ` (${res.model})` : ""}` : res.source;
      setMessages((m) => [...m, { role: "assistant", text: res.answer, meta: tag }]);
    } catch (error) {
      const p = describeError(error);
      if (p.kind === "auth") expire();
      setMessages((m) => [...m, { role: "assistant", text: `${p.title}. ${p.detail}` }]);
    } finally {
      setBusy(false);
    }
  };

  const submit = (e: FormEvent) => {
    e.preventDefault();
    void ask(input);
  };

  return (
    <>
      <button
        type="button"
        className="btn assistant-trigger"
        onClick={() => setOpen(true)}
        aria-haspopup="dialog"
        aria-expanded={open}
      >
        Ask Aegis
      </button>
      {open && (
        <div className="drawer-backdrop" onClick={(e) => e.target === e.currentTarget && setOpen(false)}>
          <aside className="drawer" role="dialog" aria-modal="true" aria-labelledby="assistant-title">
            <header className="row between" style={{ borderBottom: "1px solid var(--rule)", paddingBottom: ".85rem" }}>
              <div>
                <p className="eyebrow">Aggregate assistant</p>
                <h2 id="assistant-title" style={{ fontSize: "1.6rem" }}>Ask about <em>quality & counts</em></h2>
              </div>
              <button type="button" className="icon-btn" aria-label="Close assistant" onClick={() => setOpen(false)}>✕</button>
            </header>
            <div className="notice small" style={{ marginTop: ".75rem" }}>
              Aggregate statistics & policies only. Individual patient rows and suppressed (&lt;10) counts are never disclosed.
            </div>
            <div className="row between" style={{ marginTop: ".65rem" }}>
              <label htmlFor="assistant-lang" className="small muted">Language</label>
              <select id="assistant-lang" className="input" style={{ width: "auto", minWidth: "9.5rem" }} value={language} onChange={(e) => setLanguage(e.target.value)}>
                <option value="auto">Auto (match question)</option>
                <option value="English">English</option>
                <option value="Hindi">Hindi</option>
                <option value="Spanish">Spanish</option>
                <option value="French">French</option>
              </select>
            </div>
            <div className="drawer-feed" aria-live="polite">
              {messages.length === 0 ? (
                <div className="stack" style={{ gap: ".5rem" }}>
                  <p className="small muted">Quick questions:</p>
                  {PROMPTS.map((q) => (
                    <button key={q} type="button" className="btn chip-btn" onClick={() => void ask(q)}>{q}</button>
                  ))}
                </div>
              ) : (
                messages.map((m, i) => (
                  <div key={i} className={`chat-msg chat-${m.role}`}>
                    <p>{m.text}</p>
                    {m.meta && <p className="small muted" style={{ marginTop: ".35rem", fontSize: ".78rem" }}>{m.meta}</p>}
                  </div>
                ))
              )}
              {busy && (
                <div className="chat-msg chat-assistant" role="status" aria-label="Generating verified answer">
                  <p className="small muted" style={{ marginBottom: ".4rem" }}>Checking aggregate counts…</p>
                  <div className="indeterminate" style={{ width: "10rem" }} aria-hidden="true"><span /></div>
                </div>
              )}
              <div ref={endRef} />
            </div>
            <form className="row" style={{ borderTop: "1px solid var(--rule)", paddingTop: ".75rem", flexWrap: "nowrap" }} onSubmit={submit}>
              <input
                className="input"
                aria-label="Ask an aggregate question"
                placeholder="Ask about counts, holds, or censorship..."
                maxLength={500}
                value={input}
                onChange={(e) => setInput(e.target.value)}
                disabled={busy}
              />
              <button className="btn btn-primary" disabled={busy || !input.trim()}>{busy ? "..." : "Ask"}</button>
            </form>
          </aside>
        </div>
      )}
    </>
  );
}
