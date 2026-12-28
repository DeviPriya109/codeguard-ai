import { useState, type FormEvent } from 'react';
import { useAbout, useDismiss, useRestore } from '../api/queries';
import type { DismissReason, Finding } from '../types';
import { SeverityTag } from './Severity';
import { Alert, Button, Field } from './ui';

const reasonLabels: Record<DismissReason, string> = {
  FALSE_POSITIVE: 'The finding is wrong',
  ACCEPTED_RISK: 'It is right, but acceptable here',
};

/** What was found, why it matters, how to fix it, and the developer's decision. */
export function FindingCard({ finding }: { finding: Finding }) {
  const rule = useAbout().data?.rules.find((r) => r.rule === finding.rule);
  const restore = useRestore();
  const [open, setOpen] = useState(false);
  const { dismissal } = finding;

  return (
    <div className={`border-l-4 bg-white px-4 py-3 font-sans whitespace-normal ${dismissal ? 'border-line' : {
      CRITICAL: 'border-critical', HIGH: 'border-high', MEDIUM: 'border-medium', LOW: 'border-low',
    }[finding.severity]}`}>
      <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
        <h3 className="font-semibold">{rule?.title ?? finding.rule}</h3>
        <SeverityTag severity={finding.severity} />
        {finding.isNew && <span className="rounded-sm bg-accent-50 px-1.5 py-0.5 text-xs font-semibold text-accent-700">New</span>}
        {!dismissal && !open && (
          <button type="button" className="link ml-auto min-h-8 text-sm" onClick={() => setOpen(true)}>Dismiss</button>
        )}
      </div>
      <p className="mt-1 text-sm">{finding.message}</p>
      {dismissal ? (
        <div className="mt-2 text-sm text-muted">
          <p>Dismissed: {reasonLabels[dismissal.reason].toLowerCase()}. “{dismissal.note}”</p>
          <button type="button" className="link min-h-8" disabled={restore.isPending} onClick={() => restore.mutate(finding.id)}>Reopen</button>
          <Alert error={restore.error} />
        </div>
      ) : rule && (
        <p className="mt-1 max-w-prose text-sm text-muted">{rule.why} <strong className="font-semibold text-ink">Fix:</strong> {rule.fix}</p>
      )}
      {open && !dismissal && <DismissForm findingId={finding.id} onClose={() => setOpen(false)} />}
    </div>
  );
}

function DismissForm({ findingId, onClose }: { findingId: number; onClose: () => void }) {
  const dismiss = useDismiss();
  const [reason, setReason] = useState<DismissReason>('FALSE_POSITIVE');
  const [note, setNote] = useState('');
  const [error, setError] = useState('');

  function submit(event: FormEvent) {
    event.preventDefault();
    if (!note.trim()) return setError('Add a short note, so others understand the decision.');
    dismiss.mutate({ id: findingId, reason, note: note.trim() }, { onSuccess: onClose });
  }

  return (
    <form onSubmit={submit} className="mt-3 max-w-md space-y-3 border-t border-line pt-3">
      <Field label="Reason">
        <select className="input" value={reason} onChange={(e) => setReason(e.target.value as DismissReason)}>
          {Object.entries(reasonLabels).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
        </select>
      </Field>
      <Field label="Note" error={error} hint="It also applies to later reviews, as long as the line stays the same.">
        <input className="input" autoFocus maxLength={300} value={note} onChange={(e) => setNote(e.target.value)} />
      </Field>
      <Alert error={dismiss.error} />
      <div className="flex gap-2">
        <Button type="submit" busy={dismiss.isPending}>Dismiss finding</Button>
        <Button variant="secondary" onClick={onClose}>Cancel</Button>
      </div>
    </form>
  );
}
