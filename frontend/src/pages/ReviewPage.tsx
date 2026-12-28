import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { useAbout, useReview } from '../api/queries';
import { Breadcrumbs } from '../components/Layout';
import { SeverityCountsList, SeverityTag } from '../components/Severity';
import { Button, EmptyState, QueryState } from '../components/ui';
import { blockingCount, formatDate, plural, SEVERITIES, severityLabel, totalCount } from '../lib/format';
import type { FileSummary, Finding, ReviewDetail, Severity } from '../types';

export default function ReviewPage() {
  const { id = '' } = useParams();
  return <QueryState query={useReview(id)}>{(review) => <Review review={review} />}</QueryState>;
}

function Review({ review }: { review: ReviewDetail }) {
  const blocking = blockingCount(review.open);
  const unread = review.files.filter((f) => !f.parsed).length;
  return (
    <>
      <Breadcrumbs items={[{ to: '/projects', label: 'Projects' }, { to: `/projects/${review.project.id}`, label: review.project.name }]} />
      <header className={`panel mb-6 border-l-4 p-5 ${review.passed ? 'border-l-accent-600' : 'border-l-critical'}`}>
        <p className="text-sm text-muted">{review.label}, {formatDate(review.createdAt)}</p>
        <h1 className="mt-1 text-2xl font-bold tracking-tight">
          {review.passed ? 'Passed: nothing critical or high is open' : `Needs changes: ${plural(blocking, 'finding')} to fix or dismiss`}
        </h1>
        <div className="mt-3 flex flex-wrap gap-x-8 gap-y-2 text-sm">
          <SeverityCountsList open={review.open} />
          {/* Both are zero for a first review, which has nothing to compare with. */}
          {review.newFindings + review.fixedFindings > 0 && (
            <p className="text-muted">{review.newFindings} new, {review.fixedFindings} fixed since the review before</p>
          )}
        </div>
        {unread > 0 && <p className="mt-3 text-sm text-critical">{plural(unread, 'file')} could not be read as Python, so {unread === 1 ? 'it was' : 'they were'} not checked.</p>}
      </header>
      <div className="space-y-6">
        <FilesTable files={review.files} />
        <FindingsList review={review} />
      </div>
    </>
  );
}

function FilesTable({ files }: { files: FileSummary[] }) {
  const [showAll, setShowAll] = useState(false);
  const visible = showAll ? files : files.slice(0, 10);
  return (
    <section className="panel">
      <div className="border-b border-line px-4 py-3">
        <h2 className="font-semibold">Read these files first</h2>
        <p className="mt-0.5 text-sm text-muted">
          Ordered by findings, then by risk. Risk compares a file’s size with real projects, where larger files had more bugs. <Link to="/rules" className="link">How it works</Link>
        </p>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full">
          <thead className="border-b border-line">
            <tr><th className="th">File</th><th className="th">Open findings</th><th className="th">Risk</th><th className="th text-right!">Lines</th><th className="th text-right!">Max paths</th></tr>
          </thead>
          <tbody className="divide-y divide-line">
            {visible.map((f) => (
              <tr key={f.id} className="hover:bg-canvas">
                <td className="td"><Link to={`/files/${f.id}`} className="font-mono text-[13px] font-semibold break-all hover:underline">{f.path}</Link></td>
                {f.parsed ? (
                  <>
                    <td className="td"><SeverityCountsList open={f.open} /></td>
                    <td className="td whitespace-nowrap">Higher than {f.riskPercentile}% of files</td>
                    <td className="td text-right tabular-nums">{f.linesOfCode}</td>
                    <td className="td text-right tabular-nums">{f.maxComplexity}</td>
                  </>
                ) : <td className="td text-muted" colSpan={4}>Not valid Python, so it was not checked</td>}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {files.length > visible.length && (
        <div className="border-t border-line p-3 text-center"><Button variant="secondary" onClick={() => setShowAll(true)}>Show all {files.length} files</Button></div>
      )}
    </section>
  );
}

type Show = 'open' | 'new' | 'dismissed';

function FindingsList({ review }: { review: ReviewDetail }) {
  const [severity, setSeverity] = useState<Severity | ''>('');
  const [show, setShow] = useState<Show>('open');
  const paths = new Map(review.files.map((f) => [f.id, f.path]));
  const rank = (f: Finding) => SEVERITIES.indexOf(f.severity);
  const matches = (f: Finding) => (show === 'dismissed' ? f.dismissal !== null : f.dismissal === null && (show === 'open' || f.isNew));
  const visible = review.findings.filter((f) => matches(f) && (!severity || f.severity === severity)).sort((a, b) => rank(a) - rank(b));
  const rules = useAbout().data?.rules;
  const LIMIT = 200;

  return (
    <section className="panel">
      <div className="flex flex-wrap items-center gap-2 border-b border-line px-4 py-3">
        <h2 className="mr-auto font-semibold">Findings</h2>
        <select aria-label="Show" className="input w-auto!" value={show} onChange={(e) => setShow(e.target.value as Show)}>
          <option value="open">Open</option><option value="new">New since last review</option><option value="dismissed">Dismissed</option>
        </select>
        <select aria-label="Severity" className="input w-auto!" value={severity} onChange={(e) => setSeverity(e.target.value as Severity | '')}>
          <option value="">Any severity</option>
          {SEVERITIES.map((s) => <option key={s} value={s}>{severityLabel(s)}</option>)}
        </select>
      </div>
      {visible.length === 0 && (totalCount(review.open) === 0 && show === 'open'
        ? <EmptyState title="Nothing to fix" text="No open findings. A clean result means these rules found nothing, not that the code has no bugs." />
        : <EmptyState title="No findings match" text="Try another filter." />)}
      <ul className="divide-y divide-line">
        {visible.slice(0, LIMIT).map((f) => (
          <li key={f.id}>
            <Link to={`/files/${f.fileId}#L${f.line}`} className="grid items-start gap-x-4 gap-y-1 px-4 py-3 hover:bg-canvas sm:grid-cols-[6rem_1fr]">
              <SeverityTag severity={f.severity} />
              <span className="min-w-0 text-sm">
                <span className="font-semibold">{rules?.find((r) => r.rule === f.rule)?.title ?? f.rule}</span>
                {f.isNew && <span className="ml-2 rounded-sm bg-accent-50 px-1.5 py-0.5 text-xs font-semibold text-accent-700">New</span>}
                <span className="block text-muted">{f.message}</span>
                <span className="block font-mono text-[13px] break-all">{paths.get(f.fileId)}:{f.line}</span>
              </span>
            </Link>
          </li>
        ))}
      </ul>
      {visible.length > LIMIT && <p className="border-t border-line p-3 text-center text-sm text-muted">Showing the {LIMIT} most serious of {visible.length}. Use a filter, or open a file.</p>}
    </section>
  );
}
