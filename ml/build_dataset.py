"""Creates data/files.csv: the measurements of each file, and whether a bug was fixed in it during the next year.

Run prepare.sh first.
"""

import re
import subprocess
import sys
from collections import Counter
from dataclasses import asdict
from datetime import date
from pathlib import Path

import pandas as pd

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "backend"))
from analysis.analyzer import analyze  # noqa: E402  the application's own code measures the files

# Commits are judged by their first line, because there is no list of confirmed bugs for these projects.
FIX = re.compile(r"\b(fix|fixes|fixed|fixing|bug|bugs|bugfix|regression|crash|crashes)\b", re.IGNORECASE)
NOT_A_BUG = re.compile(
    r"\b(typos?|docs?|documentation|docstrings?|spelling|grammar|lint|linting|flake8|ruff|mypy|pyright|typing|types?|annotations?"
    r"|tests?|ci|changelog|release|format|formatting|links?|comments?|warnings?|pre-commit)\b", re.IGNORECASE)
MAX_FILES_IN_FIX = 10  # a commit that touches more is usually a clean-up of the whole project
NOT_PRODUCT_CODE = re.compile(r"(^|/)(tests?|testing|docs?|examples?|demos?|build|tools|maint|scripts?|release)/|(^|/)(test_|conftest|setup\.py)|_test\.py$")


def bug_fixes(repository: Path, start: str) -> Counter:
    """How many bug fixes changed each file in the year after the snapshot."""
    first = date.fromisoformat(start)
    log = subprocess.run(
        ["git", "-C", repository, "log", "HEAD", "--no-merges", "--no-renames", "--name-only", "--format=%x00%s",
         f"--since={start}T00:00:00Z", f"--until={first.replace(year=first.year + 1)}T00:00:00Z"],
        capture_output=True, text=True, check=True).stdout
    fixes = Counter()
    for commit in log.split("\0")[1:]:
        subject, *paths = [line for line in commit.splitlines() if line] or [""]
        product_files = [p for p in paths if p.endswith(".py") and not NOT_PRODUCT_CODE.search(p)]
        if FIX.search(subject) and not NOT_A_BUG.search(subject) and len(product_files) <= MAX_FILES_IN_FIX:
            fixes.update(product_files)
    return fixes


def main() -> None:
    rows = []
    for source in sorted((HERE / "data/source").iterdir()):
        project, start = source.name.split("@")
        fixes = bug_fixes(HERE / "data/history" / project, start)
        for path in sorted(source.rglob("*.py")):
            name = path.relative_to(source).as_posix()
            result = None if NOT_PRODUCT_CODE.search(name) else analyze(path.read_text(encoding="utf-8", errors="replace"))
            if result and result.metrics.lines_of_code > 0:
                rows.append({"project": project, "snapshot": start, "path": name, "bugs": fixes[name], **asdict(result.metrics)})
    data = pd.DataFrame(rows)
    data.to_csv(HERE / "data/files.csv", index=False)
    print(data.assign(has_bug=data["bugs"] > 0).groupby(["project", "snapshot"])["has_bug"].agg(["size", "sum", "mean"]).round(2))


if __name__ == "__main__":
    main()
