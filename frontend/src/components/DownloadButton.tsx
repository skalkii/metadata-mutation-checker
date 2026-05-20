import { triggerDownload } from "../lib/download";
import type { MetadataReport } from "../types";

export function DownloadButton({ report }: { report: MetadataReport }) {
  function handleDownload() {
    const blob = new Blob([JSON.stringify(report, null, 2)], {
      type: "application/json",
    });
    const base = report.document_name.replace(/\.pdf$/i, "");
    triggerDownload(blob, `${base}.report.json`);
  }

  return (
    <button
      type="button"
      onClick={handleDownload}
      className="inline-flex items-center gap-2 rounded-xl bg-coral-500 px-4 py-2.5 text-sm font-semibold text-white shadow-soft hover:bg-coral-600 active:bg-coral-700 transition-colors"
    >
      <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
        <path d="M12 4v12" />
        <path d="m7 11 5 5 5-5" />
        <path d="M5 20h14" />
      </svg>
      Download JSON report
    </button>
  );
}
