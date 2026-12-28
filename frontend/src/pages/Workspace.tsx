import { useState, type FormEvent } from "react";
import { ConfirmDialog } from "../components/Dialog";
import { Field, formatDate, Load, PageHeader, ProblemNotice, TableScroll } from "../components/ui";
import { describeError, type Problem } from "../service/errors";
import type { WorkspaceSettings } from "../service/types";
import { useSession } from "../state/session";
import { useResource } from "../state/useResource";

function Pairs({ title, items }: { title: string; items?: { name: string; value: string }[] }) {
  if (!items) return null;
  return (
    <section className="rule-top">
      <h2>{title}</h2>
      <dl className="facts" style={{ marginTop: ".75rem" }}>{items.map((i) => <div key={i.name}><dt>{i.name}</dt><dd>{i.value}</dd></div>)}</dl>
    </section>
  );
}

function Settings({ data, reload }: { data: WorkspaceSettings; reload: () => void }) {
  const { api, expire } = useSession();
  const [email, setEmail] = useState("");
  const roleNames = data.roles?.map((r) => r.name) ?? [];
  const [role, setRole] = useState(roleNames[roleNames.length - 1] ?? "");
  const [grantMember, setGrantMember] = useState(data.members?.[0]?.id ?? "");
  const [canQ, setCanQ] = useState(true);
  const [canR, setCanR] = useState(true);
  const [canE, setCanE] = useState(false);
  const [problem, setProblem] = useState<Problem | null>(null);
  const [note, setNote] = useState("");
  const [confirm, setConfirm] = useState<{ title: string; body: string; run: () => Promise<void>; done: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const may = (a: WorkspaceSettings["permittedActions"][number]) => data.permittedActions.includes(a);

  const act = async (run: () => Promise<void>, done: string) => {
    setBusy(true);
    setProblem(null);
    setNote("");
    try {
      await run();
      setNote(done);
    } catch (error) {
      const next = describeError(error);
      setProblem(next);
      if (next.title === "Sign in again") expire();
    } finally {
      setBusy(false);
      setConfirm(null);
      reload();
    }
  };

  const invite = (event: FormEvent) => {
    event.preventDefault();
    if (email.includes("@") && role) void act(async () => { await api.inviteMember({ email, role }); setEmail(""); }, "Invitation sent.");
  };

  const grantAccess = (event: FormEvent) => {
    event.preventDefault();
    if (grantMember && api.createGrant && (canQ || canR || canE)) {
      void act(() => api.createGrant!({ membershipId: grantMember, canQuality: canQ, canResearch: canR, canExport: canE }), "Grant issued.");
    }
  };

  return (
    <div className="stack" style={{ gap: "2.5rem" }}>
      {problem && <ProblemNotice problem={problem} />}
      <p role="status" className={note ? "notice notice-ok" : "sr-only"}>{note}</p>
      {data.members && (
        <section>
          <h2 style={{ marginBottom: ".75rem" }}>Members</h2>
          <TableScroll label="Members">
            <table>
              <thead><tr><th scope="col">Name</th><th scope="col">Email</th><th scope="col">Role</th><th scope="col">Action</th></tr></thead>
              <tbody>
                {data.members.map((m) => (
                  <tr key={m.id}>
                    <td>{m.name}</td>
                    <td>{m.email}</td>
                    <td>
                      {may("change_role") ? (
                        <select
                          className="input"
                          aria-label={`Role for ${m.name}`}
                          value={m.role}
                          onChange={(e) => {
                            const next = e.target.value;
                            setConfirm({ title: "Change role?", body: `${m.name} will become ${next}.`, run: () => api.changeRole(m.id, next), done: "Role changed." });
                          }}
                        >
                          {roleNames.map((r) => <option key={r}>{r}</option>)}
                        </select>
                      ) : m.role}
                    </td>
                    <td>
                      {may("remove_member") && (
                        <button type="button" className="btn btn-danger" aria-label={`Remove ${m.name}`} onClick={() => setConfirm({ title: "Remove member?", body: `${m.name} will lose access to this workspace.`, run: () => api.removeMember(m.id), done: "Member removed." })}>Remove</button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </TableScroll>
        </section>
      )}
      {may("invite") && (
        <form className="row rule-top" style={{ alignItems: "flex-end" }} onSubmit={invite}>
          <div style={{ flex: "1 1 16rem" }}><Field id="invite-email" label="Invite by email">{(p) => <input {...p} className="input" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} />}</Field></div>
          <div style={{ flex: "0 1 14rem" }}><Field id="invite-role" label="Role">{(p) => <select {...p} className="input" value={role} onChange={(e) => setRole(e.target.value)}>{roleNames.map((r) => <option key={r}>{r}</option>)}</select>}</Field></div>
          <button className="btn btn-primary" disabled={busy}>Send invitation</button>
        </form>
      )}
      {data.invitations && data.invitations.length > 0 && (
        <section className="rule-top">
          <h2>Open invitations</h2>
          <ul style={{ listStyle: "none", padding: 0 }}>
            {data.invitations.map((i) => (
              <li key={i.id} className="row between" style={{ borderBottom: "1px solid var(--rule)", paddingBlock: ".5rem" }}>
                <span>{i.email} · {i.role} · expires {formatDate(i.expiresAt)}</span>
                {may("invite") && <button type="button" className="btn" aria-label={`Revoke invitation for ${i.email}`} onClick={() => setConfirm({ title: "Revoke invitation?", body: `${i.email} will not be able to use it.`, run: () => api.revokeInvitation(i.id), done: "Invitation revoked." })}>Revoke</button>}
              </li>
            ))}
          </ul>
        </section>
      )}
      {may("manage_grants") && (
        <section className="rule-top stack" style={{ gap: "1rem" }}>
          <h2>Research grants</h2>
          {data.grants && data.grants.length > 0 && (
            <TableScroll label="Active grants">
              <table>
                <thead><tr><th scope="col">Member</th><th scope="col">Capabilities</th><th scope="col">Expires</th><th scope="col">Action</th></tr></thead>
                <tbody>
                  {data.grants.map((g) => (
                    <tr key={g.id}>
                      <td>{g.email}</td>
                      <td>{[g.canQuality && "Quality", g.canResearch && "Research", g.canExport && "Export"].filter(Boolean).join(" · ")}</td>
                      <td>{g.expiresAt ? formatDate(g.expiresAt) : "No expiry"}</td>
                      <td>{api.revokeGrant && <button type="button" className="btn btn-danger" onClick={() => setConfirm({ title: "Revoke grant?", body: `${g.email} will lose granted capabilities.`, run: () => api.revokeGrant!(g.id), done: "Grant revoked." })}>Revoke</button>}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </TableScroll>
          )}
          {data.members && data.members.length > 0 && api.createGrant && (
            <form className="row" style={{ alignItems: "flex-end", gap: ".75rem" }} onSubmit={grantAccess}>
              <div style={{ flex: "1 1 14rem" }}>
                <Field id="grant-member" label="Grant to member">
                  {(p) => <select {...p} className="input" value={grantMember} onChange={(e) => setGrantMember(e.target.value)}>{data.members!.map((m) => <option key={m.id} value={m.id}>{m.email} ({m.role})</option>)}</select>}
                </Field>
              </div>
              <label className="check"><input type="checkbox" checked={canQ} onChange={(e) => setCanQ(e.target.checked)} /> Quality</label>
              <label className="check"><input type="checkbox" checked={canR} onChange={(e) => setCanR(e.target.checked)} /> Research</label>
              <label className="check"><input type="checkbox" checked={canE} onChange={(e) => setCanE(e.target.checked)} /> Export</label>
              <button className="btn btn-primary" disabled={busy || !(canQ || canR || canE)}>Grant access</button>
            </form>
          )}
        </section>
      )}
      {data.projects && (
        <section className="rule-top"><h2>Projects</h2><ul style={{ paddingLeft: "1.2rem" }}>{data.projects.map((p) => <li key={p.id}>{p.name}</li>)}</ul></section>
      )}
      {data.roles && (
        <section className="rule-top"><h2>Roles</h2><dl className="facts" style={{ marginTop: ".75rem" }}>{data.roles.map((r) => <div key={r.name}><dt>{r.name}</dt><dd>{r.description}</dd></div>)}</dl></section>
      )}
      <Pairs title="Policies" items={data.policies} />
      <Pairs title="Operational limits" items={data.limits} />
      <Pairs title="Review controls" items={data.reviewControls} />
      <ConfirmDialog open={!!confirm} title={confirm?.title ?? ""} confirmLabel="Confirm" busy={busy} onClose={() => setConfirm(null)} onConfirm={() => confirm && void act(confirm.run, confirm.done)}>
        <p className="muted">{confirm?.body}</p>
      </ConfirmDialog>
    </div>
  );
}

export default function Workspace() {
  const { api, can, session } = useSession();
  const allowed = can("workspace.view_settings");
  const settings = useResource((signal) => (allowed ? api.getWorkspaceSettings(signal) : Promise.resolve(null)), [api, allowed]);
  return (
    <div className="shell page">
      {allowed ? (
        <>
          <PageHeader eyebrow="Workspace settings" title={session?.workspace.name} />
          <Load resource={settings} rows={6}>{(data) => (data ? <Settings data={data} reload={() => settings.reload(true)} /> : null)}</Load>
        </>
      ) : (
        <div className="notice notice-warn" style={{ maxWidth: "36rem" }}>This page is not available to you, or it does not exist.</div>
      )}
    </div>
  );
}
