<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue';
import { RaToast } from '@shared/index';
import { workstationApi } from './api/workstationApi';
import GlobalSettingsModal from './components/GlobalSettingsModal.vue';
import NodeModal from './components/NodeModal.vue';
import PipelineCanvas from './components/PipelineCanvas.vue';
import TopRibbon from './components/TopRibbon.vue';
import WorkstationHeader from './components/WorkstationHeader.vue';
import { createDefaultGraphEdges, createDefaultNodePositions } from './constants/pipelineDefaults';
import { useWorkstationStore } from './composables/useWorkstationStore';
import type { NodeId } from './types/pipeline';

const store = useWorkstationStore();
const windowSize = ref<'720' | '1200' | '1600'>('1200');
const dimensionsLabel = ref('1280 × 760');

function handleSetSize(preset: '720' | '1200' | '1600'): void {
  windowSize.value = preset;
  dimensionsLabel.value = preset === '720' ? '1024 × 640' : preset === '1600' ? '1600 × 920' : '1280 × 760';
}

function handleAddNode(id: NodeId): void {
  store.activeNodes.add(id);
  void store.syncFullSettingsSnapshot();
}

function handleConnect(fromId: NodeId, toId: NodeId, toPin: 'pin-in' | 'pin-in-main' | 'pin-in-anc'): void {
  const exists = store.graphEdges.value.some((e) => e.fromNode === fromId && e.toNode === toId && e.toPin === toPin);
  if (exists) return;
  store.graphEdges.value.push({
    id: `edge_${Date.now()}`,
    fromNode: fromId,
    fromPin: 'pin-out',
    toNode: toId,
    toPin,
    isAnc: toPin === 'pin-in-anc' || fromId === 'anc_input',
  });
  void store.syncEdges();
}

function handleRemoveEdge(edgeId: string): void {
  store.graphEdges.value = store.graphEdges.value.filter((e) => e.id !== edgeId);
  void store.syncEdges();
}

function handleResetWiring(): void {
  Object.assign(store.nodePositions, createDefaultNodePositions());
  store.graphEdges.value = createDefaultGraphEdges();
  void store.syncEdges();
  void handleLayoutChanged();
}

async function handleLayoutChanged(): Promise<void> {
  if (!store.online.value) return;
  const posPayload = Object.fromEntries(
    Object.entries(store.nodePositions).map(([k, v]) => [`node-${k.replace(/_/g, '-')}`, v])
  );
  await workstationApi.updateLayout({ node_positions: posPayload });
}

function handleInputMicChange(name: string): void {
  store.globalState.mic = name;
  const matched = store.inputDevices.value.find((d) => d.name === name);
  store.globalState.inputDeviceIndex = matched ? matched.index : null;
  if (store.online.value && matched) {
    void workstationApi.updateGlobal({ input_device_index: matched.index, input_device_name: name });
  }
}

onMounted(() => {
  void store.initWorkstation();
});

onBeforeUnmount(() => {
  store.disposeWorkstation();
});
</script>

<template>
  <div class="ra-app-root ra-workstation">
    <TopRibbon
      :window-size="windowSize"
      :hardware-tier="store.globalState.hardwareTier"
      :dimensions-label="dimensionsLabel"
      @set-size="handleSetSize"
      @set-tier="store.setHardwareTier"
      @reset-wiring="handleResetWiring"
    />

    <WorkstationHeader
      :online="store.online.value"
      :status-text="store.statusText.value"
      :monitor-active="store.monitorActive.value"
      :recording-active="store.recordingActive.value"
      :recording-elapsed-sec="store.recordingElapsedSec.value"
      :recording-count="store.recordingCount.value"
      :environment="store.environment"
      :dsp-health="store.dspHealth.value"
      :audition="store.audition"
      :global-state="store.globalState"
      @toggle-monitor="store.toggleMonitor"
      @toggle-record="store.toggleRecord"
      @reset-audition="store.resetAuditionToMaster"
      @open-global="store.globalModalOpen.value = true"
    />

    <PipelineCanvas
      :node-states="store.nodeStates"
      :positions="store.nodePositions"
      :active-nodes="store.activeNodes"
      :edges="store.graphEdges.value"
      :dsp-health="store.dspHealth.value"
      :telemetry="store.telemetry.value"
      :audition-selected-ids="store.audition.selected_node_ids"
      :is-node-locked="store.isNodeLocked"
      @open-modal="store.openNodeModal"
      @toggle-monitor="store.toggleNodeMonitor"
      @add-node="handleAddNode"
      @connect-nodes="handleConnect"
      @remove-edge="handleRemoveEdge"
      @layout-changed="handleLayoutChanged"
    />

    <NodeModal
      :node-id="store.activeNodeModal.value"
      :temp-state="store.tempNodeState.value"
      :global-mode="store.globalState.appMode"
      :hardware-tier="store.globalState.hardwareTier"
      :input-devices="store.inputDevices.value"
      :playback-outputs="store.playbackOutputs.value"
      :loopback-devices="store.loopbackDevices.value"
      :echo-burst-playing="store.echoBurstPlaying.value"
      :recording-active="store.recordingActive.value"
      :keep-aec-on-monitor="store.keepAecOnMonitor.value"
      :telemetry="store.activeNodeModal.value ? store.telemetry.value[store.activeNodeModal.value] : undefined"
      @close="store.cancelNodeModal"
      @apply="store.applyNodeModal"
      @param-change="store.activeNodeModal.value && store.tempNodeState.value && store.scheduleNodePreview(store.activeNodeModal.value, store.tempNodeState.value)"
      @input-mic-change="handleInputMicChange"
      @toggle-echo-burst="store.toggleAecEchoTestBurst"
      @sync-loopback="store.syncLoopbackDevice"
      @toggle-keep-aec="(v) => (store.keepAecOnMonitor.value = v)"
      @calibrate-gate="store.calibrateGateRoomFloor"
      @toggle-record="store.toggleRecord"
    />

    <GlobalSettingsModal
      :open="store.globalModalOpen.value"
      :global-state="store.globalState"
      :input-devices="store.inputDevices.value"
      :playback-outputs="store.playbackOutputs.value"
      :online="store.online.value"
      :import-report="store.importReport.value"
      @close="store.globalModalOpen.value = false"
      @apply-preset="store.applyOverarchingPreset"
      @save-snapshot="store.syncFullSettingsSnapshot"
      @reset-all="store.resetAllUserSettings"
      @export-settings="store.exportUserSettings"
      @import-file="store.importUserSettingsFile"
      @close-report="store.importReport.value = null"
    />

    <RaToast
      :visible="store.toastState.visible"
      :message="store.toastState.message"
      :variant="store.toastState.variant"
      :link-href="store.toastState.linkHref"
      :link-label="store.toastState.linkLabel"
    />
  </div>
</template>
