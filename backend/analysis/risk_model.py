"""Logistic regression trained by ml/train.py. It uses code size only: twelve measurements and a
random forest did not predict bugs in unseen projects any better (see docs/ML.md)."""

import json
import math
from bisect import bisect_right
from pathlib import Path

from .metrics import Metrics

MODEL = json.loads((Path(__file__).parent / "risk-model.json").read_text())


def score(lines_of_code: int) -> float:
    """The model's raw output between 0 and 1. It is not a real-world probability of a bug."""
    standardised = (math.log1p(lines_of_code) - MODEL["logMean"]) / MODEL["logScale"]
    return 1 / (1 + math.exp(-(MODEL["intercept"] + MODEL["weight"] * standardised)))


def risk_percentile(metrics: Metrics) -> int:
    """The share of training files that scored lower, from 0 to 100."""
    return bisect_right(MODEL["percentiles"], score(metrics.lines_of_code), lo=1) - 1
