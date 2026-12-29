<script setup lang="ts">
// A button for what cannot be undone: the first click asks, the second one does it. Leaving the button takes it back.
import { ref } from 'vue';

defineProps<{
  label: string;
  question: string;
  /** What a screen reader says for a label that is only a sign. */
  spokenLabel?: string;
  disabled?: boolean;
}>();
const emit = defineEmits<{ confirm: [] }>();
const isAsking = ref(false);

/** Ask first, then report the second click; the second half of a double click is none. */
function onClick(event: MouseEvent): void {
  if (event.detail > 1) return; // nobody has read the question yet
  isAsking.value = !isAsking.value;
  if (!isAsking.value) emit('confirm');
}
</script>

<template>
  <button type="button" class="ra-confirm-btn" :class="{ 'is-confirming': isAsking }" :aria-label="isAsking ? question : spokenLabel" :disabled="disabled" @click="onClick" @blur="isAsking = false">{{ isAsking ? question : label }}</button>
</template>
