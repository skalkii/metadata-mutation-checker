import type { CompareReport, Finding, Severity } from "../types";

import { RiskBadge } from "./RiskBadge";

const SEVERITY_STYLE: Record<Severity, string> = {
  High: "bg-terracotta-50 text-terracotta-800 ring-terracotta-100",
  Medium: "bg-ochre-50 text-ochre-800 ring-ochre-100",
  Low: "bg-sage-50 text-sage-800 ring-sage-100",
};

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

function FindingPill({ f }: { f: Finding }) {
  return (
    <div className="rounded-lg bg-canvas-card ring-1 ring-rule px-3 py-2">
      <div className="flex items-center gap-2 flex-wrap">
        <span
          className={`inline-flex items-center rounded-full px-2 py-0.5 text-[11px] font-semibold ring-1 ring-inset ${SEVERITY_STYLE[f.severity]}`}
        >
          {f.severity}
        </span>
        <span className="text-sm font-medium text-ink truncate">{f.title}</span>
        <span className="ml-auto text-[10px] font-mono text-ink-faint">
          {f.rule_id}
        </span>
      </div>
    </div>
  );
}

function SectionHeading({ children }: { children: React.ReactNode }) {
  return (
    <h3 className="font-serif text-base font-semibold text-ink mb-3">
      {children}
    </h3>
  );
}

interface Props {
  report: CompareReport;
  onReset: () => void;
}

export function CompareReportView({ report, onReset }: Props) {
  const { a, b, metadata_diff, findings_diff, score_delta } = report;
  return (
    <article className="space-y-8">
      <header className="space-y-4 border-b border-rule pb-6">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <DocSummary label="Document A" report={a} />
          <DocSummary label="Document B" report={b} />
        </div>
        <div className="text-sm text-ink-soft">
          Risk score change:{" "}
          <span
            className={`font-mono font-semibold ${
              score_delta > 0
                ? "text-terracotta-800"
                : score_delta < 0
                  ? "text-sage-800"
                  : "text-ink-muted"
            }`}
          >
            {score_delta > 0 ? `+${score_delta}` : score_delta}
          </span>{" "}
          (A → B)
        </div>
      </header>

      <section>
        <SectionHeading>Metadata fields that differ ({metadata_diff.length})</SectionHeading>
        {metadata_diff.length === 0 ? (
          <div className="rounded-xl bg-sage-50 ring-1 ring-sage-100 px-4 py-3 text-sm text-sage-800">
            No metadata fields differ between the two documents.
          </div>
        ) : (
          <div className="overflow-hidden rounded-xl ring-1 ring-rule bg-canvas-card">
            <div className="grid grid-cols-12 gap-3 px-4 py-2 text-[11px] uppercase tracking-wide text-ink-faint border-b border-rule/70">
              <div className="col-span-3">Field</div>
              <div className="col-span-4 sm:col-span-4">A</div>
              <div className="col-span-5 sm:col-span-5">B</div>
            </div>
            {metadata_diff.map((d) => (
              <div
                key={d.field}
                className="grid grid-cols-12 gap-3 px-4 py-2 text-sm border-t border-rule/60 first:border-t-0"
              >
                <div className="col-span-3 text-ink-muted">{d.field}</div>
                <div className="col-span-4 sm:col-span-4 font-mono text-ink-soft break-all">
                  {formatValue(d.a)}
                </div>
                <div className="col-span-5 sm:col-span-5 font-mono text-ink-soft break-all">
                  {formatValue(d.b)}
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      <section>
        <SectionHeading>Findings present only in A ({findings_diff.only_in_a.length})</SectionHeading>
        {findings_diff.only_in_a.length === 0 ? (
          <div className="text-sm text-ink-muted">None.</div>
        ) : (
          <ul className="space-y-2">
            {findings_diff.only_in_a.map((f) => (
              <li key={f.rule_id}>
                <FindingPill f={f} />
              </li>
            ))}
          </ul>
        )}
      </section>

      <section>
        <SectionHeading>Findings present only in B ({findings_diff.only_in_b.length})</SectionHeading>
        {findings_diff.only_in_b.length === 0 ? (
          <div className="text-sm text-ink-muted">None.</div>
        ) : (
          <ul className="space-y-2">
            {findings_diff.only_in_b.map((f) => (
              <li key={f.rule_id}>
                <FindingPill f={f} />
              </li>
            ))}
          </ul>
        )}
      </section>

      <section>
        <SectionHeading>Findings present in both ({findings_diff.common.length})</SectionHeading>
        {findings_diff.common.length === 0 ? (
          <div className="text-sm text-ink-muted">None.</div>
        ) : (
          <ul className="space-y-2">
            {findings_diff.common.map((f) => (
              <li key={f.rule_id}>
                <FindingPill f={f} />
              </li>
            ))}
          </ul>
        )}
      </section>

      <div className="flex justify-end pt-2">
        <button
          type="button"
          onClick={onReset}
          className="inline-flex items-center gap-2 rounded-xl bg-canvas-card px-4 py-2.5 text-sm font-semibold text-ink-soft ring-1 ring-rule hover:bg-canvas-subtle transition-colors"
        >
          Compare other files
        </button>
      </div>
    </article>
  );
}

function DocSummary({ label, report }: { label: string; report: Props["report"]["a"] }) {
  return (
    <div className="rounded-xl bg-canvas-subtle ring-1 ring-rule px-4 py-3 space-y-2">
      <div className="text-[11px] uppercase tracking-wider text-ink-faint">
        {label}
      </div>
      <div className="font-mono text-sm text-ink-soft break-all">
        {report.document_name}
      </div>
      <RiskBadge
        level={report.metadata_risk_level}
        score={report.metadata_risk_score}
      />
    </div>
  );
}
