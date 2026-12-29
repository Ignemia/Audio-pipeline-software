<script setup lang="ts">
import { computed } from 'vue';
import { toggleKeepAecOnMonitor } from '../../workstation/wsAudition';
import { activeNodes, bridge, nodeStates } from '../../workstation/wsState';

const visible = computed(
  () =>
    bridge.monitorEnabled &&
    activeNodes.has('aec') &&
    !nodeStates.aec.bypassed &&
    nodeStates.aec.cancelSpeakerLoop !== false
);
</script>

<template>
  <div v-if="visible" id="aec-solo-guard-bar" class="ra-aec-solo-guard-bar">
    <label for="chk-keep-aec-monitor">
      <input id="chk-keep-aec-monitor" type="checkbox" :checked="bridge.keepAecOnMonitor !== false"
        @change="toggleKeepAecOnMonitor(($event.target as HTMLInputElement).checked)">
      <span>Keep AEC active while previewing on speakers</span>
    </label>
    <span class="ra-aec-solo-guard-bar__note">Prevents speaker loopback howl</span>
  </div>
</template>
