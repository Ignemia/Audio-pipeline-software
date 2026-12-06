<script setup lang="ts">
import { showHelp } from '../../workstation/wsPopup';

defineProps<{ k: string }>();
</script>

<template>
  <span class="ra-help-btn" title="Click for explanation & value suggestions" @click="showHelp($event, k)">?</span>
</template>
