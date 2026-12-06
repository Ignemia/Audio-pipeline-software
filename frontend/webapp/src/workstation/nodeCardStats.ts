// Port of legacy updateNodeCardStats + the static node-card markup: badge text/class and
// parameter rows for each canvas node, derived from the committed node state.
import type { HardwareTier, NodeBaseState, NodeId } from '../types/pipeline';

export interface CardRow {
  label: string;
  value: string;
  id?: string;
  color?: string;
}

export interface CardView {
  badge: string;
  badgeClass: string;
  badgeId?: string;
  badgeColor?: string;
  rows: CardRow[];
}

const num = (v: unknown, d = 0): number => (typeof v === 'number' && Number.isFinite(v) ? v : d);
const signed = (v: number): string => `${v > 0 ? '+' : ''}${v.toFixed(1)}`;

function aecView(s: NodeBaseState): CardView {
  const loopOn = s.cancelSpeakerLoop !== false;
  const revOn = Boolean(s.dereverbEnabled);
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

function denoiseView(s: NodeBaseState, hw: HardwareTier): CardView {
  const model = String(s.model ?? 'RNNoise');
  let badgeClass = 'ra-badge-active';
  if (model === 'Off') badgeClass = 'ra-badge-bypassed';
  else if (model === 'DeepFilterNet' && hw === 'budget') badgeClass = 'ra-badge-warning';
  let cpu = '';
  let color = '';
  if (model === 'Off') {
    cpu = '0% CPU';
    color = 'var(--text-dim)';
  } else if (model === 'RNNoise') {
    cpu = hw === 'budget' ? '<1% CPU (Light)' : '<0.5% CPU';
    color = '#4ade80';
  } else if (model === 'DeepFilterNet') {
    if (hw === 'budget') {
      cpu = '⚠️ ~14% CPU (Heavy)';
      color = '#facc15';
    } else if (hw === 'mid') {
      cpu = '~4% CPU (Balanced)';
      color = '#38bdf8';
    } else {
      cpu = '~2% CPU (Optimal)';
      color = '#4ade80';
    }
  } else {
    cpu = '~2% CPU';
  }
  return {
    badge: model,
    badgeClass,
    badgeId: 'stat-denoise-badge',
    rows: [
      { label: 'Engine:', value: model, id: 'stat-denoise-model' },
      { label: 'Load:', value: cpu, id: 'stat-denoise-cpu', color },
      { label: 'Limit:', value: `${s.limit} dB`, id: 'stat-denoise-limit' },
    ],
  };
}

export function buildCardView(type: NodeId, s: NodeBaseState, hw: HardwareTier): CardView {
  switch (type) {
    case 'input': {
      const dev = typeof s.dev === 'string' && s.dev.trim() ? s.dev.trim().split(' ').slice(0, 2).join(' ') : 'Shure MV7';
      return {
        badge: 'SOURCE',
        badgeClass: '',
        rows: [
          { label: 'Device:', value: dev, id: 'stat-input-dev' },
          { label: 'Gain Trim:', value: `${signed(num(s.trim))} dB`, id: 'stat-input-trim' },
        ],
      };
    }
    case 'anc_input': {
      const dev = String(s.dev ?? '');
      const delay = num(s.delayComp);
      return {
        badge: 'AUX REF',
        badgeClass: 'ra-badge-anc',
        rows: [
          { label: 'Device:', value: `${dev.split(' ')[0]} ${dev.split(' ')[1] || ''}`, id: 'stat-ancin-dev' },
          { label: 'Distance Delay:', value: `${delay.toFixed(1)} ms (~${Math.round(delay * 34.3)}cm)`, id: 'stat-ancin-delay' },
          { label: 'Trim:', value: `${signed(num(s.trim))} dB`, id: 'stat-ancin-trim' },
        ],
      };
    }
    case 'anc_filter':
      return {
        badge: '2-IN · 1-OUT',
        badgeClass: 'ra-badge-anc-filter',
        rows: [
          { label: 'Inputs:', value: 'Main + Ref', color: '#f59e0b' },
          { label: 'Cancellation:', value: `${num(s.depthDb).toFixed(1)} dB`, id: 'stat-anc-depth' },
          { label: 'Phase Match:', value: `${Math.round(num(s.strength) * 0.95 + 4)}% Aligned`, id: 'stat-anc-match' },
        ],
      };
    case 'aec':
      return aecView(s);
    case 'gate':
      return {
        badge: s.bypassed ? 'BYPASS' : 'ACTIVE',
        badgeClass: s.bypassed ? 'ra-badge-bypassed' : 'ra-badge-active',
        badgeId: 'stat-gate-badge',
        rows: [
          { label: 'Threshold:', value: `${num(s.thresh).toFixed(1)} dB`, id: 'stat-gate-thresh' },
          { label: 'Release:', value: `${s.release} ms`, id: 'stat-gate-rel' },
        ],
      };
    case 'denoise':
      return denoiseView(s, hw);
    case 'hpf':
      return {
        badge: `${s.cutoff} Hz`,
        badgeClass: 'ra-badge-active',
        badgeId: 'stat-hpf-badge',
        rows: [
          { label: 'Cutoff:', value: `${s.cutoff} Hz`, id: 'stat-hpf-cutoff' },
          { label: 'Slope:', value: String(s.slope), id: 'stat-hpf-slope' },
        ],
      };
    case 'comp':
      return {
        badge: `${num(s.ratio).toFixed(1)}:1`,
        badgeClass: 'ra-badge-active',
        badgeId: 'stat-comp-badge',
        rows: [
          { label: 'Threshold:', value: `${num(s.thresh).toFixed(1)} dB`, id: 'stat-comp-thresh' },
          { label: 'Makeup:', value: `+${num(s.makeup).toFixed(1)} dB`, id: 'stat-comp-makeup' },
        ],
      };
    case 'eq': {
      const count = num(s.bandCount) || (Array.isArray(s.gains) ? s.gains.length : 10);
      return {
        badge: `${count}-BAND`,
        badgeClass: 'ra-badge-accent',
        badgeId: 'stat-eq-badge',
        rows: [
          { label: 'Bands:', value: `${count} Bands`, id: 'stat-eq-bands' },
          { label: 'Curve:', value: 'Vocal Boost' },
        ],
      };
    }
    case 'limiter':
      return {
        badge: `${num(s.ceiling).toFixed(1)} dB`,
        badgeClass: '',
        badgeId: 'stat-lim-badge',
        badgeColor: 'var(--danger)',
        rows: [
          { label: 'Ceiling:', value: `${num(s.ceiling).toFixed(1)} dBFS`, id: 'stat-lim-ceil' },
          { label: 'Release:', value: `${s.release} ms`, id: 'stat-lim-rel' },
        ],
      };
    case 'output': {
      const outGain = typeof s.gain === 'number' ? s.gain : typeof s.trim === 'number' ? s.trim : 0.0;
      const cap = typeof s.outputCap === 'number' && s.outputCap < 0 ? ` · Cap ${s.outputCap.toFixed(1)}` : '';
      return {
        badge: 'DISCORD',
        badgeClass: 'ra-badge-active',
        rows: [
          { label: 'Destination:', value: 'VB-Cable In' },
          { label: 'Master Out:', value: `${signed(outGain)} dB${cap}`, id: 'stat-out-gain' },
        ],
      };
    }
    default:
      return { badge: '', badgeClass: '', rows: [] };
  }
}

// Telemetry overrides applied by the legacy _updatePopupNodeTelemetry on every poll.
export function applyTelemetryToCard(type: NodeId, view: CardView, s: NodeBaseState, telem: Record<string, unknown> | null): CardView {
  if (!telem) return view;
  const metrics = (telem.node_metrics as Record<string, Record<string, unknown>>) || {};
  if (type === 'aec') {
    const custom = ((metrics.aec || {}).custom_metrics as Record<string, unknown>) || {};
    const idle = !custom.loopback_active || custom.aec_state === 'IDLE_NO_REF';
    const erle = view.rows.find((r) => r.id === 'stat-aec-erle');
    if (erle) {
      if (idle) erle.value = 'Idle';
      else if (typeof custom.erle_db === 'number') erle.value = `${custom.erle_db.toFixed(1)} dB`;
    }
  }
  if (type === 'gate' && metrics.gate) {
    if (s.bypassed) view.badge = 'BYPASS';
    else {
      const custom = (metrics.gate.custom_metrics as Record<string, unknown>) || {};
      const g = typeof custom.gate_state === 'string' ? custom.gate_state.toUpperCase() : '';
      if (g === 'OPEN' || g === 'ATTACK') view.badge = 'OPEN';
      else if (g === 'HOLD') view.badge = 'HOLD';
      else if (g === 'CLOSED' || g === 'RELEASE') view.badge = 'GATED';
    }
  }
  return view;
}
