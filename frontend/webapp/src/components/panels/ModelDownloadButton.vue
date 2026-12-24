<script setup lang="ts">
import { computed } from 'vue';
import type { DownloadState } from '../../workstation/modelsApi';

// Starts a model download; the panel around it asks for the progress.
const props = defineProps<{ state: DownloadState; label?: string; retryLabel?: string }>();
defineEmits<{ start: [] }>();

const caption = computed(() => {
  if (props.state === 'running') return 'Downloading…';
  if (props.state === 'failed') return props.retryLabel ?? 'Retry';
  return props.label ?? 'Download';
});
</script>

<template>
  <button class="ra-seg-opt-btn" :disabled="state === 'running'" @click="$emit('start')">
    {{ caption }}
  </button>
</template>
