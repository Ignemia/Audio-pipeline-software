// Hands a text to the browser to save as a file.

/** The browser needs the address of the file for a moment after the click. */
const DOWNLOAD_REVOCATION_MS = 1000;

/** Let the browser save a text as a file. */
export function triggerBrowserDownload(text: string, filename: string, mime: string): boolean {
  try {
    const blob = new Blob([text], { type: mime });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement('a');
    anchor.href = url;
    anchor.download = filename;
    document.body.appendChild(anchor);
    anchor.click();
    document.body.removeChild(anchor);
    window.setTimeout(() => URL.revokeObjectURL(url), DOWNLOAD_REVOCATION_MS);
    return true;
  } catch {
    return false;
  }
}
