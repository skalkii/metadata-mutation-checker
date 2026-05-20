import { useState } from "react";

import type { ExplanationMode, MetadataReport } from "../types";

import { DownloadButton } from "./DownloadButton";
import { FindingsList } from "./FindingsList";
import { MetadataTable } from "./MetadataTable";
import { ModeToggle } from "./ModeToggle";
import { PdfDownloadButton } from "./PdfDownloadButton";
import { RiskBadge } from "./RiskBadge";

interface Props {
  report: MetadataReport;
  file: File | null;
  onReset: () => void;
}

function SectionHeading({
  children,
  count,
  right,
}: {
  children: string;
  count?: number;
  right?: React.ReactNode;
}) {
  return (
    <div className="flex items-center gap-2 mb-3">
      <h3 className="font-serif text-base font-semibold text-ink">{children}</h3>
      {count !== undefined && (
        <span className="text-xs text-ink-faint font-mono">({count})</span>
      )}
      {right && <div className="ml-auto">{right}</div>}
    </div>
  );
}

export function Report({ report, file, onReset }: Props) {
  const [mode, setMode] = useState<ExplanationMode>("technical");
  return (
    <article className="space-y-8">
      <header className="space-y-4 border-b border-rule pb-6">
        <RiskBadge
          level={report.metadata_risk_level}
          score={report.metadata_risk_score}
        />
        <div className="space-y-2">
          <h2 className="font-serif text-2xl sm:text-3xl tracking-tight text-ink text-balance">
            {report.document_name}
          </h2>
          <p className="text-base text-ink-soft leading-relaxed text-pretty">
            {report.summary}
          </p>
        </div>
      </header>

      <section>
        <SectionHeading>Extracted metadata</SectionHeading>
        <MetadataTable metadata={report.extracted_metadata} />
      </section>

      <section>
        <SectionHeading
          count={report.findings.length}
          right={<ModeToggle mode={mode} onChange={setMode} />}
        >
          Findings
        </SectionHeading>
        <FindingsList findings={report.findings} mode={mode} />
      </section>

      <section>
        <SectionHeading>Recommended action</SectionHeading>
        <div className="rounded-xl bg-canvas-subtle ring-1 ring-rule px-4 py-4 text-sm text-ink-soft leading-relaxed text-pretty">
          {report.recommended_action}
        </div>
      </section>

      <div className="flex flex-col-reverse sm:flex-row sm:items-center sm:justify-between gap-3 pt-2">
        <button
          type="button"
          onClick={onReset}
          className="inline-flex items-center justify-center gap-2 rounded-xl bg-canvas-card px-4 py-2.5 text-sm font-semibold text-ink-soft ring-1 ring-rule hover:bg-canvas-subtle transition-colors"
        >
          <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <path d="M3 12a9 9 0 1 0 3.5-7.1" />
            <path d="M3 4v6h6" />
          </svg>
          Analyze another file
        </button>
        <div className="flex flex-col-reverse sm:flex-row sm:items-end gap-3">
          {file && <PdfDownloadButton file={file} report={report} mode={mode} />}
          <DownloadButton report={report} />
        </div>
      </div>
    </article>
  );
}
