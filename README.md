# CodeGuard AI for Python

**Intelligent Code Review and Bug Prediction System.** Upload Python code, see each problem on its line with
a fix, and follow what changes from one review to the next. Code is parsed, never run.

![Findings shown on the code](docs/screenshots/file.png)

## Features

- **20 checks** for security, bugs and maintainability, each with a reason and a fix.
- **Review history.** Each review lists new and fixed findings. Moving code to another line does not make a finding "new".
- **Pass or fail.** Open critical or high findings block a review until they are fixed or dismissed.
- **Decisions that last.** Dismiss a finding with a reason and note, and it stays dismissed in later reviews.
- **Reading order.** Files are sorted by the seriousness of their findings, then by a trained bug-risk score.

## Stack

Python 3.13, Django 5.2, Django REST Framework · PostgreSQL 16 · React, TypeScript, Tailwind CSS · scikit-learn (training only) · Docker

The code analysis uses only `ast` and `tokenize` from Python's standard library.

## How it works

### The path of a review

```mermaid
flowchart TD
  A[Upload .py or .zip files,<br>or paste code] --> B[Check size and unpack in memory]
  B --> C{Valid Python?}
  C -->|No| X[Listed as not checked]
  C -->|Yes| D[Syntax tree]
  D --> E[20 rules look for problems]
  D --> F[Size gives a risk rank<br>from the trained model]
  E --> G[Each finding gets a fingerprint]
  G --> H{Compare with the last review}
  H --> I[New, still open, fixed or dismissed]
  I --> J[Files in reading order]
  F --> J
  J --> K{Critical or high<br>findings open?}
  K -->|Yes| L[Needs changes]
  K -->|No| M[Passed]
```

1. **Read.** `ast.parse` turns each file into a syntax tree: functions, calls and values instead of plain text. Your code is never run.
2. **Check.** Each rule looks for one pattern in the tree, such as SQL text joined with a variable. Imports are followed, so
   `from os import system` is recognised as `os.system`.
3. **Remember.** A fingerprint is made from the rule, the file and the text of the line, but not the line number. So a finding that only
   moved is not "new", and a dismissed one stays dismissed.
4. **Order.** Files with the most serious findings come first. The risk rank decides between equals.

### Parts of the system

```mermaid
flowchart LR
  U[Browser: React] -->|/api, session cookie<br>and CSRF token| N[nginx]
  N --> A[accounts<br>sign-in and login limit]
  N --> R[reviews<br>projects, uploads, history]
  R --> Y[analysis<br>rules, metrics, risk model]
  A --> D[(PostgreSQL)]
  R --> D
  T[ml/train.py<br>run offline] -.->|weights as JSON| Y
```

`accounts` and `reviews` are Django apps. `analysis` is plain Python without Django, so the training script measures files with exactly the same code.

## Run with Docker

```bash
cp .env.example .env
```

Set `POSTGRES_PASSWORD` and `SECRET_KEY` in `.env`, then:

```bash
docker compose up --build -d
```

Open http://localhost:8084, create an account and a project, choose **Paste code** and then **Use an example**.

## Run without Docker

Needs Python 3.13, Node 22 and PostgreSQL 16 with a database and user named `codeguard`.
Copy `backend/.env.example` to `backend/.env`, fill it in, then in `backend`:

```bash
python3.13 -m venv .venv && source .venv/bin/activate && pip install -r requirements-dev.txt
```

```bash
set -a; source .env; set +a; python manage.py migrate && python manage.py runserver
```

In a second terminal, in `frontend`:

```bash
npm install && npm run dev
```

## Tests

| What | Command | Folder |
|---|---|---|
| Rules, metrics, model and API (123 tests) | `pytest` | `backend` |
| Components and highlighter (6 tests) | `npm test` | `frontend` |
| Browser journeys (4 tests) | `BASE_URL=http://localhost:8084 npx playwright test` | `frontend` |

`pytest` creates its own test database, so the database user must be allowed to create one.

## What the "AI" is, exactly

The risk score is a logistic regression trained on 2,319 Python files from 12 open-source projects, such as Flask, Scrapy and pytest.
I built the labels myself from the projects' Git history: was the file changed by a bug fix in the following year?

It uses **one input: lines of code**. I also tested 12 metrics, size-adjusted metrics and a random forest. On projects they had never
seen, none beat size alone (AUC 0.774 against 0.744 to 0.769), so the simplest model was shipped. It ranks files; it does not give the
chance of a bug. Findings come from written rules, not from a model. Details: [docs/ML.md](docs/ML.md).

## Security

- Argon2 password hashes, a server-side session in an `HttpOnly` cookie, and CSRF tokens on every change.
- Login is blocked for 15 minutes after 5 failures. Failures are kept in the database, so the limit holds for every server process.
- Every query starts from the signed-in user; other people's projects, reviews, files and findings are "not found".
- Uploads are limited in size, file count and unpacked size, which stops zip bombs. Nothing is executed.
- A finding about a secret never repeats the secret. The uploaded source is stored, so the secret is still in the database.

## Known limits

- Python 3 only. Each file is read alone, so data that passes between functions or files is not followed.
- Rules can miss problems and can be wrong. A clean review does not prove that code is safe.
- A review runs while the browser waits. All 259 files of SQLAlchemy took about 9 seconds.
- No email verification or password reset.

## Deployment

See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md). This project has not been deployed publicly.

More: [design](docs/DESIGN.md) · [model](docs/ML.md)
