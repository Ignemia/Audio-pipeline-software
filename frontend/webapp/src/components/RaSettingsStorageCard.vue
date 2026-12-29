<script setup lang="ts">
import { computed, ref } from 'vue';
import { TOAST_NORMAL_MS } from '../constants/toastConstants';
import { connection } from '../workstation/connection';
import { showToast } from '../workstation/toast';
import { SettingsTransferConstants } from '../constants/settingsTransfer';
import { exportSettings, importSettingsFile } from '../workstation/wsSettingsTransfer';
import { ui } from '../workstation/wsState';
import { resetAllSettings } from '../workstation/settingsReset';
import RaConfirmButton from './RaConfirmButton.vue';

const fileInputRef = ref<HTMLInputElement | null>(null);
const transferTitle = computed(() => (connection.online ? SettingsTransferConstants.EXPORT_HINT : SettingsTransferConstants.OFFLINE_HINT));

/** Ask for a settings file, when the app runs. */
function openImport(): void {
  if (!connection.online) {
    showToast(SettingsTransferConstants.OFFLINE_HINT, 'error', TOAST_NORMAL_MS);
    return;
  }
  if (!fileInputRef.value) return;
  fileInputRef.value.value = '';
  fileInputRef.value.click();
}

/** Import the chosen file. */
function onFileChange(ev: Event): void {
  const input = ev.target as HTMLInputElement;
  const file = input.files && input.files[0];
  input.value = '';
  if (file) void importSettingsFile(file);
}
</script>

<template>
  <div class="ra-storage-card">
    <span class="ra-storage-card__icon">
      <svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">
        <path d="M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11a2 2 0 0 1-2 2z"></path>
        <path d="M17 21v-8H7v8M7 3v5h8"></path>
      </svg>
    </span>
    <div class="ra-storage-card__text">
      <span class="ra-storage-card__title">Local Settings Storage</span>
      <span id="ra-settings-storage-path" class="ra-storage-card__path" :title="ui.storagePath">{{ ui.storagePath }}</span>
    </div>
    <div class="ra-storage-card__actions">
      <button id="ra-btn-export-settings" type="button" class="ra-btn ra-btn--secondary" :disabled="!connection.online" :title="transferTitle" @click="exportSettings()">↓ Export Settings</button>
      <button id="ra-btn-import-settings" type="button" class="ra-btn ra-btn--secondary" :disabled="!connection.online" :title="transferTitle" @click="openImport">↑ Import Settings</button>
      <span class="ra-storage-card__line" aria-hidden="true"></span>
      <RaConfirmButton class="ra-btn ra-btn--secondary is-danger" label="↺ Reset Defaults" question="Really reset?"
        title="Replaces all settings, filters and wires. Your own equalizer presets and your recordings stay." @confirm="resetAllSettings()" />
    </div>
    <input id="ra-settings-import-input" ref="fileInputRef" type="file" accept=".json,application/json" hidden @change="onFileChange">
  </div>
</template>
