// What a live card says in Basic: one sentence instead of the measurements Advanced shows.
import { AecUiConstants } from '../constants/aecUiConstants.ts';
import { IO_TELEMETRY, GATE_TELEMETRY, SPEECH_GATE_TELEMETRY } from '../constants/telemetryKeys.ts';
import { LevelMeterUiConstants } from '../constants/levelMeterUiConstants.ts';
import { num } from './apiValues.ts';
import { aecMetrics, gateMetrics, isEchoIdle, nodeCustomMetrics, peakDbfs, type LevelSide } from './liveTelemetry.ts';
import type { TelemetryPacket } from './telemetryPacket.ts';

export const NOTHING_MEASURED = 'Nothing is measured now.';
/** The phases in which the noise gate lets sound through. */
const OPEN_PHASES = ['OPEN', 'ATTACK', 'HOLD'];
/** The phases in which the detector counts the sound as speech. */
const SPEECH_PHASES = ['ACTIVE', 'HANGOVER'];

/** What the noise gate does. */
export function gateSentence(telem: TelemetryPacket | null): string {
  const metrics = gateMetrics(telem);
  if (!metrics) return NOTHING_MEASURED;
  if (metrics[GATE_TELEMETRY.isCalibrating]) return 'Your room is measured. Stay silent.';
  return OPEN_PHASES.includes(metrics[GATE_TELEMETRY.state].toUpperCase()) ? 'Your voice passes.' : 'Quiet sound is held back.';
}

/** What the speech gate hears; whether it mutes the rest is a setting. */
export function speechGateSentence(telem: TelemetryPacket | null): string {
  const metrics = nodeCustomMetrics(telem, 'speech_gate');
  if (!metrics) return NOTHING_MEASURED;
  if (metrics[SPEECH_GATE_TELEMETRY.hasFault]) return 'The speech detector has a problem.';
  if (num(metrics[SPEECH_GATE_TELEMETRY.warmupRemaining]) > 0) return 'The speech detector is starting.';
  return SPEECH_PHASES.includes(String(metrics[SPEECH_GATE_TELEMETRY.state])) ? 'It hears you speak.' : 'It hears no speech.';
}

/** What the echo cancellation does. */
export function echoSentence(telem: TelemetryPacket | null): string {
  const metrics = aecMetrics(telem);
  if (!metrics) return NOTHING_MEASURED;
  if (num(metrics[AecUiConstants.TELEM_HOWL_BINS]) > 0) return 'Whistling between speakers and microphone is held down.';
  if (isEchoIdle(metrics)) return 'Your speakers are quiet, so there is no echo to remove.';
  return metrics[AecUiConstants.TELEM_DTD_ACTIVE]
    ? 'You speak while your speakers play. Your voice is protected.'
    : 'The echo of your speakers is being removed.';
}

/** Whether the level of the input or output is fine. */
export function levelSentence(telem: TelemetryPacket | null, side: LevelSide): string {
  if (!telem) return NOTHING_MEASURED;
  const metrics = nodeCustomMetrics(telem, side) ?? {};
  if (metrics[IO_TELEMETRY.isClipping] || peakDbfs(telem, side) >= LevelMeterUiConstants.CLIP_PEAK_DBFS) {
    return 'Too loud: the sound distorts. Turn the gain down.';
  }
  return metrics[IO_TELEMETRY.isCapEngaged] ? 'The volume cap holds the sound down.' : 'The level is fine.';
}
