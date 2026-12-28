import { useEffect } from "react";
import { Link, useRouter } from "../router";

interface Section {
  id: string;
  title: string;
  what: string;
  who: string;
  fails: string;
  to: string;
  link: string;
  diagram: string[];
  caption: string;
}

const SECTIONS: Section[] = [
  {
    id: "import",
    title: "Import",
    what: "You choose four related synthetic CSV files: patients, conditions, medications and observations (or a ZIP where the service allows it). The browser only transfers bytes; it does not read the records.",
    who: "The person importing selects the files and may cancel before processing completes.",
    fails: "An interrupted transfer can resume. Only parts the service has acknowledged are skipped.",
    to: "/datasets/import",
    link: "Import a dataset",
    diagram: ["4 files", "Transfer", "Receipts"],
    caption: "Files move in parts; each part is acknowledged.",
  },
  {
    id: "inspect",
    title: "Inspect",
    what: "Uploaded files sit in quarantine and are scanned before any trusted processing can touch them.",
    who: "The service controls quarantine and scanning. Nobody can skip it from this interface.",
    fails: "If a scan is unavailable, the import stays pending. It is never treated as passed.",
    to: "/runs",
    link: "Follow import runs",
    diagram: ["Quarantine", "Scan", "Trusted area"],
    caption: "Nothing crosses into processing without a completed inspection.",
  },
  {
    id: "validate",
    title: "Validate",
    what: "Missing fields, duplicates, unit problems and broken references each receive a traceable disposition: accepted, rejected, duplicate or unresolved.",
    who: "The service applies named rules. Researchers see rule names and approved totals, not row contents.",
    fails: "A failed candidate version does not replace the previous active version.",
    to: "/quality",
    link: "Review quality",
    diagram: ["Rows", "Named rules", "Disposition"],
    caption: "Each record ends in exactly one explained category.",
  },
  {
    id: "protect",
    title: "Protect",
    what: "Patient identifiers stay private inside the service. Researchers receive aggregate findings that have been approved for release.",
    who: "Privacy policy, set by the workspace and enforced by the service, decides what may be shown.",
    fails: "When a result cannot be released, you see that it is withheld. No number, chart or download is produced.",
    to: "/reports",
    link: "See released reports",
    diagram: ["Private records", "Policy", "Aggregates"],
    caption: "Only approved aggregates cross the boundary.",
  },
  {
    id: "research",
    title: "Research",
    what: "A question is defined by a diagnosis, the first recorded exposure to a medication, age at that exposure, and a lab value on a calendar day relative to it.",
    who: "The researcher chooses allowed criteria and presses Run. Editing never starts a computation by itself.",
    fails: "If the dataset cannot supply the evidence a question needs, the service says so instead of guessing.",
    to: "/research",
    link: "Define a cohort",
    diagram: ["Diagnosis", "First exposure", "Later lab day"],
    caption: "Order in time is part of the definition.",
  },
  {
    id: "verify",
    title: "Verify",
    what: "Three things are separate. Evaluation computes the answer. Independent agreement is a second check reaching the same answer. Permission to release is a privacy decision. One does not imply the others.",
    who: "The service runs checks and attests to a specific execution and scope.",
    fails: "If checks disagree, results are blocked. In this build, independent checks are optional: a badge appears only when the service attests to the result on screen.",
    to: "/runs",
    link: "Follow executions",
    diagram: ["Evaluate", "Agree", "Release"],
    caption: "A verification mark always names what it covers.",
  },
  {
    id: "report",
    title: "Report",
    what: "Reports record the snapshot, methods, revision history, limitations and verification scope. Small groups may be withheld.",
    who: "Your current permission is checked at every open, export and download.",
    fails: "Download tickets are single-use and expire. Lost access stops delivery and clears the page. A synthetic cohort count is not clinical evidence.",
    to: "/reports",
    link: "Open reports",
    diagram: ["Execution", "Report", "One-use ticket"],
    caption: "Downloads are deliberate and permission-checked.",
  },
];

function Diagram({ steps, caption }: { steps: string[]; caption: string }) {
  return (
    <figure style={{ margin: 0 }}>
      <svg viewBox="0 0 300 200" role="img" aria-label={`${steps.join(", then ")}. ${caption}`} style={{ width: "100%", maxWidth: "24rem" }}>
        {steps.map((step, i) => (
          <g key={step} transform={`translate(${20 + i * 40} ${12 + i * 62})`}>
            <rect x="6" y="6" width="180" height="46" rx="8" fill="var(--glass-b)" opacity=".16" />
            <rect width="180" height="46" rx="8" fill="var(--surface)" stroke="var(--glass-b)" strokeWidth="1.5" />
            <circle cx="23" cy="23" r="9" fill="var(--glass-b)" opacity={0.45 + i * 0.25} />
            <text x="42" y="28" fill="var(--ink)" fontSize="14" fontWeight="500">{step}</text>
            {i < steps.length - 1 && <path d="M150 46v10h20m-6-5 6 5-6 5" fill="none" stroke="var(--field-line)" strokeWidth="1.5" />}
          </g>
        ))}
      </svg>
      <figcaption className="hint">{caption}</figcaption>
    </figure>
  );
}

export default function HowItWorks() {
  const { location } = useRouter();
  useEffect(() => {
    if (location.anchor) document.getElementById(location.anchor)?.scrollIntoView?.();
  }, [location]);

  return (
    <div className="shell page">
      <header className="stack" style={{ marginBottom: "2.5rem" }}>
        <p className="eyebrow">How it works</p>
        <h1>Every count has a <em>path</em></h1>
        <p className="lede">Seven stages take synthetic files to a reviewable aggregate. Each says what happens, who controls it and what a failure looks like.</p>
        <div><Link className="link" to="/home">← Return to Home</Link></div>
      </header>
      <div className="doc-grid">
        <nav aria-label="Contents">
          <ol className="contents">
            {SECTIONS.map((s, i) => (
              <li key={s.id}>
                <Link to={`/how-it-works#${s.id}`} aria-current={location.anchor === s.id ? "location" : undefined}>
                  <span className="muted num" style={{ width: "2rem" }}>0{i + 1}</span>{s.title}
                </Link>
              </li>
            ))}
          </ol>
        </nav>
        <div>
          {SECTIONS.map((s, i) => (
            <section key={s.id} id={s.id} className="doc-section" aria-labelledby={`${s.id}-title`}>
              <div className="stack">
                <p className="eyebrow">Stage 0{i + 1}</p>
                <h2 id={`${s.id}-title`}>{s.title}</h2>
                <p>{s.what}</p>
                <p className="small"><strong>Who controls it. </strong><span className="muted">{s.who}</span></p>
                <p className="small"><strong>If it fails. </strong><span className="muted">{s.fails}</span></p>
                <div><Link className="link" to={s.to}>{s.link} →</Link></div>
              </div>
              <Diagram steps={s.diagram} caption={s.caption} />
            </section>
          ))}
          <div className="rule-top"><Link className="btn" to="/home">Return to Home</Link></div>
        </div>
      </div>
    </div>
  );
}
