import { useState, type FormEvent } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { FileCode2 } from 'lucide-react';
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { useCreateReview, useDeleteProject, useProject } from '../api/queries';
import { Breadcrumbs } from '../components/Layout';
import { SeverityCountsList, Verdict } from '../components/Severity';
import { Alert, Button, EmptyState, Field, PageHeader, QueryState } from '../components/ui';
import { formatDate, plural, SEVERITIES, severityLabel } from '../lib/format';
import { SAMPLE_CODE, SAMPLE_NAME } from '../lib/sample';
import type { ProjectDetail, ReviewSummary } from '../types';

export default function ProjectPage() {
  const { id = '' } = useParams();
  return <QueryState query={useProject(id)}>{(project) => <Project project={project} />}</QueryState>;
}

function Project({ project }: { project: ProjectDetail }) {
  const newestFirst = [...project.reviews].reverse();
  return (
    <>
      <Breadcrumbs items={[{ to: '/projects', label: 'Projects' }]} />
      <PageHeader title={project.name} action={<DeleteButton project={project} />} />
      <div className="grid items-start gap-6 lg:grid-cols-[1fr_24rem]">
        <div className="space-y-6">
          {project.reviews.length > 1 && <Trend reviews={project.reviews.slice(-12)} />}
          <section className="panel">
            <h2 className="border-b border-line px-4 py-3 font-semibold">Reviews</h2>
            {newestFirst.length === 0 && <EmptyState title="No reviews yet" text="Upload code with the form. The first review is what later ones are compared with." />}
            <ul className="divide-y divide-line">
              {newestFirst.map((r) => (
                <li key={r.id}>
                  <Link to={`/reviews/${r.id}`} className="block space-y-1.5 p-4 hover:bg-canvas">
                    <span className="flex items-start justify-between gap-4"><span className="font-semibold">{r.label}</span><Verdict passed={r.passed} /></span>
                    <span className="block text-sm text-muted">{formatDate(r.createdAt)}{r.fixedFindings > 0 && `, ${r.fixedFindings} fixed since the review before`}</span>
                    <SeverityCountsList open={r.open} />
                  </Link>
                </li>
              ))}
            </ul>
          </section>
        </div>
        <NewReviewForm project={project} />
      </div>
    </>
  );
}

function Trend({ reviews }: { reviews: ReviewSummary[] }) {
  const data = reviews.map((r, i) => ({ key: i, label: r.label, ...r.open }));
  const tick = { fill: 'var(--color-muted)', fontSize: 12 };
  return (
    <section className="panel p-5">
      <h2 className="mb-4 font-semibold">Open findings in each review</h2>
      <ResponsiveContainer width="100%" height={220}>
        <BarChart data={data} margin={{ left: -24 }}>
          <CartesianGrid vertical={false} stroke="var(--color-line)" />
          {/* Labels can repeat, so bars are placed by position and only named by label. */}
          <XAxis dataKey="key" tickFormatter={(i) => data[i]?.label.slice(0, 14) ?? ''} tickLine={false} axisLine={false} tick={tick} />
          <YAxis allowDecimals={false} tickLine={false} axisLine={false} tick={tick} />
          <Tooltip cursor={{ fill: 'var(--color-canvas)' }} labelFormatter={(i) => data[Number(i)]?.label} />
          <Legend iconType="square" iconSize={10} itemSorter={null} formatter={(name) => <span className="text-sm text-ink">{name}</span>} />
          {SEVERITIES.map((s) => (
            <Bar key={s} stackId="open" dataKey={s} name={severityLabel(s)} fill={`var(--color-${s.toLowerCase()})`}
              stroke="white" strokeWidth={1} maxBarSize={24} isAnimationActive={false} />
          ))}
        </BarChart>
      </ResponsiveContainer>
    </section>
  );
}

function NewReviewForm({ project }: { project: ProjectDetail }) {
  const create = useCreateReview(String(project.id));
  const navigate = useNavigate();
  const [source, setSource] = useState<'upload' | 'paste'>('upload');
  const [label, setLabel] = useState(`Review ${project.reviews.length + 1}`);
  const [files, setFiles] = useState<File[]>([]);
  const [name, setName] = useState('main.py');
  const [code, setCode] = useState('');
  const [error, setError] = useState('');

  function submit(event: FormEvent) {
    event.preventDefault();
    if (!label.trim()) return setError('Give the review a label, such as a version or branch.');
    if (source === 'upload' && files.length === 0) return setError('Choose at least one .py or .zip file.');
    if (source === 'paste' && !code.trim()) return setError('Paste the code first.');
    if (source === 'paste' && !/^[\w/.-]+\.py$/.test(name)) return setError('The file name must end in .py.');
    setError('');
    // Pasted code is sent as a file too, so the server has one way in.
    const upload = source === 'upload' ? files : [new File([code], name)];
    create.mutate({ label: label.trim(), files: upload }, { onSuccess: (review) => navigate(`/reviews/${review.id}`) });
  }

  return (
    <form onSubmit={submit} className="panel space-y-4 p-5">
      <h2 className="font-semibold">New review</h2>
      <fieldset className="grid grid-cols-2 gap-2">
        <legend className="sr-only">Source of the code</legend>
        {([['upload', 'Upload files'], ['paste', 'Paste code']] as const).map(([value, text]) => (
          <label key={value} className="flex min-h-10 cursor-pointer items-center justify-center rounded border border-line text-sm font-semibold focus-within:outline-2 focus-within:outline-accent-600 has-checked:border-accent-600 has-checked:bg-accent-50">
            <input type="radio" name="source" className="sr-only" checked={source === value} onChange={() => { setSource(value); setError(''); }} />{text}
          </label>
        ))}
      </fieldset>
      <Field label="Label"><input className="input" maxLength={100} value={label} onChange={(e) => setLabel(e.target.value)} /></Field>
      {source === 'upload' ? (
        <div>
          <label className="flex cursor-pointer flex-col items-center gap-1 rounded border border-dashed border-muted px-4 py-7 text-center text-sm focus-within:outline-2 focus-within:outline-accent-600 hover:bg-canvas">
            <FileCode2 className="size-6 text-muted" aria-hidden />
            <span className="font-semibold">{files.length ? plural(files.length, 'file') + ' chosen' : 'Choose .py or .zip files'}</span>
            <span className="text-muted">{files.length ? files.map((f) => f.name).slice(0, 3).join(', ') + (files.length > 3 ? '…' : '') : 'Up to 5 MB and 300 Python files'}</span>
            <input type="file" multiple accept=".py,.zip" className="sr-only" aria-label="Files to review" onChange={(e) => setFiles([...(e.target.files ?? [])])} />
          </label>
        </div>
      ) : (
        <>
          <Field label="File name" hint="Use the same name next time to compare the reviews."><input className="input font-mono" value={name} onChange={(e) => setName(e.target.value)} /></Field>
          <Field label="Python code"><textarea className="input font-mono" rows={10} spellCheck={false} value={code} onChange={(e) => setCode(e.target.value)} /></Field>
          <button type="button" className="link text-sm" onClick={() => { setName(SAMPLE_NAME); setCode(SAMPLE_CODE); }}>Use an example</button>
        </>
      )}
      <Alert error={error ? new Error(error) : create.error} />
      <Button type="submit" className="w-full" busy={create.isPending}>Review code</Button>
    </form>
  );
}

function DeleteButton({ project }: { project: ProjectDetail }) {
  const remove = useDeleteProject();
  const navigate = useNavigate();
  const [asking, setAsking] = useState(false);
  if (!asking) return <Button variant="secondary" onClick={() => setAsking(true)}>Delete project</Button>;
  return (
    <div className="flex flex-wrap items-center gap-3" role="group" aria-label="Confirm deletion">
      <p className="text-sm">Delete this project and all its reviews?</p>
      <Button variant="danger" busy={remove.isPending} onClick={() => remove.mutate(project.id, { onSuccess: () => navigate('/projects') })}>Delete for good</Button>
      <Button variant="secondary" onClick={() => setAsking(false)}>Keep it</Button>
      <Alert error={remove.error} />
    </div>
  );
}
