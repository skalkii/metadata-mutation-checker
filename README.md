# Document Metadata Mutation Checker

A tool that analyzes uploaded **PDF** documents and reports possible metadata
mutation indicators. Findings are framed as signals for review — never as
proof of tampering.

The system is deterministic and rule-based. There are no LLM or external API
dependencies, and no API keys are required.

---

## Quick start

### Backend

```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

OpenAPI docs are served at `/docs`. Python 3.11 or 3.12 is recommended — the
pinned `pikepdf`/`pydantic` versions ship pre-built wheels for those
interpreters.

### Frontend

```bash
cd frontend
cp .env.example .env.local   # set VITE_API_BASE to your backend URL
npm install
npm run dev
```

### Run the test suite

```bash
cd backend
source .venv/bin/activate
pytest
```

Expected output: **100+ tests, all green** (typical run ~9s).

---

## Deployment

The frontend is a static Vite build; the backend is a standard ASGI app. They
are decoupled and can be deployed independently.

### Frontend (Vercel)

The repo is Vercel-ready: `frontend/vercel.json` sets the framework, build
command, and SPA fallback. To deploy:

1. Import the repo into Vercel.
2. Set **Root Directory** to `frontend`.
3. Add the environment variable `VITE_API_BASE` (your backend URL, no trailing slash).
4. Deploy.

### Backend

The backend is a single FastAPI app suitable for any container or PaaS
platform (Render, Fly.io, Railway, Cloud Run, Heroku-style buildpacks). Two
things to configure in production:

- `ALLOWED_ORIGINS` — comma-separated list of frontend origins permitted by
  CORS, e.g. `https://your-app.vercel.app`.
- `ALLOWED_ORIGIN_REGEX` *(optional)* — pattern for Vercel preview URLs,
  e.g. `^https://your-app-.*\.vercel\.app$`.

Run command:

```bash
uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

## Tech stack

- **Backend:** Python 3.12, FastAPI, `pypdf`, `pikepdf`, Pydantic v2
- **Frontend:** React 18, Vite, TypeScript, Tailwind CSS
- **Tests:** pytest + pytest-asyncio + httpx (`ASGITransport` — no live server needed)
- **No GenAI / LLM dependencies**, no API keys, no external services.

---

## Scope

- **PDF files only.** The brief explicitly warned against the "museum of file
  formats"; focusing on PDF lets the analysis go meaningfully deep instead of
  spreading thin.
- Other file types are rejected at the HTTP boundary with a clear `415` and a
  user-visible error message in the UI.

---

## Metadata fields extracted

For every uploaded PDF, the backend extracts and returns:

**Basic file information**
`file_name`, `file_size_bytes`, `file_type`, `pdf_version`, `page_count`,
`encrypted`

**Dates** (parsed ISO 8601 + the original `D:` string for transparency)
`created_date`, `created_date_raw`, `modified_date`, `modified_date_raw`

**Authoring / tools**
`author`, `creator`, `producer`, `title`, `subject`, `keywords`

**Structural**
`has_xmp`, `has_incremental_updates`, `xmp_metadata`

Missing fields are reported as `null` rather than omitted, so the JSON shape
is stable and the UI can render an em-dash placeholder.

---

## Rules implemented

Each rule produces a `Finding` with a stable `rule_id` (so the JSON report is
fully traceable back to the source rule). Categories:

### Date (`app/rules/date_rules.py`)
- `DATE_MODIFIED_NO_CREATED` — modification date present, creation date absent (Medium)
- `DATE_MODIFIED_BEFORE_CREATED` — modification timestamp earlier than creation (High)
- `DATE_MODIFIED_MUCH_LATER` — modification more than a year after creation (Low)
- `DATE_FORMAT_INVALID` — date field present but unparseable (Medium)
- `DATE_BOTH_MISSING` — neither creation nor modification date recorded (Low)

### Tools (`app/rules/tool_rules.py`)
- `TOOL_CREATOR_PRODUCER_MISMATCH` — different tool families recorded as Creator vs Producer (Low)
- `TOOL_EDITOR_IN_PRODUCER` — Producer matches a known editing/conversion tool (Low)
- `TOOL_EDITOR_IN_CREATOR` — Creator matches a known editing/conversion tool (Low)

### Structural (`app/rules/structural_rules.py`)
- `STRUCT_INCREMENTAL_UPDATES` — multiple `%%EOF` markers, indicating revisions (Medium)
- `STRUCT_XMP_INFO_AUTHOR_MISMATCH` — XMP author differs from Info-dictionary author (Low)
- `STRUCT_ENCRYPTED` — file is encrypted (Low, informational)

### Missing metadata (`app/rules/missing_rules.py`)
- `MISSING_AUTHOR` — Author field empty (Low)
- `MISSING_CREATOR_AND_PRODUCER` — neither Creator nor Producer set (Medium)
- `MISSING_ALL_METADATA` — Info dictionary effectively empty (Medium)

---

## Scoring logic

Each finding contributes `severity_weight × confidence` to a raw total:

| Severity | Weight |
|----------|--------|
| Low | 6 |
| Medium | 18 |
| High | 35 |

Contributions are then **sorted high-to-low and decayed** with the schedule
`(1.0, 0.7, 0.5, 0.35, 0.2)`, tail factor `0.15`. This prevents stacking weak
signals into a high score.

A small **compound bonus** is added when correlated stronger signals
co-occur: `+8` for 2+ non-Low findings, an additional `+7` at 3+. Final score
is clamped to `[0, 100]`.

| Score | Risk level |
|-------|-----------|
| 0 – 30 | Low |
| 31 – 65 | Medium |
| 66 – 100 | High |

**Conservative-by-design properties (enforced by `tests/test_scoring.py`):**

- A single `MISSING_AUTHOR` (Low, 0.3 confidence) → score ≤ 30, **Low** risk.
- Any number of Low-only findings, even at maximum confidence, **cannot** reach
  Medium. (`test_any_count_of_lows_only_cannot_reach_medium`)
- A single `DATE_MODIFIED_BEFORE_CREATED` (High, 0.85) lands near 30 — at the
  top of Low / bottom of Medium. Flagged but not alarming on its own.
- Two realistic-confidence Mediums plus a Low → Medium (compound bonus kicks in).
- High risk requires either multiple Medium-or-higher signals or one strong
  signal corroborated by others.

---

## Limitations

- **Metadata is a weak forensic signal.** Many "suspicious" patterns occur in
  entirely normal workflows: PDFs round-tripped through Preview, scanners
  that strip authorship, conversion tools that overwrite Creator/Producer.
  This tool surfaces signals; it does not adjudicate.
- **Encrypted PDFs** are analyzed at the surface level only (encrypted flag +
  whatever metadata is visible outside encrypted streams).
- **No content inspection.** The analyzer does not look at text, images,
  fonts, or signatures — only metadata.
- **XMP depth is limited.** Common namespaces (`dc:`, `xmp:`) are read;
  deeply-nested custom namespaces may be partially captured.
- **Date parsing** handles the standard `D:YYYYMMDDHHmmSS` form and common
  variants; unusual formats are surfaced as a `DATE_FORMAT_INVALID` finding
  rather than silently dropped.

---

## Bonus features implemented

- **Two-file compare** — `POST /compare` accepts `file_a` + `file_b` and
  returns metadata field-diff, findings-diff (only-in-A / only-in-B / common),
  and score delta. UI mode toggle switches between single-file analysis
  and side-by-side comparison.
- **Downloadable JSON report** — single-click on the result view.
- **Downloadable PDF report** — `POST /analyze.pdf` renders a styled PDF via
  `reportlab` with the same risk badge, metadata table, and findings layout
  as the UI. Honors `?mode=simple|technical`.
- **Technical vs plain-language explanation modes** — every finding carries
  both `explanation` (engineer/auditor language) and `simple_explanation`
  (non-technical reviewer language). UI toggle switches in place; PDF
  export honors the toggle.
- **XMP vs document-info mismatch detection** — `STRUCT_XMP_INFO_AUTHOR_MISMATCH`
  reads pikepdf's URI-expanded XMP keys and compares against the Info-dict author.
- **PDF incremental-update detection** — `STRUCT_INCREMENTAL_UPDATES` via
  `%%EOF` marker counting.
- **Raw vs interpreted metadata surfaced separately** — the report exposes
  both parsed ISO dates (`created_date`) and the original `D:` strings
  (`created_date_raw`), plus the raw `xmp_metadata` blob alongside derived
  findings.

## What I would improve with more time

- **File comparison:** upload two related documents (e.g. signed vs unsigned)
  and diff metadata + structure side-by-side.
- **Deeper PDF inspection:** object-level analysis of incremental updates
  rather than just `%%EOF` counting — show *what* changed, not just *that*
  something changed.
- **A non-technical-reviewer mode** that translates each finding into plain
  language for loan officers, alongside the technical mode for engineers.
- **Signature / certificate validation** for signed PDFs.
- **Larger test corpus** including real-world PDFs from each editor in
  `SUSPICIOUS_EDITORS` so we can tune confidences against reality.
- **Persistent report storage** with a shareable link, so reviewers can
  return to a finding without re-uploading.

---

## Project structure

```
metadatareport/
├── README.md
├── .gitignore
├── backend/
│   ├── requirements.txt
│   ├── pytest.ini
│   ├── app/
│   │   ├── main.py              # FastAPI app — HTTP boundary only
│   │   ├── models.py            # Pydantic contract
│   │   ├── extractor.py         # PDF bytes → ExtractedMetadata
│   │   ├── scoring.py           # findings → (score, level)
│   │   ├── reporting.py         # (level, findings) → summary text
│   │   └── rules/
│   │       ├── engine.py        # registry + defensive executor
│   │       ├── date_rules.py
│   │       ├── tool_rules.py
│   │       ├── structural_rules.py
│   │       └── missing_rules.py
│   └── tests/                   # ~100 tests, in-memory PDFs via pikepdf
└── frontend/
    ├── package.json
    ├── vite.config.ts
    ├── tailwind.config.js
    └── src/
        ├── App.tsx              # state machine: idle / loading / result / error
        ├── api.ts               # only place that knows the backend URL
        ├── types.ts             # mirror of backend/app/models.py
        └── components/
            ├── UploadZone.tsx
            ├── Report.tsx
            ├── RiskBadge.tsx
            ├── MetadataTable.tsx
            ├── FindingsList.tsx
            └── DownloadButton.tsx
```

---

## Design notes

- **Separation of concerns.** Each layer is responsible for one transform:
  bytes → metadata → findings → score → text. No layer knows about more than
  its own input and output, which makes the system easy to test and easy to
  extend.
- **Open/Closed for rules.** Adding a rule means writing a function and
  appending it to a `RULES` list in the same module. The engine iterates
  callables; it never imports specific rules.
- **Defensive engine.** A buggy or exception-raising rule is logged and
  skipped — the report still goes out. Producing a partial report is more
  useful than no report.
- **Reserved tone.** Every finding explanation has been read aloud against
  the brief's "no drama machine" criterion. The test suite asserts that no
  rule explanation or report summary contains accusatory words like *fraud*,
  *forgery*, *tampered*, or *evidence of*.
