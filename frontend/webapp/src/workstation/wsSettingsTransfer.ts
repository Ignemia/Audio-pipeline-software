// Settings export and import.
import { API_PATHS } from '../constants/apiPaths';
import { applyReplacedSettings, replaceSettings } from './applyReplacedSettings';
import { SettingsTransferConstants } from '../constants/settingsTransfer';
import { TOAST_BRIEF_MS, TOAST_LONG_MS, TOAST_NORMAL_MS } from '../constants/toastConstants';
import { triggerBrowserDownload } from './browserDownload';
import { connection } from './connection';
import { tellNotLive } from './savedNotLive';
import { showToast } from './toast';
import { recordOrNull, text } from './apiValues';
import { readImportReport } from './importReportView';
import { apiCall, type ApiResult, dataOf, failureText, isSuccess, messageOf, REFUSED_TEXT } from './wsHttp';
import { ui } from './wsState';

/** Save the settings of the app as a file. */
export async function exportSettings(): Promise<boolean> {
  if (!connection.online) {
    showToast(SettingsTransferConstants.OFFLINE_HINT, 'error', TOAST_NORMAL_MS);
    return false;
  }
  try {
    const res = await apiCall('GET', API_PATHS.settingsExport);
    const data = dataOf(res);
    if (!isSuccess(res) || !data || !data.document) {
      showToast(SettingsTransferConstants.TOASTS.exportFailed.replace('{reason}', messageOf(res, 'the app refused the export')), 'error', TOAST_NORMAL_MS);
      return false;
    }
    const filename = text(data.filename) || SettingsTransferConstants.FALLBACK_FILENAME;
    const written = triggerBrowserDownload(JSON.stringify(data.document, null, 2), filename, SettingsTransferConstants.MIME_JSON);
    if (!written) {
      showToast(SettingsTransferConstants.TOASTS.exportFailed.replace('{reason}', 'the browser did not save the file'), 'error', TOAST_NORMAL_MS);
      return false;
    }
    showToast(SettingsTransferConstants.TOASTS.exported.replace('{filename}', filename), 'success', TOAST_BRIEF_MS);
    return true;
  } catch (err) {
    showToast(SettingsTransferConstants.TOASTS.exportFailed.replace('{reason}', failureText(err)), 'error', TOAST_NORMAL_MS);
    return false;
  }
}

/** True when the app uses the imported settings, saved or not. */
function isImportInUse(res: ApiResult): boolean {
  return isSuccess(res) || dataOf(res)?.live_applied === true;
}

/** Read and check a settings file; null when it is none, and the user is told why. */
export async function readSettingsFile(file: File): Promise<Record<string, unknown> | null> {
  if (file.size > SettingsTransferConstants.MAX_FILE_BYTES) {
    showToast(SettingsTransferConstants.TOASTS.fileTooLarge, 'error', TOAST_LONG_MS);
    return null;
  }
  const parsed: unknown = await file.text().then(JSON.parse).catch(() => null);
  const content = Array.isArray(parsed) ? null : recordOrNull(parsed);
  if (!content) showToast(SettingsTransferConstants.TOASTS.notSettingsFile, 'error', TOAST_LONG_MS);
  return content;
}

/** Check a settings file, send it to the app and show the report. */
export async function importSettingsFile(file: File | null): Promise<boolean> {
  if (!connection.online) {
    showToast(SettingsTransferConstants.OFFLINE_HINT, 'error', TOAST_NORMAL_MS);
    return false;
  }
  if (!file) return false;
  const content = await readSettingsFile(file);
  if (!content) return false;
  try {
    const res = await replaceSettings(
      () => apiCall('POST', API_PATHS.settingsImport, content),
      (data) => applyReplacedSettings(data, true),
      isImportInUse,
    );
    const data = dataOf(res);
    if (!data) {
      showToast(SettingsTransferConstants.TOASTS.importFailed.replace('{reason}', messageOf(res, REFUSED_TEXT)), 'error', TOAST_LONG_MS);
      return false;
    }
    const report = readImportReport(data.report);
    ui.importReport = report;
    ui.importReportOpen = true;
    if (!isSuccess(res)) {
      const reason = messageOf(res, REFUSED_TEXT);
      if (isImportInUse(res)) {
        showToast(SettingsTransferConstants.TOASTS.importNotSaved.replace('{reason}', reason), 'error', TOAST_LONG_MS);
        return false;
      }
      showToast(
        data.refusal === SettingsTransferConstants.REFUSAL_NEWER_SCHEMA ? SettingsTransferConstants.TOASTS.refused : SettingsTransferConstants.TOASTS.importFailed.replace('{reason}', reason),
        'error',
        TOAST_LONG_MS
      );
      return false;
    }
    if (tellNotLive(res)) return true; // the report counts what was imported
    showToast(
      SettingsTransferConstants.TOASTS.imported
        .replace('{applied}', String(report.counts.applied))
        .replace('{clamped}', String(report.counts.clamped))
        .replace('{rejected}', String(report.counts.rejected))
        .replace('{skipped}', String(report.counts.skipped)),
      'success',
      TOAST_NORMAL_MS
    );
    return true;
  } catch (err) {
    showToast(SettingsTransferConstants.TOASTS.importFailed.replace('{reason}', failureText(err)), 'error', TOAST_LONG_MS);
    return false;
  }
}
