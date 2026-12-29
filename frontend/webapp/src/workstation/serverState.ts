// The answer of GET /api/state, read once at the border: a wrong or missing value becomes a fallback.
import { DspHealthUiConstants } from '../constants/dspHealthUiConstants.ts';
import type { EngineStatus } from '../types/engineStatus';
import type { AuditionState, EnvironmentState } from '../types/pipeline';
import { num, numOrNull, record, recordOrNull, text } from './apiValues';
import { readAudition } from './auditionAnswer';
import { summarizeDspHealth, type DspHealthSummary } from './dspHealthSummary';
import { readNodeDelays, type NodeDelay } from './nodeDelays';
import { readSettingsDocument, type SettingsDocument } from './settingsDocument';
import { readSpeakerCapture, type SpeakerCapture } from './speakerCapture';

/** What the app is and does now. */
export interface ServerState {
  /** The number of the app's process; another one means that the app was started again. */
  instance: number | null;
  engineStatus: EngineStatus | '';
  isRecording: boolean;
  /** The last recording has ended, but the disk has not taken all of it yet. */
  isSavingRecording: boolean;
  /** How much sound the running recording holds. */
  recordedSec: number;
  isMonitorOn: boolean;
  voiceDelayMs: number;
  /** The delay of each filter in the sound path; empty when the app does not say. */
  nodeDelays: NodeDelay[];
  /** How often sound was lost before the filters got it; null when the app does not say. */
  microphoneLosses: number | null;
  /** The block size the engine runs with. */
  bufferSize: number | null;
  /** The microphone the engine uses. */
  micIndex: number | null;
  settings: SettingsDocument | null;
  storagePath: string | null;
  /** Goes up with every change of the settings; null when the app does not say. */
  revision: number | null;
  /** What went wrong with the start or the settings and still holds. */
  warnings: string[];
  /** What is heard now; null when the app does not say. */
  audition: AuditionState | null;
  environment: EnvironmentState | null;
  health: DspHealthSummary | null;
  /** How the app listens to the speakers for the echo canceller. */
  speakerCapture: SpeakerCapture;
}

/** Read the state of the app. */
export function readServerState(data: Record<string, unknown>): ServerState {
  const engine = record(data.engine_config);
  return {
    instance: numOrNull(data.instance),
    engineStatus: text(data.engine_status) as EngineStatus | '',
    isRecording: Boolean(data.is_recording),
    isSavingRecording: data.recorder_status === 'FINALIZING',
    recordedSec: num(data.recording_sec),
    isMonitorOn: Boolean(engine.monitor_enabled),
    voiceDelayMs: num(data.voice_delay_ms),
    nodeDelays: readNodeDelays(data.node_delays),
    microphoneLosses: numOrNull(data.microphone_losses),
    bufferSize: numOrNull(engine.buffer_size) || null,
    micIndex: numOrNull(engine.input_device_index),
    settings: readSettingsDocument(data.settings),
    storagePath: readStoragePath(data.settings_status),
    revision: numOrNull(record(data.settings_status).revision),
    warnings: readWarnings(data.settings_status),
    audition: readAudition(data.audition),
    environment: recordOrNull(data.environment) as EnvironmentState | null,
    health: summarizeDspHealth(recordOrNull(data[DspHealthUiConstants.HEALTH_KEY]), recordOrNull(data[DspHealthUiConstants.ERRORS_KEY])),
    speakerCapture: readSpeakerCapture(data.loopback),
  };
}

/** Where the settings are saved; null when the answer does not say. */
export function readStoragePath(status: unknown): string | null {
  const { storage_location: path } = record(status);
  return typeof path === 'string' ? path : null;
}

/** The problems the app reports with its settings, in its own words. */
export function readWarnings(status: unknown): string[] {
  const { warnings } = record(status);
  return Array.isArray(warnings) ? warnings.filter((entry) => typeof entry === 'string' && entry !== '') : [];
}
