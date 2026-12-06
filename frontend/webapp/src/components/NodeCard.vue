<script setup lang="ts">
import { computed } from 'vue';
import type { NodeBaseState, NodeId, NodeMeta, NodePosition } from '../types/pipeline';

const props = defineProps<{
  meta: NodeMeta;
  state: NodeBaseState;
  position: NodePosition;
  hidden: boolean;
  locked: boolean;
  monitored: boolean;
  faultStatus: 'ok' | 'fault' | 'auto_bypass';
  telemetry?: Record<string, unknown>;
}>();

const emit = defineEmits<{
  (e: 'open-modal', id: NodeId): void;
  (e: 'toggle-monitor', id: NodeId): void;
  (e: 'start-drag', id: NodeId, ev: MouseEvent): void;
  (e: 'pin-down', id: NodeId, pin: string, ev: MouseEvent): void;
  (e: 'pin-up', id: NodeId, pin: string): void;
}>();

const domPrefix = computed(() => props.meta.id.replace(/_/g, '-'));
const statBadgeId = computed(() => `stat-${domPrefix.value}-badge`);

const summaryStats = computed(() => {
  const s = props.state;
  switch (props.meta.id) {
    case 'input': return [{ id: 'stat-input-dev', k: 'Device', v: String(s.dev ?? 'Default').slice(0, 14) }, { id: 'stat-input-trim', k: 'Trim', v: `${Number(s.trim ?? 0).toFixed(1)} dB` }];
    case 'aec': return [{ id: 'stat-aec-mode', k: 'Tail', v: `${s.tailMs ?? 128} ms` }, { id: 'stat-aec-erle', k: 'ERLE', v: `${Number(props.telemetry?.erle_db ?? 0).toFixed(1)} dB` }];
    case 'anc_input': return [{ id: 'stat-ancin-dev', k: 'Ref', v: String(s.dev ?? 'Rear').slice(0, 12) }, { id: 'stat-ancin-delay', k: 'Delay', v: `${s.delayComp ?? 2.5} ms` }];
    case 'anc_filter': return [{ id: 'stat-anc-depth', k: 'Depth', v: `${s.depthDb ?? -18} dB` }, { id: 'stat-anc-match', k: 'Strength', v: `${s.strength ?? 85}%` }];
    case 'gate': return [{ id: 'stat-gate-thresh', k: 'Open', v: `${s.thresh ?? -48} dB` }, { id: 'stat-gate-rel', k: 'Floor', v: `${s.floor ?? -40} dB` }];
    case 'denoise': return [{ id: 'stat-denoise-model', k: 'Engine', v: String(s.model ?? 'RNNoise') }, { id: 'stat-denoise-limit', k: 'Cap', v: `${s.limit ?? 28} dB` }];
    case 'hpf': return [{ id: 'stat-hpf-cutoff', k: 'Cutoff', v: `${s.cutoff ?? 85} Hz` }, { id: 'stat-hpf-slope', k: 'Slope', v: String(s.slope ?? '18 dB/oct') }];
    case 'comp': return [{ id: 'stat-comp-thresh', k: 'Ratio', v: `${s.ratio ?? 3.5}:1` }, { id: 'stat-comp-makeup', k: 'Makeup', v: `${s.makeup ?? 2.5} dB` }];
    case 'eq': return [{ id: 'stat-eq-bands', k: 'Bands', v: `${s.bandCount ?? 10}` }, { id: 'stat-eq-curve', k: 'Curve', v: String(s.curveType ?? 'bezier') }];
    case 'limiter': return [{ id: 'stat-lim-ceil', k: 'Ceiling', v: `${s.ceiling ?? -1.0} dB` }, { id: 'stat-lim-rel', k: 'Rel', v: `${s.release ?? 35} ms` }];
    case 'output': return [{ id: 'stat-out-gain', k: 'Gain', v: `${Number(s.gain ?? 0).toFixed(1)} dB` }, { id: 'stat-out-cap', k: 'Cap', v: `${s.outputCap ?? 0} dB` }];
  }
});
</script>

<template>
  <div
    :id="meta.domId"
    class="ra-node-card"
    :class="{
      'is-hidden': hidden,
      'is-bypassed': state.bypassed,
      'is-monitored': monitored,
      'is-faulted': faultStatus !== 'ok',
      'is-locked': locked,
    }"
    :style="{ left: `${position.x}px`, top: `${position.y}px` }"
    @mousedown="emit('start-drag', meta.id, $event)"
    @dblclick="emit('open-modal', meta.id)"
  >
    <div
      v-if="meta.id !== 'input' && meta.id !== 'anc_input'"
      class="ra-node-pin is-in"
      title="Main Input"
      @mouseup.stop="emit('pin-up', meta.id, meta.id === 'anc_filter' ? 'pin-in-main' : 'pin-in')"
    />
    <div
      v-if="meta.id === 'anc_filter'"
      class="ra-node-pin is-in-anc"
      title="ANC Reference Input"
      @mouseup.stop="emit('pin-up', meta.id, 'pin-in-anc')"
    />
    <div
      v-if="meta.id !== 'output'"
      class="ra-node-pin is-out"
      title="Output — drag to connect"
      @mousedown.stop="emit('pin-down', meta.id, 'pin-out', $event)"
    />

    <div class="ra-node-card__header" :style="{ borderTop: `2px solid ${meta.accentColor}` }">
      <span class="ra-node-card__title" @click.stop="emit('open-modal', meta.id)">{{ meta.title }}</span>
      <div class="ra-node-card__actions">
        <span v-if="faultStatus !== 'ok'" class="ra-node-fault-badge">{{ faultStatus === 'auto_bypass' ? 'AUTO-BYPASS' : 'FAULT' }}</span>
        <span :id="statBadgeId" class="ra-text-dim">{{ state.bypassed ? 'BYP' : 'ON' }}</span>
        <button
          :id="`mon-btn-${meta.id}`"
          type="button"
          class="ra-node-monitor-btn"
          :class="{ 'is-active': monitored }"
          :data-node="meta.id"
          title="Audition up to this node"
          @click.stop="emit('toggle-monitor', meta.id)"
        >
          🎧
        </button>
      </div>
    </div>

    <div class="ra-node-card__body" @click="emit('open-modal', meta.id)">
      <div v-for="row in summaryStats" :key="row.id" class="ra-node-card__row">
        <span>{{ row.k }}</span>
        <span :id="row.id" class="ra-node-card__stat">{{ row.v }}</span>
      </div>
    </div>
  </div>
</template>
