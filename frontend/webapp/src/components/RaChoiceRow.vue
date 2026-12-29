<script setup lang="ts" generic="Value extends string | number | boolean">
// The buttons of one choice, with one of them picked: the only place that decides which button is highlighted and says
// so to a screen reader. The caller names the row (aria-label) and gives it its class.
import RaChipLabel from './panels/RaChipLabel.vue';

/** One button. */
export interface ChoiceOption<Choice> {
  value: Choice;
  label: string;
  /** Element id of the button. */
  id?: string;
  title?: string;
  /** The class while it is picked, when it is not `is-active`. */
  activeClass?: string;
}

withDefaults(defineProps<{
  options: readonly ChoiceOption<Value>[];
  value: Value | null;
  buttonClass?: string;
  /** The brackets of a label take a second line. */
  isTwoLine?: boolean;
}>(), { buttonClass: 'ra-choice-row__btn' });
const emit = defineEmits<{ change: [value: Value] }>();
</script>

<template>
  <div role="group">
    <button v-for="option in options" :id="option.id" :key="String(option.value)" type="button"
      :class="[buttonClass, { 'ra-two-line': isTwoLine, [option.activeClass ?? 'is-active']: option.value === value }]"
      :aria-pressed="option.value === value" :title="option.title" @click="emit('change', option.value)"
    ><RaChipLabel v-if="isTwoLine" :text="option.label" /><template v-else>{{ option.label }}</template></button>
  </div>
</template>
