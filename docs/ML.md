# The risk model

**Question:** which files in a project should a reviewer read first?

## Data

I found no ready list of bugs for current Python projects, so I built one from the Git history of 12 projects: Flask, Werkzeug, Jinja, Requests,
Scrapy, Celery, pytest, Sphinx, aiohttp, Tornado, SQLAlchemy and mitmproxy.

1. Take each project as it was on 1 July 2022 and on 1 July 2024.
2. Measure every product file with this application's own code. Tests, examples and documentation are left out.
3. Mark a file "had a bug" if a bug-fix commit changed it during the following year. A commit counts if its first line has a word such as
   "fix", "bug" or "crash", does not mention things such as typos, docs or tests, and changes at most 10 product files.

Result: 2,319 files. I read 40 random fix commits; most described real defects, and a few were about builds or compatibility.

## Results

**Test 1, unseen project.** Train on 11 projects, test on the twelfth, repeat, take the mean. Requests had no bug fix in either year, so
it cannot be a test, and there are 11 rounds.
**Test 2, two years later.** Train on the 2022 versions, test on the 2024 versions of the same projects.

| Model | AUC, unseen project | AUC, two years later | Bugs in the top 20% of files, unseen project |
|---|---|---|---|
| **Size only (logistic regression)** | **0.774** | 0.759 | 53% |
| 12 metrics (logistic regression) | 0.769 | 0.762 | 57% |
| Metrics adjusted for size | 0.768 | 0.755 | 55% |
| Random forest | 0.744 | 0.763 | 49% |

AUC 0.5 is guessing and 1.0 is perfect.

**Decision.** The first test is the one that matters, because users upload projects the model has never seen. There, size alone is best.
Elsewhere the others win by small amounts: 0.004 in AUC, or 4 points in the last column. That is too little for eleven more inputs, so the one-input model was shipped.

## Limits

- It says little more than "large files get more bug fixes". It cannot see what the code does.
- Labels come from commit messages, so some are wrong. A file without a fix may still have a bug.
- Large files are also changed more often for any reason, which makes part of the effect.
- Training used balanced classes, so the raw score is not a probability. The app shows only a percentile.

## Repeat it

Needs git, Python 3.13 and about 1 GB of disk. Run in the `ml` folder:

```bash
./prepare.sh
```

```bash
pip install -r requirements.txt && python build_dataset.py && python train.py
```

Projects can rewrite or add history, so the numbers may differ slightly.
