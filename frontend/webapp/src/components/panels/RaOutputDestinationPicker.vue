<script setup lang="ts">
// Task 21-002A: stream the master output into an existing virtual input (default None, D5).
import { OUTPUT_ROUTING_POLL_MS } from '../../constants/pollingConstants';
import { STREAM_TARGET_LABEL } from '../../constants/settingLabels';
import { computed, ref } from 'vue';
import { connection } from '../../workstation/connection';
import { unlistedReason, withSavedDevice } from '../../workstation/deviceOptions';
import { usePolling } from '../../workstation/polling';
import { sinkDropouts } from '../../workstation/sinkDropouts';
import { noCableText, outputRouting, refreshDevices, refreshOutputRouting, setMasterDestination, unflagVirtualInput } from '../../workstation/wsOutputRouting';
import RaHelpBtn from './RaHelpBtn.vue';


const props = defineProps<{ adv: boolean }>();

const options = computed(() => {
  const opts = [{ value: '', label: 'None (do not stream into a virtual input)' }];
  for (const device of outputRouting.virtualOutputs) {
    opts.push({ value: device.name, label: device.virtual_source === 'user' ? `${device.name} (added by you)` : device.name });
  }
  return withSavedDevice(opts, outputRouting.masterDevice, unlistedReason(outputRouting.routingRead));
});

const status = computed(() => {
  const master = outputRouting.master;
  if (!outputRouting.masterDevice || !master || master.state === 'none') return { cls: '', text: 'Not streaming' };
  if (master.state === 'streaming') {
    const clocks = props.adv ? ` · buffer ${master.fill_ms.toFixed(1)} ms · drift ${master.drift_ppm.toFixed(0)} ppm` : '';
    return { cls: 'is-ok', text: `Streaming${clocks} · dropouts ${sinkDropouts(master)}` };
  }
  if (master.state === 'missing') return { cls: 'is-warn', text: `Device not found: ${master.device}` };
  return { cls: 'is-err', text: master.message || 'Could not open the device' };
});

const userFlags = computed(() => outputRouting.userFlags);
const isMissing = computed(() => Boolean(outputRouting.masterDevice) && outputRouting.master?.state === 'missing');
// Reconnect only when a reopen can help (`retryable`); `missing` never qualifies (press
// “Refresh devices” to find it, KD-011).
const canReconnect = computed((): boolean => Boolean(outputRouting.masterDevice) && outputRouting.master?.retryable === true);

/** Stream into the picked device. */
function onSelect(ev: Event): void {
  void setMasterDestination((ev.target as HTMLSelectElement).value);
}

/** Open the saved device again. */
function reconnect(): void {
  void setMasterDestination(outputRouting.masterDevice);
}

// KD-011: rescan the devices (the server reopens the microphone by itself).
const refreshing = ref(false);
/** Look for the devices again. */
async function refresh(): Promise<void> {
  refreshing.value = true;
  try {
    await refreshDevices();
  } finally {
    refreshing.value = false;
  }
}

usePolling(refreshOutputRouting, OUTPUT_ROUTING_POLL_MS, () => connection.online);
</script>

<template>
  <div class="ra-param-card ra-param-card--wide">
    <div class="ra-param-card__head">
      <span class="ra-param-card__name"><span>{{ STREAM_TARGET_LABEL }}</span><RaHelpBtn help-key="io_stream" /></span>
      <span class="ra-param-card__value ra-vout__status" :class="status.cls">{{ status.text }}</span>
    </div>
    <select v-select-face :aria-label="STREAM_TARGET_LABEL" id="ra-output-dest-select" class="ra-param-card__select" :disabled="!connection.online" :value="outputRouting.masterDevice" @change="onSelect">
      <option v-for="option in options" :key="option.value" :value="option.value">{{ option.label }}</option>
    </select>
    <div class="ra-vout__row">
      <button type="button" class="ra-btn ra-btn--secondary ra-vout__add" :disabled="!connection.online" @click="outputRouting.addOpen = true">＋ Add a new virtual input…</button>
      <button id="ra-output-dest-refresh" type="button" class="ra-btn ra-btn--secondary ra-vout__add" title="Look for devices that were connected after the app started. Audio pauses for a moment." :disabled="!connection.online || refreshing" @click="refresh">{{ refreshing ? 'Refreshing…' : '↻ Refresh devices' }}</button>
      <button v-if="canReconnect" id="ra-output-dest-reconnect" type="button" class="ra-btn ra-btn--secondary ra-vout__add" :disabled="!connection.online" @click="reconnect">↻ Reconnect</button>
      <span v-if="outputRouting.virtualOutputs.length === 0 && !isMissing" class="ra-vout__hint">{{ noCableText() }}</span>
    </div>
    <div v-if="isMissing" class="ra-vout__hint">Nothing is being sent. Connect the device, then press “↻ Refresh devices”.</div>
    <div v-if="userFlags.length > 0" class="ra-vout__flags">
      <span v-for="name in userFlags" :key="name" class="ra-vout__flag">{{ name }}<button type="button" class="ra-vout__flag-close" :title="`Stop treating ${name} as a virtual input`" @click="unflagVirtualInput(name)">✕</button></span>
    </div>
  </div>
</template>
