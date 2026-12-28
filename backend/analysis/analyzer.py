from dataclasses import dataclass

from .bug_checks import check_bugs
from .design_checks import check_design
from .metrics import Metrics, measure
from .rules import RawFinding
from .security_checks import check_security
from .source import SourceFile


@dataclass(frozen=True)
class Analysis:
    metrics: Metrics
    findings: list[RawFinding]


def analyze(text: str) -> Analysis | None:
    """Returns None when the text is not valid Python."""
    try:
        source = SourceFile(text)
        findings = {*check_security(source), *check_bugs(source), *check_design(source)}
        return Analysis(measure(source), sorted(findings, key=lambda f: (f.line, f.rule, f.message)))
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return None  # RecursionError and MemoryError: valid text that is nested thousands of levels deep
