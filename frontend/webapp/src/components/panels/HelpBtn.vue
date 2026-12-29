<script setup lang="ts">
import type { HelpKey } from '../../constants/clarifications';
import { showHelp } from '../../workstation/helpBox';

defineProps<{ helpKey: HelpKey }>();
</script>

<template>
  <span class="ra-help-btn" title="Click for explanation & value suggestions" @click="showHelp($event, helpKey)">?</span>
</template>
