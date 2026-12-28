import { useEffect, useState } from "react";
import { formatDate, Load } from "../components/ui";
import { Link, useRouter } from "../router";
import { describeError } from "../service/errors";
import { useSession } from "../state/session";
import { useResource } from "../state/useResource";

export default function Invitation() {
  const { api, session, status, drafts, refresh } = useSession();
  const { location, navigate } = useRouter();
  const [token] = useState(() => location.search.get("token") ?? (drafts.get("invitation") as string | undefined) ?? "");
  const [agreed, setAgreed] = useState(false);
  const [message, setMessage] = useState("");
  const [accepted, setAccepted] = useState(false);
  // Hold the token in memory only and remove it from the address bar and history.
  useEffect(() => {
    if (token) drafts.set("invitation", token);
    if (location.search.has("token")) navigate("/invitations/accept", { replace: true });
  }, [token, drafts, location.search, navigate]);
  const invitation = useResource((signal) => (token ? api.inspectInvitation(token, signal) : Promise.resolve(null)), [api, token]);

  const accept = async () => {
    try {
      await api.acceptInvitation(token);
      drafts.delete("invitation");
      setAccepted(true);
      await refresh();
    } catch (error) {
      setMessage(describeError(error).detail);
    }
  };

  const unusable = (
    <div className="stack">
      <p className="notice notice-warn">This invitation cannot be used. It may have expired or been revoked. Ask the person who invited you for a new one.</p>
      <Link className="btn" to="/home">Go to Home</Link>
    </div>
  );

  return (
    <div className="shell page auth-wrap" style={{ maxWidth: "36rem" }}>
      <h1 style={{ marginBottom: "1.5rem" }}>Your <em>invitation</em></h1>
      {accepted ? (
        <div className="stack">
          <p className="notice notice-ok" role="status">Invitation accepted.</p>
          <Link className="btn btn-primary" to="/home">Open your workspace</Link>
        </div>
      ) : !token || invitation.problem ? (
        unusable
      ) : (
        <Load resource={invitation}>
          {(i) =>
            !i || i.state !== "open" ? unusable : (
              <div className="stack">
                <dl className="facts">
                  <div><dt>Invited identity</dt><dd>{i.email}</dd></div>
                  <div><dt>Organization</dt><dd>{i.organization}</dd></div>
                  <div><dt>Role</dt><dd>{i.role}</dd></div>
                  <div><dt>Scope</dt><dd>{i.scope}</dd></div>
                  <div><dt>Expires</dt><dd>{formatDate(i.expiresAt)}</dd></div>
                </dl>
                <ul style={{ paddingLeft: "1.2rem" }}>{i.policies.map((p) => <li key={p.title}><strong>{p.title}.</strong> {p.summary}</li>)}</ul>
                {status === "discovering" ? null : !session ? (
                  <>
                    <p className="muted">Log in as the invited identity to accept.</p>
                    <Link className="btn btn-primary" to="/login?return=%2Finvitations%2Faccept">Log in</Link>
                    <Link className="btn" to="/signup?return=%2Finvitations%2Faccept">Create an account</Link>
                  </>
                ) : session.user.email.toLowerCase() !== i.email.toLowerCase() ? (
                  <p className="notice notice-warn">You are signed in as {session.user.email}. Sign out and use the invited identity.</p>
                ) : (
                  <>
                    <label className="check"><input type="checkbox" checked={agreed} onChange={(e) => setAgreed(e.target.checked)} /><span>I accept these policies.</span></label>
                    <button type="button" className="btn btn-primary" disabled={!agreed} onClick={() => void accept()}>Accept invitation</button>
                  </>
                )}
                {message && <p className="error-text" role="alert">{message}</p>}
              </div>
            )
          }
        </Load>
      )}
    </div>
  );
}
