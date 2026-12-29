<script setup lang="ts">
// The dialog behind the health mark of the status bar: the warnings and errors of the app, line by line.
import { computed } from 'vue';
import { DspHealthUiConstants } from '../constants/dspHealthUiConstants';
import { healthPill } from '../workstation/healthPill';
import { ui } from '../workstation/wsState';
import RaAppDialog from './RaAppDialog.vue';

const lines = computed(() => healthPill.value.title.split('\n'));

/** Close the dialog. */
function close(): void {
  ui.healthOpen = false;
}
</script>

<template>
  <RaAppDialog id="ra-health-modal" :open="ui.healthOpen" title-id="ra-health-title" :title="DspHealthUiConstants.DIALOG_TITLE"
    window-class="ra-modal__window--list" close-title="Close" @close="close">
    <div class="ra-modal__body ra-health-list">
      <div v-for="(line, i) in lines" :key="i">{{ line }}</div>
    </div>
  </RaAppDialog>
</template>
