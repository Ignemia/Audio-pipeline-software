<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, watch, type WatchStopHandle } from 'vue';
import RaAddNodeDropup from './components/RaAddNodeDropup.vue';
import RaAddVirtualInputDialog from './components/RaAddVirtualInputDialog.vue';
import RaAppStatusBar from './components/RaAppStatusBar.vue';
import RaAppTabs from './components/RaAppTabs.vue';
import RaAppTitleBar from './components/RaAppTitleBar.vue';
import RaAppToast from './components/RaAppToast.vue';
import RaGraphActions from './components/RaGraphActions.vue';
import RaComparePage from './components/RaComparePage.vue';
import RaHealthDialog from './components/RaHealthDialog.vue';
import RaHelpPopover from './components/RaHelpPopover.vue';
import RaImportReportModal from './components/RaImportReportModal.vue';
import RaNodeDelayList from './components/RaNodeDelayList.vue';
import RaNodeModal from './components/RaNodeModal.vue';
import RaPipelineCanvas from './components/RaPipelineCanvas.vue';
import RaProfilePicker from './components/RaProfilePicker.vue';
import RaSettingsPage from './components/RaSettingsPage.vue';
import RaStatsPage from './components/RaStatsPage.vue';
import RaTestEnvironmentBar from './components/RaTestEnvironmentBar.vue';
import RaVoicePathNotice from './components/RaVoicePathNotice.vue';
import { WIN_BOUNDS } from './constants/pipelineDefaults';
import { RESIZE_HANDLES } from './constants/windowLayout';
import { appFacts } from './workstation/appFacts';
import { profileStore } from './workstation/profileList';
import { askOnFirstStart, skipProfiles } from './workstation/profilesStore';
import { discardSettings, enterSettings } from './workstation/settingsSession';
import { showSettingsNotice } from './workstation/settingsNotice';
import { useTelemetryAge } from './workstation/telemetryAge';
import { activeTab, followAddress } from './workstation/useAppTab';
import { escapeTarget, type EscapeTarget } from './workstation/viewRules';
import { useWindowResize } from './workstation/useWindowResize';
import { watchPointer } from './workstation/userInput';
import { isCompact } from './workstation/windowLayout';
import { disposeBridge, initBridge } from './workstation/wsBridge';
import { outputRouting } from './workstation/wsOutputRouting';
import { closeHelp } from './workstation/helpBox';
import { cancelNodePopup } from './workstation/wsPopup';
import { ui, windowSize } from './workstation/wsState';

const { isResizing, startResize } = useWindowResize();
useTelemetryAge();
const isTestEnv = computed(() => Boolean(appFacts.environment.implemented_only));
let stopTabWatch: WatchStopHandle | null = null;
let stopPointerWatch: (() => void) | null = null;
let isUnmounted = false;

const ESCAPE_ACTIONS: Record<EscapeTarget, () => unknown> = {
  help: closeHelp,
  delayList: () => { ui.delayListOpen = false; },
  health: () => { ui.healthOpen = false; },
  profiles: skipProfiles,
  addVirtualInput: () => { outputRouting.addOpen = false; },
  importReport: () => { ui.importReportOpen = false; },
  graph: cancelNodePopup,
  settings: discardSettings,
  nothing: () => false,
};

/** Escape closes what is open on top; with nothing open on the Settings page it discards the changes there. */
function onKeydown(ev: KeyboardEvent): void {
  // Escape in an open list only closes the list.
  if (ev.key !== 'Escape' || ev.target instanceof HTMLOptionElement) return;
  const target = escapeTarget({
    tab: activeTab.value,
    hasHelp: Boolean(ui.help),
    hasDelayList: ui.delayListOpen,
    hasHealth: ui.healthOpen,
    hasProfiles: profileStore.open,
    hasAddVirtualInput: outputRouting.addOpen,
    hasImportReport: ui.importReportOpen,
  });
  ESCAPE_ACTIONS[target]();
}

/** A press outside an open help text and its button closes the help. */
function onPointerDown(ev: PointerEvent): void {
  const target = ev.target as HTMLElement;
  if (ui.help && !target.closest('.ra-help-popover') && !target.classList.contains('ra-help-btn')) closeHelp();
}

/** After the first try to read the settings. Until one works, OK is refused: it would save the built-in defaults over them. */
function onFirstTry(): void {
  if (isUnmounted) return;
  stopTabWatch?.();
  stopTabWatch = watch(activeTab, (tab) => tab === 'settings' && enterSettings(), { immediate: true });
}

/** The settings are there: ask and tell what the user has to know. */
function onConnected(): void {
  void askOnFirstStart().then(showSettingsNotice);
}

onMounted(() => {
  stopPointerWatch = watchPointer();
  window.addEventListener('hashchange', followAddress);
  document.addEventListener('keydown', onKeydown);
  document.addEventListener('pointerdown', onPointerDown);
  void initBridge(onConnected).then(onFirstTry);
});

onBeforeUnmount(() => {
  isUnmounted = true;
  stopTabWatch?.();
  stopTabWatch = null;
  stopPointerWatch?.();
  window.removeEventListener('hashchange', followAddress);
  document.removeEventListener('keydown', onKeydown);
  document.removeEventListener('pointerdown', onPointerDown);
  disposeBridge();
});
</script>

<template>
  <div class="ra-desktop">
    <RaTestEnvironmentBar v-if="isTestEnv" />

    <div id="ra-desktop-viewport" class="ra-desktop__viewport">
      <div
        id="ra-app-window"
        class="ra-app-window"
        :class="{ 'is-compact': isCompact, 'is-resizing': isResizing }"
        :style="{ width: `${windowSize.width}px`, height: `${windowSize.height}px`, minWidth: `${WIN_BOUNDS.MIN_W}px` }"
      >
        <RaAppTitleBar :is-test-env="isTestEnv" />
        <!-- Outside the frame, so that a message can lie over the title bar. -->
        <RaAppToast />

        <div id="ra-app-inner-frame" class="ra-app-window__frame">
          <RaAppTabs />
          <div v-show="activeTab === 'graph'" id="ra-page-graph" class="ra-graph">
            <RaPipelineCanvas />
            <RaAddNodeDropup />
            <RaGraphActions />
            <RaVoicePathNotice />
          </div>
          <RaStatsPage v-if="activeTab === 'stats'" />
          <RaSettingsPage v-if="activeTab === 'settings'" />
          <RaComparePage v-if="activeTab === 'compare'" />
          <RaAppStatusBar />
          <RaNodeModal />
          <RaNodeDelayList />
          <RaHealthDialog />
          <RaImportReportModal />
          <RaAddVirtualInputDialog />
          <RaProfilePicker />
        </div>

        <div
          v-for="handle in RESIZE_HANDLES"
          :key="handle.dir"
          class="ra-app-window__handle"
          :class="`ra-app-window__handle--${handle.dir}`"
          :data-dir="handle.dir"
          :title="`Drag to Resize (${handle.title})`"
          @mousedown="startResize(handle.dir, $event)"
        ></div>
        <div class="ra-app-window__handle ra-app-window__handle--br" data-dir="br" title="Drag to Resize (Bottom-Right)" @mousedown="startResize('br', $event)">
          <svg viewBox="0 0 10 10" width="8" height="8" class="ra-app-window__grip">
            <circle cx="8" cy="8" r="1.2" fill="rgba(255,255,255,0.45)" />
            <circle cx="4" cy="8" r="1.2" fill="rgba(255,255,255,0.45)" />
            <circle cx="8" cy="4" r="1.2" fill="rgba(255,255,255,0.45)" />
          </svg>
        </div>
      </div>
    </div>
    <RaHelpPopover />
  </div>
</template>
