<script setup lang="ts">
import { computed } from 'vue';
import { listening, toggleKeepAecOnMonitor } from '../../workstation/wsAudition';
import { activeNodes, nodeStates } from '../../workstation/wsState';
import { liveMonitor } from '../../workstation/wsTransport';

const visible = computed(
  () =>
    liveMonitor.monitorEnabled &&
    activeNodes.has('aec') &&
    !nodeStates.aec.bypassed &&
    nodeStates.aec.cancelSpeakerLoop !== false
);
</script>

<template>
  <div v-if="visible" id="ra-aec-solo-guard-bar" class="ra-aec-solo-guard-bar">
    <label for="ra-chk-keep-aec-monitor">
      <input id="ra-chk-keep-aec-monitor" type="checkbox" :checked="listening.keepAecOnMonitor !== false"
        @change="toggleKeepAecOnMonitor(($event.target as HTMLInputElement).checked)">
      <span>Keep echo cancelling on while previewing on speakers</span>
    </label>
    <span class="ra-aec-solo-guard-bar__note">Prevents speaker loopback howl</span>
  </div>
</template>
