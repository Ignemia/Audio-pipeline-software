<script setup lang="ts">
// Advanced mode: the hidden presets, each with a way back into the list.
import type { HiddenPreset } from '../workstation/eqPresets';

defineProps<{ items: HiddenPreset[]; busy: boolean }>();
const emit = defineEmits<{ show: [id: string] }>();
</script>

<template>
  <div class="ra-eq-preset-hidden">
    <span class="ra-eq-preset-hidden__label">Hidden presets:</span>
    <span v-for="item in items" :key="item.id" class="ra-eq-preset-hidden__item">
      <span class="ra-eq-preset-hidden__title">{{ item.title }}</span>
      <button type="button" class="ra-eq-chip-btn" :disabled="busy" @click="emit('show', item.id)">Show again</button>
    </span>
  </div>
</template>
