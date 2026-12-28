"""Trains and evaluates the file risk model.

Labels:   whether a bug-fix commit changed the file in the year after the snapshot.
Features: measured by the application's own code.
Run prepare.sh and build_dataset.py first, then: python train.py
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler

HERE = Path(__file__).parent
MODEL_FILE = HERE.parent / "backend/analysis/risk-model.json"
SIZE = "lines_of_code"
METRICS = [
    SIZE, "functions", "classes", "imports", "calls", "total_complexity", "max_complexity",
    "max_nesting", "longest_function", "max_parameters", "except_blocks", "none_checks",
]
# Metrics that grow with size say little on their own, so this set also tries them per line.
PER_LINE = ["functions", "imports", "calls", "total_complexity", "except_blocks", "none_checks"]
ADJUSTED = [SIZE, "max_complexity", "max_nesting", *[f"{m}_per_line" for m in PER_LINE]]


def load() -> pd.DataFrame:
    data = pd.read_csv(HERE / "data/files.csv")
    for metric in PER_LINE:
        data[f"{metric}_per_line"] = data[metric] / data[SIZE]
    return data


def logistic_model():
    # log1p because sizes are very skewed: most files are small and a few are huge.
    return make_pipeline(FunctionTransformer(np.log1p), StandardScaler(),
                         LogisticRegression(class_weight="balanced", max_iter=5000))


def forest_model():
    return RandomForestClassifier(300, min_samples_leaf=10, class_weight="balanced", n_jobs=-1, random_state=0)


CANDIDATES = {
    "size only": ([SIZE], logistic_model),
    "logistic, 12 metrics": (METRICS, logistic_model),
    "logistic, size-adjusted": (ADJUSTED, logistic_model),
    "forest, 12 metrics": (METRICS, forest_model),
}


def share_of_bugs_found(bugs: np.ndarray, scores: np.ndarray, reviewed: float = 0.2) -> float:
    """If you review only the 20% of files ranked highest, what share of all bugs is in them?"""
    top = np.argsort(-scores, kind="stable")[: int(len(scores) * reviewed)]
    return bugs[top].sum() / bugs.sum()


def evaluate(title: str, splits: list[tuple[str, pd.DataFrame, pd.DataFrame]]) -> pd.DataFrame:
    auc, top20 = {}, {}
    for name, train, test in splits:
        for model_name, (features, make_model) in CANDIDATES.items():
            model = make_model().fit(train[features].astype(float), train["bugs"] > 0)
            scores = model.predict_proba(test[features].astype(float))[:, 1]
            auc.setdefault(model_name, {})[name] = roc_auc_score(test["bugs"] > 0, scores)
            top20.setdefault(model_name, {})[name] = share_of_bugs_found(test["bugs"].to_numpy(), scores)
    auc, top20 = pd.DataFrame(auc), pd.DataFrame(top20)
    print(f"\n{title}: AUC (0.5 is guessing, 1.0 is perfect)\n{auc.round(3)}")
    summary = pd.DataFrame({"mean AUC": auc.mean(), "bugs found in top 20% of files": top20.mean()})
    print(summary.round(3))
    return summary


def main() -> None:
    pd.set_option("display.width", 160, "display.max_columns", 10)
    data = load()
    print(f"\n{len(data):,} files from {data['project'].nunique()} projects")

    # What CodeGuard faces in use: a project the model has never seen.
    # A project without any bug fix cannot be a test, because there is nothing to rank. It stays in the training data.
    testable = sorted(data.loc[data["bugs"] > 0, "project"].unique())
    unseen = evaluate("Unseen project", [
        (project, data[data["project"] != project], data[data["project"] == project]) for project in testable
    ])
    # A different question: the same projects two years later.
    earlier = data["snapshot"] == data["snapshot"].min()
    evaluate("Two years later", [("all projects", data[earlier], data[~earlier])])

    ship_size_model(data, unseen.loc["size only"])


def ship_size_model(data: pd.DataFrame, result: pd.Series) -> None:
    """Writes the chosen model. analysis/risk_model.py repeats the arithmetic: 1 / (1 + exp(-(intercept + weight * z)))."""
    X = data[[SIZE]].astype(float)
    model = logistic_model().fit(X, data["bugs"] > 0)
    _, scaler, regression = (step for _, step in model.steps)
    scores = model.predict_proba(X)[:, 1]
    MODEL_FILE.parent.mkdir(parents=True, exist_ok=True)
    MODEL_FILE.write_text(json.dumps({
        "trainedOnFiles": len(data),
        "trainedOnProjects": int(data["project"].nunique()),
        "aucOnUnseenProjects": round(result["mean AUC"], 2),
        "logMean": float(scaler.mean_[0]),
        "logScale": float(scaler.scale_[0]),
        "weight": float(regression.coef_[0][0]),
        "intercept": float(regression.intercept_[0]),
        # Training scores at each percentile, used to say "higher than N% of the training files".
        "percentiles": [round(p, 5) for p in np.percentile(scores, range(101)).tolist()],
    }, indent=2) + "\n")
    for lines in (20, 150, 800):
        print(f"check for test_risk_model: {lines} lines ->",
              round(model.predict_proba(pd.DataFrame({SIZE: [float(lines)]}))[0, 1], 4))


if __name__ == "__main__":
    main()
