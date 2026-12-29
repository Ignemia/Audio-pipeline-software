<script setup lang="ts">
import type { PillTone } from '../types/common';

withDefaults(defineProps<{ label: string; tone?: PillTone }>(), { tone: 'neutral' });
</script>

<template>
  <span class="ra-pill" :class="`is-${tone}`">
    <span class="ra-pill__dot" />
    <span>{{ label }}</span>
  </span>
</template>
