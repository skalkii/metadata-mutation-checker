# Architecture

Three diagrams: **system topology**, **single-file analyze flow**, and **rule-engine + scoring pipeline**. All rendered inline by GitHub.

---

## 1. System topology — features at a glance

```mermaid
flowchart LR
    User[User browser]

    subgraph FE [Frontend · React + Vite + Tailwind]
        direction TB
        App[App.tsx · state machine]
        ModeTabs[ModeTabs<br/>Analyze ↔ Compare]
        UZ[UploadZone]
        CZ[CompareZone]
        RV[Report]
        CRV[CompareReportView]
        MT[ModeToggle<br/>technical ↔ simple]
        JDL[DownloadButton<br/>JSON]
        PDL[PdfDownloadButton]
        API[api.ts<br/>analyzeFile · compareFiles · downloadPdfReport]
        LIB[lib/<br/>format · severityStyles · download]
    end

    subgraph BE [Backend · FastAPI]
        direction TB
        H[/GET /health/]
        A[/POST /analyze<br/>JSON/]
        P[/POST /analyze.pdf<br/>PDF/]
        C[/POST /compare<br/>JSON/]

        EX[extractor.py]
        XU[xmp_utils.py]
        RE[rules/engine.py]
        SC[scoring.py]
        RP[reporting.py]
        PR[pdf_report.py]
        CMP[compare.py]
    end

    User -->|loads UI| App
    App --> ModeTabs
    App --> UZ
    App --> CZ
    UZ --> API
    CZ --> API
    JDL --> RV
    PDL --> API
    MT --> RV
    MT --> PDL
    RV -.uses.-> LIB
    CRV -.uses.-> LIB
    UZ -.uses.-> LIB
    CZ -.uses.-> LIB
    API -->|HTTP| A
    API -->|HTTP| P
    API -->|HTTP| C

    A --> EX
    P --> EX
    C --> EX

    EX -.uses.-> XU
    RE -.uses.-> XU
    EX --> RE
    RE --> SC
    SC --> RP
    RP --> A
    SC --> CMP
    EX --> CMP
    CMP --> C
    RP --> PR
    PR --> P

    A -.JSON.-> RV
    C -.JSON.-> CRV
    P -.PDF blob.-> PDL
```

**Legend**
- Solid arrow — request/control flow.
- Dotted arrow — response body.

---

## 2. Single-file analyze — end-to-end dataflow

```mermaid
flowchart TD
    F([PDF bytes uploaded])
    V{validate<br/>magic bytes · size · MIME}
    F --> V
    V -->|reject| E1([HTTP 415 / 413 / 400])
    V -->|accept| X[extract_pdf_metadata]

    X --> XX[ExtractedMetadata<br/>file info · dates · authors · XMP · %%EOF count]
    XX --> EN[rules engine<br/>run_rules]

    subgraph R [14 rules · 4 categories]
        direction LR
        D[date_rules<br/>5 rules]
        T[tool_rules<br/>3 rules]
        S[structural_rules<br/>3 rules]
        M[missing_rules<br/>3 rules]
    end

    EN --> D
    EN --> T
    EN --> S
    EN --> M
    D --> FL[list&lt;Finding&gt;]
    T --> FL
    S --> FL
    M --> FL

    FL --> SC[scoring<br/>severity × confidence · decay · compound bonus]
    SC --> LV[(0–100 score<br/>Low ≤30 · Medium 31–65 · High ≥66)]

    LV --> RPT[reporting<br/>summary + recommended_action]
    RPT --> OUT[MetadataReport JSON]

    OUT -. POST /analyze.pdf .-> PDF[pdf_report.py<br/>reportlab · HTML-escaped]
    PDF --> PDFOUT([application/pdf])
    OUT --> JSONOUT([application/json])
```

---

## 3. Rule engine + scoring conservatism

```mermaid
flowchart LR
    M([ExtractedMetadata])

    subgraph EN [engine.py · run_rules]
        direction TB
        L[iterate RULES list]
        TRY{try rule meta}
        TRY -->|raises| LOG[log + skip]
        TRY -->|None| NEXT[next rule]
        TRY -->|Finding| ADD[append to list]
    end

    M --> L --> TRY

    ADD --> ALL[list&lt;Finding&gt;]
    LOG --> ALL
    NEXT --> ALL

    subgraph SC [scoring.py · compute_risk_score]
        direction TB
        W[weight = severity_weight × confidence<br/>Low=6 · Medium=18 · High=35]
        SORT[sort descending]
        DEC[decay 1.0 · 0.7 · 0.5 · 0.35 · 0.2 · then 0.15]
        BON[compound bonus<br/>+8 if ≥2 non-Low · +7 if ≥3 non-Low]
        CL[clamp 0–100]
        W --> SORT --> DEC --> BON --> CL
    end

    ALL --> W
    CL --> LV{level<br/>thresholds}
    LV -->|score ≤30| LOW([Low risk])
    LV -->|31–65| MED([Medium risk])
    LV -->|≥66| HIGH([High risk])

    style LOW fill:#EEF3EB,stroke:#3F5C32
    style MED fill:#FAF1DE,stroke:#7A4F0E
    style HIGH fill:#F8E5DD,stroke:#7C2D14
```

**Invariants enforced by tests**
- Any count of Low-only findings (even at 1.0 confidence) cannot reach Medium.
- A single High@0.85 confidence lands at score ~30 — top of Low, not auto-High.
- High requires either a strong signal corroborated by others, or multiple Mediums together.

---

## 4. Two-file compare flow

```mermaid
flowchart TD
    F1([file_a]) --> EX1[extract + run_rules + score]
    F2([file_b]) --> EX2[extract + run_rules + score]
    EX1 --> R1[MetadataReport A]
    EX2 --> R2[MetadataReport B]
    R1 --> DF[diff_reports]
    R2 --> DF

    DF --> FD[FieldDiff list<br/>per-key changed values]
    DF --> FN[FindingsDiff<br/>only_in_a · only_in_b · common by rule_id]
    DF --> SD[score_delta = B − A]

    FD --> CR([CompareReport])
    FN --> CR
    SD --> CR
    R1 --> CR
    R2 --> CR
```

---

## Module ownership

### Backend

| Layer | Module | Knows about |
|---|---|---|
| HTTP | `main.py` | endpoints, CORS, upload validation, filename sanitization |
| Contract | `models.py` | `Severity`, `RiskLevel`, `Category` Literal, `Finding`, `RuleFn`, `ExtractedMetadata`, `MetadataReport` |
| Extract | `extractor.py` | pypdf, pikepdf, PDF date parsing, narrow exception handling |
| Shared | `xmp_utils.py` | XMP key-namespace stripping + value coercion |
| Rules | `rules/*.py` | only `ExtractedMetadata` and `Finding` (+ `xmp_utils` for structural) |
| Engine | `rules/engine.py` | rule callables, defensive try/except, log breadcrumbs |
| Score | `scoring.py` | severities, weights, decay, bonuses |
| Report text | `reporting.py` | level → string templates |
| PDF render | `pdf_report.py` | reportlab, `_para` (escaped) vs `_markup` (template-only) |
| Diff | `compare.py` | two reports → `FieldDiff` / `FindingsDiff` / score delta |

### Frontend

| Layer | Module | Knows about |
|---|---|---|
| Network | `api.ts` | `VITE_API_BASE`, `analyzeFile`, `downloadPdfReport`, `compareFiles`, `AnalyzeError` |
| Contract | `types.ts` | mirror of backend models — `Finding`, `MetadataReport`, `CompareReport`, `ExplanationMode` |
| Shared | `lib/format.ts` | `formatBytes`, `formatValue` |
| Shared | `lib/severityStyles.ts` | severity → Tailwind class maps + sort order |
| Shared | `lib/download.ts` | `triggerDownload(blob, filename)` — object-URL leak-proof |
| Container | `App.tsx` | mode tabs, analyze/compare state machines, home reset |
| Presentation | `components/*.tsx` | props in, JSX out — no business logic |

Each layer depends only on the contract above it. Adding a new rule = appending a callable to a `RULES` list. Adding a new metadata field = one edit in `models.py` + one row in the frontend table. Adding a new severity colour = one edit in `lib/severityStyles.ts`.
