// Addresses, limits and texts of settings export and import.
import { APP_NOT_RUNNING_TOAST } from './toastConstants';

/** What an import did with a field, in the order of the report; mirrors ImportAction of the app. */
export const IMPORT_ACTIONS = ['applied', 'clamped', 'rejected', 'skipped'] as const;
/** One result of an imported field. */
export type ImportAction = (typeof IMPORT_ACTIONS)[number];

/** Addresses, limits and texts of settings export and import. */
export class SettingsTransferConstants {
  static REFUSAL_NEWER_SCHEMA = 'newer_schema';
  static MAX_FILE_BYTES = 1048576;
  static MIME_JSON = 'application/json';
  static FALLBACK_FILENAME = 'simplyvoice-settings.json';
  static OFFLINE_HINT = APP_NOT_RUNNING_TOAST.replace('{action}', 'export or import settings');
  static EXPORT_HINT = 'Saves the audio setup (global settings, node parameters, wiring, layout) as a JSON file';
  static ACTION_LABELS: Record<ImportAction, string> = { applied: 'Applied', clamped: 'Clamped', rejected: 'Rejected', skipped: 'Skipped' };
  static SECTION_LABELS: Record<string, string> = {
    global: 'Global audio settings',
    nodes: 'Node parameters',
    graph: 'Graph wiring',
    layout: 'Canvas layout',
    eq_presets: 'Equalizer presets',
    ui: 'Window state',
    live: 'Live runtime',
    persist: 'Local storage',
    $: 'Settings file',
  };
  /** Words of a setting key that read differently in a name. */
  static KEY_WORDS: Record<string, string> = {
    db: 'dB', hz: 'Hz', ms: 'ms', pct: '%', rms: 'RMS', thresh: 'threshold', hpf: 'high-pass', lpf: 'low-pass',
    res: 'residual', dtd: 'double-talk',
  };
  /** Setting keys whose name on the page is not made of the words of the key. */
  static KEY_NAMES: Record<string, string> = {
    lookahead: 'Look-ahead', lookaheadMs: 'Look-ahead',
    floor: 'Level when closed', floorDb: 'Level when closed',
    failPolicy: 'If detection fails', cancelSpeakerLoop: 'Echo cancelling',
    aecStrength: 'Echo cancelling strength',
  };
  static TOASTS = {
    fileTooLarge: 'Import refused: the file is larger than 1 MiB.',
    fileNotJson: 'Import refused: the file is not valid JSON.',
    fileNotObject: 'Import refused: the file root must be a JSON object.',
    exportFailed: 'Export failed: {reason}',
    exported: '↓ Exported {filename}',
    importFailed: 'Import refused: {reason}',
    importNotSaved: 'The imported settings are in use but were not saved. {reason}',
    importUnanswered: 'The settings were not imported. {reason}',
    imported: '↑ Imported {applied} applied · {clamped} clamped · {rejected} rejected · {skipped} skipped',
    refused: '↑ Import refused: this file was written by a newer settings version.',
    reportEmpty: 'The file contained no importable settings field.',
  };
}
