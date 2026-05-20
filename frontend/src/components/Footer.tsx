export function Footer() {
  const year = new Date().getFullYear();
  return (
    <footer className="mt-16 border-t border-rule/70 bg-canvas-subtle/60">
      <div className="mx-auto max-w-4xl px-5 sm:px-8 py-8 text-sm text-ink-muted">
        <div className="grid sm:grid-cols-3 gap-6">
          <div className="sm:col-span-2 space-y-2">
            <p className="font-medium text-ink-soft">
              Signals, not verdicts.
            </p>
            <p className="text-pretty leading-relaxed">
              This tool surfaces metadata patterns that may warrant review.
              Findings do not prove a document has been altered. Always
              corroborate against other evidence before acting on a result.
            </p>
          </div>
          <div className="space-y-2 sm:text-right">
            <div className="text-xs uppercase tracking-wider text-ink-faint">
              About
            </div>
            <ul className="space-y-1">
              <li>Rule-based analysis</li>
              <li>Deterministic scoring</li>
              <li>No model dependencies</li>
            </ul>
          </div>
        </div>
        <div className="mt-8 pt-4 border-t border-rule/60 flex flex-wrap items-center justify-between gap-2 text-xs text-ink-faint">
          <span>© {year} Metadata Mutation Checker</span>
          <span>Built with FastAPI + React</span>
        </div>
      </div>
    </footer>
  );
}
