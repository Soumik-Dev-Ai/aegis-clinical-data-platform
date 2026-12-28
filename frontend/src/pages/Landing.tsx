import { AsteriskStage } from "../components/hero/AsteriskStage";
import { Link } from "../router";

const STEPS = [
  ["1", "Import files", "Bring four related CSV files: patients, conditions, medications and observations. Each import is quarantined and inspected before it is used."],
  ["2", "Define a cohort", "Choose a diagnosis, a medication and a lab threshold, with codes, units and timing kept in plain view."],
  ["3", "Verify results", "See what was run, which checks attest to it, and when a small group is withheld."],
];

export default function Landing() {
  return (
    <div className="shell">
      <section className="hero" aria-labelledby="hero-title">
        <div className="stack" style={{ gap: "1.5rem", alignItems: "flex-start" }}>
          <p className="eyebrow">Clinical data platform</p>
          <h1 id="hero-title">From clinical records to <em>cohort counts.</em></h1>
          <p className="lede" style={{ fontSize: "1.15rem" }}>Import synthetic records, define your criteria, and verify how each patient group is counted.</p>
          <div className="row">
            <Link className="btn btn-primary" to="/home">Get started <span aria-hidden="true">→</span></Link>
            <Link className="btn" to="/how-it-works">How it works</Link>
          </div>
        </div>
        <AsteriskStage />
      </section>
      <ol className="steps" aria-label="How Aegis works in three steps">
        {STEPS.map(([n, title, text]) => (
          <li key={n} className="stack" style={{ gap: ".5rem" }}>
            <span className="step-number" aria-hidden="true">0{n}</span>
            <h2 className="subhead">{title}</h2>
            <p className="muted small">{text}</p>
          </li>
        ))}
      </ol>
      <p className="small muted" style={{ paddingBottom: "2.5rem" }}>Aegis is for synthetic research data only. It is not for real patient records or clinical decisions.</p>
    </div>
  );
}
