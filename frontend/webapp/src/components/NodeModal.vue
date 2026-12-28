<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue';
import type { Component } from 'vue';
import type { ConfigMode, NodeId } from '../types/pipeline';
import { eqPresetState } from '../workstation/eqPresetStore';
import { spectrumPrefs, toggleShowSpectrum, toggleViewAb } from '../workstation/spectrumPrefs';
import { applyNodePopup, cancelNodePopup, onPopupBodyMutated, popupTitle, setNodeConfigMode, togglePopupBypass } from '../workstation/wsPopup';
import { activeTab } from '../workstation/useAppTab';
import { showsGraph } from '../workstation/viewRules';
import { isTightDialog } from '../workstation/windowLayout';
import { bridge, popup, reviewHref } from '../workstation/wsState';
import { popupRecordLabel, toggleRecord } from '../workstation/wsTransport';
import DialogCloseButton from './DialogCloseButton.vue';
import EqPresetBar from './EqPresetBar.vue';
import NodePresetBar from './NodePresetBar.vue';
import TabRow, { type TabItem } from './TabRow.vue';
import PanelAec from './panels/PanelAec.vue';
import PanelAncFilter from './panels/PanelAncFilter.vue';
import PanelAncInput from './panels/PanelAncInput.vue';
import PanelComp from './panels/PanelComp.vue';
import PanelDenoise from './panels/PanelDenoise.vue';
import PanelEq from './panels/PanelEq.vue';
import PanelGate from './panels/PanelGate.vue';
import PanelHpf from './panels/PanelHpf.vue';
import PanelIo from './panels/PanelIo.vue';
import PanelLimiter from './panels/PanelLimiter.vue';
import PanelSpeechGate from './panels/PanelSpeechGate.vue';

const PANELS: Record<NodeId, Component> = {
  input: PanelIo,
  output: PanelIo,
  anc_input: PanelAncInput,
  anc_filter: PanelAncFilter,
  aec: PanelAec,
  gate: PanelGate,
  speech_gate: PanelSpeechGate,
  denoise: PanelDenoise,
  hpf: PanelHpf,
  comp: PanelComp,
  eq: PanelEq,
  limiter: PanelLimiter,
};

const panel = computed(() => (popup.nodeType ? PANELS[popup.nodeType] : null));
const isAdv = computed(() => popup.configMode === 'adv');
const isOpen = computed(() => Boolean(popup.nodeType) && showsGraph(activeTab.value));
const dialog = ref<HTMLElement | null>(null);
watch(isOpen, (open) => {
  if (open) void nextTick(() => dialog.value?.focus());
});
const MODE_TABS: readonly TabItem<ConfigMode>[] = [
  { id: 'basic', label: 'Basic', elementId: 'btn-mode-basic', controls: 'popup-node-body' },
  { id: 'adv', label: 'Advanced', elementId: 'btn-mode-adv', controls: 'popup-node-body' },
];
</script>

<template>
  <div id="node-modal" class="ra-modal-overlay ra-node-overlay" :class="{ 'is-open': isOpen, 'is-compact': isTightDialog }">
    <div id="node-modal-window" ref="dialog" class="ra-modal-window ra-node-dialog" :class="{ 'ra-modal-window-wide': popup.nodeType === 'eq' }" role="dialog" aria-modal="true" aria-labelledby="popup-node-title" tabindex="-1">
      <div class="ra-modal-header" :class="{ 'has-spectrum-switch': popup.nodeType === 'eq' }">
        <div class="ra-modal-title-left">
          <span id="popup-node-title" class="ra-modal-title">{{ popupTitle() }}</span>
          <button id="popup-bypass-btn" class="ra-btn-bypass-badge" :class="{ 'is-bypassed': popup.tempState?.bypassed }" @click="togglePopupBypass()">
            {{ popup.tempState?.bypassed ? 'Bypassed (Off)' : 'Active (In)' }}
          </button>
          <button id="popup-rec-btn" class="ra-live-pill-btn ra-live-rec-btn ra-popup-rec-btn" :class="{ 'is-recording': bridge.isRecording }"
            title="Record Raw Mic vs. this Solo-Auditioned node without leaving the popup" @click="toggleRecord()">
            <span class="ra-rec-dot"></span>
            <span id="popup-rec-label">{{ popupRecordLabel }}</span>
          </button>
          <a id="popup-review-btn" class="ra-live-pill-btn ra-live-review-link ra-popup-review-link" :href="reviewHref" title="Open in Compare: hear before and after the filters">Compare ↗</a>
          <!-- Display choices of this browser: not node settings, so neither previewed nor saved with the node. -->
          <div v-if="popup.nodeType === 'eq'" class="ra-mode-switch-wrap">
            <button id="ra-eq-spectrum-btn" type="button" class="ra-mode-switch-btn" :class="{ 'is-active': spectrumPrefs.showSpectrum }"
              :aria-pressed="spectrumPrefs.showSpectrum" title="Show your live voice spectrum behind the curve" @click="toggleShowSpectrum()">Spectrum</button>
            <button id="ra-eq-view-ab-btn" type="button" class="ra-mode-switch-btn" :class="{ 'is-active': spectrumPrefs.viewAb }"
              :aria-pressed="spectrumPrefs.viewAb" :disabled="!spectrumPrefs.showSpectrum"
              title="Show the level before the equalizer too" @click="toggleViewAb()">View A/B</button>
          </div>
        </div>
        <DialogCloseButton title="Cancel changes" @click="cancelNodePopup()" />
      </div>

      <TabRow id="popup-mode-toggle" class="ra-mode-tabs" aria-label="Detail level" :tabs="MODE_TABS" :active="popup.configMode" tab-class="ra-mode-tab" active-class="is-active" @select="setNodeConfigMode" />

      <div id="popup-node-body" class="ra-modal-body" role="tabpanel" :aria-labelledby="isAdv ? 'btn-mode-adv' : 'btn-mode-basic'" @input="onPopupBodyMutated()" @change="onPopupBodyMutated()">
        <template v-if="popup.nodeType && popup.tempState && panel">
          <!-- Not keyed: an open name field stays when a preset or the mode redraws the panel. -->
          <EqPresetBar v-if="popup.nodeType === 'eq'" :state="popup.tempState" :adv="isAdv" />
          <NodePresetBar v-else :key="`preset-${popup.renderKey}`" :type="popup.nodeType" :state="popup.tempState" />
          <component
            :is="panel"
            :key="`${popup.nodeType}-${popup.configMode}-${popup.renderKey}`"
            :type="popup.nodeType"
            :s="popup.tempState"
            :adv="isAdv"
          />
        </template>
      </div>

      <div class="ra-modal-footer">
        <button type="button" class="ra-btn-secondary" @click="cancelNodePopup()">Cancel</button>
        <button type="button" class="ra-btn-primary" :disabled="popup.nodeType === 'eq' && eqPresetState.busy" @click="applyNodePopup()">OK</button>
      </div>
    </div>
  </div>
</template>
