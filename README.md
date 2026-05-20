# Metadata Mutation Checker

Rule-based PDF metadata analyzer. Upload a document, get a report flagging
patterns that may indicate post-creation modification. Findings are framed as
**signals, not verdicts**.

- **No LLM, no API keys, no external services.** Pure deterministic logic.
- **PDF only.** Other formats rejected at the API.
- **Conservative scoring.** Weak signals cannot stack into High risk by design.

## Live

- API → http://localhost:8000 ([Swagger docs](http://localhost:8000/docs))
- UI → http://localhost:5173

## Features

- **Analyze one PDF** — extract metadata, run 14 rules, score & explain.
- **Compare two PDFs** — metadata diff + findings diff + score delta.
- **Download report** — JSON or styled PDF.
- **Two explanation modes** — technical (engineer/auditor) and plain language (non-technical reviewer).

## Docs

| Document | Purpose |
|---|---|
| [docs/SETUP.md](docs/SETUP.md) | Local setup, env vars, deploy notes |
| [docs/STRUCTURE.md](docs/STRUCTURE.md) | File and folder layout |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Feature/dataflow node diagrams |

## Stack

- **Backend** — Python 3.12, FastAPI, pypdf, pikepdf, reportlab, Pydantic v2
- **Frontend** — React 18, Vite, TypeScript, Tailwind
- **Tests** — pytest (119 tests, ~9s)

## Repo

https://github.com/skalkii/metadata-mutation-checker
