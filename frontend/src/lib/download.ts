// Trigger a browser download for an in-memory Blob. Handles object-URL
// allocation and cleanup so callers can't accidentally leak URLs.

export function triggerDownload(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  try {
    const a = document.createElement("a");
    a.href = url;
    a.download = sanitizeFilename(filename);
    document.body.appendChild(a);
    a.click();
    a.remove();
  } finally {
    URL.revokeObjectURL(url);
  }
}

function sanitizeFilename(name: string): string {
  // Strip path separators that some browsers may surface in the download
  // dialog. Allow normal punctuation otherwise.
  return name.replace(/[/\\]/g, "_");
}
