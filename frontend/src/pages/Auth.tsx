import { useState, type FormEvent, type ReactNode } from "react";
import { ErrorSummary, Field, HarnessLink } from "../components/ui";
import { Link, safeReturn, useRouter } from "../router";
import { ApiError, describeError } from "../service/errors";
import { useSession } from "../state/session";

function Frame({ title, intro, children }: { title: ReactNode; intro: string; children: ReactNode }) {
  return (
    <div className="shell page auth-wrap">
      <div className="stack" style={{ marginBottom: "1.5rem" }}>
        <h1>{title}</h1>
        <p className="muted">{intro}</p>
      </div>
      {children}
    </div>
  );
}

const validEmail = (value: string) => /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value);

/** Account errors stay generic so that they never confirm whether an address exists. */
function accountError(error: unknown, rejected: string) {
  if (error instanceof ApiError && [400, 401, 403, 404, 409, 422].includes(error.status)) return rejected;
  const problem = describeError(error);
  return `${problem.title}. ${problem.detail}`;
}

function useSubmit() {
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);
  const submit = (check: () => Record<string, string>, run: () => Promise<void>, rejected: string) => async (event: FormEvent) => {
    event.preventDefault();
    const found = check();
    setErrors(found);
    if (Object.keys(found).length || busy) return;
    setBusy(true);
    try {
      await run();
    } catch (error) {
      setErrors({ form: accountError(error, rejected) });
    } finally {
      setBusy(false);
    }
  };
  return { errors, busy, submit };
}

function useReturn() {
  const { location } = useRouter();
  const target = safeReturn(location.search.get("return"));
  return { target, query: `?return=${encodeURIComponent(target)}` };
}

export function Login() {
  const { api, session, refresh } = useSession();
  const { navigate } = useRouter();
  const { target, query } = useReturn();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [secret,setSecret]=useState("");
  const [backup,setBackup]=useState<string[]>([]);
  const [challenge, setChallenge] = useState("");
  const [code, setCode] = useState("");
  const { errors, busy, submit } = useSubmit();

  // The destination is authorised again by the service after sign in.
  const enter = async () => {
    await refresh();
    navigate(target, { replace: true });
  };

  if (session)
    return (
      <Frame title={<>You are <em>signed in</em></>} intro={`Signed in as ${session.user.email}.`}>
        <Link className="btn btn-primary" to={target}>Continue</Link>
      </Frame>
    );

  if(backup.length) return <Frame title="Save recovery codes" intro="Store these single-use codes privately before continuing.">
    <pre>{backup.join("\n")}</pre>
    <button type="button" className="btn btn-primary" onClick={()=>void enter()}>Continue to workspace</button>
  </Frame>;
  if (challenge)
    return (
      <Frame title={<>One more <em>step</em></>} intro="Enter your authenticator code or a single-use recovery code.">
        {secret && <p className="notice">Add this setup key to your authenticator and enter the six-digit code. <code style={{overflowWrap:"anywhere"}}>{secret}</code></p>}
        <form className="stack" noValidate onSubmit={submit(
          (): Record<string, string> => (code.length>=6 ? {} : { code: "Enter your code." }),
          async () => { const codes=await api.verifyMfa({ challengeId: challenge, code }); setSecret("");setCode(""); if(codes?.length)setBackup(codes); else await enter(); },
          "That code was not accepted.",
        )}>
          <ErrorSummary errors={errors} />
          <Field id="code" label="Verification code" error={errors.code}>
            {(p) => <input {...p} className="input num" inputMode="numeric" autoComplete="one-time-code" value={code} onChange={(e) => setCode(e.target.value.trim())} />}
          </Field>
          <button className="btn btn-primary" disabled={busy}>Verify and continue</button>
          <button type="button" className="btn btn-quiet" onClick={() => setChallenge("")}>Start over</button>
        </form>
      </Frame>
    );

  return (
    <Frame title={<>Log <em>in</em></>} intro="Access your research workspace.">
      <form className="stack" noValidate onSubmit={submit(
        () => {
          const found: Record<string, string> = {};
          if (!email.trim()) found.email = "Enter your email or username.";
          if (!password) found.password = "Enter your password.";
          return found;
        },
        async () => {
          const outcome = await api.login({ email, password });
          if (outcome.status === "mfa_required") {setSecret(outcome.secret??"");setChallenge(outcome.challengeId);}
          else if (outcome.status === "verification_required") navigate(`/verify${query}`);
          else await enter();
          setPassword("");
        },
        "The email or password was not accepted.",
      )}>
        <ErrorSummary errors={errors} />
        <Field id="email" label="Email" hint="Email ID or username" error={errors.email}>
          {(p) => <input {...p} className="input" type="text" autoComplete="username" value={email} onChange={(e) => setEmail(e.target.value)} />}
        </Field>
        <Field id="password" label="Password" error={errors.password}>
          {(p) => <input {...p} className="input" type="password" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} />}
        </Field>
        <button className="btn btn-primary" disabled={busy}>{busy ? "Signing in…" : "Log in"}</button>
        <div className="row between small">
          <Link className="link" to={`/recover${query}`}>Forgot your password?</Link>
          <Link className="link" to={`/signup${query}`}>Create an account</Link>
        </div>
        <HarnessLink />
      </form>
    </Frame>
  );
}

export function Signup() {
  const { api, refresh } = useSession();
  const { navigate } = useRouter();
  const { query } = useReturn();
  const [form, setForm] = useState({ name: "", email: "", password: "" });
  const { errors, busy, submit } = useSubmit();
  return (
    <Frame title={<>Create your <em>account</em></>} intro="Create an account with your email and password.">
      <form className="stack" noValidate onSubmit={submit(
        () => {
          const found: Record<string, string> = {};
          if (!form.name.trim()) found.name = "Enter your name.";
          if (!validEmail(form.email)) found.email = "Enter a valid email address.";
          if (form.password.length < 12) found.password = "Use at least 12 characters.";
          return found;
        },
        async () => {
          const out = await api.signup(form);
          if (out?.signedIn) { await refresh(); navigate("/home"); }
          else navigate(`/verify${query}`);
        },
        "The account could not be created with these details.",
      )}>
        <ErrorSummary errors={errors} />
        <Field id="name" label="Name" error={errors.name}>
          {(p) => <input {...p} className="input" autoComplete="name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />}
        </Field>
        <Field id="email" label="Email" error={errors.email}>
          {(p) => <input {...p} className="input" type="email" autoComplete="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />}
        </Field>
        <Field id="signup-password" label="Password" hint="At least 12 characters." error={errors.password}>
          {(p) => <input {...p} className="input" type="password" autoComplete="new-password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />}
        </Field>

        <button className="btn btn-primary" disabled={busy}>Sign up</button>
        <p className="small">Already registered? <Link className="link" to={`/login${query}`}>Log in</Link></p>
        <HarnessLink />
      </form>
    </Frame>
  );
}

export function Verify() {
  const { api } = useSession();
  const { location, navigate } = useRouter();
  const { query } = useReturn();
  const [code, setCode] = useState(() => location.search.get("code") ?? "");
  const [password,setPassword]=useState("");
  const [done, setDone] = useState(false);
  const { errors, busy, submit } = useSubmit();
  // Remove a one-time code from the address bar and history.
  if (location.search.has("code")) queueMicrotask(() => navigate(`/verify${query}`, { replace: true }));
  return (
    <Frame title={<>Verify your <em>address</em></>} intro="Enter the code sent to your email.">
      {done ? (
        <div className="stack">
          <p className="notice notice-ok" role="status">Your address is verified.</p>
          <Link className="btn btn-primary" to={`/login${query}`}>Continue to log in</Link>
        </div>
      ) : (
        <form className="stack" noValidate onSubmit={submit(
          (): Record<string, string> => (!code ? {code:"Enter the verification code."} : password.length<12 ? {password:"Use at least 12 characters."}:{}),
          async () => { await api.verifyEmail({ code,password }); setPassword("");setCode("");setDone(true); },
          "That code was not accepted or has expired.",
        )}>
          <ErrorSummary errors={errors} />
          <Field id="code" label="Verification code" error={errors.code}>
            {(p) => <input {...p} className="input" autoComplete="one-time-code" value={code} onChange={(e) => setCode(e.target.value.trim())} />}
          </Field>
          <Field id="password" label="Choose password" hint="At least 12 characters." error={errors.password}>
            {(p)=><input {...p} className="input" type="password" autoComplete="new-password" value={password} onChange={e=>setPassword(e.target.value)}/>}
          </Field>
          <button className="btn btn-primary" disabled={busy}>Verify</button>
        </form>
      )}
    </Frame>
  );
}

export function Recover() {
  const { api } = useSession();
  const { query } = useReturn();
  const [email, setEmail] = useState("");
  const [token,setToken]=useState("");
  const [password,setPassword]=useState("");
  const [changed,setChanged]=useState(false);
  const [sent, setSent] = useState(false);
  const { errors, busy, submit } = useSubmit();
  return (
    <Frame title={<>Recover your <em>account</em></>} intro="We will send recovery instructions if the address is registered.">
      {sent ? (
        <div className="stack">
          <p className="notice notice-ok" role="status">If an account exists for that address, recovery instructions are on their way.</p>
          {changed?<p>Password changed.</p>:api.resetPassword&&<form className="stack" onSubmit={submit(()=>({}),async()=>{
            await api.resetPassword!({email,password,token});setPassword("");setToken("");setChanged(true);
          },"Check your recovery code and password.")}>
            <ErrorSummary errors={errors}/>
            <label>Recovery code<input required className="input" value={token} onChange={e=>setToken(e.target.value.trim())}/></label>
            <label>New password<input required minLength={12} type="password" className="input" value={password} onChange={e=>setPassword(e.target.value)}/></label>
            <button disabled={busy} className="btn">Reset password</button>
          </form>}
          <Link className="btn" to={`/login${query}`}>Back to log in</Link>
        </div>
      ) : (
        <form className="stack" noValidate onSubmit={submit(
          (): Record<string, string> => (validEmail(email) ? {} : { email: "Enter a valid email address." }),
          async () => {
            try {
              await api.recover({ email });
            } catch (error) {
              if (!(error instanceof ApiError && error.status === 404)) throw error;
            }
            setSent(true);
          },
          "The request could not be completed.",
        )}>
          <ErrorSummary errors={errors} />
          <Field id="email" label="Email" error={errors.email}>
            {(p) => <input {...p} className="input" type="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} />}
          </Field>
          <button className="btn btn-primary" disabled={busy}>Send instructions</button>
        </form>
      )}
    </Frame>
  );
}
