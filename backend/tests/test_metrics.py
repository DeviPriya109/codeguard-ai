import json
from pathlib import Path

import pytest

from analysis.analyzer import analyze
from analysis.metrics import Metrics
from analysis.risk_model import risk_percentile, score

CODE = '''"""Module text."""
import os  # a comment
from sys import path


class Shop:
    def total(self, items, tax=None):
        """Adds
        everything."""
        if tax is None and items:
            for item in items:
                try:
                    item.check()
                except ValueError:
                    continue
        elif tax:
            return sum(i.price for i in items)
        return 0
'''


def test_measures_a_file():
    assert analyze(CODE).metrics == Metrics(
        lines_of_code=13, functions=1, classes=1, imports=2, calls=2,
        total_complexity=7,  # 1 + if + and + for + except + elif + comprehension
        max_complexity=7, max_nesting=3, longest_function=10, max_parameters=2, except_blocks=1, none_checks=1)


def test_inner_function_does_not_count_for_the_outer_one():
    metrics = analyze("def outer():\n    def inner(x):\n        if x: return 1\n    return inner").metrics
    assert (metrics.functions, metrics.max_complexity, metrics.total_complexity) == (2, 2, 3)


def test_match_counts_each_case_except_the_default():
    code = "def f(x):\n    match x:\n        case 1: pass\n        case 2: pass\n        case _: pass"
    assert analyze(code).metrics.max_complexity == 3


@pytest.mark.parametrize(("lines", "expected"), [(20, 0.1546), (150, 0.4668), (800, 0.7669)])
def test_score_matches_the_trained_model(lines, expected):
    """The expected values are printed by scikit-learn in ml/train.py."""
    assert score(lines) == pytest.approx(expected, abs=0.0001)


def test_percentile_grows_with_size_and_stays_in_range():
    def percentile(lines: int) -> int:
        return risk_percentile(Metrics(lines, *[0] * 11))

    values = [percentile(n) for n in (0, 1, 50, 200, 1000, 100_000)]
    assert values == sorted(values)
    assert values[0] == 0
    assert values[-1] == 100


def test_model_file_is_complete():
    model = json.loads((Path(__file__).parent.parent / "analysis/risk-model.json").read_text())
    assert len(model["percentiles"]) == 101
