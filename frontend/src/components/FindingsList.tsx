import type { ExplanationMode, Finding, Severity } from "../types";

const SEVERITY_ORDER: Record<Severity, number> = { High: 0, Medium: 1, Low: 2 };

const SEVERITY_STYLE: Record<Severity, string> = {
  High: "bg-terracotta-50 text-terracotta-800 ring-terracotta-100",
  Medium: "bg-ochre-50 text-ochre-800 ring-ochre-100",
  Low: "bg-sage-50 text-sage-800 ring-sage-100",
};

const SEVERITY_BORDER: Record<Severity, string> = {
  High: "border-l-terracotta-800/70",
  Medium: "border-l-ochre-800/60",
  Low: "border-l-sage-800/50",
};

function sortFindings(findings: Finding[]): Finding[] {
  return [...findings].sort((a, b) => {
    const sev = SEVERITY_ORDER[a.severity] - SEVERITY_ORDER[b.severity];
    if (sev !== 0) return sev;
    return b.confidence - a.confidence;
  });
}

export function FindingsList({
  findings,
  mode,
}: {
  findings: Finding[];
  mode: ExplanationMode;
}) {
  if (findings.length === 0) {
    return (
      <div className="rounded-xl bg-sage-50 ring-1 ring-sage-100 px-4 py-4 text-sm text-sage-800">
        No notable indicators were detected.
      </div>
    );
  }
  const sorted = sortFindings(findings);
  return (
    <ul className="space-y-3">
      {sorted.map((f) => (
        <li
          key={f.rule_id}
          className={`rounded-xl bg-canvas-card ring-1 ring-rule shadow-soft border-l-4 ${SEVERITY_BORDER[f.severity]} px-4 py-3.5`}
        >
          <div className="flex items-center gap-2 flex-wrap">
            <span
              className={`inline-flex items-center rounded-full px-2 py-0.5 text-xs font-semibold ring-1 ring-inset ${SEVERITY_STYLE[f.severity]}`}
            >
              {f.severity}
            </span>
            <span className="text-sm font-semibold text-ink">{f.title}</span>
            <span className="text-xs text-ink-muted">
              {Math.round(f.confidence * 100)}% confidence
            </span>
            <span className="ml-auto text-[11px] text-ink-faint font-mono">
              {f.rule_id}
            </span>
          </div>
          <p className="mt-2 text-sm text-ink-soft leading-relaxed text-pretty">
            {mode === "simple" ? f.simple_explanation : f.explanation}
          </p>
        </li>
      ))}
    </ul>
  );
}
