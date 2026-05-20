// Shared severity → Tailwind class mappings used by the Risk badge and
// every findings-card surface. Keep all severity colours in one place so a
// palette change can't leave parts of the UI mismatched.

import type { Severity } from "../types";

export const SEVERITY_ORDER: Record<Severity, number> = {
  High: 0,
  Medium: 1,
  Low: 2,
};

export const SEVERITY_STYLE: Record<Severity, string> = {
  High: "bg-terracotta-50 text-terracotta-800 ring-terracotta-100",
  Medium: "bg-ochre-50 text-ochre-800 ring-ochre-100",
  Low: "bg-sage-50 text-sage-800 ring-sage-100",
};

export const SEVERITY_BORDER: Record<Severity, string> = {
  High: "border-l-terracotta-800/70",
  Medium: "border-l-ochre-800/60",
  Low: "border-l-sage-800/50",
};
