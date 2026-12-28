import { useState, type FormEvent } from "react";
import { ConfirmDialog } from "../components/Dialog";
import { Field, formatDate, Load, PageHeader, ProblemNotice, TableScroll } from "../components/ui";
import { Link } from "../router";
import { describeError, type Problem } from "../service/errors";
import type { AccountInfo } from "../service/types";
import { usePreferences, type Motion, type Theme } from "../state/preferences";
import { useSession } from "../state/session";
import { useResource } from "../state/useResource";

function Forms({ account, reload }: { account: AccountInfo; reload: () => void }) {
  const { api, expire, refresh } = useSession();
  const { themeChoice, setTheme, motion, setMotion } = usePreferences();
  const [name, setName] = useState(account.name);
  const [orgName, setOrgName] = useState("");
  const [passwords, setPasswords] = useState({ current: "", next: "" });
  const [problem, setProblem] = useState<Problem | null>(null);
  const [note, setNote] = useState("");
  const [confirm, setConfirm] = useState<{ kind: "password" } | { kind: "session"; id: string; device: string } | null>(null);
  const [busy, setBusy] = useState(false);

  const act = async (operation: () => Promise<void>, success: string) => {
    setBusy(true);
    setProblem(null);
    setNote("");
    try {
      await operation();
      setNote(success);
    } catch (error) {
      const next = describeError(error);
      setProblem(next);
      if (next.kind === "auth" && next.title === "Sign in again") expire();
    } finally {
      setBusy(false);
      setConfirm(null);
    }
  };

  const saveProfile = (event: FormEvent) => {
    event.preventDefault();
    if (name.trim()) void act(async () => { await api.updateProfile({ name: name.trim() }); await refresh(); }, "Profile saved.");
  };

  return (
    <div className="stack" style={{ gap: "2.5rem", maxWidth: "48rem" }}>
      {problem && (
        <div className="stack">
          <ProblemNotice problem={problem} />
          {problem.kind === "auth" && <Link className="btn" to="/login?return=%2Faccount">Sign in again</Link>}
        </div>
      )}
      <p role="status" className={note ? "notice notice-ok" : "sr-only"}>{note}</p>
      <form className="stack rule-top" onSubmit={saveProfile}>
        <h2>Profile</h2>
        <Field id="profile-name" label="Name">{(p) => <input {...p} className="input" value={name} onChange={(e) => setName(e.target.value)} />}</Field>
        <Field id="profile-email" label="Email" hint="Verified address">{(p) => <input {...p} className="input" readOnly value={account.email} />}</Field>
        <div><button className="btn" disabled={busy}>Save profile</button></div>
      </form>
      {api.createWorkspace && (
        <form className="stack rule-top" onSubmit={(e) => { e.preventDefault(); if (orgName.trim()) void act(async () => { await api.createWorkspace!(orgName.trim()); setOrgName(""); await refresh(); }, "Organization created."); }}>
          <h2>Organizations</h2>
          <Field id="new-org" label="Create organization">{(p) => <input {...p} className="input" maxLength={80} value={orgName} onChange={(e) => setOrgName(e.target.value)} />}</Field>
          <div><button className="btn" disabled={busy || !orgName.trim()}>Create organization</button></div>
        </form>
      )}
      <section className="stack rule-top">
        <h2>Preferences</h2>
        <p className="small muted">Stored on this device, separately from workspace data.</p>
        <Field id="pref-theme" label="Theme">
          {(p) => (
            <select {...p} className="input" value={themeChoice} onChange={(e) => setTheme(e.target.value as Theme | "system")}>
              <option value="system">Follow the system</option><option value="light">Light</option><option value="dark">Dark</option>
            </select>
          )}
        </Field>
        <Field id="pref-motion" label="Motion">
          {(p) => (
            <select {...p} className="input" value={motion} onChange={(e) => setMotion(e.target.value as Motion)}>
              <option value="system">Follow the system</option><option value="reduce">Reduce motion</option><option value="allow">Allow motion</option>
            </select>
          )}
        </Field>
      </section>
      <form className="stack rule-top" onSubmit={(e) => { e.preventDefault(); if (passwords.current && passwords.next.length >= 12) setConfirm({ kind: "password" }); }}>
        <h2>Security</h2>
        <p>Multi-factor authentication: <strong>{account.mfaEnabled ? "On" : "Not enabled"}</strong></p>
        <Field id="current-password" label="Current password">{(p) => <input {...p} className="input" type="password" autoComplete="current-password" value={passwords.current} onChange={(e) => setPasswords({ ...passwords, current: e.target.value })} />}</Field>
        <Field id="new-password" label="New password" hint="At least 12 characters.">{(p) => <input {...p} className="input" type="password" autoComplete="new-password" value={passwords.next} onChange={(e) => setPasswords({ ...passwords, next: e.target.value })} />}</Field>
        <div><button className="btn" disabled={busy || !passwords.current || passwords.next.length < 12}>Change password</button></div>
      </form>
      {account.sessions.length>0 && <section className="rule-top">
        <h2 style={{ marginBottom: ".75rem" }}>Active sessions</h2>
        <TableScroll label="Active sessions">
          <table>
            <thead><tr><th scope="col">Device</th><th scope="col">Last seen</th><th scope="col">Action</th></tr></thead>
            <tbody>
              {account.sessions.map((s) => (
                <tr key={s.id}>
                  <td>{s.device}</td>
                  <td>{formatDate(s.lastSeenAt)}</td>
                  <td>{s.current ? "This session" : <button type="button" className="btn btn-danger" aria-label={`Revoke ${s.device}`} onClick={() => setConfirm({ kind: "session", id: s.id, device: s.device })}>Revoke</button>}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </TableScroll>
      </section>}
      <ConfirmDialog
        open={!!confirm}
        title={confirm?.kind === "session" ? "Revoke this session?" : "Change your password?"}
        confirmLabel={confirm?.kind === "session" ? "Revoke session" : "Change password"}
        danger={confirm?.kind === "session"}
        busy={busy}
        onClose={() => setConfirm(null)}
        onConfirm={() => {
          if (confirm?.kind === "session") void act(async () => { await api.revokeSession(confirm.id); reload(); }, "Session revoked.");
          else void act(async () => { await api.changePassword(passwords); setPasswords({ current: "", next: "" }); }, "Password changed.");
        }}
      >
        <p className="muted">{confirm?.kind === "session" ? `${confirm.device} will need to sign in again.` : "The service may sign out your other sessions."}</p>
      </ConfirmDialog>
    </div>
  );
}

export default function Account() {
  const { api } = useSession();
  const account = useResource((signal) => api.getAccount(signal), [api]);
  return (
    <div className="shell page">
      <PageHeader eyebrow="Account" title={<>Account and <em>security</em></>} />
      <Load resource={account} rows={6}>{(data) => <Forms account={data} reload={() => account.reload(true)} />}</Load>
    </div>
  );
}
