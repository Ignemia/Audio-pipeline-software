<script setup lang="ts">
import { computed } from 'vue';
import { NODE_PRESETS } from '../constants/nodePresets';
import type { NodeBaseState, NodeId } from '../types/pipeline';
import { applyNodePreset } from '../workstation/wsPopup';

const props = defineProps<{ type: NodeId; state: NodeBaseState }>();
const dict = computed(() => NODE_PRESETS[props.type] ?? null);
const active = computed(() => (props.state._activePreset ? String(props.state._activePreset) : ''));
/** The name without the picture in front of it. */
const plain = (label: string): string => label.replace(/^[\p{Extended_Pictographic}\uFE0F\u200D\s]+/u, '');
</script>

<template>
  <div v-if="dict" class="ra-node-preset-bar">
    <span class="ra-preset-bar-label">Preset:</span>
    <select v-select-face class="ra-preset-select" :value="active" @change="applyNodePreset(($event.target as HTMLSelectElement).value)">
      <option value="" disabled>Select preset (e.g. Mic Distance / Room Acoustics)...</option>
      <option v-for="(p, k) in dict" :key="k" :value="k">{{ plain(p.label) }}</option>
    </select>
  </div>
</template>
