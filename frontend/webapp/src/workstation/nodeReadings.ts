// What each node measured, with a type for every value: read once here, so a card cannot ask for a name no node reports.
import { AecUiConstants } from '../constants/aecUiConstants.ts';
import { CompressorUiConstants } from '../constants/compressorUiConstants.ts';
import { isGateState } from '../constants/gateStates.ts';
import { LimiterUiConstants } from '../constants/limiterUiConstants.ts';
import { GATE_TELEMETRY, IO_TELEMETRY, SPEECH_GATE_TELEMETRY } from '../constants/telemetryKeys.ts';
import type { GateState, VoiceActivityState } from '../types/pipeline.ts';
import { num, numOrNull, text } from './apiValues.ts';
import { nodeCustomMetrics } from './liveTelemetry.ts';
import type { Metrics, TelemetryPacket } from './telemetryPacket.ts';

/** What the compressor measured; null stands for no reading. */
export interface CompReading {
  inputDbfs: number | null;
  outputDbfs: number | null;
  gainReductionDb: number | null;
  momentaryLufs: number | null;
  whisperBoostDb: number | null;
  effectiveThreshDb: number | null;
  effectiveRatio: number | null;
  isCompressing: boolean;
  isBoostingWhispers: boolean;
}

/** What the limiter measured; null stands for no reading. */
export interface LimiterReading {
  inputTruePeakDbtp: number | null;
  outputTruePeakDbtp: number | null;
  headroomDb: number | null;
  gainReductionDb: number | null;
  isLimiting: boolean;
}

/** What the echo cancellation measured; null stands for no reading. */
export interface AecReading {
  loopbackDbfs: number | null;
  erleDb: number | null;
  dereverbDb: number | null;
  delayMs: number | null;
  isDelayLocked: boolean;
  isLoopbackActive: boolean;
  isDoubleTalk: boolean;
  /** No speaker sound to work against. */
  isIdle: boolean;
  /** How many whistling frequencies are held down. */
  howlBins: number;
}

/** What the noise gate measured; null stands for no reading. */
export interface GateReading {
  /** The phase; null when the gate reports none the page knows. */
  state: GateState | null;
  inputEnvDbfs: number | null;
  gainReductionDb: number | null;
  ambientFloorDbfs: number | null;
  effectiveOpenThreshDb: number | null;
  effectiveCloseThreshDb: number | null;
  isCalibrating: boolean;
}

/** What the speech gate measured; null stands for no reading. */
export interface SpeechGateReading {
  probability: number | null;
  isActive: boolean | null;
  /** The phase; silent when the speech gate reports none. */
  state: VoiceActivityState;
  /** The id of the detector that runs; empty when the speech gate reports none. */
  backend: string;
  decisionLatencyMs: number | null;
  inferenceUs: number | null;
  hasFault: boolean;
  /** Only a reported "not loaded" counts. */
  isModelMissing: boolean;
  warmupRemaining: number;
  isOnsetAtRisk: boolean;
  inputLevelDbfs: number | null;
  isLevelGateOpen: boolean | null;
}

/** What the input or output measured; null stands for no reading. */
export interface IoReading {
  dcOffset: number | null;
  headroomDb: number | null;
  clippedSamples: number;
  isClipping: boolean;
  isCapEngaged: boolean;
}

/** The value when it is yes or no, else null. */
const flagOrNull = (value: unknown): boolean | null => (typeof value === 'boolean' ? value : null);

/** Read the values of the compressor. */
export function readComp(metrics: Metrics): CompReading {
  return {
    inputDbfs: numOrNull(metrics[CompressorUiConstants.TELEM_INPUT_DBFS]),
    outputDbfs: numOrNull(metrics[CompressorUiConstants.TELEM_OUTPUT_DBFS]),
    gainReductionDb: numOrNull(metrics[CompressorUiConstants.TELEM_GAIN_REDUCTION_DB]),
    momentaryLufs: numOrNull(metrics[CompressorUiConstants.TELEM_MOMENTARY_LUFS]),
    whisperBoostDb: numOrNull(metrics[CompressorUiConstants.TELEM_WHISPER_BOOST_DB]),
    effectiveThreshDb: numOrNull(metrics[CompressorUiConstants.TELEM_EFFECTIVE_THRESH_DB]),
    effectiveRatio: numOrNull(metrics[CompressorUiConstants.TELEM_EFFECTIVE_RATIO]),
    isCompressing: Boolean(metrics[CompressorUiConstants.TELEM_IS_COMPRESSING]),
    isBoostingWhispers: Boolean(metrics[CompressorUiConstants.TELEM_IS_BOOSTING_WHISPERS]),
  };
}

/** Read the values of the limiter. */
export function readLimiter(metrics: Metrics): LimiterReading {
  return {
    inputTruePeakDbtp: numOrNull(metrics[LimiterUiConstants.TELEM_INPUT_TRUE_PEAK_DBTP]),
    outputTruePeakDbtp: numOrNull(metrics[LimiterUiConstants.TELEM_OUTPUT_TRUE_PEAK_DBTP]),
    headroomDb: numOrNull(metrics[LimiterUiConstants.TELEM_HEADROOM_DB]),
    gainReductionDb: numOrNull(metrics[LimiterUiConstants.TELEM_GAIN_REDUCTION_DB]),
    isLimiting: Boolean(metrics[LimiterUiConstants.TELEM_IS_LIMITING]),
  };
}

/** Read the values of the echo cancellation. */
export function readAec(metrics: Metrics): AecReading {
  const isLoopbackActive = Boolean(metrics[AecUiConstants.TELEM_LOOPBACK_ACTIVE]);
  return {
    loopbackDbfs: numOrNull(metrics[AecUiConstants.TELEM_LOOPBACK_DBFS]),
    erleDb: numOrNull(metrics[AecUiConstants.TELEM_ERLE_DB]),
    dereverbDb: numOrNull(metrics[AecUiConstants.TELEM_DEREVERB_DB]),
    delayMs: numOrNull(metrics[AecUiConstants.TELEM_DELAY_MS]),
    isDelayLocked: Boolean(metrics[AecUiConstants.TELEM_DELAY_LOCKED]),
    isLoopbackActive,
    isDoubleTalk: Boolean(metrics[AecUiConstants.TELEM_DTD_ACTIVE]),
    isIdle: !isLoopbackActive || metrics[AecUiConstants.TELEM_STATE] === AecUiConstants.STATE_IDLE,
    howlBins: num(metrics[AecUiConstants.TELEM_HOWL_BINS]),
  };
}

/** Read the values of the noise gate. */
export function readGate(metrics: Metrics): GateReading {
  const phase = text(metrics[GATE_TELEMETRY.state]).toUpperCase();
  return {
    state: isGateState(phase) ? phase : null,
    inputEnvDbfs: numOrNull(metrics[GATE_TELEMETRY.inputEnvDbfs]),
    gainReductionDb: numOrNull(metrics[GATE_TELEMETRY.gainReductionDb]),
    ambientFloorDbfs: numOrNull(metrics[GATE_TELEMETRY.ambientFloorDbfs]),
    effectiveOpenThreshDb: numOrNull(metrics[GATE_TELEMETRY.effectiveOpenThreshDb]),
    effectiveCloseThreshDb: numOrNull(metrics[GATE_TELEMETRY.effectiveCloseThreshDb]),
    isCalibrating: Boolean(metrics[GATE_TELEMETRY.isCalibrating]),
  };
}

/** Read the values of the speech gate. */
export function readSpeechGate(metrics: Metrics): SpeechGateReading {
  return {
    probability: numOrNull(metrics[SPEECH_GATE_TELEMETRY.probability]),
    isActive: flagOrNull(metrics[SPEECH_GATE_TELEMETRY.isActive]),
    state: text(metrics[SPEECH_GATE_TELEMETRY.state], 'SILENT') as VoiceActivityState,
    backend: text(metrics[SPEECH_GATE_TELEMETRY.backend]),
    decisionLatencyMs: numOrNull(metrics[SPEECH_GATE_TELEMETRY.decisionLatencyMs]),
    inferenceUs: numOrNull(metrics[SPEECH_GATE_TELEMETRY.inferenceUs]),
    hasFault: Boolean(metrics[SPEECH_GATE_TELEMETRY.hasFault]),
    isModelMissing: metrics[SPEECH_GATE_TELEMETRY.isModelLoaded] === false,
    warmupRemaining: num(metrics[SPEECH_GATE_TELEMETRY.warmupRemaining]),
    isOnsetAtRisk: Boolean(metrics[SPEECH_GATE_TELEMETRY.isOnsetAtRisk]),
    inputLevelDbfs: numOrNull(metrics[SPEECH_GATE_TELEMETRY.inputLevelDbfs]),
    isLevelGateOpen: flagOrNull(metrics[SPEECH_GATE_TELEMETRY.isLevelGateOpen]),
  };
}

/** Read the values of the input or output. */
export function readIo(metrics: Metrics): IoReading {
  return {
    dcOffset: numOrNull(metrics[IO_TELEMETRY.dcOffset]),
    headroomDb: numOrNull(metrics[IO_TELEMETRY.headroomDb]),
    clippedSamples: num(metrics[IO_TELEMETRY.clippedSamples]),
    isClipping: Boolean(metrics[IO_TELEMETRY.isClipping]),
    isCapEngaged: Boolean(metrics[IO_TELEMETRY.isCapEngaged]),
  };
}

/** True when the node was skipped in this packet; its metrics are those of its last block. */
function isBypassed(telem: TelemetryPacket, nodeId: string): boolean {
  return telem.node_metrics?.[nodeId]?.is_bypassed === true;
}

/** The compressor's values; null without telemetry or while it is bypassed. */
export function compReading(telem: TelemetryPacket | null): CompReading | null {
  return !telem || isBypassed(telem, 'comp') ? null : readComp(nodeCustomMetrics(telem, 'comp') ?? {});
}

/** The limiter's values; null without telemetry or while it is bypassed. */
export function limiterReading(telem: TelemetryPacket | null): LimiterReading | null {
  return !telem || isBypassed(telem, 'limiter') ? null : readLimiter(nodeCustomMetrics(telem, 'limiter') ?? {});
}

/** What the echo cancellation measured; null when the packet holds nothing from one that runs. */
export function aecReading(telem: TelemetryPacket | null): AecReading | null {
  if (!telem || isBypassed(telem, 'aec')) return null;
  const metrics = nodeCustomMetrics(telem, 'aec');
  return metrics && Object.keys(metrics).length > 0 ? readAec(metrics) : null;
}

/** What the gate measured; null when the packet holds no level and phase of a gate that runs. */
export function gateReading(telem: TelemetryPacket | null): (GateReading & { state: GateState; inputEnvDbfs: number }) | null {
  if (!telem || isBypassed(telem, 'gate')) return null;
  const reading = readGate(nodeCustomMetrics(telem, 'gate') ?? {});
  const { state, inputEnvDbfs } = reading;
  return state && inputEnvDbfs !== null ? { ...reading, state, inputEnvDbfs } : null;
}

/**
 * What the speech gate measured; null when the packet holds nothing from it, or while it is switched
 * off. A faulted gate is skipped too and still tells of its fault.
 */
export function speechGateReading(telem: TelemetryPacket | null): SpeechGateReading | null {
  const metrics = nodeCustomMetrics(telem, 'speech_gate');
  if (!telem || !metrics) return null;
  const reading = readSpeechGate(metrics);
  return isBypassed(telem, 'speech_gate') && !reading.hasFault ? null : reading;
}
