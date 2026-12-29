<script setup lang="ts">
import { API_PATHS } from '../../constants/apiPaths';
import { HOOK_POLL_MS } from '../../constants/pollingConstants';
import { usePolling } from '../../workstation/polling';
import { refreshHookClients, speechGateModel } from '../../workstation/speechGateModelStore';

// The push-to-talk hook: its address and the number of programs connected to it.
usePolling(refreshHookClients, HOOK_POLL_MS);
</script>

<template>
  <div class="ra-gate-meter__foot">
    <span>Push-to-talk hook clients: <strong id="ra-sgate-hook-clients">{{ speechGateModel.hookKnown ? speechGateModel.hookClients : '--' }}</strong></span>
    <span>{{ API_PATHS.hookStream }}</span>
  </div>
</template>
