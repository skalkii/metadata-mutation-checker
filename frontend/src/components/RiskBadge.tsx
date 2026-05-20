import type { RiskLevel } from "../types";

const STYLES: Record<RiskLevel, string> = {
  Low: "bg-sage-50 text-sage-800 ring-sage-100",
  Medium: "bg-ochre-50 text-ochre-800 ring-ochre-100",
  High: "bg-terracotta-50 text-terracotta-800 ring-terracotta-100",
};

const DOT: Record<RiskLevel, string> = {
  Low: "bg-sage-800",
  Medium: "bg-ochre-800",
  High: "bg-terracotta-800",
};

export function RiskBadge({
  level,
  score,
}: {
  level: RiskLevel;
  score: number;
}) {
  return (
    <div className="flex flex-wrap items-center gap-3">
      <span
        className={`inline-flex items-center gap-2 rounded-full px-3 py-1 text-sm font-medium ring-1 ring-inset ${STYLES[level]}`}
      >
        <span className={`h-1.5 w-1.5 rounded-full ${DOT[level]}`} />
        {level} risk
      </span>
      <div className="flex items-baseline gap-1.5 text-sm text-ink-muted">
        <span className="font-mono text-base text-ink-soft">{score}</span>
        <span className="text-ink-faint">/ 100</span>
      </div>
    </div>
  );
}
