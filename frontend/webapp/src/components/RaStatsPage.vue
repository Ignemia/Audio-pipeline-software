<script setup lang="ts">
import { computed } from 'vue';
import { OUTPUT_ROUTING_POLL_MS } from '../constants/pollingConstants';
import { isCancellingEcho } from '../workstation/aecDialog';
import { connection } from '../workstation/connection';
import { liveTelemetry } from '../workstation/telemetryAge';
import type { NodeId } from '../types/pipeline';
import { usePolling } from '../workstation/polling';
import { engineHealth } from '../workstation/statePoll';
import { buildStatsTiles } from '../workstation/statsView';
import { isTightStats } from '../workstation/windowLayout';
import { loadOutputRouting, outputRouting } from '../workstation/wsOutputRouting';
import { activeNodes, nodeStates } from '../workstation/wsState';
import RaStatTile from './RaStatTile.vue';

/** True while the node is on the canvas and not bypassed. */
const isRunning = (id: NodeId): boolean => activeNodes.has(id) && !nodeStates[id].bypassed;
const tiles = computed(() =>
  buildStatsTiles({
    telemetry: liveTelemetry.value,
    stream: liveTelemetry.value ? outputRouting.master : null,
    microphoneLosses: liveTelemetry.value ? engineHealth.microphoneLosses : null,
    isRunning,
    isCancellingEcho: isCancellingEcho(nodeStates.aec),
    isAnswering: liveTelemetry.value !== null,
  })
);

usePolling(() => connection.online && loadOutputRouting(), OUTPUT_ROUTING_POLL_MS);
</script>

<template>
  <main id="ra-page-stats" class="ra-stats" :class="{ 'is-tight': isTightStats }">
    <RaStatTile v-for="tile in tiles" :key="tile.id" :tile="tile" />
  </main>
</template>
