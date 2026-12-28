<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch, type WatchStopHandle } from 'vue';
import AddNodeDropup from './components/AddNodeDropup.vue';
import AddVirtualInputDialog from './components/AddVirtualInputDialog.vue';
import AppStatusBar from './components/AppStatusBar.vue';
import AppTabs from './components/AppTabs.vue';
import GraphActions from './components/GraphActions.vue';
import ComparePage from './components/ComparePage.vue';
import HelpPopover from './components/HelpPopover.vue';
import ImportReportModal from './components/ImportReportModal.vue';
import NodeModal from './components/NodeModal.vue';
import PipelineCanvas from './components/PipelineCanvas.vue';
import ProfilePicker from './components/ProfilePicker.vue';
import SettingsPage from './components/SettingsPage.vue';
import StatsPage from './components/StatsPage.vue';
import TestEnvironmentBar from './components/TestEnvironmentBar.vue';
import { APP_NAME } from './constants/appInfo';
import { WIN_BOUNDS } from './constants/pipelineDefaults';
import { askOnFirstStart, closeProfiles, profileStore } from './workstation/profilesApi';
import { discardSettings, enterSettings } from './workstation/settingsSession';
import { showSettingsNotice } from './workstation/settingsNotice';
import { activeTab, followAddress } from './workstation/useAppTab';
import { escapeTarget, type EscapeTarget } from './workstation/viewRules';
import { isCompact } from './workstation/windowLayout';
import { disposeBridge, initBridge } from './workstation/wsBridge';
import { setWindowSize, toggleMaxWindow } from './workstation/wsGraph';
import { outputRouting } from './workstation/wsOutputRouting';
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
const isTestEnv = computed(() => Boolean(bridge.environment.implemented_only));
let stopActiveResize: (() => void) | null = null;
let stopTabWatch: WatchStopHandle | null = null;
let isUnmounted = false;

function startResize(dir: string, ev: MouseEvent): void {
  ev.preventDefault();
  ev.stopPropagation();
  stopActiveResize?.();
  const startX = ev.clientX;
  const startY = ev.clientY;
  const startW = windowSize.width;
  const startH = windowSize.height;
  isResizing.value = true;
  document.body.style.userSelect = 'none';
  document.body.style.cursor = CURSORS[dir] || 'default';
  const onMove = (moveEvent: MouseEvent): void => {
    const dx = moveEvent.clientX - startX;
    const dy = moveEvent.clientY - startY;
    let width = startW;
    let height = startH;
    if (dir.includes('r')) width = startW + dx;
    if (dir.includes('l')) width = startW - dx;
    if (dir.includes('b')) height = startH + dy;
    if (dir.includes('t')) height = startH - dy;
    windowSize.width = Math.max(WIN_BOUNDS.MIN_W, Math.min(WIN_BOUNDS.MAX_W, Math.round(width)));
    windowSize.height = Math.max(WIN_BOUNDS.MIN_H, Math.min(WIN_BOUNDS.MAX_H, Math.round(height)));
  };
  const cleanup = (persist: boolean): void => {
    stopActiveResize = null;
    isResizing.value = false;
    document.body.style.userSelect = '';
    document.body.style.cursor = '';
    window.removeEventListener('mousemove', onMove);
    window.removeEventListener('mouseup', onUp);
    window.removeEventListener('pointercancel', onCancel);
    if (persist && !bridge.isHydrating) {
      void syncLayout({ ui: { width: windowSize.width, height: windowSize.height } });
    }
  };
  const onUp = (): void => cleanup(true);
  const onCancel = (): void => cleanup(false);
  stopActiveResize = onCancel;
  window.addEventListener('mousemove', onMove);
  window.addEventListener('mouseup', onUp);
  window.addEventListener('pointercancel', onCancel);
}

const ESCAPE_ACTIONS: Record<EscapeTarget, () => unknown> = {
  help: closeHelp,
  profiles: closeProfiles,
  addVirtualInput: () => { outputRouting.addOpen = false; },
  importReport: () => { ui.importReportOpen = false; },
  graph: cancelNodePopup,
  settings: discardSettings,
  nothing: () => false,
};

function onKeydown(ev: KeyboardEvent): void {
  // Escape in an open list only closes the list.
  if (ev.key !== 'Escape' || ev.target instanceof HTMLOptionElement) return;
  const target = escapeTarget({
    tab: activeTab.value,
    hasHelp: Boolean(ui.help),
    hasProfiles: profileStore.open,
    hasAddVirtualInput: outputRouting.addOpen,
    hasImportReport: ui.importReportOpen,
  });
  ESCAPE_ACTIONS[target]();
}

function onPointerDown(ev: PointerEvent): void {
  const target = ev.target as HTMLElement;
  if (ui.help && !target.closest('.ra-help-popover') && !target.classList.contains('ra-help-btn')) closeHelp();
}

/** Settings are read from the server first, so OK can never save the built-in defaults over them. */
function onBridgeReady(online: boolean): void {
  if (isUnmounted) return;
  stopTabWatch?.();
  stopTabWatch = watch(activeTab, (tab) => tab === 'settings' && enterSettings(), { immediate: true });
  if (online) void askOnFirstStart().then(showSettingsNotice);
}

onMounted(() => {
  window.addEventListener('hashchange', followAddress);
  document.addEventListener('keydown', onKeydown);
  document.addEventListener('pointerdown', onPointerDown);
  void initBridge().then(onBridgeReady);
});

onBeforeUnmount(() => {
  isUnmounted = true;
  stopTabWatch?.();
  stopTabWatch = null;
  stopActiveResize?.();
  window.removeEventListener('hashchange', followAddress);
  document.removeEventListener('keydown', onKeydown);
  document.removeEventListener('pointerdown', onPointerDown);
  disposeBridge();
});
</script>

<template>
  <div class="ra-desktop-workbench">
    <TestEnvironmentBar v-if="isTestEnv" />

    <div id="desktop-viewport" class="ra-desktop-viewport">
      <div
        id="app-window"
        class="ra-app-window"
        :class="{ 'is-compact': isCompact, 'is-resizing': isResizing }"
        :style="{ width: `${windowSize.width}px`, height: `${windowSize.height}px`, minWidth: `${WIN_BOUNDS.MIN_W}px` }"
      >
        <div id="window-titlebar" class="ra-window-titlebar">
          <div class="ra-win-title-left">
            <span class="ra-win-app-dot"></span>
            <span class="ra-win-app-title">{{ APP_NAME }}</span>
            <span v-if="isTestEnv" id="win-dim-pill" class="ra-win-dim-pill">{{ windowSize.width }} × {{ windowSize.height }}</span>
          </div>
          <div class="ra-win-controls">
            <button class="ra-win-btn ra-win-btn-min" :title="`Minimize to Min (${WIN_BOUNDS.MIN_W}x${WIN_BOUNDS.MIN_H})`" @click="setWindowSize(WIN_BOUNDS.MIN_W, WIN_BOUNDS.MIN_H)"><svg viewBox="0 0 12 12" aria-hidden="true"><path d="M2 6h8"></path></svg></button>
            <button class="ra-win-btn ra-win-btn-max" :title="`Toggle Max (${WIN_BOUNDS.MAX_W}x${WIN_BOUNDS.MAX_H}) / Default (${WIN_BOUNDS.DEFAULT_W}x${WIN_BOUNDS.DEFAULT_H})`" @click="toggleMaxWindow()"><svg viewBox="0 0 12 12" aria-hidden="true"><path d="M2 2h8v8H2z"></path></svg></button>
            <button class="ra-win-btn ra-win-btn-close" :title="`Reset to Default (${WIN_BOUNDS.DEFAULT_W}x${WIN_BOUNDS.DEFAULT_H})`" @click="setWindowSize(WIN_BOUNDS.DEFAULT_W, WIN_BOUNDS.DEFAULT_H)"><svg viewBox="0 0 12 12" aria-hidden="true"><path d="M2 2l8 8M10 2l-8 8"></path></svg></button>
          </div>
        </div>

        <div id="app-inner-frame" class="ra-app-inner-frame">
          <AppTabs />
          <div v-show="activeTab === 'graph'" id="page-graph" class="ra-graph-page">
            <PipelineCanvas />
            <AddNodeDropup />
            <GraphActions />
          </div>
          <StatsPage v-if="activeTab === 'stats'" />
          <SettingsPage v-if="activeTab === 'settings'" />
          <ComparePage v-if="activeTab === 'compare'" />
          <AppStatusBar />
          <NodeModal />
          <ImportReportModal />
          <AddVirtualInputDialog />
          <ProfilePicker />
          <div id="live-toast" class="ra-live-toast" :class="[{ 'is-visible': ui.toast.visible }, ui.toast.variant ? `is-${ui.toast.variant}` : '']">
            {{ ui.toast.message }}<template v-if="ui.toast.link"> — <a :href="ui.toast.link.href">{{ ui.toast.link.text }}</a></template>
          </div>
        </div>

        <div
          v-for="handle in HANDLES"
          :key="handle.dir"
          class="ra-resize-handle"
          :class="`ra-rh-${handle.dir}`"
          :data-dir="handle.dir"
          :title="`Drag to Resize (${handle.title})`"
          @mousedown="startResize(handle.dir, $event)"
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
