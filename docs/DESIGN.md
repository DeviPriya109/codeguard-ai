# Design

## One review, step by step

1. `CreateReviewView` receives the files. `uploads.py` checks sizes, unpacks a zip in memory and keeps only `.py` files.
2. `analysis/source.py` turns each file into a syntax tree. A file that cannot be parsed is stored and marked as not checked.
3. `analyze()` runs the security, bug and design checks, and `metrics.py` measures the file.
4. `risk_model.py` turns the size into a percentile of the training files.
5. `Fingerprints` gives each finding an identity: rule + path + text of the line + copy number.
   The line number is left out, so a finding that only moved keeps its identity.
6. `create_review()` compares fingerprints with the previous review, for files present in both. It saves everything in one transaction,
   and locks the project so that two uploads at the same moment are compared one after the other.

## Database

```mermaid
erDiagram
  User ||--o{ Project : owns
  Project ||--o{ Review : has
  Review ||--o{ SourceFile : contains
  SourceFile ||--o{ Finding : has
  Project ||--o{ Dismissal : keeps
```

A dismissal belongs to the project and a fingerprint, not to one finding. That is why it applies to later reviews.
Important rules are also database constraints, for example one name per project owner, and no risk value for a file that was not measured.

## Decisions

| Decision | Why | Cost |
|---|---|---|
| Syntax tree, not regular expressions | It knows a string from a comment, and which import a name comes from | Only valid Python can be checked |
| Rules, not a language model | Same input gives the same result, each finding can be explained, and code stays on the server | Finds only what a rule describes |
| `analysis` without Django | Training and tests use it directly | Results are copied into models |
| Model weights in JSON | scikit-learn is not needed in production; a test checks that both give the same number | Only suits simple models |
| Pass or fail computed on request | Dismissing a finding changes the result at once | One more count per page |
| Review inside the request | No queue or worker to run and explain | Large uploads make the user wait |

## False positives

The rules were run on 1,352 files from the 12 training projects, and a sample of each rule was read by hand. That led to two changes:
`yaml.load()` is reported only when `yaml` really is the imported module (mitmproxy uses a safe one with the same name), and values that contain
"TODO" are not secrets.

Some reports are correct about the code but harmless in context: Jinja runs generated code with `exec`, because that is how templates work.
This is what dismissal is for.

A real problem it found: `extract_zipped_paths` in Requests opens a zip file and never closes it (version of July 2024). The home page shows it.
