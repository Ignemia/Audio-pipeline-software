<script setup lang="ts">
import { computed, ref } from 'vue';
import { HARDWARE_POLL_MS } from '../constants/pollingConstants';
import { STREAM_TARGET_LABEL } from '../constants/settingLabels';
import { SETTINGS_ONE_PAGE, SETTINGS_SECTIONS, type SettingsSection } from '../constants/settingsLayout';
import type { ConfigMode } from '../types/pipeline';
import { hardwareStore, refreshHardware } from '../workstation/hardwareStore';
import { usePolling } from '../workstation/polling';
import { saveSettings } from '../workstation/settingsApply';
import { discardSettings } from '../workstation/settingsSession';
import { settingsDraft, selectGlobalMode } from '../workstation/settingsEdit';
import { tabPanelAttrs } from '../workstation/tabStep';
import { globalState, ui, windowSize } from '../workstation/wsState';
import RaChoiceRow from './RaChoiceRow.vue';
import RaSettingsBuffer from './RaSettingsBuffer.vue';
import RaSettingsComputer from './RaSettingsComputer.vue';
import RaSettingsDevices from './RaSettingsDevices.vue';
import RaSettingsPresets from './RaSettingsPresets.vue';
import RaSettingsStorageCard from './RaSettingsStorageCard.vue';
import RaTabRow from './RaTabRow.vue';

const MODE_CHOICES: { value: ConfigMode; label: string; id: string }[] = [
  { value: 'basic', label: 'Basic', id: 'ra-card-mode-basic' },
  { value: 'adv', label: 'Advanced', id: 'ra-card-mode-adv' },
];
const section = ref<SettingsSection>('preset');
/** What OK does with a newly chosen level; null for the saved one, which leaves every filter on its own. */
const levelChange = computed(() => {
  if (settingsDraft.mode === globalState.appMode) return null;
  return settingsDraft.mode === 'adv' ? { chosen: 'Advanced', other: 'Basic' } : { chosen: 'Basic', other: 'Advanced' };
});
/** A small window shows one section at a time, so nothing needs scrolling. */
const hasTabs = computed(() => windowSize.width < SETTINGS_ONE_PAGE.minWidth || windowSize.height < SETTINGS_ONE_PAGE.minHeight);
/** A large window shows "Your PC" instead of the other sections, which have no room left for it. */
const isComputerOpen = ref(false);
/** True while the section is on the page. */
const isShown = (id: SettingsSection): boolean => (hasTabs.value ? section.value === id : isComputerOpen.value === (id === 'computer'));
/** What each section consists of, for screen readers. */
const SECTION_PANELS: Record<SettingsSection, string> = {
  preset: 'ra-settings-panel-preset',
  devices: 'ra-settings-panel-devices',
  buffer: 'ra-settings-panel-buffer',
  storage: 'ra-settings-panel-note ra-settings-panel-storage',
  computer: 'ra-settings-panel-computer',
};
const sectionTabs = computed(() => SETTINGS_SECTIONS
  .filter((entry) => entry.id !== 'computer' || hardwareStore.report) // an older app knows nothing about the computer
  .map((entry) => ({ ...entry, elementId: `ra-settings-tab-${entry.id}`, controls: SECTION_PANELS[entry.id] })));
/** The attributes of a section that is shown as a tab panel. */
const panelOf = (id: SettingsSection): Record<string, string> => tabPanelAttrs(hasTabs.value, `ra-settings-tab-${id}`);
usePolling(refreshHardware, HARDWARE_POLL_MS);
</script>

<template>
  <main id="ra-page-settings" class="ra-settings" :class="{ 'has-tabs': hasTabs }">
    <div class="ra-settings__top">
      <span>Detail level</span>
      <RaChoiceRow id="ra-settings-mode-toggle" class="ra-choice-row ra-choice-row--track" aria-label="Detail level" :options="MODE_CHOICES"
        :value="settingsDraft.mode" @change="selectGlobalMode" />
      <button v-if="hardwareStore.report && !hasTabs" id="ra-btn-your-pc" type="button" class="ra-choice-row__btn" :class="{ 'is-active': isComputerOpen }"
        :aria-pressed="isComputerOpen" title="Shows the parts of this PC; click again for the settings" @click="isComputerOpen = !isComputerOpen">Your PC</button>
      <div class="ra-settings__top-save">
        <span id="ra-settings-save-hint" class="ra-settings__top-hint">OK saves your settings changes. Cancel discards them.</span>
        <button type="button" class="ra-btn ra-btn--secondary" @click="discardSettings()">Cancel</button>
        <button type="button" class="ra-btn ra-btn--primary" :disabled="!ui.hasSettingsDraft" @click="saveSettings()">OK</button>
      </div>
    </div>
    <div v-if="levelChange" class="ra-vout__notice ra-settings__notice" role="status">
      <b>{{ levelChange.chosen }} is on:</b> OK sets all filters to {{ levelChange.chosen }} mode. You can switch any of them back to {{ levelChange.other }} individually.
    </div>

    <RaTabRow v-if="hasTabs" class="ra-mode-tabs ra-settings__tabs" aria-label="Settings" :tabs="sectionTabs" :active="section" tab-class="ra-mode-tabs__tab" @select="section = $event" />

    <div class="ra-settings__body">
      <div v-show="isShown('preset') || isShown('storage')" class="ra-settings__column">
        <RaSettingsPresets v-show="isShown('preset')" id="ra-settings-panel-preset" v-bind="panelOf('preset')" />
        <hr v-if="!hasTabs" class="ra-settings__line">
        <div v-show="isShown('storage')" id="ra-settings-panel-note" class="ra-settings__note" v-bind="panelOf('storage')">
          <b>Listening and recording</b>
          <p>In the graph view, the headphones button plays the sound live. The record button captures the raw
            microphone and the filtered sound side by side while you keep listening. To feed Discord, OBS or Zoom, open the
            <b>Virtual Output</b> card and pick a virtual input under <b>{{ STREAM_TARGET_LABEL }}</b>.</p>
        </div>
      </div>
      <div v-show="isShown('devices') || isShown('buffer')" class="ra-settings__column">
        <div v-show="isShown('devices')" id="ra-settings-panel-devices" class="ra-settings__group" v-bind="panelOf('devices')">
          <div class="ra-settings__title">Microphone and Listening</div>
          <RaSettingsDevices />
        </div>
        <RaSettingsBuffer v-show="isShown('buffer')" id="ra-settings-panel-buffer" v-bind="panelOf('buffer')" />
      </div>
      <div v-show="isShown('computer')" class="ra-settings__column">
        <RaSettingsComputer v-if="hardwareStore.report" id="ra-settings-panel-computer" v-bind="panelOf('computer')" />
      </div>
    </div>
    <RaSettingsStorageCard v-show="isShown('storage')" id="ra-settings-panel-storage" v-bind="panelOf('storage')" />
  </main>
</template>
