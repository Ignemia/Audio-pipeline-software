<script setup lang="ts">
// Which speakers the echo canceller listens to.
import { computed } from 'vue';
import { DEFAULT_SPEAKER_ID } from '../../constants/pipelineDefaults';
import { audioDevices } from '../../workstation/audioDevices';
import { deviceText } from '../../workstation/deviceText';
import { inputValue } from '../../workstation/inputEvents';
import RaHelpBtn from './RaHelpBtn.vue';

defineProps<{ label: string; device: string }>();
defineEmits<{ change: [device: string] }>();

const speakers = computed(() =>
  audioDevices.playbackOutputs.map((dev) => {
    const id = String(dev.endpoint_id || '');
    return { id, label: deviceText(String(dev.name || id), Number(dev.sample_rate), dev.is_default) };
  })
);
</script>

<template>
  <div class="ra-param-card">
    <div class="ra-param-card__head">
      <span class="ra-param-card__name"><span>{{ label }}</span><RaHelpBtn help-key="aec_ref_device" /></span>
    </div>
    <select v-select-face :aria-label="label" id="ra-aec-ref-device-select" class="ra-form-select ra-aec-reference" @change="$emit('change', inputValue($event))">
      <option :value="DEFAULT_SPEAKER_ID" :selected="device === DEFAULT_SPEAKER_ID">Windows Default Playback Speakers (Auto)</option>
      <option v-for="speaker in speakers" :key="speaker.id" :value="speaker.id" :selected="device === speaker.id">{{ speaker.label }}</option>
      <option v-if="audioDevices.playbackProblem" disabled>{{ audioDevices.playbackProblem }}</option>
    </select>
  </div>
</template>
