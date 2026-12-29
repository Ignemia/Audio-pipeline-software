<script setup lang="ts">
// Advanced mode: the hidden presets, each with a way back into the list. A small or low window has no line for them,
// so there they are one list beside the preset list.
import { PRESET_TEXT } from '../constants/eqPresetConstants';
import type { HiddenPreset } from '../workstation/eqPresets';
import { isTightDialog } from '../workstation/windowLayout';

defineProps<{ items: HiddenPreset[]; busy: boolean }>();
const emit = defineEmits<{ show: [id: string] }>();

/** Bring the chosen preset back; the list shows its own title again. */
function showChosen(select: HTMLSelectElement): void {
  emit('show', select.value);
  select.value = '';
}
</script>

<template>
  <select v-if="isTightDialog" v-select-face class="ra-preset-bar__select ra-voice-presets__hidden" value=""
    :aria-label="PRESET_TEXT.showHidden" :disabled="busy" @input.stop @change.stop="showChosen($event.target as HTMLSelectElement)">
    <option value="">{{ PRESET_TEXT.hiddenCount }}: {{ items.length }}</option>
    <option v-for="item in items" :key="item.id" :value="item.id">{{ item.title }}</option>
  </select>
  <div v-else class="ra-voice-preset-hidden">
    <span class="ra-voice-preset-hidden__label">Hidden presets:</span>
    <span v-for="item in items" :key="item.id" class="ra-voice-preset-hidden__item">
      <span class="ra-voice-preset-hidden__title">{{ item.title }}</span>
      <button type="button" class="ra-eq__chip" :disabled="busy" @click="emit('show', item.id)">Show again</button>
    </span>
  </div>
</template>
