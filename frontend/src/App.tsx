import { useState } from "react";

import { analyzeFile, AnalyzeError } from "./api";
import { Footer } from "./components/Footer";
import { Header } from "./components/Header";
import { Report } from "./components/Report";
import { UploadZone } from "./components/UploadZone";
import type { MetadataReport } from "./types";

type State =
  | { kind: "idle" }
  | { kind: "loading" }
  | { kind: "result"; report: MetadataReport }
  | { kind: "error"; message: string };

export function App() {
  const [state, setState] = useState<State>({ kind: "idle" });

  async function handleSubmit(file: File) {
    setState({ kind: "loading" });
    try {
      const report = await analyzeFile(file);
      setState({ kind: "result", report });
    } catch (e) {
      const message =
        e instanceof AnalyzeError
          ? e.message
          : "Unexpected error analyzing the file.";
      setState({ kind: "error", message });
    }
  }

  const isLoading = state.kind === "loading";
  const showResult = state.kind === "result";

  return (
    <div className="min-h-full flex flex-col">
      <Header />
      <main className="flex-1">
        <div className="mx-auto max-w-3xl px-5 sm:px-8 py-10 sm:py-14">
          {!showResult && (
            <div className="mb-8 sm:mb-10 space-y-3">
              <h1 className="font-serif text-3xl sm:text-4xl tracking-tight text-ink text-balance">
                Inspect a PDF's metadata story.
              </h1>
              <p className="text-base sm:text-lg text-ink-soft leading-relaxed text-pretty max-w-2xl">
                Upload a document to surface patterns that may warrant review.
                Every finding is framed as a signal, never as a verdict.
              </p>
            </div>
          )}

          <div className="rounded-2xl bg-canvas-card ring-1 ring-rule shadow-card p-5 sm:p-8">
            {showResult ? (
              <Report
                report={state.report}
                onReset={() => setState({ kind: "idle" })}
              />
            ) : (
              <UploadZone
                onSubmit={handleSubmit}
                isLoading={isLoading}
                error={state.kind === "error" ? state.message : null}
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

function Hint({ title, body }: { title: string; body: string }) {
  return (
    <div className="rounded-xl bg-canvas-subtle/60 ring-1 ring-rule/60 px-4 py-3">
      <div className="text-ink-soft font-semibold mb-0.5">{title}</div>
      <div className="text-ink-muted text-pretty leading-snug">{body}</div>
    </div>
  );
}
