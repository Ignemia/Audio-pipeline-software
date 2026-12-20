<script setup lang="ts">
// Task 21-002A: stream the master output into an existing virtual input (default None, D5).
import { computed, onMounted, onUnmounted, ref } from 'vue';
import { outputRouting, refreshDevices, refreshOutputRouting, setMasterDestination, unflagVirtualInput } from '../../workstation/wsOutputRouting';
import { bridge } from '../../workstation/wsState';

const STATUS_POLL_MS = 2000;
let pollId: number | null = null;

const options = computed(() => {
  const opts = [{ value: '', label: 'None (do not stream into a virtual input)' }];
  for (const d of outputRouting.virtualOutputs) {
    opts.push({ value: d.name, label: d.virtual_source === 'user' ? `${d.name} (added by you)` : d.name });
  }
  const saved = outputRouting.masterDevice;
  if (saved && !opts.some((o) => o.value === saved)) opts.push({ value: saved, label: `${saved} (not connected)` });
  return opts;
});

const status = computed(() => {
  const m = outputRouting.master;
  if (!outputRouting.masterDevice || !m || m.state === 'none') return { cls: '', text: 'Not streaming' };
  if (m.state === 'streaming') {
    return { cls: 'is-ok', text: `Streaming · buffer ${m.fill_ms.toFixed(1)} ms · drift ${m.drift_ppm.toFixed(0)} ppm · dropouts ${m.underruns + (m.hard_skips ?? 0)}` };
  }
  if (m.state === 'missing') return { cls: 'is-warn', text: `Device not found: ${m.device}` };
  return { cls: 'is-err', text: m.message || 'Could not open the device' };
});

const userFlags = computed(() => outputRouting.userFlags);
const isMissing = computed(() => Boolean(outputRouting.masterDevice) && outputRouting.master?.state === 'missing');
// Prefix of MSG_RECORDING_DEVICE (master_output_constants): reopening a capture-only device never helps.
const RECORDING_DEVICE_PREFIX = 'This is a recording device';
// Reconnect only when a reopen can help. Older servers omit `retryable`: fall back to any error except the
// recording-device one; `missing` never qualifies (press “Refresh devices” to find it, KD-011).
const canReconnect = computed((): boolean => {
  const m = outputRouting.master;
  if (!outputRouting.masterDevice || !m) return false;
  if (typeof m.retryable === 'boolean') return m.retryable;
  return m.state === 'error' && !(m.message ?? '').startsWith(RECORDING_DEVICE_PREFIX);
});

function onSelect(ev: Event): void {
  void setMasterDestination((ev.target as HTMLSelectElement).value);
}

function reconnect(): void {
  void setMasterDestination(outputRouting.masterDevice);
}

// KD-011: rescan the devices (the server reopens the microphone by itself).
const refreshing = ref(false);
async function refresh(): Promise<void> {
  refreshing.value = true;
  try {
    await refreshDevices();
  } finally {
    refreshing.value = false;
  }
}

onMounted(() => {
  if (!bridge.online) return;
  void refreshOutputRouting();
  pollId = window.setInterval(() => void refreshOutputRouting(), STATUS_POLL_MS);
});
onUnmounted(() => {
  if (pollId) window.clearInterval(pollId);
  pollId = null;
});
</script>

<template>
  <div class="ra-param-card" style="grid-column: span 2;">
    <div class="ra-param-label-row">
      <span class="ra-param-name-wrap"><span>Stream Into Virtual Input</span></span>
      <span class="ra-param-val ra-vout-status" :class="status.cls">{{ status.text }}</span>
    </div>
    <select id="output-dest-select" class="ra-param-select" :disabled="!bridge.online" :value="outputRouting.masterDevice" @change="onSelect">
      <option v-for="o in options" :key="o.value" :value="o.value">{{ o.label }}</option>
    </select>
    <div class="ra-vout-row">
      <button type="button" class="ra-btn-secondary ra-vout-add-btn" :disabled="!bridge.online" @click="outputRouting.addOpen = true">＋ Add a new virtual input…</button>
      <button id="output-dest-refresh" type="button" class="ra-btn-secondary ra-vout-add-btn" title="Look for devices that were connected after the app started. Audio pauses for a moment." :disabled="!bridge.online || refreshing" @click="refresh">{{ refreshing ? 'Refreshing…' : '↻ Refresh devices' }}</button>
      <button v-if="canReconnect" id="output-dest-reconnect" type="button" class="ra-btn-secondary ra-vout-add-btn" :disabled="!bridge.online" @click="reconnect">↻ Reconnect</button>
      <span v-if="outputRouting.virtualOutputs.length === 0" class="ra-vout-hint">No virtual cable detected (VB-Cable, VoiceMeeter, Sonar Microphone, Steam Streaming Microphone…).</span>
    </div>
    <div v-if="isMissing" class="ra-vout-hint">Nothing is being sent. Connect the device, then press “↻ Refresh devices”.</div>
    <div v-if="userFlags.length > 0" class="ra-vout-flags">
      <span v-for="n in userFlags" :key="n" class="ra-vout-flag">{{ n }}<button type="button" class="ra-vout-flag-x" :title="`Stop treating ${n} as a virtual input`" @click="unflagVirtualInput(n)">✕</button></span>
    </div>
  </div>
</template>
