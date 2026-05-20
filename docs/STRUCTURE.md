# File and folder structure

```
metadatareport/
│
├── README.md                          ← project overview + links
├── .gitignore
│
├── docs/                              ← documentation
│   ├── SETUP.md                       local setup guide
│   ├── STRUCTURE.md                   this file
│   └── ARCHITECTURE.md                feature/dataflow diagrams
│
├── backend/                           ← FastAPI service
│   ├── requirements.txt
│   ├── pytest.ini
│   ├── .env.example                   ALLOWED_ORIGINS / ALLOWED_ORIGIN_REGEX
│   │
│   ├── app/                           production code
│   │   ├── __init__.py
│   │   ├── main.py                    HTTP boundary — FastAPI app, CORS,
│   │   │                                 4 endpoints, filename sanitizer
│   │   ├── models.py                  Pydantic contract — Severity, RiskLevel,
│   │   │                                 Category Literal, Finding, RuleFn,
│   │   │                                 ExtractedMetadata, MetadataReport
│   │   ├── extractor.py               PDF bytes → ExtractedMetadata
│   │   │                                 (pypdf + pikepdf, XMP date fallback,
│   │   │                                 %%EOF incremental-update detection,
│   │   │                                 path-component stripping on filename,
│   │   │                                 narrow exceptions + logger breadcrumbs)
│   │   ├── xmp_utils.py               xmp_local_name + xmp_first_value —
│   │   │                                 shared XMP key/value helpers
│   │   ├── scoring.py                 list[Finding] → (score, RiskLevel)
│   │   │                                 (severity weights + decay schedule +
│   │   │                                 compound bonus, clamped 0–100)
│   │   ├── reporting.py               (RiskLevel, findings) → summary / action text
│   │   ├── pdf_report.py              MetadataReport → bytes (reportlab)
│   │   │                                 _para() HTML-escapes user strings;
│   │   │                                 _markup() reserved for templates
│   │   ├── compare.py                 (report_a, report_b) → CompareReport
│   │   │                                 (FieldDiff, FindingsDiff, score_delta)
│   │   │
│   │   └── rules/                     14 rules across 4 categories
│   │       ├── __init__.py
│   │       ├── engine.py              defensive runner — buggy rule logged, skipped
│   │       ├── date_rules.py          5 rules (NO_CREATED, BEFORE_CREATED,
│   │       │                                       MUCH_LATER, FORMAT_INVALID,
│   │       │                                       BOTH_MISSING)
│   │       ├── tool_rules.py          3 rules + SUSPICIOUS_EDITORS dict
│   │       ├── structural_rules.py    3 rules (INCREMENTAL_UPDATES,
│   │       │                                       XMP_INFO_AUTHOR_MISMATCH,
│   │       │                                       ENCRYPTED)
│   │       └── missing_rules.py       3 rules (AUTHOR, CREATOR_AND_PRODUCER,
│   │                                            ALL_METADATA)
│   │
│   └── tests/                         119 tests, ~9s
│       ├── conftest.py                make_pdf, make_pdf_with_incremental,
│       │                                make_meta, http_client fixtures
│       ├── test_models.py             Pydantic contract round-trip + bounds
│       ├── test_extractor.py          parse_pdf_date, XMP fallback, basename strip
│       ├── test_date_rules.py         per-rule triggers + jargon-free simple text
│       ├── test_tool_rules.py         editor list + whitespace guard + same-vendor
│       ├── test_structural_rules.py   incremental, XMP/Info mismatch, encrypted
│       ├── test_missing_rules.py      author/creator+producer/all-missing
│       ├── test_engine.py             defensive isolation of buggy rules
│       ├── test_scoring.py            boundary asserts — Lows-only cannot reach High
│       ├── test_reporting.py          tone — no fraud/forgery/tampered language
│       ├── test_api.py                /analyze + /health + 415/413/400 errors
│       ├── test_pdf_report.py         /analyze.pdf + filename sanitization + escape
│       └── test_compare.py            /compare + diff partitioning + 415 rejection
│
├── frontend/                          ← React + Vite + Tailwind
│   ├── package.json
│   ├── tsconfig.json
│   ├── vite.config.ts
│   ├── vercel.json                    Vercel deploy config (SPA fallback)
│   ├── tailwind.config.js             Claude-style palette + Source Serif + Inter
│   ├── postcss.config.js
│   ├── .env.example                   VITE_API_BASE template
│   ├── index.html                     favicon, theme-color, meta description
│   │
│   ├── public/
│   │   └── favicon.svg                coral chat-bubble mark
│   │
│   └── src/
│       ├── main.tsx                   ReactDOM root
│       ├── App.tsx                    state machine: idle / loading / result / error
│       │                                 ModeTabs switch Analyze ↔ Compare
│       ├── api.ts                     fetch wrapper — analyzeFile,
│       │                                 downloadPdfReport, compareFiles
│       ├── types.ts                   mirror of backend/app/models.py
│       ├── vite-env.d.ts
│       ├── index.css                  Google Fonts + Tailwind directives
│       │
│       ├── lib/                       shared utilities (no React imports)
│       │   ├── format.ts              formatBytes + formatValue (em-dash, JSON
│       │   │                             fallback, KB/MB rollover)
│       │   ├── severityStyles.ts      SEVERITY_ORDER + SEVERITY_STYLE +
│       │   │                             SEVERITY_BORDER — one source of truth
│       │   └── download.ts            triggerDownload(blob, filename) —
│       │                                 createObjectURL + revoke in try/finally
│       │
│       └── components/
│           ├── Header.tsx             sticky header — click to reset
│           ├── Footer.tsx
│           ├── UploadZone.tsx         single-file drag/drop, keyboard reachable
│           ├── CompareZone.tsx        twin upload slots
│           ├── Report.tsx             result view — hosts ModeToggle + downloads
│           ├── CompareReportView.tsx  diff view — side-by-side risk +
│           │                            field diff + partitioned findings
│           ├── RiskBadge.tsx          sage / ochre / terracotta pill
│           ├── MetadataTable.tsx      key/value rows, em-dash for null
│           ├── FindingsList.tsx       sorted High→Med→Low, severity-tinted border
│           ├── ModeToggle.tsx         technical ↔ plain language
│           ├── DownloadButton.tsx     JSON download (client-side Blob)
│           └── PdfDownloadButton.tsx  PDF download via /analyze.pdf
│
├── samples/                           ← test corpora (PDFs git-ignored)
│   ├── README.md                      auto-generated manifest (19 files)
│   ├── 17_not_a_pdf.txt               non-PDF for 415 rejection test
│   └── real/
│       └── README.md                  9 real-world PDFs (IRS, NIST, CFPB, …)
│
└── scripts/
    ├── generate_corpus.py             synthesize 19 PDFs covering every rule
    └── download_real_corpus.sh        idempotent puller for real-world PDFs
```

## Notes

- **PDFs are git-ignored.** Both corpora regenerate from the scripts above.
- **`.venv/`, `node_modules/`, `dist/`** are excluded — fresh installs cost ~100 MB locally but nothing in the repo.
- **`.env.local`** is ignored; commit only `.env.example` templates.
- **Caches** (`.mypy_cache/`, `.ruff_cache/`, `.pytest_cache/`, `__pycache__/`) are excluded.
