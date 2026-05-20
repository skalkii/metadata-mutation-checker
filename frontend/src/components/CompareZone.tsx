import { useRef, useState, type DragEvent, type KeyboardEvent } from "react";

interface Props {
  onSubmit: (a: File, b: File) => void;
  isLoading: boolean;
  error: string | null;
}

function SingleSlot({
  label,
  file,
  onPick,
  onClear,
}: {
  label: string;
  file: File | null;
  onPick: (f: File) => void;
  onClear: () => void;
}) {
  const [dragging, setDragging] = useState(false);
  const ref = useRef<HTMLInputElement>(null);

  function accept(picked: File | undefined | null) {
    if (!picked) return;
    if (!picked.name.toLowerCase().endsWith(".pdf")) return;
    onPick(picked);
  }

  function handleDrop(e: DragEvent<HTMLDivElement>) {
    e.preventDefault();
    setDragging(false);
    accept(e.dataTransfer.files?.[0]);
  }

  return (
    <div
      role="button"
      tabIndex={0}
      aria-label={`Upload ${label}`}
      onDragOver={(e) => {
        e.preventDefault();
        setDragging(true);
      }}
      onDragLeave={() => setDragging(false)}
      onDrop={handleDrop}
      onClick={() => ref.current?.click()}
      onKeyDown={(e: KeyboardEvent<HTMLDivElement>) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          ref.current?.click();
        }
      }}
      className={`cursor-pointer rounded-2xl border-2 border-dashed bg-canvas-card transition-all px-5 py-10 sm:py-12 text-center focus:outline-none focus-visible:ring-2 focus-visible:ring-coral-400 ${
        dragging
          ? "border-coral-400 bg-coral-50/40"
          : "border-rule hover:border-coral-300"
      }`}
    >
      <input
        ref={ref}
        type="file"
        accept="application/pdf,.pdf"
        className="hidden"
        onChange={(e) => accept(e.target.files?.[0] ?? null)}
      />
      <div className="text-xs uppercase tracking-wider text-ink-faint mb-2">
        {label}
      </div>
      {file ? (
        <div className="space-y-2">
          <div className="font-mono text-sm text-ink-soft break-all">
            {file.name}
          </div>
          <div className="text-xs text-ink-muted">
            {(file.size / 1024).toFixed(1)} KB
          </div>
          <button
            type="button"
            aria-label={`Remove ${label}`}
            onClick={(e) => {
              e.stopPropagation();
              if (ref.current) ref.current.value = "";
              onClear();
            }}
            className="text-xs text-ink-faint hover:text-terracotta-800"
          >
            Remove
          </button>
        </div>
      ) : (
        <div>
          <div className="font-serif text-base text-ink">Drop or choose</div>
          <div className="mt-1 text-xs text-ink-muted">PDF only</div>
        </div>
      )}
    </div>
  );
}

export function CompareZone({ onSubmit, isLoading, error }: Props) {
  const [fileA, setFileA] = useState<File | null>(null);
  const [fileB, setFileB] = useState<File | null>(null);
  const ready = !!fileA && !!fileB && !isLoading;

  return (
    <div className="space-y-5">
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <SingleSlot
          label="Document A"
          file={fileA}
          onPick={setFileA}
          onClear={() => setFileA(null)}
        />
        <SingleSlot
          label="Document B"
          file={fileB}
          onPick={setFileB}
          onClear={() => setFileB(null)}
        />
      </div>

      {error && (
        <div className="rounded-xl bg-terracotta-50 ring-1 ring-terracotta-100 px-4 py-3 text-sm text-terracotta-800">
          {error}
        </div>
      )}

      <div className="flex justify-end">
        <button
          type="button"
          onClick={() => fileA && fileB && onSubmit(fileA, fileB)}
          disabled={!ready}
          className="inline-flex items-center justify-center gap-2 rounded-xl bg-coral-500 px-5 py-2.5 text-sm font-semibold text-white shadow-soft hover:bg-coral-600 active:bg-coral-700 disabled:bg-ink-faint disabled:cursor-not-allowed transition-colors"
        >
          {isLoading && (
            <span className="h-4 w-4 animate-spin rounded-full border-2 border-white/70 border-t-transparent" />
          )}
          {isLoading ? "Comparing…" : "Compare documents"}
        </button>
      </div>
    </div>
  );
}
