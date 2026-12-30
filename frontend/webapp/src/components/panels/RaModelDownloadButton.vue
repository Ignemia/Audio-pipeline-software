<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, ref } from 'vue';
import type { DownloadState } from '../../workstation/modelsApi';

// Starts a model download and cancels it while it runs; the panel around it asks for the progress.
// `next` is the id of what takes the keyboard focus when the button goes away with it.
const props = defineProps<{ state: DownloadState; next: string; label?: string; retryLabel?: string }>();
defineEmits<{ start: []; cancel: [] }>();

const caption = computed(() => {
  if (props.state === 'running') return 'Cancel Download';
  if (props.state === 'cancelling') return 'Cancelling…';
  if (props.state === 'failed') return props.retryLabel ?? 'Retry';
  return props.label ?? 'Download';
});

const button = ref<HTMLButtonElement | null>(null);
onBeforeUnmount(() => {
  if (!button.value || document.activeElement !== button.value) return;
  void nextTick(() => document.getElementById(props.next)?.focus()); // not there when the whole dialog closes
});
</script>

<template>
  <button ref="button" class="ra-segments__btn" :disabled="state === 'cancelling'" @click="state === 'running' ? $emit('cancel') : $emit('start')">
    {{ caption }}
  </button>
</template>
