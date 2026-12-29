<script setup lang="ts">
import { computed } from 'vue';
import { NODE_PRESETS } from '../constants/nodePresets';
import type { NodeBaseState, NodeId } from '../types/pipeline';
import { applyNodePreset } from '../workstation/wsPopup';

const props = defineProps<{ type: NodeId; state: NodeBaseState }>();
const dict = computed(() => NODE_PRESETS[props.type] ?? null);
const active = computed(() => (props.state._activePreset ? String(props.state._activePreset) : ''));
</script>

<template>
  <div v-if="dict" class="ra-preset-bar">
    <span class="ra-preset-bar__label">Preset:</span>
    <select v-select-face aria-label="Preset" class="ra-preset-bar__select" :value="active" @change="applyNodePreset(($event.target as HTMLSelectElement).value)">
      <option value="" disabled>Custom</option>
      <option v-for="(preset, presetKey) in dict" :key="presetKey" :value="presetKey">{{ preset.label }}</option>
    </select>
  </div>
</template>
