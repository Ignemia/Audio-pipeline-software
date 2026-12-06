<script setup lang="ts">
import type { RecordingTake } from '../types/review';

defineProps<{
  takes: RecordingTake[];
  selectedId: string | null;
}>();

const emit = defineEmits<{
  (e: 'refresh'): void;
  (e: 'select', id: string): void;
}>();
</script>

<template>
  <aside class="ra-review-sidebar">
    <div class="ra-ctrl-row">
      <strong>Recorded Takes (<span id="sidebar-count">{{ takes.length }}</span>)</strong>
      <button id="btn-refresh-takes" type="button" class="ra-btn ra-btn--sm" @click="emit('refresh')">Refresh</button>
    </div>

    <div id="takes-list" class="ra-ctrl-stack">
      <div
        v-for="t in takes"
        :key="t.recording_id"
        class="ra-review-take"
        :class="{ 'is-selected': selectedId === t.recording_id }"
        @click="emit('select', t.recording_id)"
      >
        <div class="ra-ctrl-row">
          <strong class="ra-mono">{{ t.recording_id }}</strong>
          <span class="ra-text-dim">{{ Number(t.duration_sec ?? 0).toFixed(1) }}s</span>
        </div>
        <span class="ra-text-dim">{{ t.input_device_name ?? 'Unknown Mic' }}</span>
        <span class="ra-text-dim">{{ t.audition_label ?? 'Master Chain' }}</span>
      </div>
      <p v-if="takes.length === 0" class="ra-text-dim">No takes recorded yet. Record from the workstation header.</p>
    </div>
  </aside>
</template>
