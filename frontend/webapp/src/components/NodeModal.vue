<script setup lang="ts">
import { computed } from 'vue';
import type { Component } from 'vue';
import type { ConfigMode, NodeId } from '../types/pipeline';
import { eqPresetState } from '../workstation/eqPresetStore';
import {
  applyNodePopup,
  cancelNodePopup,
  onPopupBodyMutated,
  popupTitle,
  setNodeConfigMode,
  togglePopupBypass,
} from '../workstation/wsPopup';
import { activeTab } from '../workstation/useAppTab';
import { showsGraph } from '../workstation/viewRules';
import { isTightDialog } from '../workstation/windowLayout';
import { popup, reviewHref } from '../workstation/wsState';
import { popupRecordLabel, recording, toggleRecord } from '../workstation/abRecording';
import AppDialog from './AppDialog.vue';
import EqPresetBar from './EqPresetBar.vue';
import EqSpectrumSwitches from './EqSpectrumSwitches.vue';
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
import PanelInput from './panels/PanelInput.vue';
import PanelOutput from './panels/PanelOutput.vue';
import PanelLimiter from './panels/PanelLimiter.vue';
import PanelSpeechGate from './panels/PanelSpeechGate.vue';

/** What the dialog of one node consists of, and how it differs from the others. */
interface NodeDialog {
  panel: Component;
  /** A preset row of its own instead of the common one; it stays when a preset redraws the panel. */
  presetBar?: Component;
  /** More switches in the header. */
  headerExtras?: Component;
  /** A wider window. */
  isWide?: boolean;
  /** True while OK has to wait. */
  isBusy?: () => boolean;
}

const PANELS: Record<NodeId, NodeDialog> = {
  input: { panel: PanelInput },
  output: { panel: PanelOutput },
  anc_input: { panel: PanelAncInput },
  anc_filter: { panel: PanelAncFilter },
  aec: { panel: PanelAec },
  gate: { panel: PanelGate },
  speech_gate: { panel: PanelSpeechGate },
  denoise: { panel: PanelDenoise },
  hpf: { panel: PanelHpf },
  comp: { panel: PanelComp },
  eq: { panel: PanelEq, presetBar: EqPresetBar, headerExtras: EqSpectrumSwitches, isWide: true, isBusy: () => eqPresetState.busy },
  limiter: { panel: PanelLimiter },
};

const entry = computed(() => (popup.nodeType ? PANELS[popup.nodeType] : null));
const isAdv = computed(() => popup.configMode === 'adv');
const isOpen = computed(() => Boolean(popup.nodeType) && showsGraph(activeTab.value));
const MODE_TABS: readonly TabItem<ConfigMode>[] = [
  { id: 'basic', label: 'Basic', elementId: 'btn-mode-basic', controls: 'popup-node-body' },
  { id: 'adv', label: 'Advanced', elementId: 'btn-mode-adv', controls: 'popup-node-body' },
];
</script>

<template>
  <AppDialog id="node-modal" class="ra-node-overlay" :class="{ 'is-compact': isTightDialog }" :open="isOpen" title-id="popup-node-title"
    window-id="node-modal-window" :window-class="{ 'ra-node-dialog': true, 'ra-modal-window-wide': Boolean(entry?.isWide) }"
    :header-class="{ 'has-spectrum-switch': Boolean(entry?.headerExtras) }" close-title="Cancel changes" @close="cancelNodePopup()">
    <template #heading>
      <div class="ra-modal-title-left">
        <span id="popup-node-title" class="ra-modal-title">{{ popupTitle() }}</span>
        <button id="popup-bypass-btn" class="ra-btn-bypass-badge" :class="{ 'is-bypassed': popup.tempState?.bypassed }"
          role="switch" aria-label="Node" :aria-checked="!popup.tempState?.bypassed" @click="togglePopupBypass()">
          {{ popup.tempState?.bypassed ? 'Off' : 'On' }}
        </button>
        <button id="popup-rec-btn" class="ra-live-pill-btn ra-live-rec-btn ra-popup-rec-btn" :class="{ 'is-recording': recording.isRecording }"
          title="Record Raw Mic vs. this monitored node without leaving the popup" @click="toggleRecord()">
          <span class="ra-rec-dot"></span>
          <span id="popup-rec-label">{{ popupRecordLabel }}</span>
        </button>
        <a id="popup-review-btn" class="ra-live-pill-btn ra-live-review-link ra-popup-review-link" :href="reviewHref" title="Open in Compare: hear before and after the filters">Compare ↗</a>
        <component :is="entry.headerExtras" v-if="entry?.headerExtras" />
      </div>
    </template>

    <TabRow id="popup-mode-toggle" class="ra-mode-tabs" aria-label="Detail level" :tabs="MODE_TABS" :active="popup.configMode" tab-class="ra-mode-tab" @select="setNodeConfigMode" />

    <div id="popup-node-body" class="ra-modal-body" role="tabpanel" :aria-labelledby="isAdv ? 'btn-mode-adv' : 'btn-mode-basic'" @input="onPopupBodyMutated()" @change="onPopupBodyMutated()">
      <template v-if="popup.nodeType && popup.tempState && entry">
        <!-- Not keyed: an open name field stays when a preset or the mode redraws the panel. -->
        <component :is="entry.presetBar" v-if="entry.presetBar" :state="popup.tempState" :adv="isAdv" />
        <NodePresetBar v-else :key="`preset-${popup.renderKey}`" :type="popup.nodeType" :state="popup.tempState" />
        <component
          :is="entry.panel"
          :key="`${popup.nodeType}-${popup.configMode}-${popup.renderKey}`"
          :type="popup.nodeType"
          :node-state="popup.tempState"
          :adv="isAdv"
        />
      </template>
    </div>

    <div class="ra-modal-footer">
      <button type="button" class="ra-btn-secondary" @click="cancelNodePopup()">Cancel</button>
      <button type="button" class="ra-btn-primary" :disabled="entry?.isBusy?.()" @click="applyNodePopup()">OK</button>
    </div>
  </AppDialog>
</template>
