<script setup lang="ts">
import type { SliderSpec } from './sliderSpec';
import HelpBtn from './HelpBtn.vue';

// One setting with a slider: its name, the slider and the value in words. A class given by the parent goes on the card.
defineProps<{ slider: SliderSpec }>();
const emit = defineEmits<{ change: [value: number] }>();
/** Report the number of the slider. */
const onInput = (ev: Event): void => emit('change', parseFloat((ev.target as HTMLInputElement).value));
</script>

<template>
  <div class="ra-param-card">
    <div class="ra-param-label-row">
      <span class="ra-param-name-wrap"><span>{{ slider.label }}</span><HelpBtn v-if="slider.help" :help-key="slider.help" /></span>
      <span :id="slider.id" class="ra-param-val">{{ slider.text }}</span>
    </div>
    <input type="range" class="ra-param-slider" :min="slider.min" :max="slider.max" :step="slider.step" :value="slider.value" :aria-label="slider.label" :aria-valuetext="slider.text" @input="onInput">
  </div>
</template>
