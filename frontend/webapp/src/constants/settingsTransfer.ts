// Addresses, limits and texts of settings export and import.
import { DENOISE_FAIL_LABEL, SPEECH_GATE_FAIL_LABEL } from './settingLabels';
import { APP_NOT_RUNNING_TOAST } from './toastConstants';

/** What an import did with a field, in the order of the report; mirrors ImportAction of the app. */
export const IMPORT_ACTIONS = ['applied', 'clamped', 'rejected', 'skipped'] as const;
/** One result of an imported field. */
export type ImportAction = (typeof IMPORT_ACTIONS)[number];

/** The largest settings file that is imported, in megabytes; mirrors MAX_BODY_MB of the app. */
const MAX_FILE_MB = 1;

/** Addresses, limits and texts of settings export and import. */
export class SettingsTransferConstants {
  static REFUSAL_NEWER_SCHEMA = 'newer_schema';
  static MAX_FILE_BYTES = MAX_FILE_MB * 1024 * 1024;
  static MIME_JSON = 'application/json';
  static FALLBACK_FILENAME = 'simplyvoice-settings.json';
  static OFFLINE_HINT = APP_NOT_RUNNING_TOAST.replace('{action}', 'export or import settings');
  static EXPORT_HINT = 'Saves the audio setup (global settings, filter settings, wiring, layout) as a JSON file';
  static ACTION_LABELS: Record<ImportAction, string> = { applied: 'Applied', clamped: 'Adjusted', rejected: 'Rejected', skipped: 'Skipped' };
  static SECTION_LABELS: Record<string, string> = {
    global: 'Global audio settings',
    nodes: 'Filter settings',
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
  /** The part of a node's path that holds its values; it is no word of a name. */
  static PARAMS_KEY = 'params';
  /** Setting keys whose name on the page is not made of the words of the key; `node.key` counts for that node only. */
  static KEY_NAMES: Record<string, string> = {
    lookahead: 'Look-ahead', lookaheadMs: 'Look-ahead',
    floor: 'Level when closed', floorDb: 'Level when closed',
    'speech_gate.failPolicy': SPEECH_GATE_FAIL_LABEL, 'denoise.failPolicy': DENOISE_FAIL_LABEL,
    cancelSpeakerLoop: 'Echo cancelling',
    aecStrength: 'Echo cancelling strength',
  };
  static TOASTS = {
    fileTooLarge: `The settings were not imported. The file is larger than ${MAX_FILE_MB} MB.`,
    notSettingsFile: 'This is not a settings file of Simply Voice.',
    exportFailed: 'Export failed: {reason}',
    exported: '↓ Exported {filename}',
    importFailed: 'The settings were not imported. {reason}',
    importNotSaved: 'The imported settings are in use but were not saved. {reason}',
    imported: '↑ Imported {applied} applied · {clamped} adjusted · {rejected} rejected · {skipped} skipped',
    refused: 'The settings were not imported. The file comes from a newer version of Simply Voice.',
    reportEmpty: 'The file has no settings to import.',
  };
}
