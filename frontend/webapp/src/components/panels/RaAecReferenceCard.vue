<script setup lang="ts">
// Which speakers the echo canceller listens to.
import { computed } from 'vue';
import { DEFAULT_SPEAKER_ID } from '../../constants/pipelineDefaults';
import { audioDevices } from '../../workstation/audioDevices';
import { unlistedReason, withSavedDevice, type DeviceOption } from '../../workstation/deviceOptions';
import { deviceText } from '../../workstation/deviceText';
import { inputValue } from '../../workstation/inputEvents';
import { outputRouting } from '../../workstation/wsOutputRouting';
import RaHelpBtn from './RaHelpBtn.vue';

const props = defineProps<{ label: string; device: string }>();
defineEmits<{ change: [device: string] }>();

const speakers = computed(() => {
  const listed: DeviceOption[] = audioDevices.playbackOutputs.map((dev) => {
    const id = String(dev.endpoint_id || '');
    return { value: id, label: deviceText(String(dev.name || id), Number(dev.sample_rate), dev.is_default) };
  });
  const options = [{ value: DEFAULT_SPEAKER_ID, label: 'Windows Default Playback Speakers (Auto)' }, ...listed];
  // The app keeps listening to the saved speakers, so the list must not show the default ones instead.
  const why = audioDevices.playbackProblem ? 'could not be checked' : unlistedReason(outputRouting.devicesRead);
  return withSavedDevice(options, props.device, why, 'The speakers you chose before');
});
</script>

<template>
  <div class="ra-param-card">
    <div class="ra-param-card__head">
      <span class="ra-param-card__name"><span>{{ label }}</span><RaHelpBtn help-key="aec_ref_device" /></span>
    </div>
    <select v-select-face :aria-label="label" id="ra-aec-ref-device-select" class="ra-select ra-aec-reference" @change="$emit('change', inputValue($event))">
      <option v-for="speaker in speakers" :key="speaker.value" :value="speaker.value" :selected="device === speaker.value">{{ speaker.label }}</option>
      <option v-if="audioDevices.playbackProblem" disabled>{{ audioDevices.playbackProblem }}</option>
    </select>
  </div>
</template>
