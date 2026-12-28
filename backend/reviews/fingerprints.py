import hashlib
import re
from collections import Counter

from analysis.rules import RawFinding


class Fingerprints:
    """Gives a finding an identity that survives edits elsewhere in the file.

    It uses the rule, the path and the text of the line, but not the line number. Create one object per file.
    """

    def __init__(self, path: str, text: str):
        self.path = path
        self.lines = re.split(r"\r\n|\r|\n", text)
        self.seen = Counter()

    def of(self, finding: RawFinding) -> str:
        line = " ".join(self.lines[finding.line - 1].split())
        key = f"{finding.rule}\n{self.path}\n{line}"
        self.seen[key] += 1  # identical lines are told apart by their order: first, second, third...
        return hashlib.sha256(f"{key}\n{self.seen[key]}".encode()).hexdigest()
