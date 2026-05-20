import { useRef, useState, type DragEvent, type KeyboardEvent } from "react";

import { formatBytes } from "../lib/format";

interface Props {
  onSubmit: (file: File) => void;
  isLoading: boolean;
  error: string | null;
}

export function UploadZone({ onSubmit, isLoading, error }: Props) {
  const [file, setFile] = useState<File | null>(null);
  const [dragging, setDragging] = useState(false);
  const [localError, setLocalError] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  function accept(picked: File | undefined | null) {
    setLocalError(null);
    if (!picked) return;
    if (!picked.name.toLowerCase().endsWith(".pdf")) {
      setLocalError("Only PDF files are supported.");
      return;
    }
    setFile(picked);
  }

  function handleDrop(e: DragEvent<HTMLDivElement>) {
    e.preventDefault();
    setDragging(false);
    accept(e.dataTransfer.files?.[0]);
  }

  function handleAnalyze() {
    if (file && !isLoading) onSubmit(file);
  }

  function handleClear() {
    setFile(null);
    setLocalError(null);
    if (inputRef.current) inputRef.current.value = "";
  }

  const message = localError ?? error;

  return (
    <div className="space-y-5">
      <div
        role="button"
        tabIndex={0}
        aria-label="Upload a PDF document"
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
        onClick={() => inputRef.current?.click()}
        onKeyDown={(e: KeyboardEvent<HTMLDivElement>) => {
          if (e.key === "Enter" || e.key === " ") {
            e.preventDefault();
            inputRef.current?.click();
          }
        }}
        className={`group cursor-pointer rounded-2xl border-2 border-dashed bg-canvas-card transition-all px-6 py-14 sm:py-20 text-center focus:outline-none focus-visible:ring-2 focus-visible:ring-coral-400 ${
          dragging
            ? "border-coral-400 bg-coral-50/40 shadow-card"
            : "border-rule hover:border-coral-300 hover:bg-canvas-subtle/40"
        }`}
      >
        <input
          ref={inputRef}
          type="file"
          accept="application/pdf,.pdf"
          className="hidden"
          onChange={(e) => accept(e.target.files?.[0] ?? null)}
        />
        <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-xl bg-coral-50 ring-1 ring-coral-100 group-hover:ring-coral-200 transition">
          <svg
            viewBox="0 0 24 24"
            className="h-6 w-6 text-coral-500"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.8"
            strokeLinecap="round"
            strokeLinejoin="round"
            aria-hidden="true"
          >
            <path d="M12 16V4" />
            <path d="m7 9 5-5 5 5" />
            <path d="M5 20h14" />
          </svg>
        </div>
        <div className="font-serif text-xl text-ink">
          Drop a PDF here, or click to choose
        </div>
        <div className="mt-2 text-sm text-ink-muted">
          PDF only · up to 20&nbsp;MB · analyzed locally
        </div>
        {file && (
          <div className="mt-6 inline-flex items-center gap-2 rounded-lg bg-canvas-subtle ring-1 ring-rule px-3 py-2 text-sm">
            <svg viewBox="0 0 24 24" className="h-4 w-4 text-coral-500" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
              <path d="M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z" />
              <path d="M14 3v6h6" />
            </svg>
            <span className="font-mono text-ink-soft">{file.name}</span>
            <span className="text-ink-muted">{formatBytes(file.size)}</span>
            <button
              type="button"
              onClick={(e) => {
                e.stopPropagation();
                handleClear();
              }}
              className="ml-1 text-ink-faint hover:text-terracotta-800"
              aria-label="Remove selected file"
            >
              ×
            </button>
          </div>
        )}
      </div>

      {message && (
        <div className="rounded-xl bg-terracotta-50 ring-1 ring-terracotta-100 px-4 py-3 text-sm text-terracotta-800">
          {message}
        </div>
      )}

      <div className="flex flex-col-reverse sm:flex-row sm:justify-end gap-3">
        <button
          type="button"
          onClick={handleAnalyze}
          disabled={!file || isLoading}
          className="inline-flex items-center justify-center gap-2 rounded-xl bg-coral-500 px-5 py-2.5 text-sm font-semibold text-white shadow-soft hover:bg-coral-600 active:bg-coral-700 disabled:bg-ink-faint disabled:cursor-not-allowed transition-colors"
        >
          {isLoading && (
            <span className="h-4 w-4 animate-spin rounded-full border-2 border-white/70 border-t-transparent" aria-hidden="true" />
          )}
          {isLoading ? "Analyzing…" : "Analyze document"}
        </button>
      </div>
    </div>
  );
}
