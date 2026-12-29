<script setup lang="ts">
import { computed } from 'vue';
import type { DownloadState } from '../../workstation/modelsApi';

// Starts a model download and cancels it while it runs; the panel around it asks for the progress.
const props = defineProps<{ state: DownloadState; label?: string; retryLabel?: string }>();
defineEmits<{ start: []; cancel: [] }>();

const caption = computed(() => {
  if (props.state === 'running') return 'Cancel Download';
  if (props.state === 'cancelling') return 'Cancelling…';
  if (props.state === 'failed') return props.retryLabel ?? 'Retry';
  return props.label ?? 'Download';
});
</script>

<template>
  <button class="ra-segments__btn" :disabled="state === 'cancelling'" @click="state === 'running' ? $emit('cancel') : $emit('start')">
    {{ caption }}
  </button>
</template>
