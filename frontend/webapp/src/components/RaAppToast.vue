<script setup lang="ts">
// The short message over the page, with its link when it has one. It stands in one of two places that are always on
// the page, so that a screen reader says it: an error at once, everything else when it has finished what it says.
import { computed } from 'vue';
import { ui } from '../workstation/wsState';

const regions = computed(() => {
  const isError = ui.toast.variant === 'error';
  return [{ role: 'alert', isUsed: isError }, { role: 'status', isUsed: !isError }];
});
</script>

<template>
  <div id="ra-live-toast">
    <div v-for="{ role, isUsed } in regions" :key="role" :role="role">
      <div class="ra-toast" :class="isUsed && [`is-${ui.toast.variant}`, { 'is-visible': ui.toast.visible }]">
        <template v-if="isUsed">{{ ui.toast.message }}<template v-if="ui.toast.link"> — <a :href="ui.toast.link.href">{{ ui.toast.link.text }}</a></template></template>
      </div>
    </div>
  </div>
</template>
