import { useEffect, useMemo } from 'react';
import { useLocation, useParams } from 'react-router-dom';
import { useFile } from '../api/queries';
import { CodeLine } from '../components/CodeLine';
import { FindingCard } from '../components/FindingCard';
import { Breadcrumbs } from '../components/Layout';
import { QueryState } from '../components/ui';
import { plural } from '../lib/format';
import { highlight } from '../lib/highlight';
import type { FileDetail, Finding } from '../types';

export default function FilePage() {
  const { id = '' } = useParams();
  return <QueryState query={useFile(id)}>{(file) => <FileView file={file} />}</QueryState>;
}

function FileView({ file }: { file: FileDetail }) {
  const { hash } = useLocation();
  const lines = useMemo(() => highlight(file.content), [file.content]);
  const byLine = useMemo(() => Map.groupBy(file.findings, (f: Finding) => f.line), [file.findings]);
  const open = file.findings.filter((f) => !f.dismissal).length;

  // Scroll to the line in the address, such as #L42, once the code is on the page.
  useEffect(() => {
    if (hash) document.getElementById(hash.slice(1))?.scrollIntoView({ block: 'center' });
  }, [hash]);

  return (
    <>
      <Breadcrumbs items={[
        { to: '/projects', label: 'Projects' }, { to: `/projects/${file.project.id}`, label: file.project.name },
        { to: `/reviews/${file.reviewId}`, label: file.reviewLabel },
      ]} />
      <header className="mb-5">
        <h1 className="font-mono text-xl font-semibold break-all">{file.path}</h1>
        <p className="mt-1 text-sm text-muted">{file.parsed ? plural(open, 'open finding') : 'This file is not valid Python, so it was not checked.'}</p>
      </header>
      <div className="panel overflow-x-auto py-3 font-mono text-[13px] leading-6">
        <div className="w-max min-w-full">
          {lines.map((tokens, i) => {
            const findings = byLine.get(i + 1);
            return (
              <div key={i} id={`L${i + 1}`}>
                <CodeLine number={i + 1} tokens={tokens} marked={findings?.some((f) => !f.dismissal)} />
                {findings && (
                  // Stays in view while long lines are scrolled sideways.
                  <div className="sticky left-0 my-2 w-[min(100vw-2.5rem,70rem)] space-y-2 border-y border-line bg-canvas px-3 py-3 sm:pl-14">
                    {findings.map((f) => <FindingCard key={f.id} finding={f} />)}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>
    </>
  );
}
