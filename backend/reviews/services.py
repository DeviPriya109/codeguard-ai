"""Creates reviews and decides what counts as new, fixed, open and passed."""

from collections import Counter, defaultdict

from django.db import transaction

from analysis.analyzer import analyze
from analysis.risk_model import risk_percentile
from analysis.rules import RULES, Severity
from reviews.fingerprints import Fingerprints
from reviews.models import Dismissal, Finding, Project, Review, SourceFile

Dismissals = dict[str, Dismissal]


@transaction.atomic
def create_review(project: Project, label: str, sources: dict[str, str]) -> Review:
    """Analyses every file and compares the result with the project's previous review."""
    # Two uploads at the same moment wait for each other, so each is compared with the right review.
    Project.objects.select_for_update().get(pk=project.pk)
    previous = project.reviews.order_by("-id").first()
    # Leaving a file out must not count as fixing its problems, so only files uploaded again are compared.
    before = set(Finding.objects.filter(file__review=previous, file__path__in=sources).values_list("fingerprint", flat=True))

    review = Review.objects.create(project=project, label=label)
    findings = []
    for path, text in sources.items():
        file = SourceFile(review=review, path=path, content=text, parsed=False)
        result = analyze(text)
        if result:
            fingerprints = Fingerprints(path, text)
            file.parsed = True
            file.lines_of_code = result.metrics.lines_of_code
            file.functions = result.metrics.functions
            file.max_complexity = result.metrics.max_complexity
            file.max_nesting = result.metrics.max_nesting
            file.longest_function = result.metrics.longest_function
            file.risk_percentile = risk_percentile(result.metrics)
            for raw in result.findings:
                fingerprint = fingerprints.of(raw)
                # In a first review nothing is marked new, because there is nothing to compare with.
                is_new = previous is not None and fingerprint not in before
                findings.append(Finding(file=file, rule=raw.rule, line=raw.line, message=raw.message[:500],
                                        fingerprint=fingerprint, is_new=is_new))
        file.save()
    # The findings were created before their files had an id, so set it now.
    for finding in findings:
        finding.file_id = finding.file.id
    Finding.objects.bulk_create(findings)
    review.fixed_findings = len(before - {f.fingerprint for f in findings})
    review.save(update_fields=["fixed_findings"])
    return review


def dismissals_of(project: Project) -> Dismissals:
    return {d.fingerprint: d for d in project.dismissals.all()}


def count_open(findings: list[Finding], dismissals: Dismissals) -> dict[str, int]:
    counts = Counter(f.severity for f in findings if f.fingerprint not in dismissals)
    return {severity.value: counts[severity.value] for severity in Severity}


def passes(open_counts: dict[str, int]) -> bool:
    return not any(open_counts[s.value] for s in Severity if s.blocks_review)


def review_order(file: SourceFile, open_counts: dict[str, int]) -> tuple:
    """What to read first: most critical, then most high, then most medium findings, then the risk model."""
    risk = -1 if file.risk_percentile is None else file.risk_percentile
    return -open_counts["CRITICAL"], -open_counts["HIGH"], -open_counts["MEDIUM"], -risk, file.path


def finding_json(finding: Finding, dismissals: Dismissals) -> dict:
    dismissal = dismissals.get(finding.fingerprint)
    return {
        "id": finding.id, "fileId": finding.file_id, "rule": finding.rule, "severity": finding.severity,
        "line": finding.line, "message": finding.message, "isNew": finding.is_new,
        "dismissal": dismissal and {"reason": dismissal.reason, "note": dismissal.note},
    }


def summary_json(review: Review, open_counts: dict[str, int]) -> dict:
    return {"id": review.id, "label": review.label, "createdAt": review.created_at, "passed": passes(open_counts),
            "open": open_counts, "fixedFindings": review.fixed_findings}


def review_json(review: Review) -> dict:
    dismissals = dismissals_of(review.project)
    # The text of the files can be megabytes and is not shown here, so it is not loaded.
    files = list(review.files.defer("content"))
    findings = list(Finding.objects.filter(file__review=review).order_by("file__path", "line", "id"))
    by_file = defaultdict(list)
    for finding in findings:
        by_file[finding.file_id].append(finding)
    counts = {f.id: count_open(by_file[f.id], dismissals) for f in files}
    files.sort(key=lambda f: review_order(f, counts[f.id]))
    return summary_json(review, count_open(findings, dismissals)) | {
        "project": {"id": review.project.id, "name": review.project.name},
        "newFindings": sum(f.is_new and f.fingerprint not in dismissals for f in findings),
        "files": [{
            "id": f.id, "path": f.path, "parsed": f.parsed, "linesOfCode": f.lines_of_code, "functions": f.functions,
            "maxComplexity": f.max_complexity, "maxNesting": f.max_nesting, "longestFunction": f.longest_function,
            "riskPercentile": f.risk_percentile, "open": counts[f.id],
        } for f in files],
        "findings": [finding_json(f, dismissals) for f in findings],
    }


def file_json(file: SourceFile) -> dict:
    project = file.review.project
    dismissals = dismissals_of(project)
    return {
        "id": file.id, "path": file.path, "content": file.content, "parsed": file.parsed,
        "reviewId": file.review.id, "reviewLabel": file.review.label, "project": {"id": project.id, "name": project.name},
        "findings": [finding_json(f, dismissals) for f in file.findings.all()],
    }


def history_json(projects: list[Project]) -> dict[int, list[dict]]:
    """The reviews of each project, oldest first. Three queries, however many projects there are."""
    dismissed = set(Dismissal.objects.filter(project__in=projects).values_list("project_id", "fingerprint"))
    open_counts = defaultdict(lambda: {s.value: 0 for s in Severity})
    rows = Finding.objects.filter(file__review__project__in=projects).order_by()
    for project_id, review_id, rule, fingerprint in rows.values_list("file__review__project_id", "file__review_id", "rule", "fingerprint"):
        if (project_id, fingerprint) not in dismissed:
            open_counts[review_id][RULES[rule].severity.value] += 1
    history = defaultdict(list)
    for review in Review.objects.filter(project__in=projects).order_by("id"):
        history[review.project_id].append(summary_json(review, open_counts[review.id]))
    return history
