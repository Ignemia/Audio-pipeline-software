<script setup lang="ts">
// Review workspace (legacy review.html <main> + review.js selectTake/_renderSnapshot).
import { computed, onBeforeUnmount, onMounted, ref } from 'vue';
import { ReviewConstants as RC } from '../review/ReviewConstants';
import {
  getDurationSec, review, reviewCanvases, renderWaveforms, seekTo, setActiveTrack, setVolume, stopPlayback, toggleLoop, togglePlay,
} from '../review/reviewController';

const waveRaw = ref<HTMLCanvasElement | null>(null);
const waveProc = ref<HTMLCanvasElement | null>(null);
const take = computed(() => review.selectedTake);
const isA = computed(() => review.activeTrack === RC.TRACK_A);
const signed = (v: unknown): string => `${Number(v) >= 0 ? '+' : ''}${Number(v).toFixed(2)} dB`;
const dbfs = (v: unknown): string => `${Number(v).toFixed(2)} dBFS`;

const micName = computed(() => {
  const t = take.value;
  const dev = t?.node_params_snapshot?.input?.params?.dev;
  return (t && t.input_device_name) || (typeof dev === 'string' && dev ? dev : '') || 'Default Microphone';
});
const trackBTitle = computed(() => {
  const t = take.value;
  if (!t) return 'Selected Monitor Output';
  return `${t.audition_label || 'Selected Monitor Output'}${t.environment_mode === 'implemented_only' ? ' · [🧪 Test Env]' : ''}`;
});
const snapshot = computed(() => {
  const t = take.value;
  const snap = (t && t.node_params_snapshot) || {};
  const selected = new Set(t?.selected_node_ids || []);
  return Object.entries(snap)
    .filter(([k]) => k !== 'user_note')
    .map(([nodeId, info]) => {
      const params = info && info.params ? info.params : {};
      const pairs = Object.entries(params).filter(([, v]) => typeof v !== 'object').map(([k, v]) => `${k}: ${v}`).join(' · ');
      return { nodeId, selected: selected.has(nodeId), enabled: Boolean(info) && info.enabled !== false, params: pairs || 'Default passthrough' };
    });
});

function onSeek(ev: MouseEvent): void {
  const duration = getDurationSec();
  if (duration <= 0) return;
  const rect = (ev.currentTarget as HTMLCanvasElement).getBoundingClientRect();
  seekTo(Math.max(0, Math.min(1, (ev.clientX - rect.left) / rect.width)) * duration);
}

onMounted(() => {
  reviewCanvases.raw = waveRaw.value;
  reviewCanvases.proc = waveProc.value;
  renderWaveforms();
});
onBeforeUnmount(() => {
  reviewCanvases.raw = null;
  reviewCanvases.proc = null;
});
</script>

<template>
  <main id="workspace" class="ra-workspace">
    <div id="empty-state" class="ra-empty-state" :style="take ? { display: 'none' } : undefined">
      <h2>No Dual-Track Recordings Yet</h2>
      <p>
        Open the main ResonantAudio Pipeline, select any filter (or Master Output), and click
        <b>⏺ Rec A/B</b>. Live browser monitoring automatically mutes while both the
        <b>Raw Microphone Input</b> and your <b>Selected Monitor Output</b> are recorded sample-aligned for side-by-side comparison here.
      </p>
      <a class="ra-nav-btn" href="index.html" style="display:inline-block;">Open ResonantAudio Pipeline →</a>
    </div>

    <div id="review-content" :style="{ display: take ? 'flex' : 'none', flexDirection: 'column', gap: '18px' }">
      <section class="ra-transport-bar">
        <div class="ra-transport-controls">
          <button id="btn-play" class="ra-t-btn ra-primary" @click="togglePlay()">{{ review.isPlaying ? '⏸ Pause' : '▶ Play' }}</button>
          <button id="btn-stop" class="ra-t-btn" @click="stopPlayback(true)">⏹ Stop</button>
          <button id="btn-loop" class="ra-t-btn" :class="{ 'is-on': review.isLooping }" @click="toggleLoop()">🔁 Loop: {{ review.isLooping ? 'ON' : 'OFF' }}</button>
        </div>

        <div class="ra-ab-switcher">
          <button id="btn-listen-a" class="ra-ab-btn" :class="{ 'ra-active-a': isA }" @click="setActiveTrack(RC.TRACK_A)">A · Raw Mic Input</button>
          <button id="btn-listen-b" class="ra-ab-btn" :class="{ 'ra-active-b': !isA }" @click="setActiveTrack(RC.TRACK_B)">B · {{ take?.audition_label || 'Selected Filter' }}</button>
        </div>

        <div class="ra-transport-right">
          <div class="ra-vol-wrap">
            <span>🔊</span>
            <input id="vol-slider" type="range" min="0" max="1.5" step="0.02" :value="review.volume" title="Review Monitor Gain" @input="setVolume(($event.target as HTMLInputElement).value)">
          </div>
          <div id="time-readout" class="ra-time-readout">{{ review.timeText }}</div>
        </div>
      </section>

      <section class="ra-tracks-grid">
        <article id="card-track-a" class="ra-track-card" :class="{ 'ra-listening-a': isA }">
          <div class="ra-track-head">
            <div class="ra-track-title-wrap">
              <span class="ra-track-badge ra-badge-a">TRACK A</span>
              <span class="ra-track-name">Raw Microphone Input</span>
            </div>
            <a id="dl-raw" class="ra-dl-link" :href="take?.raw_audio_url || '#'" download>⬇ WAV</a>
          </div>
          <div id="wrap-raw" class="ra-wave-wrap">
            <canvas id="wave-raw" ref="waveRaw" @click="onSeek"></canvas>
          </div>
          <div class="ra-track-foot">
            <span>Peak: <b id="stat-raw-peak">{{ take ? dbfs(take.raw_peak_dbfs) : '-120.0 dBFS' }}</b></span>
            <span>RMS: <b id="stat-raw-rms">{{ take ? dbfs(take.raw_rms_dbfs) : '-120.0 dBFS' }}</b></span>
          </div>
        </article>

        <article id="card-track-b" class="ra-track-card" :class="{ 'ra-listening-b': !isA }">
          <div class="ra-track-head">
            <div class="ra-track-title-wrap">
              <span class="ra-track-badge ra-badge-b">TRACK B</span>
              <span id="track-b-title" class="ra-track-name">{{ trackBTitle }}</span>
            </div>
            <a id="dl-proc" class="ra-dl-link" :href="take?.processed_audio_url || '#'" download>⬇ WAV</a>
          </div>
          <div id="wrap-proc" class="ra-wave-wrap">
            <canvas id="wave-proc" ref="waveProc" @click="onSeek"></canvas>
          </div>
          <div class="ra-track-foot">
            <span>Peak: <b id="stat-proc-peak">{{ take ? dbfs(take.proc_peak_dbfs) : '-120.0 dBFS' }}</b></span>
            <span>RMS: <b id="stat-proc-rms">{{ take ? dbfs(take.proc_rms_dbfs) : '-120.0 dBFS' }}</b></span>
          </div>
        </article>
      </section>

      <section class="ra-kpi-row">
        <div class="ra-kpi-card">
          <div class="ra-kpi-label">Microphone</div>
          <div id="kpi-mic" class="ra-kpi-val" style="font-size:13px; color:#38bdf8;" :title="take ? micName : undefined">{{ take ? micName : '—' }}</div>
        </div>
        <div class="ra-kpi-card">
          <div class="ra-kpi-label">Audition Target</div>
          <div id="kpi-audition" class="ra-kpi-val" style="font-size:13.5px; color:#2dce89;">{{ take ? take.audition_label || 'Master Output' : '—' }}</div>
        </div>
        <div class="ra-kpi-card">
          <div class="ra-kpi-label">Peak Delta (B − A)</div>
          <div id="kpi-peak-delta" class="ra-kpi-val">{{ take ? signed(take.peak_delta_db) : '0.00 dB' }}</div>
        </div>
        <div class="ra-kpi-card">
          <div class="ra-kpi-label">RMS Delta (B − A)</div>
          <div id="kpi-rms-delta" class="ra-kpi-val">{{ take ? signed(take.rms_delta_db) : '0.00 dB' }}</div>
        </div>
        <div class="ra-kpi-card">
          <div class="ra-kpi-label">Sample Rate</div>
          <div id="kpi-sr" class="ra-kpi-val">{{ take ? `${Number(take.sample_rate || 48000).toLocaleString()} Hz` : '48,000 Hz' }}</div>
        </div>
        <div class="ra-kpi-card">
          <div class="ra-kpi-label">Aligned Frames</div>
          <div id="kpi-frames" class="ra-kpi-val">{{ take ? Number(take.frame_count || 0).toLocaleString() : '0' }}</div>
        </div>
      </section>

      <section class="ra-snapshot-card">
        <div class="ra-snapshot-title">Captured Pipeline &amp; Filter Parameter Snapshot</div>
        <div id="snapshot-grid" class="ra-snapshot-grid">
          <div v-if="snapshot.length === 0" style="color:var(--text-dim); font-size:12px;">No node parameter metadata captured.</div>
          <div v-for="n in snapshot" :key="n.nodeId" class="ra-snap-node" :class="{ 'is-selected': n.selected }">
            <div class="ra-snap-node-head">
              <span>{{ n.nodeId }}</span>
              <span class="ra-snap-status" :class="{ 'ra-off': !n.enabled }">{{ n.enabled ? 'ACTIVE' : 'BYPASSED' }}</span>
            </div>
            <div class="ra-snap-params">{{ n.params }}</div>
          </div>
        </div>
      </section>
    </div>
  </main>
</template>
