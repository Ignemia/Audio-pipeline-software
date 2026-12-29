<script setup lang="ts">
// The dialog of the virtual output: where it goes, its gain and its volume cap.
import { computed } from 'vue';
import { IoUiConstants } from '../../constants/ioUiConstants';
import type { NodeBaseState, NodeId } from '../../types/pipeline';
import { num } from '../../workstation/apiValues';
import IoLiveMeter from './IoLiveMeter.vue';
import { gainSlider, smoothingSlider } from './ioSliders';
import OutputDestinationPicker from './OutputDestinationPicker.vue';
import ParamSlider from './ParamSlider.vue';
import SubTabs from './SubTabs.vue';

const props = defineProps<{ type: NodeId; nodeState: NodeBaseState; adv: boolean }>();

const outCap = computed(() => num(props.nodeState.outputCap, 0.0));
// A state from before the output kept its level as 'gain' holds it as 'trim'.
const gain = computed(() => gainSlider('Output Master Gain', num(props.nodeState.gain, num(props.nodeState.trim, 0.0))));
const smoothing = computed(() => smoothingSlider(num(props.nodeState.gainSmoothMs, 5.0)));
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
