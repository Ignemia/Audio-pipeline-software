// What a live card says in Basic: one sentence instead of the measurements Advanced shows.
import { LevelMeterUiConstants } from '../constants/levelMeterUiConstants.ts';
import type { GateState, VoiceActivityState } from '../types/pipeline.ts';
import { nodeCustomMetrics, peakDbfs, type LevelSide } from './liveTelemetry.ts';
import { aecReading, gateReading, readIo, speechGateReading } from './nodeReadings.ts';
import type { TelemetryPacket } from './telemetryPacket.ts';

export const NOTHING_MEASURED = 'Nothing is measured now.';
/** The phases in which the noise gate lets sound through. */
const OPEN_PHASES: readonly GateState[] = ['OPEN', 'ATTACK', 'HOLD'];
/** The phases in which the detector counts the sound as speech. */
const SPEECH_PHASES: readonly VoiceActivityState[] = ['ACTIVE', 'HANGOVER'];

/** What the noise gate does. */
export function gateSentence(telem: TelemetryPacket | null): string {
  const reading = gateReading(telem);
  if (!reading) return NOTHING_MEASURED;
  if (reading.isCalibrating) return 'Your room is measured. Stay silent.';
  return OPEN_PHASES.includes(reading.state) ? 'Your voice passes.' : 'Quiet sound is held back.';
}

/** What the speech gate hears; whether it mutes the rest is a setting. */
export function speechGateSentence(telem: TelemetryPacket | null): string {
  const reading = speechGateReading(telem);
  if (!reading) return NOTHING_MEASURED;
  if (reading.hasFault) return 'The speech detector has a problem.';
  if (reading.warmupRemaining > 0) return 'The speech detector is starting.';
  return SPEECH_PHASES.includes(reading.state) ? 'It hears you speak.' : 'It hears no speech.';
}

/** What the echo cancellation does; missingSpeaker says why it gets no speaker sound, else empty. Switched off, it reports the same as with quiet speakers. */
export function echoSentence(telem: TelemetryPacket | null, missingSpeaker: string, isCancelling: boolean): string {
  const reading = aecReading(telem);
  if (!reading) return NOTHING_MEASURED;
  if (!isCancelling) return 'Echo cancelling is off.';
  if (reading.howlBins > 0) return 'Whistling between speakers and microphone is held down.';
  if (reading.isIdle) return missingSpeaker || 'Your speakers are quiet, so there is no echo to remove.';
  return reading.isDoubleTalk
    ? 'You speak while your speakers play. Your voice is protected.'
    : 'The echo of your speakers is being removed.';
}

/** Whether the level of the input or output is fine. */
export function levelSentence(telem: TelemetryPacket | null, side: LevelSide): string {
  if (!telem) return NOTHING_MEASURED;
  const reading = readIo(nodeCustomMetrics(telem, side) ?? {});
  const peak = peakDbfs(telem, side);
  if (reading.isClipping || peak >= LevelMeterUiConstants.CLIP_PEAK_DBFS) {
    return 'Too loud: the sound distorts. Turn the gain down.';
  }
  // A dead or muted microphone gives no level, or one below what the meter shows.
  if (peak <= LevelMeterUiConstants.FLOOR_DBFS) return 'No sound arrives.';
  return reading.isCapEngaged ? 'The volume cap holds the sound down.' : 'The level is fine.';
}
