<script setup lang="ts">
import { computed } from 'vue';
import type { NodeBaseState } from '../../types/pipeline';
import { bridge } from '../../workstation/wsState';
import { nodeCustomMetrics } from './liveTelemetry';

// Live readout of the SpeechGateNode telemetry (SpeechGateTelemetryKeys): probability meter with
// open/close markers, FSM state pill, backend, decision latency and fault / model-missing banners.
const props = defineProps<{ s: NodeBaseState }>();
const pct = (p: number): number => Math.max(0, Math.min(100, p * 100));
const onPct = computed(() => pct(Number(props.s.onThresh ?? 0.5)).toFixed(1));
const offPct = computed(() => pct(Number(props.s.offThresh ?? 0.35)).toFixed(1));

const live = computed(() => {
  const m = nodeCustomMetrics(bridge.latestTelemetry, 'speech_gate');
  if (!m) return null;
  const num = (v: unknown): number | null => (typeof v === 'number' && Number.isFinite(v) ? v : null);
  return {
    prob: num(m.speech_probability) ?? 0,
    active: Boolean(m.speech_active),
    state: typeof m.vad_state === 'string' ? m.vad_state : 'SILENT',
    backend: typeof m.vad_backend === 'string' ? m.vad_backend : '',
    latencyMs: num(m.vad_decision_latency_ms),
    inferUs: num(m.vad_inference_us),
    fault: Boolean(m.vad_fault),
    modelLoaded: m.model_loaded !== false,
    warmup: num(m.warmup_remaining) ?? 0,
    clipRisk: Boolean(m.onset_clip_risk),
  };
});

const stateClasses = computed(() => {
  const l = live.value;
  if (!l) return {};
  return {
    'ra-state-open': !l.fault && l.state === 'ACTIVE',
    'ra-state-hold': !l.fault && l.state === 'ONSET_DEBOUNCE',
    'ra-state-release': !l.fault && l.state === 'HANGOVER',
    'ra-state-closed': l.fault || l.state === 'SILENT',
  };
});

const pillText = computed(() => {
  const l = live.value;
  if (!l) return 'IDLE';
  if (l.fault) return 'FAULT';
  if (l.warmup > 0) return 'WARM-UP';
  return l.state === 'ONSET_DEBOUNCE' ? 'ONSET' : l.state;
});
</script>

<template>
  <div class="ra-gate-live-meter-card">
    <div class="ra-gate-live-header">
      <span>Live Speech Probability</span>
      <span id="sgate-live-prob" style="font-family:var(--font-mono); color:var(--text-muted);">{{ live ? `p = ${live.prob.toFixed(2)}` : 'p = --' }}</span>
      <span id="sgate-live-backend" style="font-family:var(--font-mono); color:var(--text-dim);">{{ live && live.backend ? live.backend : '--' }}</span>
      <span id="sgate-live-state" class="ra-gate-state-pill" :class="stateClasses">{{ pillText }}</span>
    </div>
    <div class="ra-gate-live-track">
      <div id="sgate-live-bar" class="ra-gate-live-fill" :style="live ? { width: `${pct(live.prob).toFixed(1)}%` } : undefined"></div>
      <div class="ra-gate-close-marker" :style="{ left: `${offPct}%` }" title="Close Threshold (probability)"></div>
      <div class="ra-gate-thresh-marker" :style="{ left: `${onPct}%` }" title="Open Threshold (probability)"></div>
    </div>
    <div class="ra-gate-live-foot">
      <span>Decision latency: <strong id="sgate-live-latency">{{ live && live.latencyMs !== null ? `${live.latencyMs.toFixed(1)} ms` : '-- ms' }}</strong></span>
      <span>Inference: <strong id="sgate-live-infer">{{ live && live.inferUs !== null ? `${Math.round(live.inferUs)} µs` : '-- µs' }}</strong></span>
    </div>
    <div v-if="live && live.fault" class="ra-aec-loop-warning" style="margin-top:8px;">
      ⚠️ Speech detector fault: the gate follows its fail policy ({{ s.failPolicy === 'fail_closed' ? 'muted' : 'passing audio' }}). Reset by toggling bypass or restarting audio.
    </div>
    <div v-else-if="live && !live.modelLoaded && s.backend !== 'heuristic'" class="ra-aec-loop-warning" style="margin-top:8px;">
      ℹ️ Silero model not loaded, so the heuristic detector is in use. Install <code>onnxruntime</code> and run <code>py tools/model_fetcher/__init__.py</code>.
    </div>
    <div v-else-if="live && live.clipRisk" class="ra-aec-loop-warning" style="margin-top:8px;">
      ⚠️ Detector decides later than the lookahead: word onsets may be clipped. Increase Lookahead.
    </div>
  </div>
</template>
