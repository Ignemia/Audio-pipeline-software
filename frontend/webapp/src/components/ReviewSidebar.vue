<script setup lang="ts">
// Saved Takes sidebar (legacy review.js _renderSidebar).
import type { RecordingTake } from '../types/review';
import { deleteTake, refreshTakes, review, selectTake } from '../review/reviewController';

function deltaStr(t: RecordingTake): string {
  const d = Number(t.rms_delta_db);
  return `${Number(t.rms_delta_db) >= 0 ? '+' : ''}${d.toFixed(1)} dB RMS`;
}
function created(t: RecordingTake): string {
  return t.created_iso ? new Date(t.created_iso).toLocaleString() : t.recording_id;
}
function micLabel(t: RecordingTake): string {
  const dev = t.node_params_snapshot?.input?.params?.dev;
  return t.input_device_name || (typeof dev === 'string' ? dev : '') || '';
}
function onCardClick(e: MouseEvent, t: RecordingTake): void {
  const el = e.target as HTMLElement | null;
  if (el && el.classList.contains('ra-take-delete-btn')) return;
  void selectTake(t);
}
</script>

<template>
  <aside class="ra-sidebar">
    <div class="ra-sidebar-header">
      <span class="ra-sidebar-title">Saved Takes (<span id="sidebar-count">{{ review.takes.length }}</span>)</span>
      <button id="btn-refresh-takes" class="ra-nav-btn" style="padding:4px 9px; font-size:11px;" @click="refreshTakes()">↻ Refresh</button>
    </div>
    <div id="takes-list" class="ra-takes-list">
      <div v-if="review.loadError" style="color:#fda4af; font-size:12px; padding:10px;">Unable to contact Python backend at /api/recordings.</div>
      <template v-else>
        <div v-for="t in review.takes" :key="t.recording_id" class="ra-take-card"
          :class="{ 'is-active': review.selectedTake?.recording_id === t.recording_id }" @click="onCardClick($event, t)">
          <div class="ra-take-card-top">
            <div class="ra-take-label" :title="t.audition_label">{{ t.audition_label || t.recording_id }}</div>
            <button class="ra-take-delete-btn" title="Delete recording" @click.stop="deleteTake(t.recording_id)">×</button>
          </div>
          <div class="ra-take-meta">
            <span>{{ Number(t.duration_sec).toFixed(2) }} s</span>
            <span>{{ deltaStr(t) }}</span>
          </div>
          <div v-if="micLabel(t)" class="ra-take-time" :title="micLabel(t)">🎙️ {{ micLabel(t) }}</div>
          <div class="ra-take-time">{{ created(t) }}</div>
          <span v-if="t.environment_mode === 'implemented_only'" class="ra-take-env-badge">🧪 Test Env</span>
        </div>
      </template>
    </div>
  </aside>
</template>
