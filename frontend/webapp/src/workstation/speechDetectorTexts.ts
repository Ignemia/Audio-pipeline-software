// What the dialog of the speech gate says about its detectors and the Silero model file.
import { SPEECH_GATE_TELEMETRY } from '../constants/telemetryKeys.ts';
import { detectorName } from './cardValueTexts.ts';
import { APP_SILENT_TEXT } from './deviceOptions.ts';
import { nodeCustomMetrics } from './liveTelemetry.ts';
import { modelSize, type ModelFileStatus } from './modelsApi.ts';
import type { TelemetryPacket } from './telemetryPacket.ts';

/** The detector that runs now by its name; empty while the node reports none. */
export function runningDetectorName(telem: TelemetryPacket | null): string {
  const id = nodeCustomMetrics(telem, 'speech_gate')?.[SPEECH_GATE_TELEMETRY.backend];
  return typeof id === 'string' ? detectorName(id) : '';
}

/** The state of the model file; null while it is not known. */
export function modelStateText(status: ModelFileStatus | null, isAppSilent: boolean): string {
  if (!status) return isAppSilent ? APP_SILENT_TEXT : 'Checking…';
  if (status.state === 'running') return 'Downloading…';
  if (status.present) return status.sha256Ok ? `Installed (${modelSize(status.sizeBytes)})` : 'Damaged';
  return 'Not installed';
}

/** Why the model should be downloaded, and what detects speech until then. */
export function missingModelText(status: ModelFileStatus, runningDetector: string): string {
  const reason = status.present ? 'The model file is damaged. Download it again.' : '';
  const standIn = runningDetector ? `In use now: ${runningDetector}.` : '';
  const offer = `The neural Silero model (MIT licence, about ${modelSize(status.downloadBytes)}) is downloaded from its official `
    + 'repository only when you press the button, and its SHA-256 is verified before it is saved.';
  return [reason, standIn, offer].filter(Boolean).join(' ');
}
