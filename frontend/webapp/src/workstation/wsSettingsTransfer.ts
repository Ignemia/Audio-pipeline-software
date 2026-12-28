// Settings export and import, with the import report as a view model for
// ImportReportModal.vue.
import { APP_NOT_RUNNING_TOAST, TOAST_BRIEF_MS, TOAST_LONG_MS, TOAST_NORMAL_MS } from '../constants/toastConstants';
import { applyHydratedSettings, showToast } from './wsBridge';
import { apiCall, dataOf, isSuccess, messageOf } from './wsHttp';
import { refillSettings } from './settingsSession';
import { refreshOutputRouting } from './wsOutputRouting';
import { closeReplacedNodePopup } from './wsPopup';
import { bridge, ui } from './wsState';

const NEWER_SCHEMA = /newer .*schema version/; // the refusal text of the server, whatever the app is called

/** What an import did with a field, in the order of the report; mirrors ImportAction of the app. */
export const IMPORT_ACTIONS = ['applied', 'clamped', 'rejected', 'skipped'] as const;
/** One result of an imported field. */
export type ImportAction = (typeof IMPORT_ACTIONS)[number];

/** Addresses, limits and texts of settings export and import. */
export class SettingsTransferConstants {
  static EXPORT_ENDPOINT = '/api/settings/export';
  static IMPORT_ENDPOINT = '/api/settings/import';
  static MAX_FILE_BYTES = 1048576;
  static MIME_JSON = 'application/json';
  static FALLBACK_FILENAME = 'simplyvoice-settings.json';
  static DOWNLOAD_REVOCATION_MS = 1000;
  static OFFLINE_HINT = APP_NOT_RUNNING_TOAST.replace('{action}', 'export or import settings');
  static EXPORT_HINT = 'Saves the audio setup (global settings, node parameters, wiring, layout) as a JSON file';
  static ACTION_LABELS: Record<ImportAction, string> = { applied: 'Applied', clamped: 'Clamped', rejected: 'Rejected', skipped: 'Skipped' };
  static SECTION_LABELS: Record<string, string> = {
    global: 'Global audio settings',
    nodes: 'Node parameters',
    graph: 'Graph wiring',
    layout: 'Canvas layout',
    ui: 'Window state',
    live: 'Live runtime',
    persist: 'Local storage',
    $: 'Settings file',
  };
  static TOASTS = {
    fileTooLarge: 'Import refused: the file is larger than 1 MiB.',
    fileNotJson: 'Import refused: the file is not valid JSON.',
    fileNotObject: 'Import refused: the file root must be a JSON object.',
    exportFailed: 'Export failed: {reason}',
    exported: '↓ Exported {filename}',
    importFailed: 'Import refused: {reason}',
    imported: '↑ Imported {applied} applied · {clamped} clamped · {rejected} rejected · {skipped} skipped',
    refused: '↑ Import refused: this file was written by a newer settings version.',
    reportEmpty: 'The file contained no importable settings field.',
  };
}

/** One field of the import report. */
export interface ImportReportRow {
  path: string;
  action: string;
  from: string;
  to: string;
  reason: string;
}

/** The fields of one part of the settings. */
export interface ImportReportGroup {
  title: string;
  section: string;
  rows: ImportReportRow[];
}

/** A value as the report shows it. */
function formatValue(value: unknown): string {
  if (value === null || value === undefined) return '—';
  if (typeof value === 'object') return Array.isArray(value) ? 'array' : 'object';
  return String(value);
}

/** How many fields had each result. */
export function buildReportChips(report: Record<string, unknown> | null): Array<{ action: ImportAction; label: string; count: number }> {
  const counts = ((report && report.summary) as Record<string, unknown>) || {};
  return IMPORT_ACTIONS.map((action) => ({
    action,
    label: SettingsTransferConstants.ACTION_LABELS[action],
    count: Number(counts[action] || 0),
  }));
}

/** The remarks of the report. */
export function buildReportNotes(report: Record<string, unknown> | null): string[] {
  const notes = report ? report.notes : null;
  return Array.isArray(notes) ? notes.map((n) => String(n ?? '')) : [];
}

/** The report's fields grouped by part of the settings. */
export function buildReportGroups(report: Record<string, unknown> | null): ImportReportGroup[] {
  const entries = report && Array.isArray(report.entries) ? (report.entries as Array<Record<string, unknown>>) : [];
  const order: string[] = [];
  const grouped = new Map<string, ImportReportGroup>();
  for (const entry of entries) {
    const path = String(entry.path ?? '');
    const parts = path.split('.');
    const head = parts[0];
    const section = SettingsTransferConstants.SECTION_LABELS[head] || head || 'Settings file';
    const key = parts.length > 1 ? parts.slice(0, 2).join('.') : parts[0];
    const groupKey = `${section}::${key}`;
    if (!grouped.has(groupKey)) {
      grouped.set(groupKey, { title: key, section, rows: [] });
      order.push(groupKey);
    }
    grouped.get(groupKey)!.rows.push({
      path,
      action: String(entry.action ? entry.action : 'skipped'),
      from: formatValue(entry.from),
      to: formatValue(entry.to),
      reason: String(entry.reason ?? ''),
    });
  }
  return order.map((k) => grouped.get(k)!);
}

/** Let the browser save a text as a file. */
function triggerBrowserDownload(text: string, filename: string, mime: string): boolean {
  try {
    const blob = new Blob([text], { type: mime });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement('a');
    anchor.href = url;
    anchor.download = filename;
    document.body.appendChild(anchor);
    anchor.click();
    document.body.removeChild(anchor);
    window.setTimeout(() => URL.revokeObjectURL(url), SettingsTransferConstants.DOWNLOAD_REVOCATION_MS);
    return true;
  } catch {
    return false;
  }
}

/** Save the settings of the app as a file. */
export async function exportSettings(): Promise<boolean> {
  if (!bridge.online) {
    showToast(SettingsTransferConstants.OFFLINE_HINT, 'error', TOAST_NORMAL_MS);
    return false;
  }
  try {
    const res = await apiCall('GET', SettingsTransferConstants.EXPORT_ENDPOINT);
    const data = dataOf(res);
    if (!res.ok || !isSuccess(res) || !data || !data.document) {
      showToast(SettingsTransferConstants.TOASTS.exportFailed.replace('{reason}', messageOf(res, 'server refused the export')), 'error', TOAST_NORMAL_MS);
      return false;
    }
    const filename = typeof data.filename === 'string' && data.filename ? data.filename : SettingsTransferConstants.FALLBACK_FILENAME;
    const written = triggerBrowserDownload(JSON.stringify(data.document, null, 2), filename, SettingsTransferConstants.MIME_JSON);
    if (written) showToast(SettingsTransferConstants.TOASTS.exported.replace('{filename}', filename), 'success', TOAST_BRIEF_MS);
    return written;
  } catch (err) {
    showToast(SettingsTransferConstants.TOASTS.exportFailed.replace('{reason}', err instanceof Error ? err.message : String(err)), 'error', TOAST_NORMAL_MS);
    return false;
  }
}

/** Check a settings file, send it to the app and show the report. */
export async function importSettingsFile(file: File | null): Promise<boolean> {
  if (!bridge.online) {
    showToast(SettingsTransferConstants.OFFLINE_HINT, 'error', TOAST_NORMAL_MS);
    return false;
  }
  if (!file) return false;
  if (file.size > SettingsTransferConstants.MAX_FILE_BYTES) {
    showToast(SettingsTransferConstants.TOASTS.fileTooLarge, 'error', TOAST_LONG_MS);
    return false;
  }
  let parsed: unknown = null;
  try {
    parsed = JSON.parse(await file.text());
  } catch {
    showToast(SettingsTransferConstants.TOASTS.fileNotJson, 'error', TOAST_LONG_MS);
    return false;
  }
  if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
    showToast(SettingsTransferConstants.TOASTS.fileNotObject, 'error', TOAST_LONG_MS);
    return false;
  }
  try {
    const res = await apiCall('POST', SettingsTransferConstants.IMPORT_ENDPOINT, parsed);
    const data = dataOf(res);
    if (!data) {
      showToast(SettingsTransferConstants.TOASTS.importFailed.replace('{reason}', messageOf(res, 'no report returned')), 'error', TOAST_LONG_MS);
      return false;
    }
    ui.importReport = (data.report as Record<string, unknown>) || {};
    ui.importReportOpen = true;
    if (!res.ok || !isSuccess(res)) {
      const reason = messageOf(res, 'the settings file was refused');
      showToast(
        NEWER_SCHEMA.test(reason) ? SettingsTransferConstants.TOASTS.refused : SettingsTransferConstants.TOASTS.importFailed.replace('{reason}', reason),
        'error',
        TOAST_LONG_MS
      );
      return false;
    }
    closeReplacedNodePopup();
    applyHydratedSettings(data.settings as Record<string, unknown>, (data.settings_status as Record<string, unknown>) || null);
    await refreshOutputRouting(); // an imported file may carry its own destination / server monitor
    refillSettings();
    const summary = ((data.report as Record<string, unknown>)?.summary as Record<string, unknown>) || {};
    showToast(
      SettingsTransferConstants.TOASTS.imported
        .replace('{applied}', String(Number(summary.applied || 0)))
        .replace('{clamped}', String(Number(summary.clamped || 0)))
        .replace('{rejected}', String(Number(summary.rejected || 0)))
        .replace('{skipped}', String(Number(summary.skipped || 0))),
      'success',
      TOAST_NORMAL_MS
    );
    return true;
  } catch (err) {
    showToast(SettingsTransferConstants.TOASTS.importFailed.replace('{reason}', err instanceof Error ? err.message : String(err)), 'error', TOAST_LONG_MS);
    return false;
  }
}
