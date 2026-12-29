<script setup lang="ts" generic="Value extends string | number | boolean">
// One setting with a few choices: its name, what is chosen in words, and a button for each choice. A class given by
// the parent goes on the card, and the slot is what stands under the buttons.
import type { HelpKey } from '../../constants/clarifications';
import ChipLabel from './ChipLabel.vue';
import HelpBtn from './HelpBtn.vue';

/** One button. */
export interface ParamOption<Choice> {
  value: Choice;
  label: string;
  /** Element id of the button. */
  id?: string;
}

defineProps<{
  label: string;
  help: HelpKey;
  options: readonly ParamOption<Value>[];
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
    <div class="ra-param-label-row">
      <span class="ra-param-name-wrap"><span>{{ label }}</span><HelpBtn :help-key="help" /></span>
      <span v-if="text !== undefined" :id="textId" class="ra-param-val" :class="{ 'ra-param-val--below': isTextBelow }">{{ text }}</span>
    </div>
    <div class="ra-seg-options" :class="layout && `ra-seg-options--${layout}`" role="group" :aria-label="label">
      <button v-for="option in options" :id="option.id" :key="String(option.value)" type="button" class="ra-seg-opt-btn"
        :class="{ 'ra-two-line': isTwoLine, 'is-active': option.value === value }" :aria-pressed="option.value === value" @click="emit('change', option.value)">
        <ChipLabel v-if="isTwoLine" :text="option.label" /><template v-else>{{ option.label }}</template>
      </button>
    </div>
    <slot />
  </div>
</template>
