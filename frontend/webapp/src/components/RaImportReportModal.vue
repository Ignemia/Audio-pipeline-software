<script setup lang="ts">
import { computed } from 'vue';
import { SettingsTransferConstants } from '../constants/settingsTransfer';
import { buildReportChips, buildReportGroups } from '../workstation/importReportView';
import { ui } from '../workstation/wsState';
import RaAppDialog from './RaAppDialog.vue';

const chips = computed(() => buildReportChips(ui.importReport));
const notes = computed(() => ui.importReport?.notes ?? []);
const groups = computed(() => buildReportGroups(ui.importReport));

/** Close the report. */
function close(): void {
  ui.importReportOpen = false;
}
</script>

<template>
  <RaAppDialog id="ra-import-report-modal" :open="ui.importReportOpen" title-id="ra-import-report-title" title="📥 Settings Import Report"
    close-title="Close" @close="close">
    <div class="ra-modal__body">
      <div id="ra-import-report-summary" class="ra-import__summary">
        <span v-for="chip in chips" :key="chip.action" class="ra-import__chip" :class="`ra-import__chip--${chip.action}`">
          <span>{{ chip.label }}</span><span class="ra-import__chip-count">{{ chip.count }}</span>
        </span>
      </div>
      <div id="ra-import-report-notes" class="ra-import__notes">
        <div v-for="(note, i) in notes" :key="i">• {{ note }}</div>
      </div>
      <div id="ra-import-report-groups">
        <template v-if="groups.length > 0">
          <div class="ra-import__row ra-import__row--head">
            <span>Setting</span><span>Result</span><span>In the file</span><span>Now used</span><span>Why</span>
          </div>
          <div v-for="group in groups" :key="`${group.section}::${group.title}`" class="ra-import__group">
            <div class="ra-import__group-title"><span>{{ group.title }}</span><span>{{ group.section }} · {{ group.rows.length }}</span></div>
            <div class="ra-import__rows">
              <div v-for="(row, i) in group.rows" :key="i" class="ra-import__row">
                <span class="ra-import__cell ra-import__path" :title="row.path">{{ row.name }}</span>
                <span class="ra-import__cell ra-import__action" :class="`ra-import__action--${row.action}`">{{ row.result }}</span>
                <span class="ra-import__cell">{{ row.from }}</span>
                <span class="ra-import__cell">{{ row.to }}</span>
                <span class="ra-import__cell">{{ row.reason }}</span>
              </div>
            </div>
          </div>
        </template>
        <div v-else>{{ SettingsTransferConstants.TOASTS.reportEmpty }}</div>
      </div>
    </div>
    <div class="ra-modal__footer">
      <button class="ra-btn ra-btn--primary" @click="close">Done</button>
    </div>
  </RaAppDialog>
</template>
