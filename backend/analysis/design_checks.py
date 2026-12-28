from collections.abc import Iterator

from . import metrics
from .rules import RawFinding
from .source import SourceFile

LIMITS = [
    ("COMPLEX_FUNCTION", metrics.complexity, 15, "possible paths"),
    ("DEEP_NESTING", metrics.nesting, 4, "levels of nesting"),
    ("LONG_FUNCTION", metrics.length, 60, "lines"),
    ("MANY_PARAMETERS", metrics.parameters, 6, "parameters"),
]


def check_design(source: SourceFile) -> Iterator[RawFinding]:
    for function in source.functions:
        for rule, measure, limit, unit in LIMITS:
            value = measure(function)
            if value > limit:
                yield RawFinding(rule, function.lineno, f"{function.name}() has {value} {unit}. The limit is {limit}.")
