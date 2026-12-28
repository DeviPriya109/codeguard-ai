import type { Severity, SeverityCounts } from '../types';

export const SEVERITIES: Severity[] = ['CRITICAL', 'HIGH', 'MEDIUM', 'LOW'];

export const severityLabel = (severity: Severity) => severity[0] + severity.slice(1).toLowerCase();

const dateFormat = new Intl.DateTimeFormat('en-IN', { day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' });
export const formatDate = (iso: string) => dateFormat.format(new Date(iso));

export const plural = (count: number, word: string) => `${count} ${word}${count === 1 ? '' : 's'}`;

export const blockingCount = (open: SeverityCounts) => open.CRITICAL + open.HIGH;
export const totalCount = (open: SeverityCounts) => SEVERITIES.reduce((sum, s) => sum + open[s], 0);
