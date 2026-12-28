import { DisksArt, LensArt, ReportArt, ShieldArt, StopwatchArt } from "../components/FeatureArt";
import { formatDate, ProblemNotice, Skeleton, Status } from "../components/ui";
import { Link } from "../router";
import { useSession } from "../state/session";
import { useResource } from "../state/useResource";

const FEATURES = [
  { n: "01", title: "Datasets", to: "/datasets", art: DisksArt, text: "Import four CSV files and manage dataset versions.", wide: true },
  { n: "02", title: "Quality", to: "/quality", art: ShieldArt, text: "Review missing values, duplicates and rejected rows.", wide: true },
  { n: "03", title: "Research", to: "/research", art: LensArt, text: "Choose a diagnosis, medication and lab threshold." },
  { n: "04", title: "Runs", to: "/runs", art: StopwatchArt, text: "Follow processing stages and query progress." },
  { n: "05", title: "Reports", to: "/reports", art: ReportArt, text: "Review results, methods and verification checks." },
];

function RecentWork() {
  const { api, can } = useSession();
  const recent = useResource((signal) => api.listDatasets({}, signal), [api]);
  return (
    <section aria-labelledby="recent-title" style={{ marginTop: "3rem" }}>
      <h2 id="recent-title" style={{ marginBottom: "1rem" }}>Recent work</h2>
      {recent.problem ? (
        <ProblemNotice problem={recent.problem} onRetry={() => recent.reload()} />
      ) : !recent.data ? (
        <Skeleton rows={2} />
      ) : recent.data.items.length === 0 ? (
        <div className="notice">
          <p>No datasets yet. {can("dataset.import") ? "Import four synthetic CSV files to begin." : "Ask a workspace owner to import a dataset."}</p>
          {can("dataset.import") && <Link className="btn btn-primary" style={{ marginTop: ".75rem" }} to="/datasets/import">Import a dataset</Link>}
        </div>
      ) : (
        <ul style={{ listStyle: "none", margin: 0, padding: 0, borderTop: "1px solid var(--rule)" }}>
          {recent.data.items.slice(0, 3).map((d) => (
            <li key={d.id} className="row between" style={{ borderBottom: "1px solid var(--rule)", paddingBlock: ".6rem" }}>
              <Link className="link" to={`/datasets/${encodeURIComponent(d.id)}`}>{d.name}</Link>
              <span className="row small"><Status value={d.state} /><span className="muted">{formatDate(d.updatedAt)}</span></span>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

export default function Home() {
  const { session, scope } = useSession();
  return (
    <div className="shell page">
      <header className="stack" style={{ marginBottom: "2rem", gap: ".6rem" }}>
        <p className="eyebrow">Platform home</p>
        <h1>Your research <em>workspace</em></h1>
        <p className="lede">Move from imported files to a reviewable, aggregate answer. <Link className="link" to="/how-it-works">How it works</Link></p>
      </header>
      <ul className="directory" style={{ listStyle: "none", margin: 0, padding: 0 }}>
        {FEATURES.map(({ n, title, to, art: Art, text, wide }) => (
          <li key={to} style={{ display: "contents" }}>
            <Link to={to} className={`feature${wide ? " feature-wide" : ""}`}>
              <div className="feature-art"><Art /></div>
              <div className="feature-copy">
                <span className="eyebrow num">{n}</span>
                <h2>{title}</h2>
                <span className="muted">{text}</span>
                <span className="feature-arrow" aria-hidden="true">→</span>
              </div>
            </Link>
          </li>
        ))}
      </ul>
      {session && <RecentWork key={scope} />}
    </div>
  );
}
