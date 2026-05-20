import type { ExplanationMode } from "../types";

interface Props {
  mode: ExplanationMode;
  onChange: (mode: ExplanationMode) => void;
}

const OPTIONS: { value: ExplanationMode; label: string; description: string }[] = [
  { value: "technical", label: "Technical", description: "Engineer & auditor language" },
  { value: "simple", label: "Plain language", description: "For non-technical reviewers" },
];

export function ModeToggle({ mode, onChange }: Props) {
  return (
    <div
      role="tablist"
      aria-label="Explanation mode"
      className="inline-flex items-center rounded-lg bg-canvas-subtle ring-1 ring-rule p-0.5 text-xs"
    >
      {OPTIONS.map((opt) => {
        const active = opt.value === mode;
        return (
          <button
            key={opt.value}
            role="tab"
            aria-selected={active}
            type="button"
            onClick={() => onChange(opt.value)}
            title={opt.description}
            className={`px-3 py-1.5 rounded-md font-medium transition-colors ${
              active
                ? "bg-canvas-card text-ink shadow-soft ring-1 ring-rule"
                : "text-ink-muted hover:text-ink-soft"
            }`}
          >
            {opt.label}
          </button>
        );
      })}
    </div>
  );
}
