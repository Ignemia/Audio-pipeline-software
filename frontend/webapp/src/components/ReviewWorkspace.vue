<script setup lang="ts">
import { computed, ref, watch } from 'vue';
import { drawWaveformCanvas } from '../canvas/dynamicsMeters';
import type { RecordingTake, TrackSide } from '../types/review';

const props = defineProps<{
  take: RecordingTake | null;
  rawBuffer: AudioBuffer | null;
  procBuffer: AudioBuffer | null;
  playing: boolean;
  loop: boolean;
  activeSide: TrackSide;
  volume: number;
  currentTimeSec: number;
  durationSec: number;
}>();

const emit = defineEmits<{
  (e: 'toggle-play'): void;
  (e: 'stop'): void;
  (e: 'toggle-loop'): void;
  (e: 'set-side', side: TrackSide): void;
  (e: 'set-volume', val: number): void;
  (e: 'seek', ratio: number): void;
}>();

const waveRawRef = ref<HTMLCanvasElement | null>(null);
const waveProcRef = ref<HTMLCanvasElement | null>(null);

const progress = computed(() => (props.durationSec > 0 ? props.currentTimeSec / props.durationSec : 0));
const peakDelta = computed(() => {
  if (!props.take) return '—';
  const d = Number(props.take.proc_peak_db ?? 0) - Number(props.take.raw_peak_db ?? 0);
  return `${d >= 0 ? '+' : ''}${d.toFixed(1)} dB`;
});
const rmsDelta = computed(() => {
  if (!props.take) return '—';
  const d = Number(props.take.proc_rms_db ?? 0) - Number(props.take.raw_rms_db ?? 0);
  return `${d >= 0 ? '+' : ''}${d.toFixed(1)} dB`;
});

function redraw(): void {
  drawWaveformCanvas(waveRawRef.value, props.rawBuffer, progress.value, '#38bdf8', 'rgba(56,189,248,0.22)');
  drawWaveformCanvas(waveProcRef.value, props.procBuffer, progress.value, '#2dce89', 'rgba(45,206,137,0.22)');
}

function onCanvasClick(ev: MouseEvent): void {
  const target = ev.currentTarget as HTMLCanvasElement;
  const rect = target.getBoundingClientRect();
  if (rect.width > 0) emit('seek', (ev.clientX - rect.left) / rect.width);
}

watch(() => [props.rawBuffer, props.procBuffer, props.currentTimeSec, props.take], redraw, { flush: 'post' });
</script>

<template>
  <section id="workspace" class="ra-review-main">
    <div v-if="!take" id="empty-state" class="ra-ctrl-card">
      <strong>Select a take on the left to inspect Raw vs. Processed A/B waveforms.</strong>
    </div>

    <div v-else id="review-content" class="ra-ctrl-stack">
      <div class="ra-review-transport">
        <div class="ra-flex-row">
          <button id="btn-play" type="button" class="ra-btn ra-btn--primary" @click="emit('toggle-play')">
            {{ playing ? 'Pause (Space)' : 'Play (Space)' }}
          </button>
          <button id="btn-stop" type="button" class="ra-btn" @click="emit('stop')">Stop</button>
          <button id="btn-loop" type="button" class="ra-btn" :class="{ 'ra-btn--success': loop }" @click="emit('toggle-loop')">Loop</button>
        </div>

        <div class="ra-flex-row">
          <button id="btn-listen-a" type="button" class="ra-btn" :class="{ 'ra-btn--primary': activeSide === 'A' }" @click="emit('set-side', 'A')">Listen A (Raw)</button>
          <button id="btn-listen-b" type="button" class="ra-btn" :class="{ 'ra-btn--success': activeSide === 'B' }" @click="emit('set-side', 'B')">Listen B (Filtered)</button>
        </div>

        <div class="ra-flex-row">
          <input id="vol-slider" type="range" min="0" max="1.5" step="0.05" :value="volume" @input="emit('set-volume', parseFloat(($event.target as HTMLInputElement).value))" />
          <span id="time-readout" class="ra-mono">{{ currentTimeSec.toFixed(2) }}s / {{ durationSec.toFixed(2) }}s</span>
        </div>
      </div>

      <div id="card-track-a" class="ra-wave-card">
        <div class="ra-ctrl-row">
          <strong>Track A · Raw Microphone</strong>
          <div class="ra-flex-row">
            <span id="stat-raw-peak" class="ra-mono">Peak {{ Number(take.raw_peak_db ?? 0).toFixed(1) }} dBFS</span>
            <span id="stat-raw-rms" class="ra-mono">RMS {{ Number(take.raw_rms_db ?? 0).toFixed(1) }} dBFS</span>
            <a id="dl-raw" class="ra-btn ra-btn--sm" :href="take.raw_url || `/api/recordings/${take.recording_id}/audio/raw`" download>WAV</a>
          </div>
        </div>
        <canvas id="wave-raw" ref="waveRawRef" class="ra-wave-canvas" @click="onCanvasClick" />
      </div>

      <div id="card-track-b" class="ra-wave-card">
        <div class="ra-ctrl-row">
          <strong id="track-b-title">Track B · Filtered Output ({{ take.audition_label ?? 'Master' }})</strong>
          <div class="ra-flex-row">
            <span id="stat-proc-peak" class="ra-mono">Peak {{ Number(take.proc_peak_db ?? 0).toFixed(1) }} dBFS</span>
            <span id="stat-proc-rms" class="ra-mono">RMS {{ Number(take.proc_rms_db ?? 0).toFixed(1) }} dBFS</span>
            <a id="dl-proc" class="ra-btn ra-btn--sm" :href="take.processed_url || `/api/recordings/${take.recording_id}/audio/processed`" download>WAV</a>
          </div>
        </div>
        <canvas id="wave-proc" ref="waveProcRef" class="ra-wave-canvas" @click="onCanvasClick" />
      </div>

      <div class="ra-kpi-grid">
        <div class="ra-kpi-tile"><span class="ra-text-dim">Input Device</span><strong id="kpi-mic">{{ take.input_device_name ?? 'Unknown' }}</strong></div>
        <div class="ra-kpi-tile"><span class="ra-text-dim">Audition Tap</span><strong id="kpi-audition">{{ take.audition_mode ?? 'output' }}</strong></div>
        <div class="ra-kpi-tile"><span class="ra-text-dim">Peak Delta</span><strong id="kpi-peak-delta" class="ra-mono">{{ peakDelta }}</strong></div>
        <div class="ra-kpi-tile"><span class="ra-text-dim">RMS Delta</span><strong id="kpi-rms-delta" class="ra-mono">{{ rmsDelta }}</strong></div>
        <div class="ra-kpi-tile"><span class="ra-text-dim">Sample Rate</span><strong id="kpi-sr" class="ra-mono">{{ take.sample_rate ?? 48000 }} Hz</strong></div>
        <div class="ra-kpi-tile"><span class="ra-text-dim">Frames</span><strong id="kpi-frames" class="ra-mono">{{ take.frame_count ?? 0 }}</strong></div>
      </div>
      <div id="snapshot-grid" class="ra-kpi-grid" />
    </div>
  </section>
</template>
