<script setup lang="ts">
import type { DownloadState } from '../../workstation/modelsApi';

// Starts a model download; the panel around it asks for the progress.
defineProps<{ state: DownloadState; label?: string; retryLabel?: string }>();
defineEmits<{ start: [] }>();
</script>

<template>
  <button class="ra-seg-opt-btn" :disabled="state === 'running'" @click="$emit('start')">
    {{ state === 'running' ? 'Downloading…' : state === 'failed' ? retryLabel ?? 'Retry' : label ?? 'Download' }}
  </button>
</template>
