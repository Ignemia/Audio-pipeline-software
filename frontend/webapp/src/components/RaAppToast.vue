<script setup lang="ts">
// The short message over the page, with its link when it has one.
import { ui } from '../workstation/wsState';
</script>

<template>
  <div id="ra-live-toast" class="ra-live-toast" :class="[{ 'is-visible': ui.toast.visible }, ui.toast.variant ? `is-${ui.toast.variant}` : '']">
    {{ ui.toast.message }}<template v-if="ui.toast.link"> — <a :href="ui.toast.link.href">{{ ui.toast.link.text }}</a></template>
  </div>
</template>
