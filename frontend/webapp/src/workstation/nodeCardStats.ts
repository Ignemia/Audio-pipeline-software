// Badge text and class and the parameter rows of each canvas node, derived from the
// committed node state.
import { denoiseEngineName, denoiseStrengthText } from '../constants/denoiseConstants';
import { AecUiConstants } from '../constants/dspUiConstants';
import type { NodeBaseState, NodeId } from '../types/pipeline';
import { num } from './apiValues';
import { denoiseStore, type DenoiseHealth } from './denoiseApi';
import { eqPresetName } from './eqPresets';
import { withMinusSign } from './minusSign';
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

const LEVEL_FLOOR_DBFS = -80.0;

/** Same peak source and -80..0 dBFS scale as the popup IoLiveMeter. */
function levelPercent(telem: Record<string, unknown>, key: 'input' | 'output'): number {
  const map = (telem.node_metrics as Record<string, Record<string, unknown>>) || {};
  const nodeMetrics = map[key] || {};
  const fallback = telem[`${key}_peak_dbfs`];
  const peakDb = typeof nodeMetrics.peak_dbfs === 'number' ? nodeMetrics.peak_dbfs : typeof fallback === 'number' ? fallback : -120.0;
  return Math.max(0, Math.min(100, ((peakDb - LEVEL_FLOOR_DBFS) / -LEVEL_FLOOR_DBFS) * 100));
}

/** One decimal place, as shown on a card. */
const fixed = (value: number): string => withMinusSign(value.toFixed(1));

/** A number with its plus sign. */
const signed = (value: number): string => `${value > 0 ? '+' : ''}${fixed(value)}`;

/** The card of the echo canceller. */
function aecView(nodeState: NodeBaseState): CardView {
  const loopOn = nodeState.cancelSpeakerLoop !== false;
  const revOn = Boolean(nodeState.dereverbEnabled);
  const badge = loopOn && revOn ? 'AEC+REV' : loopOn ? 'AEC' : revOn ? 'DEREV' : 'IDLE';
  const mode = loopOn && revOn ? 'Loop + Room' : loopOn ? 'Speaker Loop' : revOn ? 'Dereverb Only' : 'Standby';
  return {
    badge,
    badgeClass: 'ra-badge-active',
    badgeId: 'stat-aec-badge',
    rows: [
      { label: 'Mode:', value: mode, id: 'stat-aec-mode' },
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
  const engine = node?.engine ? denoiseEngineName(node.engine) : denoiseEngineName(String(nodeState.model ?? 'auto'));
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

/** What the graph card of a node shows. */
export function buildCardView(type: NodeId, nodeState: NodeBaseState): CardView {
  switch (type) {
    case 'input': {
      const dev = typeof nodeState.dev === 'string' && nodeState.dev.trim() ? nodeState.dev.trim().split(' ').slice(0, 2).join(' ') : 'No Device';
      return {
        badge: 'SOURCE',
        badgeClass: '',
        rows: [
          { label: 'Device:', value: dev, id: 'stat-input-dev' },
          { label: 'Gain Trim:', value: `${signed(num(nodeState.trim))} dB`, id: 'stat-input-trim' },
        ],
        meter: { kind: 'level', percent: 0 },
      };
    }
    case 'anc_input': {
      const dev = String(nodeState.dev ?? '');
      const delay = num(nodeState.delayComp);
      return {
        badge: 'AUX REF',
        badgeClass: '',
        rows: [
          { label: 'Device:', value: `${dev.split(' ')[0]} ${dev.split(' ')[1] || ''}`, id: 'stat-ancin-dev' },
          { label: 'Distance Delay:', value: `${fixed(delay)} ms`, extra: ` (~${Math.round(delay * 34.3)}cm)`, id: 'stat-ancin-delay' },
          { label: 'Trim:', value: `${signed(num(nodeState.trim))} dB`, id: 'stat-ancin-trim' },
        ],
      };
    }
    case 'anc_filter':
      return {
        badge: '2-IN · 1-OUT',
        badgeClass: '',
        rows: [
          { label: 'Inputs:', value: 'Main + Ref', color: 'var(--status-amber)' },
          { label: 'Cancellation:', value: `${fixed(num(nodeState.depthDb))} dB`, id: 'stat-anc-depth' },
          { label: 'Phase Match:', value: `${Math.round(num(nodeState.strength) * 0.95 + 4)}% Aligned`, id: 'stat-anc-match' },
        ],
      };
    case 'aec':
      return aecView(nodeState);
    case 'gate':
      return {
        badge: nodeState.bypassed ? 'BYPASS' : 'ACTIVE',
        badgeClass: nodeState.bypassed ? 'ra-badge-bypassed' : 'ra-badge-active',
        badgeId: 'stat-gate-badge',
        rows: [
          { label: 'Threshold:', value: `${fixed(num(nodeState.thresh))} dB`, id: 'stat-gate-thresh' },
          { label: 'Release:', value: `${nodeState.release} ms`, id: 'stat-gate-rel' },
          { label: 'Pre-Open:', value: num(nodeState.lookaheadMs) > 0 ? `${num(nodeState.lookaheadMs)} ms` : 'Off', id: 'stat-gate-lookahead' },
        ],
      };
    case 'speech_gate':
      return {
        badge: nodeState.bypassed ? 'BYPASS' : nodeState.gateMode === 'observe' ? 'OBSERVE' : 'VAD',
        badgeClass: nodeState.bypassed ? 'ra-badge-bypassed' : 'ra-badge-active',
        badgeId: 'stat-sgate-badge',
        rows: [
          { label: 'Detector:', value: nodeState.backend === 'heuristic' ? 'Heuristic' : nodeState.backend === 'resonant_cnn' ? 'ResonantVAD' : 'Silero', id: 'stat-sgate-backend' },
          { label: 'Lookahead:', value: `${num(nodeState.lookaheadMs, 120)} ms`, id: 'stat-sgate-lookahead' },
        ],
        meter: { kind: 'gate', open: nodeState.bypassed ? true : null },
      };
    case 'denoise':
      return denoiseView(nodeState);
    case 'hpf':
      return {
        badge: `${nodeState.cutoff} Hz`,
        badgeClass: 'ra-badge-active',
        badgeId: 'stat-hpf-badge',
        rows: [
          { label: 'Cutoff:', value: `${nodeState.cutoff} Hz`, id: 'stat-hpf-cutoff' },
          { label: 'Slope:', value: String(nodeState.slope), id: 'stat-hpf-slope' },
        ],
      };
    case 'comp':
      return {
        badge: `${num(nodeState.ratio).toFixed(1)}:1`,
        badgeClass: 'ra-badge-active',
        badgeId: 'stat-comp-badge',
        rows: [
          { label: 'Threshold:', value: `${fixed(num(nodeState.thresh))} dB`, id: 'stat-comp-thresh' },
          { label: 'Makeup:', value: `+${fixed(num(nodeState.makeup))} dB`, id: 'stat-comp-makeup' },
        ],
      };
    case 'eq': {
      const count = num(nodeState.bandCount) || (Array.isArray(nodeState.gains) ? nodeState.gains.length : 10);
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
    case 'limiter':
      return {
        badge: `${fixed(num(nodeState.ceiling))} dB`,
        badgeClass: '',
        badgeId: 'stat-lim-badge',
        badgeColor: 'var(--text-danger)',
        rows: [
          { label: 'Ceiling:', value: `${fixed(num(nodeState.ceiling))} dBFS`, id: 'stat-lim-ceil' },
          { label: 'Release:', value: `${nodeState.release} ms`, id: 'stat-lim-rel' },
        ],
      };
    case 'output': {
      const outGain = typeof nodeState.gain === 'number' ? nodeState.gain : typeof nodeState.trim === 'number' ? nodeState.trim : 0.0;
      const cap = typeof nodeState.outputCap === 'number' && nodeState.outputCap < 0 ? ` · Cap ${fixed(nodeState.outputCap)}` : '';
      const dest = outputRouting.masterDevice;
      const live = Boolean(dest) && outputRouting.master?.state === 'streaming';
      return {
        badge: live ? 'VIRTUAL IN' : dest ? 'NOT CONNECTED' : 'NO STREAM',
        badgeClass: live ? 'ra-badge-active' : '',
        rows: [
          { label: 'Destination:', value: dest ? dest.split(' (')[0] : 'None' },
          { label: 'Master Out:', value: `${signed(outGain)} dB${cap}`, id: 'stat-out-gain' },
        ],
        meter: { kind: 'level', percent: 0 },
      };
    }
    default:
      return { badge: '', badgeClass: '', rows: [] };
  }
}

/** Lays the values of the latest telemetry over the card of a node. */
export function applyTelemetryToCard(type: NodeId, view: CardView, nodeState: NodeBaseState, telem: Record<string, unknown> | null): CardView {
  if (!telem) return view;
  const metrics = (telem.node_metrics as Record<string, Record<string, unknown>>) || {};
  if (type === 'aec') {
    const custom = ((metrics.aec || {}).custom_metrics as Record<string, unknown>) || {};
    const idle = !custom[AecUiConstants.TELEM_LOOPBACK_ACTIVE] || custom[AecUiConstants.TELEM_STATE] === AecUiConstants.STATE_IDLE;
    const erle = view.rows.find((r) => r.id === 'stat-aec-erle');
    if (erle) {
      if (idle) erle.value = 'Idle';
      else {
        const erleDb = custom[AecUiConstants.TELEM_ERLE_DB];
        if (typeof erleDb === 'number') erle.value = `${fixed(erleDb)} dB`;
      }
    }
  }
  if (type === 'gate' && metrics.gate) {
    if (nodeState.bypassed) view.badge = 'BYPASS';
    else {
      const custom = (metrics.gate.custom_metrics as Record<string, unknown>) || {};
      const gateState = typeof custom.gate_state === 'string' ? custom.gate_state.toUpperCase() : '';
      if (gateState === 'OPEN' || gateState === 'ATTACK') view.badge = 'OPEN';
      else if (gateState === 'HOLD') view.badge = 'HOLD';
      else if (gateState === 'CLOSED' || gateState === 'RELEASE') view.badge = 'GATED';
    }
  }
  if (type === 'input' || type === 'output') view.meter = { kind: 'level', percent: levelPercent(telem, type) };
  if (type === 'speech_gate' && metrics.speech_gate && !nodeState.bypassed) {
    const custom = (metrics.speech_gate.custom_metrics as Record<string, unknown>) || {};
    const active = typeof custom.vad_backend === 'string' ? custom.vad_backend : '';
    const detRow = view.rows.find((r) => r.id === 'stat-sgate-backend');
    if (detRow && active) detRow.value = active === 'heuristic' ? 'Heuristic' : active.startsWith('silero') ? 'Silero' : active === 'resonant_cnn' ? 'ResonantVAD' : active;
    // The chosen detector's model is missing and another one runs instead: say so (KD-016).
    if (detRow && active && nodeState.backend !== 'heuristic' && custom.model_loaded === false) {
      detRow.value = `${detRow.value} (fallback)`;
      detRow.color = 'var(--status-amber)';
    }
    if (custom.vad_fault) view.badge = 'FAULT';
    else if (typeof custom.speech_active === 'boolean') view.badge = custom.speech_active ? 'SPEECH' : 'SILENT';
    if (typeof custom.speech_active === 'boolean') view.meter = { kind: 'gate', open: custom.speech_active };
  }
  return view;
}
