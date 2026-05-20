import { useState } from "react";

import { analyzeFile, AnalyzeError, compareFiles } from "./api";
import { CompareReportView } from "./components/CompareReportView";
import { CompareZone } from "./components/CompareZone";
import { Footer } from "./components/Footer";
import { Header } from "./components/Header";
import { Report } from "./components/Report";
import { UploadZone } from "./components/UploadZone";
import type { CompareReport, MetadataReport } from "./types";

type Mode = "analyze" | "compare";

type AnalyzeState =
  | { kind: "idle" }
  | { kind: "loading" }
  | { kind: "result"; report: MetadataReport; file: File }
  | { kind: "error"; message: string };

type CompareState =
  | { kind: "idle" }
  | { kind: "loading" }
  | { kind: "result"; report: CompareReport }
  | { kind: "error"; message: string };

export function App() {
  const [mode, setMode] = useState<Mode>("analyze");
  const [analyzeState, setAnalyzeState] = useState<AnalyzeState>({ kind: "idle" });
  const [compareState, setCompareState] = useState<CompareState>({ kind: "idle" });

  async function handleAnalyze(file: File) {
    setAnalyzeState({ kind: "loading" });
    try {
      const report = await analyzeFile(file);
      setAnalyzeState({ kind: "result", report, file });
    } catch (e) {
      setAnalyzeState({
        kind: "error",
        message: e instanceof AnalyzeError ? e.message : "Unexpected error analyzing the file.",
      });
    }
  }

  async function handleCompare(a: File, b: File) {
    setCompareState({ kind: "loading" });
    try {
      const report = await compareFiles(a, b);
      setCompareState({ kind: "result", report });
    } catch (e) {
      setCompareState({
        kind: "error",
        message: e instanceof AnalyzeError ? e.message : "Unexpected error comparing files.",
      });
    }
  }

  const showAnalyzeResult = mode === "analyze" && analyzeState.kind === "result";
  const showCompareResult = mode === "compare" && compareState.kind === "result";
  const showResult = showAnalyzeResult || showCompareResult;

  function handleHome() {
    setMode("analyze");
    setAnalyzeState({ kind: "idle" });
    setCompareState({ kind: "idle" });
  }

  return (
    <div className="min-h-full flex flex-col">
      <Header onHome={handleHome} />
      <main className="flex-1">
        <div className="mx-auto max-w-3xl px-5 sm:px-8 py-10 sm:py-14">
          {!showResult && (
            <div className="mb-8 sm:mb-10 space-y-5">
              <div className="space-y-3">
                <h1 className="font-serif text-3xl sm:text-4xl tracking-tight text-ink text-balance">
                  Inspect a PDF's metadata story.
                </h1>
                <p className="text-base sm:text-lg text-ink-soft leading-relaxed text-pretty max-w-2xl">
                  Upload a document to surface patterns that may warrant review.
                  Every finding is framed as a signal, never as a verdict.
                </p>
              </div>
              <ModeTabs mode={mode} onChange={setMode} />
            </div>
          )}

          <div className="rounded-2xl bg-canvas-card ring-1 ring-rule shadow-card p-5 sm:p-8">
            {mode === "analyze" ? (
              showAnalyzeResult ? (
                <Report
                  report={analyzeState.report}
                  file={analyzeState.file}
                  onReset={() => setAnalyzeState({ kind: "idle" })}
                />
              ) : (
                <UploadZone
                  onSubmit={handleAnalyze}
                  isLoading={analyzeState.kind === "loading"}
                  error={analyzeState.kind === "error" ? analyzeState.message : null}
                />
              )
            ) : showCompareResult ? (
              <CompareReportView
                report={compareState.report}
                onReset={() => setCompareState({ kind: "idle" })}
              />
            ) : (
              <CompareZone
                onSubmit={handleCompare}
                isLoading={compareState.kind === "loading"}
                error={compareState.kind === "error" ? compareState.message : null}
              />
            )}
          </div>

          {!showResult && (
            <div className="mt-8 grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs text-ink-muted">
              <Hint title="Deterministic" body="Rule-based scoring. No model calls, no API keys, no network requests after upload." />
              <Hint title="Conservative" body="Weak signals cannot stack into a high score. The system avoids false alarms by design." />
              <Hint title="Transparent" body="Every finding includes a stable rule ID so the JSON report is fully traceable." />
            </div>
          )}
        </div>
      </main>
      <Footer />
    </div>
  );
}

function ModeTabs({ mode, onChange }: { mode: Mode; onChange: (m: Mode) => void }) {
  const tabs: { value: Mode; label: string; hint: string }[] = [
    { value: "analyze", label: "Analyze one file", hint: "Full metadata report" },
    { value: "compare", label: "Compare two files", hint: "Diff metadata + findings" },
  ];
  return (
    <div
      role="tablist"
      aria-label="Action"
      className="inline-flex items-center rounded-xl bg-canvas-subtle ring-1 ring-rule p-1 text-sm"
    >
      {tabs.map((t) => {
        const active = t.value === mode;
        return (
          <button
            key={t.value}
            role="tab"
            aria-selected={active}
            type="button"
            onClick={() => onChange(t.value)}
            title={t.hint}
            className={`px-4 py-1.5 rounded-lg font-medium transition-colors ${
              active
                ? "bg-canvas-card text-ink shadow-soft ring-1 ring-rule"
                : "text-ink-muted hover:text-ink-soft"
            }`}
          >
            {t.label}
          </button>
        );
      })}
    </div>
  );
}

function Hint({ title, body }: { title: string; body: string }) {
  return (
    <div className="rounded-xl bg-canvas-subtle/60 ring-1 ring-rule/60 px-4 py-3">
      <div className="text-ink-soft font-semibold mb-0.5">{title}</div>
      <div className="text-ink-muted text-pretty leading-snug">{body}</div>
    </div>
  );
}
