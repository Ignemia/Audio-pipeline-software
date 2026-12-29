<script setup lang="ts">
// The dialog of the virtual output: where it goes, its gain and its volume cap.
import { computed } from 'vue';
import { IoUiConstants } from '../../constants/ioUiConstants';
import type { NodeBaseState, NodeId } from '../../types/pipeline';
import { num } from '../../workstation/apiValues';
import { settingsOf } from '../../workstation/nodeSettings';
import IoLiveMeter from './IoLiveMeter.vue';
import { gainSlider, smoothingSlider } from './ioSliders';
import OutputDestinationPicker from './OutputDestinationPicker.vue';
import ParamSlider from './ParamSlider.vue';
import SubTabs from './SubTabs.vue';

const props = defineProps<{ type: NodeId; nodeState: NodeBaseState; adv: boolean }>();
/** The settings to show; changes are written to the node's state. */
const settings = computed(() => settingsOf('output', props.nodeState));

const outCap = computed(() => settings.value.outputCap);
// A state from before the output kept its level as 'gain' holds it as 'trim'.
const gain = computed(() => gainSlider('Output Master Gain', typeof props.nodeState.gain === 'number' ? settings.value.gain : num(props.nodeState.trim)));
const smoothing = computed(() => smoothingSlider(settings.value.gainSmoothMs));
</script>

<template>
  <div class="ra-param-grid">
    <SubTabs :type="type" :adv="adv">
      <template #live><IoLiveMeter node-id="output" :adv="adv" /></template>
      <template #routing>
        <OutputDestinationPicker :adv="adv" />
      </template>
      <template #levels>
        <ParamSlider class="ra-param-card--wide" :slider="gain" @change="nodeState.gain = $event" />
        <ParamSlider class="ra-param-card--wide" :slider="{
          id: 'val-io-cap', label: 'Output Volume Cap (Ceiling)', help: 'io_cap', value: outCap,
          ...IoUiConstants.CAP_SLIDER, text: `${outCap.toFixed(1)} dBFS`
        }" @change="nodeState.outputCap = $event" />
        <ParamSlider v-if="adv" class="ra-param-card--wide" :slider="smoothing" @change="nodeState.gainSmoothMs = $event" />
      </template>
    </SubTabs>
  </div>
</template>
