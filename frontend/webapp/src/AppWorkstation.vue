<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue';
import { RaToast } from '@shared/index';
import { workstationApi } from './api/workstationApi';
import GlobalSettingsModal from './components/GlobalSettingsModal.vue';
import NodeModal from './components/NodeModal.vue';
import PipelineCanvas from './components/PipelineCanvas.vue';
import TopRibbon from './components/TopRibbon.vue';
import WorkstationHeader from './components/WorkstationHeader.vue';
import { createDefaultGraphEdges, createDefaultNodePositions, WIN_BOUNDS } from './constants/pipelineDefaults';
import { useWorkstationStore } from './composables/useWorkstationStore';
import type { NodeId } from './types/pipeline';

const store = useWorkstationStore();
const winWidth = ref<number>(WIN_BOUNDS.DEFAULT_W);
const winHeight = ref<number>(WIN_BOUNDS.DEFAULT_H);
const isResizing = ref(false);

const isCompact = computed(() => winWidth.value < 960 || winHeight.value < 580);
const dimensionsLabel = computed(() => {
  let suffix = '';
  if (winWidth.value === WIN_BOUNDS.MIN_W && winHeight.value === WIN_BOUNDS.MIN_H) suffix = ' (Min)';
  else if (winWidth.value === WIN_BOUNDS.MAX_W && winHeight.value === WIN_BOUNDS.MAX_H) suffix = ' (Max)';
  return `${winWidth.value} × ${winHeight.value} px${suffix}`;
});

function setWindowSize(w: number, h: number, skipSync = false): void {
  winWidth.value = Math.max(WIN_BOUNDS.MIN_W, Math.min(WIN_BOUNDS.MAX_W, Math.round(w)));
  winHeight.value = Math.max(WIN_BOUNDS.MIN_H, Math.min(WIN_BOUNDS.MAX_H, Math.round(h)));
  if (!skipSync && store.online.value) {
    void workstationApi.updateLayout({ ui: { width: winWidth.value, height: winHeight.value } });
  }
}

function toggleMaxWindow(): void {
  if (winWidth.value === WIN_BOUNDS.MAX_W && winHeight.value === WIN_BOUNDS.MAX_H) {
    setWindowSize(WIN_BOUNDS.DEFAULT_W, WIN_BOUNDS.DEFAULT_H);
  } else {
    setWindowSize(WIN_BOUNDS.MAX_W, WIN_BOUNDS.MAX_H);
  }
}

function startResize(dir: string, ev: MouseEvent): void {
  ev.preventDefault();
  ev.stopPropagation();
  const startX = ev.clientX;
  const startY = ev.clientY;
  const startW = winWidth.value;
  const startH = winHeight.value;
  isResizing.value = true;

  const onMove = (m: MouseEvent): void => {
    const dx = m.clientX - startX;
    const dy = m.clientY - startY;
    let nextW = startW;
    let nextH = startH;
    if (dir.includes('r')) nextW = startW + dx;
    if (dir.includes('l')) nextW = startW - dx;
    if (dir.includes('b')) nextH = startH + dy;
    if (dir.includes('t')) nextH = startH - dy;
    setWindowSize(nextW, nextH, true);
  };

  const onUp = (): void => {
    isResizing.value = false;
    window.removeEventListener('mousemove', onMove);
    window.removeEventListener('mouseup', onUp);
    if (store.online.value) {
      void workstationApi.updateLayout({ ui: { width: winWidth.value, height: winHeight.value } });
    }
  };

  window.addEventListener('mousemove', onMove);
  window.addEventListener('mouseup', onUp);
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
      :win-width="winWidth"
      :win-height="winHeight"
      :hardware-tier="store.globalState.hardwareTier"
      :dimensions-label="dimensionsLabel"
      @set-size="(w, h) => setWindowSize(w, h)"
      @set-tier="store.setHardwareTier"
    />

    <div id="desktop-viewport" class="ra-desktop-viewport">
      <div
        id="app-window"
        class="ra-app-window"
        :class="{ 'is-compact': isCompact, 'is-resizing': isResizing }"
        :style="{ width: `${winWidth}px`, height: `${winHeight}px` }"
      >
        <div class="ra-resize-handle ra-rh-t" @mousedown="startResize('t', $event)" />
        <div class="ra-resize-handle ra-rh-b" @mousedown="startResize('b', $event)" />
        <div class="ra-resize-handle ra-rh-l" @mousedown="startResize('l', $event)" />
        <div class="ra-resize-handle ra-rh-r" @mousedown="startResize('r', $event)" />
        <div class="ra-resize-handle ra-rh-tl" @mousedown="startResize('tl', $event)" />
        <div class="ra-resize-handle ra-rh-tr" @mousedown="startResize('tr', $event)" />
        <div class="ra-resize-handle ra-rh-bl" @mousedown="startResize('bl', $event)" />
        <div class="ra-resize-handle ra-rh-br" @mousedown="startResize('br', $event)" />

        <div id="window-titlebar" class="ra-window-titlebar">
          <div class="ra-win-title-left">
            <span class="ra-win-app-dot" />
            <span class="ra-win-app-title">ResonantAudio — Vocal Processing Engine</span>
            <span id="win-dim-pill" class="ra-win-dim-pill">{{ winWidth }} × {{ winHeight }}</span>
          </div>
          <div class="ra-win-controls">
            <button type="button" class="ra-win-btn" title="Minimize to Min (720x480)" @click="setWindowSize(720, 480)">🗕</button>
            <button type="button" class="ra-win-btn" title="Toggle Max (1600x900) / Default (1200x800)" @click="toggleMaxWindow">🗖</button>
            <button type="button" class="ra-win-btn ra-win-btn--close" title="Reset to Default (1200x800)" @click="setWindowSize(1200, 800)">✕</button>
          </div>
        </div>

        <div id="app-inner-frame" class="ra-app-inner-frame">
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
            @cycle-tier="store.setHardwareTier"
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
            @reset-wiring="handleResetWiring"
            @open-global="store.globalModalOpen.value = true"
          />
        </div>
      </div>
    </div>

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
