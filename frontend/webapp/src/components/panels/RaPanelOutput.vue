<script setup lang="ts">
// The dialog of the virtual output: where it goes, its gain and its volume cap.
import { computed } from 'vue';
import { IoUiConstants } from '../../constants/ioUiConstants';
import type { NodeBaseState, NodeId } from '../../types/pipeline';
import { num } from '../../workstation/apiValues';
import { settingsOf } from '../../workstation/nodeSettings';
import RaIoLiveMeter from './RaIoLiveMeter.vue';
import { gainSlider, smoothingSlider } from './ioSliders';
import RaOutputDestinationPicker from './RaOutputDestinationPicker.vue';
import RaParamSlider from './RaParamSlider.vue';
import RaSubTabs from './RaSubTabs.vue';

const props = defineProps<{ type: NodeId; nodeState: NodeBaseState; adv: boolean }>();
/** The settings to show; changes are written to the node's state. */
const settings = computed(() => settingsOf('output', props.nodeState));

const outCap = computed(() => settings.value.outputCap);
// A state from before the output kept its level as 'gain' holds it as 'trim'.
const gain = computed(() => gainSlider('Output Master Gain', 'io_out_gain', typeof props.nodeState.gain === 'number' ? settings.value.gain : num(props.nodeState.trim)));
const smoothing = computed(() => smoothingSlider(settings.value.gainSmoothMs));
</script>

<template>
  <div class="ra-param-grid">
    <RaSubTabs :type="type" :adv="adv">
      <template #live><RaIoLiveMeter node-id="output" :adv="adv" /></template>
      <template #routing>
        <RaOutputDestinationPicker :adv="adv" />
      </template>
      <template #levels>
        <RaParamSlider class="ra-param-card--wide" :slider="gain" @change="nodeState.gain = $event" />
        <RaParamSlider class="ra-param-card--wide" :slider="{
          id: 'ra-val-io-cap', label: 'Output Volume Cap (Ceiling)', help: 'io_cap', value: outCap,
          ...IoUiConstants.CAP_SLIDER, text: `${outCap.toFixed(1)} dBFS`
        }" @change="nodeState.outputCap = $event" />
        <RaParamSlider v-if="adv" class="ra-param-card--wide" :slider="smoothing" @change="nodeState.gainSmoothMs = $event" />
      </template>
    </RaSubTabs>
  </div>
</template>
