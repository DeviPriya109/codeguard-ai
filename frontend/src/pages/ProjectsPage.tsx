import { useState, type FormEvent } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useCreateProject, useProjects } from '../api/queries';
import { SeverityCountsList, Verdict } from '../components/Severity';
import { Alert, Button, EmptyState, Field, PageHeader, QueryState } from '../components/ui';
import { formatDate, plural } from '../lib/format';

export default function ProjectsPage() {
  const query = useProjects();
  return (
    <>
      <PageHeader title="Projects" description="A project keeps the review history of one codebase." />
      <div className="grid items-start gap-6 lg:grid-cols-[1fr_19rem]">
        <section className="panel">
          <QueryState query={query}>
            {(projects) => projects.length === 0
              ? <EmptyState title="No projects yet" text="Create one, then upload Python files or paste some code to review it." />
              : (
                <ul className="divide-y divide-line">
                  {projects.map((p) => (
                    <li key={p.id}>
                      <Link to={`/projects/${p.id}`} className="flex flex-wrap items-center justify-between gap-x-8 gap-y-2 p-4 hover:bg-canvas">
                        <span className="min-w-0">
                          <span className="block truncate font-semibold">{p.name}</span>
                          <span className="text-sm text-muted">
                            {p.latest ? `${plural(p.reviewCount, 'review')}, last on ${formatDate(p.latest.createdAt)}` : 'Not reviewed yet'}
                          </span>
                        </span>
                        {p.latest && <span className="flex flex-wrap items-center gap-x-6 gap-y-1"><SeverityCountsList open={p.latest.open} /><Verdict passed={p.latest.passed} /></span>}
                      </Link>
                    </li>
                  ))}
                </ul>
              )}
          </QueryState>
        </section>
        <NewProjectForm />
      </div>
    </>
  );
}

function NewProjectForm() {
  const create = useCreateProject();
  const navigate = useNavigate();
  const [name, setName] = useState('');
  const [error, setError] = useState('');

  function submit(event: FormEvent) {
    event.preventDefault();
    if (!name.trim()) return setError('Enter a project name.');
    create.mutate(name.trim(), { onSuccess: (project) => navigate(`/projects/${project.id}`) });
  }
  return (
    <form onSubmit={submit} className="panel space-y-4 p-5">
      <h2 className="font-semibold">New project</h2>
      <Field label="Name" error={error}><input className="input" maxLength={100} value={name} onChange={(e) => setName(e.target.value)} /></Field>
      <Alert error={create.error} />
      <Button type="submit" className="w-full" busy={create.isPending}>Create project</Button>
    </form>
  );
}
