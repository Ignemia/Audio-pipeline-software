<script setup lang="ts">
// Preset bar of the equalizer popup: list, pitch button, save, rename, delete and hide.
import { computed, ref, watch } from 'vue';
import { FLAT_PRESET_ID, PRESET_TEXT } from '../constants/eqPresetConstants';
import { TOAST_LONG_MS } from '../constants/toastConstants';
import type { NodeBaseState } from '../types/pipeline';
import { connection } from '../workstation/connection';
import { activePreset, hiddenPresets, ownKey, pitchLabel, presetOptions } from '../workstation/eqPresets';
import {
  choosePitch, choosePreset, deletePreset, eqPresetState, errorPlace, loadEqLibrary, renamePreset, saveAsPreset,
  setPresetHidden,
} from '../workstation/eqPresetStore';
import { isTightDialog } from '../workstation/windowLayout';
import { showToast } from '../workstation/toast';
import EqHiddenPresets from './EqHiddenPresets.vue';
import EqPresetNameField from './EqPresetNameField.vue';

const props = defineProps<{ state: NodeBaseState; adv: boolean }>();

const library = computed(() => eqPresetState.library);
const active = computed(() => (library.value ? activePreset(library.value, props.state._activePreset) : null));
const options = computed(() => (library.value ? presetOptions(library.value, props.state._activePreset) : null));
const hidden = computed(() => (library.value ? hiddenPresets(library.value) : []));
// Without a list nothing is known about the loaded curve, so the list must not say "Custom".
const placeholder = computed(() => {
  if (library.value) return PRESET_TEXT.custom;
  return eqPresetState.error ? PRESET_TEXT.unavailable : PRESET_TEXT.loading;
});
const canRetry = computed(() => connection.online && !library.value && Boolean(eqPresetState.error));
const selected = computed(() => {
  if (!active.value) return '';
  return active.value.own ? ownKey(active.value.id) : active.value.id;
});
const note = computed(() => active.value?.note ?? '');
const errorAt = computed(() => errorPlace(isTightDialog.value, library.value !== null));
// A small or low window has no room for the note and error lines, so the list carries them as its tooltip.
const listTitle = computed(() => [
  note.value, active.value?.hidden ? PRESET_TEXT.hiddenActive : '',
  errorAt.value === 'tooltip' ? eqPresetState.error : '',
].filter(Boolean).join(' ') || undefined);
const canHide = computed(() => active.value !== null && !active.value.hidden && active.value.id !== FLAT_PRESET_ID);

watch(() => eqPresetState.error, (error) => {
  if (error && errorAt.value === 'message') showToast(error, 'error', TOAST_LONG_MS);
});

const naming = ref<'save' | 'rename' | null>(null);
const nameError = ref('');
const confirmingDelete = ref(false);

/** Close the name field and forget its message. */
function closeField(): void {
  naming.value = null;
  nameError.value = '';
}

watch(() => props.state._activePreset, () => {
  closeField();
  confirmingDelete.value = false;
});

/** Open the name field for a new preset or for renaming. */
function openField(kind: 'save' | 'rename'): void {
  nameError.value = '';
  naming.value = kind;
}

/** Save or rename; the field stays open with the reason when it was not done. */
async function submitName(title: string): Promise<void> {
  const result = naming.value === 'rename' && active.value
    ? await renamePreset(active.value.id, title)
    : await saveAsPreset(title);
  if (result.outcome === 'done') closeField();
  else nameError.value = result.error;
}

/** The first click asks, the second one deletes. */
function askDelete(): void {
  if (!active.value) return;
  if (!confirmingDelete.value) {
    confirmingDelete.value = true;
    return;
  }
  confirmingDelete.value = false;
  void deletePreset(active.value.id);
}
</script>

<template>
  <div class="ra-eq-preset-bar">
    <div class="ra-eq-preset-bar__row">
      <label class="ra-preset-bar-label" for="ra-eq-preset-select">Preset:</label>
      <select v-select-face id="ra-eq-preset-select" class="ra-preset-select ra-eq-preset-bar__select" :value="selected"
        :title="listTitle" :disabled="!options" @change.stop="choosePreset(($event.target as HTMLSelectElement).value)">
        <option v-if="!active" value="">{{ placeholder }}</option>
        <template v-if="options">
          <optgroup :label="PRESET_TEXT.builtinGroup">
            <option v-for="option in options.builtins" :key="option.value" :value="option.value">{{ option.title }}</option>
          </optgroup>
          <optgroup v-if="options.own.length" :label="PRESET_TEXT.ownGroup">
            <option v-for="option in options.own" :key="option.value" :value="option.value">{{ option.title }}</option>
          </optgroup>
        </template>
      </select>

      <button v-if="canRetry" type="button" class="ra-eq-chip-btn" @click="loadEqLibrary()">{{ PRESET_TEXT.retry }}</button>

      <div v-if="active && active.pitches.length" class="ra-eq-preset-bar__pitch" role="group"
        aria-labelledby="ra-eq-preset-pitch-label" :title="PRESET_TEXT.pitchHint">
        <span id="ra-eq-preset-pitch-label" class="ra-preset-bar-label">{{ PRESET_TEXT.pitchLabel }}:</span>
        <div class="ra-mode-switch-wrap">
          <button v-for="pitch in active.pitches" :key="pitch" type="button" class="ra-mode-switch-btn"
            :class="{ 'is-active': active.pitch === pitch }" :aria-pressed="active.pitch === pitch" @click="choosePitch(pitch)">
            {{ pitchLabel(active.id, pitch) }}
          </button>
        </div>
      </div>

      <button v-if="library && !active && naming !== 'save'" id="ra-eq-preset-save" type="button" class="ra-eq-chip-btn"
        :disabled="eqPresetState.busy" @click="openField('save')">Save as preset</button>
      <template v-if="active?.own">
        <button type="button" class="ra-eq-chip-btn" :disabled="eqPresetState.busy" @click="openField('rename')">Rename</button>
        <button type="button" class="ra-eq-chip-btn ra-eq-preset-bar__delete" :class="{ 'is-confirming': confirmingDelete }"
          :disabled="eqPresetState.busy" @click="askDelete" @blur="confirmingDelete = false">
          {{ confirmingDelete ? 'Really delete?' : 'Delete' }}
        </button>
      </template>
      <button v-if="active && canHide" type="button" class="ra-eq-chip-btn" :disabled="eqPresetState.busy"
        title="Take this preset off the list. Advanced mode brings it back." @click="setPresetHidden(active.id, true)">
        Hide
      </button>
      <EqHiddenPresets v-if="isTightDialog && adv && hidden.length" :items="hidden" :busy="eqPresetState.busy"
        @show="setPresetHidden($event, false)" />
    </div>

    <EqPresetNameField v-if="naming" :key="naming" :initial="naming === 'rename' ? (active?.title ?? '') : ''"
      :error="nameError" :busy="eqPresetState.busy" @submit="submitName" @cancel="closeField" />
    <p v-if="eqPresetState.error && errorAt === 'line'" class="ra-eq-preset-bar__error" role="alert">{{ eqPresetState.error }}</p>
    <p v-if="note" class="ra-eq-preset-bar__note">{{ note }}</p>
    <p v-if="active?.hidden" class="ra-eq-preset-bar__note">{{ PRESET_TEXT.hiddenActive }}</p>
    <EqHiddenPresets v-if="!isTightDialog && adv && hidden.length" :items="hidden" :busy="eqPresetState.busy"
      @show="setPresetHidden($event, false)" />
  </div>
</template>
