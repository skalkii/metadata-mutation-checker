import type { ExtractedMetadata } from "../types";

type Row = { label: string; value: string };

function formatValue(value: unknown): string {
  if (value === null || value === undefined) return "—";
  if (typeof value === "boolean") return value ? "Yes" : "No";
  if (typeof value === "object") {
    try {
      return JSON.stringify(value);
    } catch {
      return "—";
    }
  }
  const str = String(value).trim();
  return str === "" ? "—" : str;
}

function formatBytes(n: number): string {
  if (n < 1024) return `${n} B`;
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KB`;
  return `${(n / 1024 / 1024).toFixed(2)} MB`;
}

function buildRows(meta: ExtractedMetadata): Row[] {
  return [
    { label: "File name", value: meta.file_name },
    { label: "File size", value: formatBytes(meta.file_size_bytes) },
    { label: "File type", value: meta.file_type },
    { label: "PDF version", value: formatValue(meta.pdf_version) },
    { label: "Pages", value: formatValue(meta.page_count) },
    { label: "Encrypted", value: formatValue(meta.encrypted) },
    { label: "Created", value: formatValue(meta.created_date) },
    { label: "Created (raw)", value: formatValue(meta.created_date_raw) },
    { label: "Modified", value: formatValue(meta.modified_date) },
    { label: "Modified (raw)", value: formatValue(meta.modified_date_raw) },
    { label: "Author", value: formatValue(meta.author) },
    { label: "Creator", value: formatValue(meta.creator) },
    { label: "Producer", value: formatValue(meta.producer) },
    { label: "Title", value: formatValue(meta.title) },
    { label: "Subject", value: formatValue(meta.subject) },
    { label: "Keywords", value: formatValue(meta.keywords) },
    { label: "Has XMP metadata", value: formatValue(meta.has_xmp) },
    {
      label: "Incremental updates",
      value: formatValue(meta.has_incremental_updates),
    },
  ];
}

export function MetadataTable({ metadata }: { metadata: ExtractedMetadata }) {
  const rows = buildRows(metadata);
  return (
    <div className="overflow-hidden rounded-xl ring-1 ring-rule bg-canvas-card">
      <dl className="divide-y divide-rule/70 text-sm">
        {rows.map((row) => (
          <div
            key={row.label}
            className="grid grid-cols-1 sm:grid-cols-3 gap-1 sm:gap-4 px-4 py-2.5"
          >
            <dt className="text-ink-muted text-xs sm:text-sm uppercase sm:normal-case tracking-wide sm:tracking-normal">
              {row.label}
            </dt>
            <dd className="sm:col-span-2 font-mono text-ink-soft break-all">
              {row.value}
            </dd>
          </div>
        ))}
      </dl>
    </div>
  );
}
