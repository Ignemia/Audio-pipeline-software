<script setup lang="ts">
import { computed, ref } from 'vue';
import { SETTINGS_ONE_PAGE, SETTINGS_SECTIONS, type SettingsSection } from '../constants/settingsLayout';
import { discardSettings, saveSettings } from '../workstation/settingsSession';
import { globalTemp, selectGlobalMode } from '../workstation/wsGlobalPopup';
import { tabPanelAttrs } from '../workstation/tabStep';
import { ui, windowSize } from '../workstation/wsState';
import SettingsBuffer from './SettingsBuffer.vue';
import SettingsDevices from './SettingsDevices.vue';
import SettingsPresets from './SettingsPresets.vue';
import SettingsStorageCard from './SettingsStorageCard.vue';
import TabRow from './TabRow.vue';

const section = ref<SettingsSection>('preset');
const isAdvanced = computed(() => globalTemp.mode === 'adv');
/** A small window shows one section at a time, so nothing needs scrolling. */
const hasTabs = computed(() => windowSize.width < SETTINGS_ONE_PAGE.minWidth || windowSize.height < SETTINGS_ONE_PAGE.minHeight);
const isShown = (id: SettingsSection): boolean => !hasTabs.value || section.value === id;
/** What each section consists of, for screen readers. */
const SECTION_PANELS: Record<SettingsSection, string> = {
  preset: 'settings-panel-preset',
  devices: 'settings-panel-devices',
  buffer: 'settings-panel-buffer',
  storage: 'settings-panel-note settings-panel-storage',
};
const sectionTabs = SETTINGS_SECTIONS.map((entry) => ({ ...entry, elementId: `settings-tab-${entry.id}`, controls: SECTION_PANELS[entry.id] }));
const panelOf = (id: SettingsSection): Record<string, string> => tabPanelAttrs(hasTabs.value, `settings-tab-${id}`);
</script>

<template>
  <main id="page-settings" class="ra-settings-page" :class="{ 'has-tabs': hasTabs }">
    <div class="ra-settings-top">
      <span>Detail level</span>
      <div id="settings-mode-toggle" class="ra-segmented-pill" role="group" aria-label="Detail level">
        <button id="card-mode-basic" type="button" class="ra-segmented-pill__btn" :class="{ 'is-active': !isAdvanced }" :aria-pressed="!isAdvanced" @click="selectGlobalMode('basic')">Basic</button>
        <button id="card-mode-adv" type="button" class="ra-segmented-pill__btn" :class="{ 'is-active': isAdvanced }" :aria-pressed="isAdvanced" @click="selectGlobalMode('adv')">Advanced</button>
      </div>
      <div class="ra-settings-top__save">
        <span id="settings-save-hint" class="ra-settings-top__hint">OK saves your settings changes. Cancel discards them.</span>
        <button type="button" class="ra-btn-secondary" @click="discardSettings()">Cancel</button>
        <button type="button" class="ra-btn-primary" :disabled="!ui.globalOpen" @click="saveSettings()">OK</button>
      </div>
    </div>
    <div v-if="isAdvanced" class="ra-vout-notice ra-settings-notice" role="status">
      <b>Advanced is on:</b> OK sets all filters to Advanced mode. You can switch any of them back to Basic individually.
    </div>

    <TabRow v-if="hasTabs" class="ra-mode-tabs ra-settings-tabs" aria-label="Settings" :tabs="sectionTabs" :active="section" tab-class="ra-mode-tab" active-class="is-active" @select="section = $event" />

    <div class="ra-settings-body">
      <div v-show="isShown('preset') || isShown('storage')" class="ra-settings-column">
        <SettingsPresets v-show="isShown('preset')" id="settings-panel-preset" v-bind="panelOf('preset')" />
        <hr v-if="!hasTabs" class="ra-settings-line">
        <div v-show="isShown('storage')" id="settings-panel-note" class="ra-settings-note" v-bind="panelOf('storage')">
          <b>✓ IN-BROWSER MONITOR &amp; A/B RECORDER READY</b>
          <p>In the graph view, the headphones button plays the live 48 kHz sound through this page. The record button captures the raw
            microphone and the filtered sound side by side while you keep listening. To feed Discord, OBS or Zoom, open the
            <b>Virtual Cable</b> node and pick a virtual input under <b>Stream Into Virtual Input</b>.</p>
        </div>
      </div>
      <div v-show="isShown('devices') || isShown('buffer')" class="ra-settings-column">
        <div v-show="isShown('devices')" id="settings-panel-devices" class="ra-settings-group" v-bind="panelOf('devices')">
          <div class="ra-settings-section-title">Hardware Audio Endpoints</div>
          <SettingsDevices />
        </div>
        <SettingsBuffer v-show="isShown('buffer')" id="settings-panel-buffer" v-bind="panelOf('buffer')" />
      </div>
    </div>
    <SettingsStorageCard v-show="isShown('storage')" id="settings-panel-storage" v-bind="panelOf('storage')" />
  </main>
</template>
