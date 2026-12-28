import { EmptyState, formatDate, GuideLink, Load, PageHeader, Status, TableScroll } from "../components/ui";
import { Pagination, useCursor } from "../components/Pagination";
import { Link } from "../router";
import { useSession } from "../state/session";
import { useResource } from "../state/useResource";

export default function Reports() {
  const { api } = useSession();
  const paging = useCursor("");
  const reports = useResource((signal) => api.listReports({ cursor: paging.cursor }, signal), [api, paging.cursor]);
  return (
    <div className="shell page">
      <PageHeader eyebrow="Reports" title={<>Released <em>findings</em></>}>
        Aggregates with their methods, limits and history. <GuideLink section="report" />
      </PageHeader>
      <Load resource={reports}>
        {(page) =>
          page.items.length === 0 ? (
            <EmptyState title="No reports yet">
              <p className="muted">Export an approved result from Research to create a report.</p>
              <Link className="btn" to="/research">Define a cohort</Link>
            </EmptyState>
          ) : (
            <>
              <TableScroll label="Reports table">
                <table>
                  <thead><tr><th scope="col">Report</th><th scope="col">Revision</th><th scope="col">Availability</th><th scope="col">Created</th></tr></thead>
                  <tbody>
                    {page.items.map((r) => (
                      <tr key={r.id}>
                        <td><Link className="link" to={`/reports/${encodeURIComponent(r.id)}`}>{r.title}</Link></td>
                        <td className="num">{r.revision}</td>
                        <td><Status value={r.status} /></td>
                        <td>{formatDate(r.createdAt)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </TableScroll>
              <Pagination paging={paging} next={page.nextCursor} />
            </>
          )
        }
      </Load>
    </div>
  );
}
