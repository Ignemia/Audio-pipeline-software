<script setup lang="ts">
import { computed, ref } from 'vue';
import { RaModal } from '@shared/index';
import { NODE_CATALOG_META } from '../constants/pipelineDefaults';
import { getPresetsForNode } from '../constants/presets';
import type { AudioDeviceItem, ConfigMode, HardwareTier, NodeBaseState, NodeId } from '../types/pipeline';
import NodePanelDynamics from './NodePanelDynamics.vue';
import NodePanelFiltering from './NodePanelFiltering.vue';
import NodePanelIoAecAnc from './NodePanelIoAecAnc.vue';

const props = defineProps<{
  nodeId: NodeId | null;
  tempState: NodeBaseState | null;
  globalMode: ConfigMode;
  hardwareTier: HardwareTier;
  inputDevices: AudioDeviceItem[];
  playbackOutputs: AudioDeviceItem[];
  loopbackDevices: AudioDeviceItem[];
  echoBurstPlaying: boolean;
  recordingActive: boolean;
  keepAecOnMonitor: boolean;
  telemetry?: Record<string, unknown>;
}>();

const emit = defineEmits<{
  (e: 'close'): void;
  (e: 'apply'): void;
  (e: 'param-change'): void;
  (e: 'input-mic-change', name: string): void;
  (e: 'toggle-echo-burst'): void;
  (e: 'sync-loopback', deviceId: string, enabled: boolean): void;
  (e: 'toggle-keep-aec', enabled: boolean): void;
  (e: 'calibrate-gate'): void;
  (e: 'toggle-record'): void;
}>();

const localMode = ref<ConfigMode>(props.tempState?.mode ?? props.globalMode);
const meta = computed(() => (props.nodeId ? NODE_CATALOG_META[props.nodeId] : null));
const presets = computed(() => (props.nodeId ? getPresetsForNode(props.nodeId) : {}));

function applyPreset(key: string): void {
  if (!props.tempState || !key || !presets.value[key]) return;
  Object.assign(props.tempState, presets.value[key].values);
  props.tempState._activePreset = key;
  emit('param-change');
}
</script>

<template>
  <RaModal
    :open="Boolean(nodeId && tempState)"
    :title="meta?.title ?? 'Node'"
    modal-id="node-modal"
    panel-id="node-modal-window"
    title-id="popup-node-title"
    @close="emit('close')"
  >
    <template #header-extra>
      <div id="popup-mode-toggle" class="ra-flex-row">
        <button id="btn-mode-basic" type="button" class="ra-btn ra-btn--sm" :class="{ 'ra-btn--primary': localMode === 'basic' }" @click="localMode = 'basic'">Basic</button>
        <button id="btn-mode-adv" type="button" class="ra-btn ra-btn--sm" :class="{ 'ra-btn--primary': localMode === 'adv' }" @click="localMode = 'adv'">Advanced</button>
      </div>
    </template>

    <template #header-actions>
      <button
        v-if="tempState"
        id="popup-bypass-btn"
        type="button"
        class="ra-btn ra-btn--sm"
        :class="{ 'ra-btn--danger': tempState.bypassed }"
        @click="tempState.bypassed = !tempState.bypassed; emit('param-change')"
      >
        {{ tempState.bypassed ? 'Bypassed' : 'Active' }}
      </button>
      <button id="popup-rec-btn" type="button" class="ra-btn ra-btn--sm" :class="{ 'ra-btn--danger': recordingActive }" @click="emit('toggle-record')">
        <span id="popup-rec-label">{{ recordingActive ? 'Stop Rec' : 'Solo Rec' }}</span>
      </button>
      <a id="popup-review-btn" href="review.html" class="ra-btn ra-btn--sm">Review A/B</a>
    </template>

    <div v-if="nodeId && tempState" id="popup-node-body" class="ra-ctrl-stack">
      <div v-if="Object.keys(presets).length > 0" class="ra-preset-bar">
        <span class="ra-text-dim">Preset:</span>
        <select class="ra-field-input" :value="String(tempState._activePreset ?? '')" @change="applyPreset(($event.target as HTMLSelectElement).value)">
          <option value="">Custom / Select Preset</option>
          <option v-for="(p, k) in presets" :key="k" :value="k">{{ p.label }}</option>
        </select>
      </div>

      <NodePanelIoAecAnc
        v-if="['input', 'aec', 'anc_input', 'anc_filter', 'output'].includes(nodeId)"
        :node-id="nodeId"
        :state="tempState"
        :mode="localMode"
        :input-devices="inputDevices"
        :playback-outputs="playbackOutputs"
        :loopback-devices="loopbackDevices"
        :echo-burst-playing="echoBurstPlaying"
        :keep-aec-on-monitor="keepAecOnMonitor"
        :telemetry="telemetry"
        @param-change="emit('param-change')"
        @input-mic-change="emit('input-mic-change', $event)"
        @toggle-echo-burst="emit('toggle-echo-burst')"
        @sync-loopback="(d, e) => emit('sync-loopback', d, e)"
        @toggle-keep-aec="emit('toggle-keep-aec', $event)"
      />

      <NodePanelDynamics
        v-else-if="['gate', 'comp', 'limiter'].includes(nodeId)"
        :node-id="nodeId"
        :state="tempState"
        :mode="localMode"
        :telemetry="telemetry"
        @param-change="emit('param-change')"
        @calibrate-gate="emit('calibrate-gate')"
      />

      <NodePanelFiltering
        v-else
        :node-id="nodeId"
        :state="tempState"
        :mode="localMode"
        :hardware-tier="hardwareTier"
        :telemetry="telemetry"
        @param-change="emit('param-change')"
      />
    </div>

    <template #footer>
      <button type="button" class="ra-btn" @click="emit('close')">Cancel</button>
      <button type="button" class="ra-btn ra-btn--primary" @click="emit('apply')">Apply & Save</button>
    </template>
  </RaModal>
</template>
