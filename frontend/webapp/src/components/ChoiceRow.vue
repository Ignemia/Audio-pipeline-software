<script setup lang="ts" generic="Id extends string">
// A row of choices with one of them picked. The caller names the row and may give it a modifier class.
export interface ChoiceItem<Id extends string = string> {
  id: Id;
  label: string;
  /** Element id of the button. */
  elementId: string;
  title?: string;
}

defineProps<{ options: readonly ChoiceItem<Id>[]; active: Id | null }>();
defineEmits<{ (e: 'select', id: Id): void }>();
</script>

<template>
  <div class="ra-choice-row" role="group">
    <button
      v-for="option in options"
      :id="option.elementId"
      :key="option.id"
      type="button"
      class="ra-choice-row__btn"
      :class="{ 'is-active': option.id === active }"
      :aria-pressed="option.id === active"
      :title="option.title"
      @click="$emit('select', option.id)"
    >{{ option.label }}</button>
  </div>
</template>
