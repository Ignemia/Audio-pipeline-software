<script setup lang="ts" generic="Id extends string">
// A row of tabs with one selected: click or arrow keys. The caller gives the look as classes.
import { nextTick, ref } from 'vue';
import { tabAfter } from '../workstation/tabStep';

export interface TabItem<Id extends string = string> {
  id: Id;
  label: string;
  /** Element id of the button. */
  elementId?: string;
  /** Element ids of what the tab shows, separated by spaces. */
  controls?: string;
}

const props = defineProps<{ tabs: readonly TabItem<Id>[]; active: Id; tabClass: string; activeClass?: string }>();
const emit = defineEmits<{ (e: 'select', id: Id): void }>();
const rowRef = ref<HTMLElement | null>(null);

function step(by: number): void {
  emit('select', tabAfter(props.tabs.map((tab) => tab.id), props.active, by));
  void nextTick(() => rowRef.value?.querySelector<HTMLElement>('[aria-selected="true"]')?.focus());
}
</script>

<template>
  <div ref="rowRef" role="tablist" @keydown.right.prevent="step(1)" @keydown.left.prevent="step(-1)">
    <button
      v-for="tab in tabs"
      :id="tab.elementId"
      :key="tab.id"
      type="button"
      role="tab"
      :class="[tabClass, tab.id === active ? activeClass : undefined]"
      :aria-selected="tab.id === active"
      :aria-controls="tab.controls"
      :tabindex="tab.id === active ? 0 : -1"
      @click="emit('select', tab.id)"
    >{{ tab.label }}</button>
  </div>
</template>
