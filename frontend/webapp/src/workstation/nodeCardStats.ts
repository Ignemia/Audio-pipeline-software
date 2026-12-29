// Badge text and class and the parameter rows of each canvas node, derived from the
// committed node state.
import { clampNumber } from '../../../shared/src/types/common.ts';
import { denoiseEngineName, denoiseStrengthText } from '../constants/denoiseConstants';
import { GATE_STATE_LOOKS } from '../constants/gateStates';
import { AecUiConstants, AncUiConstants, LevelMeterUiConstants } from '../constants/dspUiConstants';
import type { GateState, NodeBaseState, NodeId } from '../types/pipeline';
import { num, numOrNull, record, text } from './apiValues';
import { aecWords, detectorName, SAVED_ROW_TEXTS, type SavedValues } from './cardValueTexts';
import type { DenoiseHealth } from './denoiseApi';
import { denoiseStore } from './denoiseStore';
import { eqPresetName } from './eqPresets';
import { isEchoIdle, nodeCustomMetrics } from './liveTelemetry';
import { numberText } from './minusSign';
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

type Telemetry = Record<string, unknown>;
type LevelSide = 'input' | 'output';
type CardBuilder = (nodeState: NodeBaseState) => CardView;
/** Lays the latest telemetry over a card and returns the new card. */
type CardOverlay = (view: CardView, nodeState: NodeBaseState, telem: Telemetry) => CardView;

/** Same peak source and scale as the popup IoLiveMeter. */
function levelPercent(telem: Telemetry, key: LevelSide): number {
  const nodeMetrics = record(record(telem.node_metrics)[key]);
  const overallDb = num(telem[`${key}_peak_dbfs`], LevelMeterUiConstants.NO_LEVEL_DBFS);
  const peakDb = num(nodeMetrics.peak_dbfs, overallDb);
  const floorDb = LevelMeterUiConstants.FLOOR_DBFS;
  return clampNumber(((peakDb - floorDb) / -floorDb) * 100, 0, 100);
}

/** The card of the echo canceller. */
function aecView(nodeState: NodeBaseState): CardView {
  return {
    badge: aecWords(nodeState as unknown as SavedValues).badge,
    badgeClass: 'ra-badge-active',
    badgeId: 'stat-aec-badge',
    rows: [
      savedRow('Mode:', 'stat-aec-mode', nodeState),
      { label: 'ERLE:', value: 'Idle', id: 'stat-aec-erle' },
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
  if (isInactive) return 'ra-badge-bypassed';
  return isTroubled ? 'ra-badge-warning' : 'ra-badge-active';
}

/** The denoise card: badge, engine, state and strength. */
function denoiseView(nodeState: NodeBaseState): CardView {
  const node = denoiseStore.status?.node;
  const built = Boolean(node && node.health !== 'not_built');
  const engine = denoiseEngineName(node?.engine || String(nodeState.model ?? 'auto'));
  const troubled = node?.health === 'dry' || node?.health === 'fault';
  const resting = node?.health === 'running' && node.asleep;
  const words = node?.health ? DENOISE_CARD_WORDS[node.health] : null;
  const liveStatus = resting ? 'Resting' : words?.status;
  return {
    badge: words?.badge ?? '--',
    badgeClass: denoiseBadgeClass(Boolean(nodeState.bypassed) || !built, troubled),
    badgeId: 'stat-denoise-badge',
    rows: [
      { label: 'Engine:', value: engine, id: 'stat-denoise-model' },
      { label: 'Status:', value: liveStatus ?? '--', id: 'stat-denoise-state' },
      { label: 'Strength:', value: denoiseStrengthText(nodeState.limit), id: 'stat-denoise-limit' },
    ],
  };
}

/** The badge of the speech gate as it is set. */
function speechGateBadge(nodeState: NodeBaseState): string {
  if (nodeState.bypassed) return 'BYPASS';
  return nodeState.gateMode === 'observe' ? 'OBSERVE' : 'VAD';
}

/** Badge and colour of the output: whether the voice reaches a virtual input. */
function outputBadge(destination?: string | null): Pick<CardView, 'badge' | 'badgeClass'> {
  const isStreaming = outputRouting.master?.state === 'streaming';
  if (destination && isStreaming) return { badge: 'VIRTUAL IN', badgeClass: 'ra-badge-active' };
  return { badge: destination ? 'NOT CONNECTED' : 'NO STREAM', badgeClass: '' };
}

/** The card of the microphone. */
function inputView(nodeState: NodeBaseState): CardView {
  const dev = typeof nodeState.dev === 'string' ? nodeState.dev.trim() : '';
  const shortName = dev.split(' ').slice(0, 2).join(' ');
  return {
    badge: 'SOURCE',
    badgeClass: '',
    rows: [
      { label: 'Device:', value: shortName || 'No Device', id: 'stat-input-dev' },
      savedRow('Gain Trim:', 'stat-input-trim', nodeState),
    ],
    meter: { kind: 'level', percent: 0 },
  };
}

/** The card of the reference microphone. */
function ancInputView(nodeState: NodeBaseState): CardView {
  const [first, second] = String(nodeState.dev ?? '').split(' ');
  const delay = num(nodeState.delayComp);
  return {
    badge: 'AUX REF',
    badgeClass: '',
    rows: [
      { label: 'Device:', value: `${first} ${second || ''}`, id: 'stat-ancin-dev' },
      {
        label: 'Distance Delay:',
        value: numberText(delay, { unit: 'ms' }),
        extra: ` (~${Math.round(delay * AncUiConstants.SOUND_CM_PER_MS)}cm)`,
        id: 'stat-ancin-delay',
      },
      savedRow('Trim:', 'stat-ancin-trim', nodeState),
    ],
  };
}

/** The card of the noise canceller that works from the reference microphone. */
function ancFilterView(nodeState: NodeBaseState): CardView {
  const perStrength = AncUiConstants.PHASE_MATCH_PCT_PER_STRENGTH;
  const match = num(nodeState.strength) * perStrength + AncUiConstants.PHASE_MATCH_BASE_PCT;
  return {
    badge: '2-IN · 1-OUT',
    badgeClass: '',
    rows: [
      { label: 'Inputs:', value: 'Main + Ref', color: 'var(--status-amber)' },
      savedRow('Cancellation:', 'stat-anc-depth', nodeState),
      { label: 'Phase Match:', value: `${Math.round(match)}% Aligned`, id: 'stat-anc-match' },
    ],
  };
}

/** The card of the noise gate. */
function gateView(nodeState: NodeBaseState): CardView {
  const lookahead = num(nodeState.lookaheadMs);
  return {
    badge: nodeState.bypassed ? 'BYPASS' : 'ACTIVE',
    badgeClass: nodeState.bypassed ? 'ra-badge-bypassed' : 'ra-badge-active',
    badgeId: 'stat-gate-badge',
    rows: [
      savedRow('Threshold:', 'stat-gate-thresh', nodeState),
      savedRow('Release:', 'stat-gate-rel', nodeState),
      {
        label: 'Pre-Open:',
        value: lookahead > 0 ? `${lookahead} ms` : 'Off',
        id: 'stat-gate-lookahead',
      },
    ],
  };
}

/** The card of the speech gate. */
function speechGateView(nodeState: NodeBaseState): CardView {
  return {
    badge: speechGateBadge(nodeState),
    badgeClass: nodeState.bypassed ? 'ra-badge-bypassed' : 'ra-badge-active',
    badgeId: 'stat-sgate-badge',
    rows: [
      savedRow('Detector:', 'stat-sgate-backend', nodeState),
      savedRow('Lookahead:', 'stat-sgate-lookahead', nodeState),
    ],
    meter: { kind: 'gate', open: nodeState.bypassed ? true : null },
  };
}

/** The card of the high-pass filter. */
function hpfView(nodeState: NodeBaseState): CardView {
  return {
    badge: `${nodeState.cutoff} Hz`,
    badgeClass: 'ra-badge-active',
    badgeId: 'stat-hpf-badge',
    rows: [
      savedRow('Cutoff:', 'stat-hpf-cutoff', nodeState),
      savedRow('Slope:', 'stat-hpf-slope', nodeState),
    ],
  };
}

/** The card of the compressor. */
function compView(nodeState: NodeBaseState): CardView {
  return {
    badge: `${num(nodeState.ratio).toFixed(1)}:1`,
    badgeClass: 'ra-badge-active',
    badgeId: 'stat-comp-badge',
    rows: [
      savedRow('Threshold:', 'stat-comp-thresh', nodeState),
      savedRow('Makeup:', 'stat-comp-makeup', nodeState),
    ],
  };
}

/** The card of the equalizer. */
function eqView(nodeState: NodeBaseState): CardView {
  const gainCount = Array.isArray(nodeState.gains) ? nodeState.gains.length : 10;
  const count = num(nodeState.bandCount) || gainCount;
  return {
    badge: `${count}-BAND`,
    badgeClass: 'ra-badge-accent',
    badgeId: 'stat-eq-badge',
    rows: [
      { label: 'Bands:', value: `${count} Bands`, id: 'stat-eq-bands' },
      { label: 'Curve:', value: eqPresetName(nodeState._activePreset) },
    ],
  };
}

/** The card of the limiter. */
function limiterView(nodeState: NodeBaseState): CardView {
  return {
    badge: numberText(num(nodeState.ceiling), { unit: 'dB' }),
    badgeClass: '',
    badgeId: 'stat-lim-badge',
    badgeColor: 'var(--text-danger)',
    rows: [
      savedRow('Ceiling:', 'stat-lim-ceil', nodeState),
      savedRow('Release:', 'stat-lim-rel', nodeState),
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
      savedRow('Master Out:', 'stat-out-gain', nodeState),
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
function aecLive(view: CardView, _nodeState: NodeBaseState, telem: Telemetry): CardView {
  const custom = nodeCustomMetrics(telem, 'aec') ?? {};
  if (isEchoIdle(custom)) return withRow(view, 'stat-aec-erle', { value: 'Idle' });
  const erleDb = numOrNull(custom[AecUiConstants.TELEM_ERLE_DB]);
  if (erleDb === null) return view;
  return withRow(view, 'stat-aec-erle', { value: numberText(erleDb, { unit: 'dB' }) });
}

/** The badge of the noise gate follows the gate. */
function gateLive(view: CardView, nodeState: NodeBaseState, telem: Telemetry): CardView {
  if (!record(telem.node_metrics).gate) return view;
  if (nodeState.bypassed) return { ...view, badge: 'BYPASS' };
  const gateState = text(nodeCustomMetrics(telem, 'gate')?.gate_state).toUpperCase() as GateState;
  return { ...view, badge: GATE_STATE_LOOKS[gateState]?.badge ?? view.badge };
}

/** The detector that really runs, marked when it stands in for a missing model (KD-016). */
function liveDetector(
  nodeState: NodeBaseState,
  active: string,
  isModelMissing: boolean,
): Partial<CardRow> {
  const name = detectorName(active);
  if (nodeState.backend === 'heuristic' || !isModelMissing) return { value: name };
  return { value: `${name} (fallback)`, color: 'var(--status-amber)' };
}

/** The card that says whether speech is heard. */
function withSpeech(view: CardView, isSpeaking: boolean): CardView {
  const meter: CardMeter = { kind: 'gate', open: isSpeaking };
  return { ...view, badge: isSpeaking ? 'SPEECH' : 'SILENT', meter };
}

/** The speech gate card names the running detector and what it hears now. */
function speechGateLive(view: CardView, nodeState: NodeBaseState, telem: Telemetry): CardView {
  if (!record(telem.node_metrics).speech_gate || nodeState.bypassed) return view;
  const custom = nodeCustomMetrics(telem, 'speech_gate') ?? {};
  const active = text(custom.vad_backend);
  const detector = active ? liveDetector(nodeState, active, custom.model_loaded === false) : null;
  const named = detector ? withRow(view, 'stat-sgate-backend', detector) : view;
  const speaking = typeof custom.speech_active === 'boolean' ? custom.speech_active : null;
  const heard = speaking === null ? named : withSpeech(named, speaking);
  return custom.vad_fault ? { ...heard, badge: 'FAULT' } : heard;
}

/** The level bar of the input or output card follows the peak. */
function levelLive(side: LevelSide): CardOverlay {
  return (view, _nodeState, telem) => {
    const meter: CardMeter = { kind: 'level', percent: levelPercent(telem, side) };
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
  telem: Telemetry | null,
): CardView {
  const overlay = LIVE_CARDS[type];
  return telem && overlay ? overlay(view, nodeState, telem) : view;
}
