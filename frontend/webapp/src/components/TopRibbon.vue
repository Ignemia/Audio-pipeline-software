<script setup lang="ts">
import type { HardwareTier } from '../types/pipeline';

defineProps<{
  windowSize: '720' | '1200' | '1600';
  hardwareTier: HardwareTier;
  dimensionsLabel: string;
}>();

const emit = defineEmits<{
  (e: 'set-size', preset: '720' | '1200' | '1600'): void;
  (e: 'set-tier', tier: HardwareTier): void;
  (e: 'reset-wiring'): void;
}>();
</script>

<template>
  <div class="ra-ribbon">
    <div class="ra-ribbon__group">
      <span>Viewport:</span>
      <button id="btn-size-720" type="button" class="ra-btn ra-btn--sm" :class="{ 'ra-btn--primary': windowSize === '720' }" @click="emit('set-size', '720')">720p</button>
      <button id="btn-size-1200" type="button" class="ra-btn ra-btn--sm" :class="{ 'ra-btn--primary': windowSize === '1200' }" @click="emit('set-size', '1200')">1200p</button>
      <button id="btn-size-1600" type="button" class="ra-btn ra-btn--sm" :class="{ 'ra-btn--primary': windowSize === '1600' }" @click="emit('set-size', '1600')">1600p</button>
      <span id="ribbon-dim-badge" class="ra-mono">{{ dimensionsLabel }}</span>
    </div>

    <div class="ra-ribbon__group">
      <span>Compute Tier:</span>
      <button id="btn-hw-budget" type="button" class="ra-btn ra-btn--sm" :class="{ 'ra-btn--primary': hardwareTier === 'budget' }" @click="emit('set-tier', 'budget')">CPU Lite</button>
      <button id="btn-hw-mid" type="button" class="ra-btn ra-btn--sm" :class="{ 'ra-btn--primary': hardwareTier === 'mid' }" @click="emit('set-tier', 'mid')">Balanced</button>
      <button id="btn-hw-high" type="button" class="ra-btn ra-btn--sm" :class="{ 'ra-btn--primary': hardwareTier === 'high' }" @click="emit('set-tier', 'high')">GPU Studio</button>
      <button type="button" class="ra-btn ra-btn--sm" @click="emit('reset-wiring')">Reset Wiring</button>
    </div>
  </div>
</template>
