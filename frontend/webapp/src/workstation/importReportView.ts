// The import report as ImportReportModal.vue shows it.
import { IMPORT_ACTIONS, SettingsTransferConstants, type ImportAction } from '../constants/settingsTransfer';
import { list, record } from './apiValues';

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
  const counts = record(report?.summary);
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
  const entries = list(report?.entries);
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
