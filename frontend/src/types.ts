export type Severity = 'CRITICAL' | 'HIGH' | 'MEDIUM' | 'LOW';
export type SeverityCounts = Record<Severity, number>;
export type DismissReason = 'FALSE_POSITIVE' | 'ACCEPTED_RISK';

export interface User { id: number; fullName: string; email: string }
export interface ProjectRef { id: number; name: string }

export interface ReviewSummary {
  id: number;
  label: string;
  createdAt: string;
  passed: boolean;
  open: SeverityCounts;
  fixedFindings: number;
}

export interface ProjectOverview extends ProjectRef { reviewCount: number; latest: ReviewSummary | null }
export interface ProjectDetail extends ProjectRef { reviews: ReviewSummary[] } // oldest first

export interface Finding {
  id: number;
  fileId: number;
  rule: string;
  severity: Severity;
  line: number;
  message: string;
  isNew: boolean;
  dismissal: { reason: DismissReason; note: string } | null;
}

export interface FileSummary {
  id: number;
  path: string;
  parsed: boolean;
  linesOfCode: number;
  functions: number;
  maxComplexity: number;
  maxNesting: number;
  longestFunction: number;
  riskPercentile: number | null; // null when the file is not valid Python
  open: SeverityCounts;
}

export interface ReviewDetail extends ReviewSummary {
  project: ProjectRef;
  newFindings: number;
  files: FileSummary[];
  findings: Finding[];
}

export interface FileDetail {
  id: number;
  path: string;
  content: string;
  parsed: boolean;
  reviewId: number;
  reviewLabel: string;
  project: ProjectRef;
  findings: Finding[];
}

export interface Rule { rule: string; severity: Severity; category: string; title: string; why: string; fix: string }
export interface About { rules: Rule[]; trainedOnFiles: number; trainedOnProjects: number; aucOnUnseenProjects: number }
