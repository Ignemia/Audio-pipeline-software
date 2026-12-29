// Badge text and class and the parameter rows of each canvas node, derived from the
// committed node state.
import { denoiseEngineName, denoiseStrengthText } from '../constants/denoiseConstants';
import { GATE_STATE_LOOKS, SPEECH_GATE_WORDS } from '../constants/gateStates';
import { AncUiConstants } from '../constants/ancUiConstants.ts';
import type { DenoiseHealth } from '../types/denoise';
import type { NodeBaseState, NodeId, SpeechGateMode } from '../types/pipeline';
import { num } from './apiValues';
import { aecWords, detectorName, SAVED_ROW_TEXTS, type SavedValues } from './cardValueTexts';
import { CompressorMacroUiMapper } from './compressorMacroUiMapper';
import { connection } from './connection';
import { denoiseStore } from './denoiseStore';
import { eqPresetName } from './eqPresets';
import { levelPercent, nodeCustomMetrics, peakDbfs, type LevelSide } from './liveTelemetry';
import { numberText } from './minusSign';
import { aecReading, readGate, readSpeechGate } from './nodeReadings';
import { settingsOf } from './nodeSettings';
import type { TelemetryPacket } from './telemetryPacket';
import { outputRouting } from './wsOutputRouting';

/** One line of values on a card. */
export interface CardRow {
  label: string;
  value: string;
  id?: string;
  color?: string;
  /** Extra words after the value; the small window leaves them out. */
  extra?: string;
}

/** Bottom-of-card live strip: a peak level bar (input/output) or a solid gate open/closed bar. */
export type CardMeter = { kind: 'level'; percent: number } | { kind: 'gate'; open: boolean | null };

/** What a node card shows. */
export interface CardView {
  badge: string;
  badgeClass: string;
  badgeId?: string;
  badgeColor?: string;
  rows: CardRow[];
  meter?: CardMeter;
}

/** A row that words a saved value, as Compare words it too. */
function savedRow(label: string, id: string, nodeState: NodeBaseState): CardRow {
  return { label, id, value: SAVED_ROW_TEXTS[id](nodeState as unknown as SavedValues) };
}

type CardBuilder = (nodeState: NodeBaseState) => CardView;
/** Lays the latest telemetry over a card and returns the new card. */
type CardOverlay = (view: CardView, nodeState: NodeBaseState, telem: TelemetryPacket) => CardView;

/** The card of the echo canceller. */
function aecView(nodeState: NodeBaseState): CardView {
  return {
    badge: aecWords(nodeState as unknown as SavedValues).badge,
    badgeClass: 'ra-badge--active',
    badgeId: 'ra-stat-aec-badge',
    rows: [
      savedRow('Mode:', 'ra-stat-aec-mode', nodeState),
      { label: 'ERLE:', value: 'Idle', id: 'ra-stat-aec-erle' },
    ],
  };
}

// Badge and status words of the denoise card; they say what the panel says.
const DENOISE_CARD_WORDS: Record<DenoiseHealth, { badge: string; status: string }> = {
  not_built: { badge: 'OFF', status: 'Not in pipeline' },
  off: { badge: 'OFF', status: 'Off' },
  warming_up: { badge: 'WAIT', status: 'Starting' },
  running: { badge: 'AI', status: 'Running' },
  dry: { badge: 'PAUSED', status: 'Paused: PC too slow' },
  missing_model: { badge: 'INACTIVE', status: 'Not active' },
  fault: { badge: 'PROBLEM', status: 'Problem' },
};

/** Badge colour: muted when nothing runs, a warning when something is wrong. */
function denoiseBadgeClass(isInactive: boolean, isTroubled: boolean): string {
  if (isInactive) return 'ra-badge--bypassed';
  return isTroubled ? 'ra-badge--warning' : 'ra-badge--active';
}

/** The denoise card: badge, engine, state and strength. */
function denoiseView(nodeState: NodeBaseState): CardView {
  const node = connection.isOffline ? null : denoiseStore.status?.node;
  const built = Boolean(node && node.health !== 'not_built');
  const engine = denoiseEngineName(node?.engine || String(nodeState.model ?? 'auto'));
  const troubled = node?.health === 'dry' || node?.health === 'fault' || node?.health === 'missing_model';
  const resting = node?.health === 'running' && node.asleep;
  const words = node?.health ? DENOISE_CARD_WORDS[node.health] : null;
  const liveStatus = resting ? 'Resting' : words?.status;
  return {
    badge: words?.badge ?? '--',
    badgeClass: denoiseBadgeClass(Boolean(nodeState.bypassed) || !built, troubled),
    badgeId: 'ra-stat-denoise-badge',
    rows: [
      { label: 'Model:', value: engine, id: 'ra-stat-denoise-model' },
      { label: 'Status:', value: liveStatus ?? '--', id: 'ra-stat-denoise-state' },
      { label: 'Strength:', value: denoiseStrengthText(nodeState.limit), id: 'ra-stat-denoise-limit' },
    ],
  };
}

/** The badge of the speech gate as it is set. */
function speechGateBadge(nodeState: NodeBaseState): string {
  if (nodeState.bypassed) return 'BYPASS';
  return settingsOf('speech_gate', nodeState).gateMode === 'observe' ? 'OBSERVE' : 'VAD';
}

/** Badge and colour of the output: whether the voice reaches a virtual input. */
function outputBadge(destination?: string | null): Pick<CardView, 'badge' | 'badgeClass'> {
  const isStreaming = !connection.isOffline && outputRouting.master?.state === 'streaming';
  if (destination && isStreaming) return { badge: 'VIRTUAL IN', badgeClass: 'ra-badge--active' };
  return { badge: destination ? 'NOT CONNECTED' : 'NO STREAM', badgeClass: '' };
}

/** The first two words of a device name, as the cards show it. */
function shortDeviceName(name: unknown): string {
  return typeof name === 'string' && name.trim() ? name.trim().split(' ').slice(0, 2).join(' ') : 'No Device';
}

/** The card of the microphone. */
function inputView(nodeState: NodeBaseState): CardView {
  return {
    badge: 'SOURCE',
    badgeClass: '',
    rows: [
      { label: 'Device:', value: shortDeviceName(nodeState.dev), id: 'ra-stat-input-dev' },
      savedRow('Microphone gain:', 'ra-stat-input-trim', nodeState),
    ],
    meter: { kind: 'level', percent: 0 },
  };
}

/** The card of the reference microphone. */
function ancInputView(nodeState: NodeBaseState): CardView {
  const delay = num(nodeState.delayComp);
  return {
    badge: 'AUX REF',
    badgeClass: '',
    rows: [
      { label: 'Device:', value: shortDeviceName(nodeState.dev), id: 'ra-stat-ancin-dev' },
      {
        label: 'Distance Delay:',
        value: numberText(delay, { unit: 'ms' }),
        extra: ` (~${Math.round(delay * AncUiConstants.SOUND_CM_PER_MS)}cm)`,
        id: 'ra-stat-ancin-delay',
      },
      savedRow('Trim:', 'ra-stat-ancin-trim', nodeState),
    ],
  };
}

/** The card of the noise canceller that works from the reference microphone. */
function ancFilterView(nodeState: NodeBaseState): CardView {
  return {
    badge: '2-IN · 1-OUT',
    badgeClass: '',
    rows: [
      { label: 'Inputs:', value: 'Main + Ref', color: 'var(--status-amber)' },
      savedRow('Cancellation:', 'ra-stat-anc-depth', nodeState),
    ],
  };
}

/** The card of the noise gate. */
function gateView(nodeState: NodeBaseState): CardView {
  const lookahead = num(nodeState.lookaheadMs);
  return {
    badge: nodeState.bypassed ? 'BYPASS' : 'ACTIVE',
    badgeClass: nodeState.bypassed ? 'ra-badge--bypassed' : 'ra-badge--active',
    badgeId: 'ra-stat-gate-badge',
    rows: [
      savedRow('Threshold:', 'ra-stat-gate-thresh', nodeState),
      savedRow('Release:', 'ra-stat-gate-rel', nodeState),
      {
        label: 'Look-ahead:',
        value: lookahead > 0 ? `${lookahead} ms` : 'Off',
        id: 'ra-stat-gate-lookahead',
      },
    ],
  };
}

/** The card of the speech gate. */
function speechGateView(nodeState: NodeBaseState): CardView {
  return {
    badge: speechGateBadge(nodeState),
    badgeClass: nodeState.bypassed ? 'ra-badge--bypassed' : 'ra-badge--active',
    badgeId: 'ra-stat-sgate-badge',
    rows: [
      savedRow('Detector:', 'ra-stat-sgate-backend', nodeState),
      savedRow('Look-ahead:', 'ra-stat-sgate-lookahead', nodeState),
    ],
    meter: { kind: 'gate', open: nodeState.bypassed ? true : null },
  };
}

/** The card of the high-pass filter. */
function hpfView(nodeState: NodeBaseState): CardView {
  return {
    badge: `${nodeState.cutoff} Hz`,
    badgeClass: 'ra-badge--active',
    badgeId: 'ra-stat-hpf-badge',
    rows: [
      savedRow('Cutoff:', 'ra-stat-hpf-cutoff', nodeState),
      savedRow('Slope:', 'ra-stat-hpf-slope', nodeState),
    ],
  };
}

/** The card of the compressor. */
function compView(nodeState: NodeBaseState): CardView {
  return {
    badge: `${num(CompressorMacroUiMapper.running(nodeState).ratio).toFixed(1)}:1`,
    badgeClass: 'ra-badge--active',
    badgeId: 'ra-stat-comp-badge',
    rows: [
      savedRow('Threshold:', 'ra-stat-comp-thresh', nodeState),
      savedRow('Makeup:', 'ra-stat-comp-makeup', nodeState),
    ],
  };
}

/** The card of the equalizer. */
function eqView(nodeState: NodeBaseState): CardView {
  const gainCount = Array.isArray(nodeState.gains) ? nodeState.gains.length : 10;
  const count = num(nodeState.bandCount) || gainCount;
  return {
    badge: `${count}-BAND`,
    badgeClass: 'ra-badge--accent',
    badgeId: 'ra-stat-eq-badge',
    rows: [
      { label: 'Bands:', value: `${count} Bands`, id: 'ra-stat-eq-bands' },
      { label: 'Preset:', value: eqPresetName(nodeState._activePreset) },
    ],
  };
}

/** The card of the limiter. */
function limiterView(nodeState: NodeBaseState): CardView {
  return {
    badge: numberText(num(nodeState.ceiling), { unit: 'dB' }),
    badgeClass: '',
    badgeId: 'ra-stat-lim-badge',
    badgeColor: 'var(--text-danger)',
    rows: [
      savedRow('Ceiling:', 'ra-stat-lim-ceil', nodeState),
      savedRow('Release:', 'ra-stat-lim-rel', nodeState),
    ],
  };
}

/** The card of the output. */
function outputView(nodeState: NodeBaseState): CardView {
  const dest = outputRouting.masterDevice;
  return {
    ...outputBadge(dest),
    rows: [
      { label: 'Destination:', value: dest ? dest.split(' (')[0] : 'None' },
      savedRow('Master Out:', 'ra-stat-out-gain', nodeState),
    ],
    meter: { kind: 'level', percent: 0 },
  };
}

const CARD_VIEWS: Record<NodeId, CardBuilder> = {
  input: inputView,
  anc_input: ancInputView,
  anc_filter: ancFilterView,
  aec: aecView,
  gate: gateView,
  speech_gate: speechGateView,
  denoise: denoiseView,
  hpf: hpfView,
  comp: compView,
  eq: eqView,
  limiter: limiterView,
  output: outputView,
};

/** What the graph card of a node shows. */
export function buildCardView(type: NodeId, nodeState: NodeBaseState): CardView {
  return CARD_VIEWS[type](nodeState);
}

/** The card with one of its rows changed. */
function withRow(view: CardView, id: string, change: Partial<CardRow>): CardView {
  return { ...view, rows: view.rows.map((row) => (row.id === id ? { ...row, ...change } : row)) };
}

/** The echo card shows how much echo is cancelled now. */
function aecLive(view: CardView, _nodeState: NodeBaseState, telem: TelemetryPacket): CardView {
  const reading = aecReading(telem);
  if (!reading || reading.isIdle) return withRow(view, 'ra-stat-aec-erle', { value: 'Idle' });
  if (reading.erleDb === null) return view;
  return withRow(view, 'ra-stat-aec-erle', { value: numberText(reading.erleDb, { unit: 'dB' }) });
}

/** The badge of the noise gate follows the gate. */
function gateLive(view: CardView, nodeState: NodeBaseState, telem: TelemetryPacket): CardView {
  if (!telem.node_metrics?.gate) return view;
  if (nodeState.bypassed) return { ...view, badge: 'BYPASS' };
  const { state } = readGate(nodeCustomMetrics(telem, 'gate') ?? {});
  return { ...view, badge: state ? GATE_STATE_LOOKS[state].badge : view.badge };
}

/** The detector that really runs, marked when it stands in for a missing model (KD-016). */
function liveDetector(
  nodeState: NodeBaseState,
  active: string,
  isModelMissing: boolean,
): Partial<CardRow> {
  const name = detectorName(active);
  const chosen = settingsOf('speech_gate', nodeState).backend;
  if (chosen === 'heuristic' || !isModelMissing) return { value: name };
  return { value: `${name} (fallback)`, color: 'var(--status-amber)' };
}

/** The card that says whether the gate is open. */
function withSpeech(view: CardView, isSpeaking: boolean, gateMode: SpeechGateMode): CardView {
  const meter: CardMeter = { kind: 'gate', open: isSpeaking };
  return { ...view, badge: SPEECH_GATE_WORDS[gateMode][isSpeaking ? 'ACTIVE' : 'SILENT'], meter };
}

/** The speech gate card names the running detector and what it hears now. */
function speechGateLive(view: CardView, nodeState: NodeBaseState, telem: TelemetryPacket): CardView {
  if (!telem.node_metrics?.speech_gate || nodeState.bypassed) return view;
  const reading = readSpeechGate(nodeCustomMetrics(telem, 'speech_gate') ?? {});
  const detector = reading.backend ? liveDetector(nodeState, reading.backend, reading.isModelMissing) : null;
  const named = detector ? withRow(view, 'ra-stat-sgate-backend', detector) : view;
  const heard = reading.isActive === null ? named : withSpeech(named, reading.isActive, settingsOf('speech_gate', nodeState).gateMode);
  return reading.hasFault ? { ...heard, badge: 'PROBLEM' } : heard;
}

/** The level bar of the input or output card follows the peak. */
function levelLive(side: LevelSide): CardOverlay {
  return (view, _nodeState, telem) => {
    const meter: CardMeter = { kind: 'level', percent: levelPercent(peakDbfs(telem, side)) };
    return { ...view, meter };
  };
}

const LIVE_CARDS: Partial<Record<NodeId, CardOverlay>> = {
  input: levelLive('input'),
  aec: aecLive,
  gate: gateLive,
  speech_gate: speechGateLive,
  output: levelLive('output'),
};

/** The card of a node with the values of the latest telemetry laid over it. */
export function applyTelemetryToCard(
  type: NodeId,
  view: CardView,
  nodeState: NodeBaseState,
  telem: TelemetryPacket | null,
): CardView {
  const overlay = LIVE_CARDS[type];
  return telem && overlay ? overlay(view, nodeState, telem) : view;
}
