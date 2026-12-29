<script setup lang="ts">
// The words under a slider, each at the place of its value.
import type { SliderMark } from '../../workstation/sliderScales';

defineProps<{ marks: readonly SliderMark[] }>();

/** A mark moves back by its own width as far as it stands along the slider, so the end ones stay inside. */
function placeStyle({ place }: SliderMark): { left: string; transform: string } {
  const share = `${(place * 100).toFixed(1)}%`;
  return { left: share, transform: `translateX(-${share})` };
}
</script>

<template>
  <div class="ra-param-scale ra-param-scale--placed">
    <span v-for="mark in marks" :key="mark.text" :style="placeStyle(mark)">{{ mark.text }}</span>
  </div>
</template>
