<script setup lang="ts">
// Task 21-002A: list every device not already recognised so the user can flag one as a virtual input.
import { computed, nextTick, ref, watch } from 'vue';
import { APP_NAME } from '../constants/appInfo';
import type { ServerAudioDevice } from '../types/outputRouting';
import { audioDevices } from '../workstation/audioDevices';
import { activeTab } from '../workstation/useAppTab';
import { showsGraph } from '../workstation/viewRules';
import { flagVirtualInput, loadServerDevices, noPlaybackText, outputRouting } from '../workstation/wsOutputRouting';
import RaAppDialog from './RaAppDialog.vue';

const pendingInput = ref<ServerAudioDevice | null>(null);
const busy = ref(false);
const warningRef = ref<HTMLElement | null>(null);

const playback = computed(() => outputRouting.serverOutputs.filter((device) => !device.is_virtual));
const recording = computed(() => audioDevices.inputDevices);

watch(
  () => outputRouting.addOpen,
  (open) => {
    pendingInput.value = null;
    if (open) void loadServerDevices();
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
  <RaAppDialog id="ra-add-virtual-input-modal" :open="outputRouting.addOpen && showsGraph(activeTab)" title-id="ra-add-virtual-input-title"
    title="＋ Add a New Virtual Input" window-class="ra-modal__window--wide" close-title="Close" @close="close">
    <div class="ra-modal__body">
      <div class="ra-vout__notice">
        <b>A "virtual input" is really an OUTPUT device.</b>
        Pick the playback side of a virtual cable, the device that forwards everything it plays into a matching
        virtual microphone (for example "CABLE Input" feeds "CABLE Output"). {{ APP_NAME }} plays its master output
        into it, and Discord, OBS or Zoom then select the matching virtual microphone. Picking ordinary speakers or
        headphones only plays your processed voice out loud.
      </div>
      <div class="ra-settings__title">Playback devices (can receive the stream)</div>
      <div class="ra-vout__list">
        <button v-for="device in playback" :key="`o-${device.index}`" type="button" class="ra-vout__item" :disabled="busy" @click="pick(device.name)">
          <span>🔈 {{ device.name }}</span><span class="ra-vout__item-tag">Use as virtual input</span>
        </button>
        <div v-if="playback.length === 0" class="ra-vout__hint">{{ noPlaybackText() }}</div>
      </div>
      <div v-if="recording.length > 0" class="ra-settings__title">Recording devices (cannot receive the stream)</div>
      <div v-if="recording.length > 0" class="ra-vout__list">
        <button v-for="device in recording" :key="`i-${device.index}`" type="button" class="ra-vout__item is-recording" :disabled="busy" @click="warnAbout(device)">
          <span>🎙 {{ device.name }}</span><span class="ra-vout__item-tag">Recording device</span>
        </button>
      </div>
      <div v-if="pendingInput" ref="warningRef" class="ra-vout__confirm">
        <b>"{{ pendingInput.name }}" is a recording device, so it will not work as a destination.</b>
        A recording device only captures sound, and audio cannot be played into it. If it belongs to a virtual cable,
        pick that cable's playback side from the list above instead. You will usually see the same cable name with
        "Input" instead of "Output". Add it only if you know your driver exposes a matching playback endpoint
        with this exact name.
        <div class="ra-vout__confirm-actions">
          <button type="button" class="ra-btn ra-btn--secondary" @click="pendingInput = null">Cancel</button>
          <button type="button" class="ra-btn ra-btn--primary ra-btn--danger" :disabled="busy" @click="pick(pendingInput.name)">I know what I'm doing, add it</button>
        </div>
      </div>
    </div>
    <div class="ra-modal__footer">
      <button class="ra-btn ra-btn--secondary" @click="close">Close</button>
    </div>
  </RaAppDialog>
</template>
