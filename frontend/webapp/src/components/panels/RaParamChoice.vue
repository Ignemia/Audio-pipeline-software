<script setup lang="ts" generic="Value extends string | number | boolean">
// One setting with a few choices: its name, what is chosen in words, and a button for each choice. A class given by
// the parent goes on the card, and the slot is what stands under the buttons.
import type { HelpKey } from '../../constants/clarifications';
import RaChoiceRow, { type ChoiceOption } from '../RaChoiceRow.vue';
import RaHelpBtn from './RaHelpBtn.vue';

defineProps<{
  label: string;
  help: HelpKey;
  options: readonly ChoiceOption<Value>[];
  value: Value;
  /** What is chosen, in words; none means that the buttons say enough. */
  text?: string;
  /** Element id of these words. */
  textId?: string;
  /** Long words stand below the name. */
  isTextBelow?: boolean;
  /** The brackets of a label take a second line. */
  isTwoLine?: boolean;
  /** Another spacing of the buttons. */
  layout?: 'roomy' | 'detect';
}>();
const emit = defineEmits<{ change: [value: Value] }>();
</script>

<template>
  <div class="ra-param-card">
    <div class="ra-param-card__head">
      <span class="ra-param-card__name"><span>{{ label }}</span><RaHelpBtn :help-key="help" /></span>
      <span v-if="text !== undefined" :id="textId" class="ra-param-card__value" :class="{ 'ra-param-card__value--below': isTextBelow }">{{ text }}</span>
    </div>
    <RaChoiceRow class="ra-seg-options" :class="layout && `ra-seg-options--${layout}`" button-class="ra-seg-opt-btn" :aria-label="label"
      :options="options" :value="value" :is-two-line="isTwoLine" @change="emit('change', $event)" />
    <slot />
  </div>
</template>
