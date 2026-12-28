import { CircleCheck, CircleX } from 'lucide-react';
import { SEVERITIES, severityLabel } from '../lib/format';
import type { Severity, SeverityCounts } from '../types';

export const severityColor: Record<Severity, string> = {
  CRITICAL: 'bg-critical', HIGH: 'bg-high', MEDIUM: 'bg-medium', LOW: 'bg-low',
};

export function SeverityTag({ severity }: { severity: Severity }) {
  return (
    <span className="inline-flex items-center gap-1.5 text-sm font-semibold whitespace-nowrap">
      <span className={`size-2.5 rounded-sm ${severityColor[severity]}`} aria-hidden />
      {severityLabel(severity)}
    </span>
  );
}

/** "2 critical, 1 high", leaving out the zeros. */
export function SeverityCountsList({ open }: { open: SeverityCounts }) {
  const present = SEVERITIES.filter((s) => open[s] > 0);
  if (present.length === 0) return <span className="text-sm text-muted">No open findings</span>;
  return (
    <ul className="flex flex-wrap gap-x-3 gap-y-1 text-sm">
      {present.map((s) => (
        <li key={s} className="inline-flex items-center gap-1.5 whitespace-nowrap">
          <span className={`size-2.5 rounded-sm ${severityColor[s]}`} aria-hidden />
          {open[s]} {severityLabel(s).toLowerCase()}
        </li>
      ))}
    </ul>
  );
}

export function Verdict({ passed }: { passed: boolean }) {
  const Icon = passed ? CircleCheck : CircleX;
  return (
    <span className={`inline-flex items-center gap-1.5 text-sm font-semibold whitespace-nowrap ${passed ? 'text-accent-600' : 'text-critical'}`}>
      <Icon className="size-4" aria-hidden />{passed ? 'Passed' : 'Needs changes'}
    </span>
  );
}
