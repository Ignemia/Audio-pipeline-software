<script setup lang="ts">
import { computed } from 'vue';
import { OUTPUT_ROUTING_POLL_MS } from '../constants/pollingConstants';
import { useTelemetryFreshness } from '../workstation/telemetryAge';
import type { NodeId } from '../types/pipeline';
import { usePolling } from '../workstation/polling';
import { buildStatsTiles } from '../workstation/statsView';
import { isTightStats } from '../workstation/windowLayout';
import { loadOutputRouting, outputRouting } from '../workstation/wsOutputRouting';
import { activeNodes, bridge, nodeStates } from '../workstation/wsState';
import StatTile from './StatTile.vue';

/** True while the node is on the canvas and not bypassed. */
const isRunning = (id: NodeId): boolean => activeNodes.has(id) && !nodeStates[id].bypassed;
// A server that stopped must not leave its last numbers standing as live ones.
const isFresh = useTelemetryFreshness(() => bridge.telemetryAtMs);
const isLive = computed(() => bridge.online && isFresh.value);
const tiles = computed(() =>
  buildStatsTiles({
    telemetry: isLive.value ? bridge.latestTelemetry : null,
    stream: isLive.value ? outputRouting.master : null,
    isRunning,
    isAnswering: isLive.value,
  })
);

usePolling(() => bridge.online && loadOutputRouting(), OUTPUT_ROUTING_POLL_MS);
</script>

<template>
  <main id="page-stats" class="ra-stats-page" :class="{ 'is-tight': isTightStats }">
    <StatTile v-for="tile in tiles" :key="tile.id" :tile="tile" />
  </main>
</template>
