<script setup lang="ts">
import type { PillTone } from '../types/common';

withDefaults(
  defineProps<{
    label: string;
    tone?: PillTone;
    title?: string;
    pillId?: string;
    dotId?: string;
    labelId?: string;
  }>(),
  {
    tone: 'neutral',
    title: '',
    pillId: undefined,
    dotId: undefined,
    labelId: undefined,
  }
);
</script>

<template>
  <span
    :id="pillId"
    class="ra-pill"
    :class="`is-${tone}`"
    :title="title"
  >
    <span :id="dotId" class="ra-pill__dot" />
    <span :id="labelId">{{ label }}</span>
  </span>
</template>
