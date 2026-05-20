interface Props {
  onHome: () => void;
}

export function Header({ onHome }: Props) {
  return (
    <header className="border-b border-rule/70 bg-canvas/80 backdrop-blur-sm sticky top-0 z-10">
      <div className="mx-auto max-w-4xl px-5 sm:px-8 py-4 flex items-center gap-3">
        <button
          type="button"
          onClick={onHome}
          aria-label="Go to home"
          className="flex items-center gap-3 min-w-0 flex-1 text-left rounded-lg -m-1 p-1 hover:bg-canvas-subtle/60 transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-coral-400"
        >
          <Logo />
          <div className="flex-1 min-w-0">
            <div className="text-[15px] font-semibold tracking-tight text-ink truncate">
              Metadata Mutation Checker
            </div>
            <div className="text-xs text-ink-muted hidden sm:block">
              PDF metadata signal analyzer
            </div>
          </div>
        </button>
      </div>
    </header>
  );
}

function Logo() {
  return (
    <div className="h-9 w-9 rounded-lg bg-coral-50 ring-1 ring-coral-200 flex items-center justify-center shrink-0">
      <svg viewBox="0 0 24 24" className="h-5 w-5 text-coral-500" fill="none" stroke="currentColor" strokeWidth="2" strokeLinejoin="round" strokeLinecap="round" aria-hidden="true">
        <path d="M5 6h12a3 3 0 0 1 3 3v3a3 3 0 0 1-3 3H8l-3 3V6z" />
        <circle cx="10" cy="10.5" r="0.9" fill="currentColor" stroke="none" />
        <circle cx="13" cy="10.5" r="0.9" fill="currentColor" stroke="none" />
        <circle cx="16" cy="10.5" r="0.9" fill="currentColor" stroke="none" />
      </svg>
    </div>
  );
}
