<script setup lang="ts">
import { clampNumber } from '../../../../shared/src/types/common';
import type { SliderSpec } from './sliderSpec';
import { inputNumber } from '../../workstation/inputEvents';
import RaHelpBtn from './RaHelpBtn.vue';

// One setting with a slider: its name, the slider and the value in words. A class given by the parent goes on the card.
// The slot is what stands under the slider, `above` what stands over it.
const props = defineProps<{ slider: SliderSpec }>();
/** `change` follows the drag, `release` comes once at its end. */
const emit = defineEmits<{ change: [value: number]; release: [value: number] }>();

/** The value of the slider, held at its limits; a knob that went past one goes back to it. */
function heldValue(event: Event): number {
  const { min, max, lowest = min, highest = max } = props.slider;
  const value = inputNumber(event);
  const held = clampNumber(value, lowest, highest);
  if (held !== value) (event.target as HTMLInputElement).value = String(held);
  return held;
}
</script>

<template>
  <div class="ra-param-card">
    <div class="ra-param-card__head">
      <span class="ra-param-card__name"><span>{{ slider.label }}</span><RaHelpBtn v-if="slider.help" :help-key="slider.help" /></span>
      <span :id="slider.id" class="ra-param-card__value" :class="{ 'ra-param-card__value--below': slider.isTextBelow }">{{ slider.text }}</span>
    </div>
    <slot name="above" />
    <input :id="slider.inputId" type="range" class="ra-param-card__slider" :min="slider.min" :max="slider.max" :step="slider.step" :value="slider.value"
      :aria-label="slider.spokenLabel ?? slider.label" :aria-valuetext="slider.spokenText ?? slider.text"
      @input="emit('change', heldValue($event))" @change="emit('release', heldValue($event))">
    <slot />
  </div>
</template>
