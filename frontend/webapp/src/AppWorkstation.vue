<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue';
import AddNodeDropup from './components/AddNodeDropup.vue';
import AddVirtualInputDialog from './components/AddVirtualInputDialog.vue';
import GlobalSettingsModal from './components/GlobalSettingsModal.vue';
import HelpPopover from './components/HelpPopover.vue';
import ImportReportModal from './components/ImportReportModal.vue';
import NodeModal from './components/NodeModal.vue';
import PipelineCanvas from './components/PipelineCanvas.vue';
import ProfilePicker from './components/ProfilePicker.vue';
import TopRibbon from './components/TopRibbon.vue';
import WorkstationHeader from './components/WorkstationHeader.vue';
import { WIN_BOUNDS } from './constants/pipelineDefaults';
import { askOnFirstStart, closeProfiles, profileStore } from './workstation/profilesApi';
import { showSettingsNotice } from './workstation/settingsNotice';
import { disposeBridge, initBridge } from './workstation/wsBridge';
import { cancelGlobalPopup, openGlobalPopup } from './workstation/wsGlobalPopup';
import { setWindowSize, toggleMaxWindow } from './workstation/wsGraph';
import { cancelNodePopup, closeHelp } from './workstation/wsPopup';
import { bridge, ui, windowSize } from './workstation/wsState';
import { syncLayout } from './workstation/wsSync';

const HANDLES: Array<{ dir: string; title: string }> = [
  { dir: 't', title: 'Top' },
  { dir: 'b', title: 'Bottom' },
  { dir: 'l', title: 'Left' },
  { dir: 'r', title: 'Right' },
  { dir: 'tl', title: 'Top-Left' },
  { dir: 'tr', title: 'Top-Right' },
  { dir: 'bl', title: 'Bottom-Left' },
];
const CURSORS: Record<string, string> = {
  t: 'ns-resize', b: 'ns-resize', l: 'ew-resize', r: 'ew-resize',
  tl: 'nwse-resize', br: 'nwse-resize', tr: 'nesw-resize', bl: 'nesw-resize',
};

const isResizing = ref(false);
const isCompact = computed(() => windowSize.width < 960 || windowSize.height < 580);

function startResize(dir: string, ev: MouseEvent): void {
  ev.preventDefault();
  ev.stopPropagation();
  const startX = ev.clientX;
  const startY = ev.clientY;
  const startW = windowSize.width;
  const startH = windowSize.height;
  isResizing.value = true;
  document.body.style.userSelect = 'none';
  document.body.style.cursor = CURSORS[dir] || 'default';
  const onMove = (m: MouseEvent): void => {
    const dx = m.clientX - startX;
    const dy = m.clientY - startY;
    let w = startW;
    let h = startH;
    if (dir.includes('r')) w = startW + dx;
    if (dir.includes('l')) w = startW - dx;
    if (dir.includes('b')) h = startH + dy;
    if (dir.includes('t')) h = startH - dy;
    windowSize.width = Math.max(WIN_BOUNDS.MIN_W, Math.min(WIN_BOUNDS.MAX_W, Math.round(w)));
    windowSize.height = Math.max(WIN_BOUNDS.MIN_H, Math.min(WIN_BOUNDS.MAX_H, Math.round(h)));
  };
  const onUp = (): void => {
    isResizing.value = false;
    document.body.style.userSelect = '';
    document.body.style.cursor = '';
    window.removeEventListener('mousemove', onMove);
    window.removeEventListener('mouseup', onUp);
    if (!bridge.isHydrating) void syncLayout({ ui: { width: windowSize.width, height: windowSize.height } });
  };
  window.addEventListener('mousemove', onMove);
  window.addEventListener('mouseup', onUp);
}

function onKeydown(ev: KeyboardEvent): void {
  if (ev.key !== 'Escape') return;
  if (ui.help) {
    closeHelp();
    return;
  }
  if (profileStore.open) {
    void closeProfiles();
    return;
  }
  cancelNodePopup();
  cancelGlobalPopup();
}

function onPointerDown(ev: PointerEvent): void {
  const target = ev.target as HTMLElement;
  if (ui.help && !target.closest('.ra-help-popover') && !target.classList.contains('ra-help-btn')) closeHelp();
}

onMounted(() => {
  document.addEventListener('keydown', onKeydown);
  document.addEventListener('pointerdown', onPointerDown);
  void initBridge().then((online) => (online ? askOnFirstStart().then(showSettingsNotice) : false));
});

onBeforeUnmount(() => {
  document.removeEventListener('keydown', onKeydown);
  document.removeEventListener('pointerdown', onPointerDown);
  disposeBridge();
});
</script>

<template>
  <div class="ra-desktop-workbench">
    <TopRibbon />

    <div id="desktop-viewport" class="ra-desktop-viewport">
      <div
        id="app-window"
        class="ra-app-window"
        :class="{ 'is-compact': isCompact, 'is-resizing': isResizing }"
        :style="{ width: `${windowSize.width}px`, height: `${windowSize.height}px` }"
      >
        <div id="window-titlebar" class="ra-window-titlebar">
          <div class="ra-win-title-left">
            <span class="ra-win-app-dot"></span>
            <span class="ra-win-app-title">ResonantAudio — Vocal Processing Engine</span>
            <span id="win-dim-pill" class="ra-win-dim-pill">{{ windowSize.width }} × {{ windowSize.height }}</span>
          </div>
          <div class="ra-win-controls">
            <button class="ra-win-btn ra-win-btn-min" title="Minimize to Min (720x480)" @click="setWindowSize(720, 480)">🗕</button>
            <button class="ra-win-btn ra-win-btn-max" title="Toggle Max (1600x900) / Default (1200x800)" @click="toggleMaxWindow()">🗖</button>
            <button class="ra-win-btn ra-win-btn-close" title="Reset to Default (1200x800)" @click="setWindowSize(1200, 800)">✕</button>
          </div>
        </div>

        <div id="app-inner-frame" class="ra-app-inner-frame">
          <WorkstationHeader />
          <PipelineCanvas />
          <AddNodeDropup />
          <button class="ra-btn-cogwheel" title="Settings (Workstation Mode, Presets & Audio Devices)" @click="openGlobalPopup()">
            ⚙️
          </button>
          <NodeModal />
          <GlobalSettingsModal />
          <ImportReportModal />
          <AddVirtualInputDialog />
          <ProfilePicker />
          <div id="live-toast" class="ra-live-toast" :class="[{ 'is-visible': ui.toast.visible }, ui.toast.variant ? `ra-toast-${ui.toast.variant}` : '']">
            {{ ui.toast.message }}<template v-if="ui.toast.link"> — <a :href="ui.toast.link.href">{{ ui.toast.link.text }}</a></template>
          </div>
        </div>

        <div
          v-for="h in HANDLES"
          :key="h.dir"
          class="ra-resize-handle"
          :class="`ra-rh-${h.dir}`"
          :data-dir="h.dir"
          :title="`Drag to Resize (${h.title})`"
          @mousedown="startResize(h.dir, $event)"
        ></div>
        <div class="ra-resize-handle ra-rh-br" data-dir="br" title="Drag to Resize (Bottom-Right)" @mousedown="startResize('br', $event)">
          <svg viewBox="0 0 10 10" width="8" height="8" class="ra-resize-grip-icon">
            <circle cx="8" cy="8" r="1.2" fill="rgba(255,255,255,0.45)" />
            <circle cx="4" cy="8" r="1.2" fill="rgba(255,255,255,0.45)" />
            <circle cx="8" cy="4" r="1.2" fill="rgba(255,255,255,0.45)" />
          </svg>
        </div>
      </div>
    </div>
    <HelpPopover />
  </div>
</template>
