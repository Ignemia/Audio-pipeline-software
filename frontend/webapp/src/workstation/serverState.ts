// The answer of GET /api/state, read once at the border: a wrong or missing value becomes a fallback.
import { DspHealthUiConstants } from '../constants/dspHealthUiConstants.ts';
import type { EngineStatus } from '../types/engineStatus';
import type { EnvironmentState } from '../types/pipeline';
import { num, numOrNull, record, recordOrNull, text } from './apiValues';
import { summarizeDspHealth, type DspHealthSummary } from './dspHealthSummary';
import { readSettingsDocument, type SettingsDocument } from './settingsDocument';

/** What the app is and does now. */
export interface ServerState {
  /** The number of the app's process; another one means that the app was started again. */
  instance: number | null;
  engineStatus: EngineStatus | '';
  isRecording: boolean;
  /** How much sound the running recording holds. */
  recordedSec: number;
  isMonitorOn: boolean;
  voiceDelayMs: number;
  /** How often sound was lost before the filters got it; null when the app does not say. */
  microphoneLosses: number | null;
  /** The block size the engine runs with. */
  bufferSize: number | null;
  /** The microphone the engine uses. */
  micIndex: number | null;
  settings: SettingsDocument | null;
  storagePath: string | null;
  /** What is heard now; null when the app does not say. */
  audition: Record<string, unknown> | null;
  environment: EnvironmentState | null;
  health: DspHealthSummary | null;
}

/** Read the state of the app. */
export function readServerState(data: Record<string, unknown>): ServerState {
  const engine = record(data.engine_config);
  const heard = record(data.audition);
  return {
    instance: numOrNull(data.instance),
    engineStatus: text(data.engine_status) as EngineStatus | '',
    isRecording: Boolean(data.is_recording),
    recordedSec: num(data.recording_sec),
    isMonitorOn: Boolean(engine.monitor_enabled),
    voiceDelayMs: num(data.voice_delay_ms),
    microphoneLosses: numOrNull(data.microphone_losses),
    bufferSize: numOrNull(engine.buffer_size) || null,
    micIndex: numOrNull(engine.input_device_index),
    settings: readSettingsDocument(data.settings),
    storagePath: readStoragePath(data.settings_status),
    audition: Array.isArray(heard.selected_node_ids) ? heard : null,
    environment: recordOrNull(data.environment) as EnvironmentState | null,
    health: summarizeDspHealth(recordOrNull(data[DspHealthUiConstants.HEALTH_KEY]), recordOrNull(data[DspHealthUiConstants.ERRORS_KEY])),
  };
}

/** Where the settings are saved; null when the answer does not say. */
export function readStoragePath(status: unknown): string | null {
  const { storage_location: path } = record(status);
  return typeof path === 'string' ? path : null;
}
