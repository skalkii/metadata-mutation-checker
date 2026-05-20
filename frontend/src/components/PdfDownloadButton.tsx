import { useState } from "react";

import { AnalyzeError, downloadPdfReport } from "../api";
import type { ExplanationMode, MetadataReport } from "../types";

interface Props {
  file: File;
  report: MetadataReport;
  mode: ExplanationMode;
}

export function PdfDownloadButton({ file, report, mode }: Props) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleClick() {
    setBusy(true);
    setError(null);
    try {
      const blob = await downloadPdfReport(file, mode);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      const base = report.document_name.replace(/\.pdf$/i, "");
      a.download = `${base}.report.pdf`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    } catch (e) {
      setError(
        e instanceof AnalyzeError
          ? e.message
          : "Could not download the PDF report.",
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex flex-col items-stretch sm:items-end gap-1">
      <button
        type="button"
        onClick={handleClick}
        disabled={busy}
        className="inline-flex items-center justify-center gap-2 rounded-xl bg-canvas-card px-4 py-2.5 text-sm font-semibold text-ink-soft ring-1 ring-rule hover:bg-canvas-subtle disabled:opacity-60 transition-colors"
      >
        {busy && (
          <span className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-ink-muted/60 border-t-transparent" />
        )}
        <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
          <path d="M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z" />
          <path d="M14 3v6h6" />
          <path d="M12 12v6" />
          <path d="m9 15 3 3 3-3" />
        </svg>
        {busy ? "Building PDF…" : "Download PDF report"}
      </button>
      {error && <div className="text-xs text-terracotta-800">{error}</div>}
    </div>
  );
}
