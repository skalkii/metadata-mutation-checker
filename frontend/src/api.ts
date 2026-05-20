// Single place that knows the backend URL. Components import analyzeFile,
// never fetch directly — easier to swap, mock, or instrument.
//
// Configure the backend URL via `VITE_API_BASE` at build/deploy time.
// Falls back to a same-origin request if unset, so a co-located reverse
// proxy or Vercel rewrite ("/analyze" -> backend) works out of the box.

import type { MetadataReport } from "./types";

const API_BASE = (import.meta.env.VITE_API_BASE ?? "").replace(/\/$/, "");

export class AnalyzeError extends Error {
  readonly status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

export async function analyzeFile(file: File): Promise<MetadataReport> {
  const form = new FormData();
  form.append("file", file);

  let response: Response;
  try {
    response = await fetch(`${API_BASE}/analyze`, {
      method: "POST",
      body: form,
    });
  } catch {
    throw new AnalyzeError(
      "Could not reach the analyzer service. Check your network connection and try again.",
      0,
    );
  }

  if (!response.ok) {
    const detail = await extractErrorDetail(response);
    throw new AnalyzeError(detail, response.status);
  }

  return (await response.json()) as MetadataReport;
}

async function extractErrorDetail(response: Response): Promise<string> {
  try {
    const body = await response.json();
    if (body && typeof body.detail === "string") return body.detail;
  } catch {
    /* fall through */
  }
  return `Request failed with status ${response.status}.`;
}
