<script setup lang="ts">
// Task 21-002A: list every device not already recognised so the user can flag one as a virtual input.
import { computed, nextTick, ref, watch } from 'vue';
import { APP_NAME } from '../constants/appInfo';
import type { ServerAudioDevice } from '../types/outputRouting';
import { activeTab } from '../workstation/useAppTab';
import { showsGraph } from '../workstation/viewRules';
import { flagVirtualInput, loadServerDevices, outputRouting } from '../workstation/wsOutputRouting';
import { bridge } from '../workstation/wsState';
import DialogCloseButton from './DialogCloseButton.vue';

const pendingInput = ref<ServerAudioDevice | null>(null);
const busy = ref(false);
const warningRef = ref<HTMLElement | null>(null);
const dialog = ref<HTMLElement | null>(null);

const playback = computed(() => outputRouting.serverOutputs.filter((d) => !d.is_virtual));
const recording = computed(() => bridge.inputDevices);

watch(
  () => outputRouting.addOpen,
  (open) => {
    pendingInput.value = null;
    if (open) {
      void loadServerDevices();
      void nextTick(() => dialog.value?.focus());
    }
  }
);

/** A recording device needs a second look; the warning may open below the visible part. */
async function warnAbout(device: ServerAudioDevice): Promise<void> {
  pendingInput.value = device;
  await nextTick();
  warningRef.value?.scrollIntoView({ block: 'nearest' });
}

/** Use the picked device as a virtual input and close the dialog. */
async function pick(name: string): Promise<boolean> {
  busy.value = true;
  try {
    const ok = await flagVirtualInput(name, true);
    if (ok) outputRouting.addOpen = false;
    return ok;
  } finally {
    busy.value = false;
  }
}

/** Close the dialog. */
function close(): void {
  outputRouting.addOpen = false;
}
</script>

<template>
  <div id="add-virtual-input-modal" class="ra-modal-overlay" :class="{ 'is-open': outputRouting.addOpen && showsGraph(activeTab) }">
    <div ref="dialog" class="ra-modal-window ra-modal-window-wide" role="dialog" aria-modal="true" aria-labelledby="ra-add-virtual-input-title" tabindex="-1">
      <div class="ra-modal-header">
        <div id="ra-add-virtual-input-title" class="ra-modal-title">＋ Add a New Virtual Input</div>
        <DialogCloseButton title="Close" @click="close" />
      </div>
      <div class="ra-modal-body">
        <div class="ra-vout-notice">
          <b>A "virtual input" is really an OUTPUT device.</b>
          Pick the playback side of a virtual cable, the device that forwards everything it plays into a matching
          virtual microphone (for example "CABLE Input" feeds "CABLE Output"). {{ APP_NAME }} plays its master output
          into it, and Discord, OBS or Zoom then select the matching virtual microphone. Picking ordinary speakers or
          headphones only plays your processed voice out loud.
        </div>
        <div class="ra-settings-section-title">Playback devices (can receive the stream)</div>
        <div class="ra-vout-list">
          <button v-for="d in playback" :key="`o-${d.index}`" type="button" class="ra-vout-item" :disabled="busy" @click="pick(d.name)">
            <span>🔈 {{ d.name }}</span><span class="ra-vout-item-tag">Use as virtual input</span>
          </button>
          <div v-if="playback.length === 0" class="ra-vout-hint">Every playback device is already listed as a virtual input.</div>
        </div>
        <div class="ra-settings-section-title">Recording devices (cannot receive the stream)</div>
        <div class="ra-vout-list">
          <button v-for="d in recording" :key="`i-${d.index}`" type="button" class="ra-vout-item is-recording" :disabled="busy" @click="warnAbout(d)">
            <span>🎙 {{ d.name }}</span><span class="ra-vout-item-tag">Recording device</span>
          </button>
        </div>
        <div v-if="pendingInput" ref="warningRef" class="ra-vout-confirm">
          <b>"{{ pendingInput.name }}" is a recording device, so it will not work as a destination.</b>
          A recording device only captures sound, and audio cannot be played into it. If it belongs to a virtual cable,
          pick that cable's playback side from the list above instead. You will usually see the same cable name with
          "Input" instead of "Output". Add it only if you know your driver exposes a matching playback endpoint
          with this exact name.
          <div class="ra-vout-confirm-actions">
            <button type="button" class="ra-btn-secondary" @click="pendingInput = null">Cancel</button>
            <button type="button" class="ra-btn-primary ra-btn-danger" :disabled="busy" @click="pick(pendingInput.name)">I know what I'm doing, add it</button>
          </div>
        </div>
      </div>
      <div class="ra-modal-footer">
        <button class="ra-btn-secondary" @click="close">Close</button>
      </div>
    </div>
  </div>
</template>
