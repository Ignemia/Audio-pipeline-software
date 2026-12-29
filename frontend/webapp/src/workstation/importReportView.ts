// The import report as RaImportReportModal.vue shows it.
import { NODE_CATALOG_META } from '../constants/pipelineDefaults';
import { IMPORT_ACTIONS, SettingsTransferConstants, type ImportAction } from '../constants/settingsTransfer';
import { list, num, record, text } from './apiValues';

/** What became of one imported field. */
interface ImportEntry {
  path: string;
  action: string;
  /** The value of the file and the one taken over; any kind. */
  from: unknown;
  to: unknown;
  reason: string;
}

/** What the app did with an imported settings file. */
export interface ImportReport {
  /** How many fields had each result. */
  counts: Record<ImportAction, number>;
  notes: string[];
  entries: ImportEntry[];
}

/** Read the report of an import; an empty one when the answer carries none. */
export function readImportReport(raw: unknown): ImportReport {
  const report = record(raw);
  const summary = record(report.summary);
  return {
    counts: Object.fromEntries(IMPORT_ACTIONS.map((action) => [action, num(summary[action])])) as Record<ImportAction, number>,
    notes: Array.isArray(report.notes) ? report.notes.map((note) => text(note)) : [],
    entries: list(report.entries).map((entry) => ({
      path: text(entry.path), action: text(entry.action) || 'skipped', from: entry.from, to: entry.to, reason: text(entry.reason),
    })),
  };
}

/** One field of the import report. */
export interface ImportReportRow {
  path: string;
  /** The setting in words. */
  name: string;
  action: string;
  /** The action in words. */
  result: string;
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

/** A value as the report shows it; the app names a list or a group itself, in the same words. */
function formatValue(value: unknown): string {
  if (value === null || value === undefined) return '—';
  if (Array.isArray(value)) return `${value.length} ${value.length === 1 ? 'value' : 'values'}`;
  if (typeof value === 'object') return 'a group of settings';
  return String(value);
}

/** A setting key as words: `closeThresh` reads "Close threshold". `part` is the node it belongs to. */
function settingName(key: string, part = ''): string {
  const named = SettingsTransferConstants.KEY_NAMES[`${part}.${key}`] ?? SettingsTransferConstants.KEY_NAMES[key];
  if (named) return named;
  const words = key.replace(/([a-z0-9])([A-Z])/g, '$1 $2').split(/[_\s]+/);
  const text = words.map((word) => SettingsTransferConstants.KEY_WORDS[word.toLowerCase()] ?? word.toLowerCase()).join(' ');
  return text.charAt(0).toUpperCase() + text.slice(1);
}

/** The name of a part of the settings: a node by its card title, anything else by its key. */
function partName(key: string): string {
  const node = (NODE_CATALOG_META as Record<string, { title: string } | undefined>)[key];
  return node?.title ?? settingName(key);
}

/** The name of one field: the setting inside its part, or the part itself. */
function fieldName(parts: string[]): string {
  const [head, part, ...inner] = parts;
  const keys = inner.length > 1 && inner[0] === SettingsTransferConstants.PARAMS_KEY ? inner.slice(1) : inner;
  return keys.length > 0 ? settingName(keys.join(' '), part) : partName(part ?? head);
}

/** How many fields had each result. */
export function buildReportChips(report: ImportReport | null): Array<{ action: ImportAction; label: string; count: number }> {
  return IMPORT_ACTIONS.map((action) => ({
    action,
    label: SettingsTransferConstants.ACTION_LABELS[action],
    count: report?.counts[action] ?? 0,
  }));
}

/** The report's fields grouped by part of the settings. */
export function buildReportGroups(report: ImportReport | null): ImportReportGroup[] {
  const order: string[] = [];
  const grouped = new Map<string, ImportReportGroup>();
  for (const entry of report?.entries ?? []) {
    const { path } = entry;
    const parts = path.split('.');
    const head = parts[0];
    const section = SettingsTransferConstants.SECTION_LABELS[head] || head || 'Settings file';
    const key = parts.length > 1 ? parts.slice(0, 2).join('.') : parts[0];
    const groupKey = `${section}::${key}`;
    if (!grouped.has(groupKey)) {
      grouped.set(groupKey, { title: partName(parts[1] ?? head), section, rows: [] });
      order.push(groupKey);
    }
    grouped.get(groupKey)!.rows.push({
      path,
      name: fieldName(parts),
      action: entry.action,
      result: SettingsTransferConstants.ACTION_LABELS[entry.action as ImportAction] ?? entry.action,
      from: formatValue(entry.from),
      to: formatValue(entry.to),
      reason: entry.reason,
    });
  }
  return order.map((groupKey) => grouped.get(groupKey)!);
}
