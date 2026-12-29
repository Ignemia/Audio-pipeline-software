<script setup lang="ts">
import { PARAM_CLARIFICATIONS, type HelpKey } from '../../constants/clarifications';
import { showHelp } from '../../workstation/helpBox';

defineProps<{ helpKey: HelpKey }>();
</script>

<template>
  <button type="button" class="ra-help-btn" :aria-label="`Help: ${PARAM_CLARIFICATIONS[helpKey].title}`" title="Click for explanation & value suggestions" @click="showHelp($event, helpKey)">?</button>
</template>
