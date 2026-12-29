<script setup lang="ts">
import { computed } from 'vue';
import { SettingsTransferConstants } from '../constants/settingsTransfer';
import { buildReportChips, buildReportGroups, buildReportNotes } from '../workstation/importReportView';
import { ui } from '../workstation/wsState';
import AppDialog from './AppDialog.vue';

const chips = computed(() => buildReportChips(ui.importReport));
const notes = computed(() => buildReportNotes(ui.importReport));
const groups = computed(() => buildReportGroups(ui.importReport));

/** Close the report. */
function close(): void {
  ui.importReportOpen = false;
}
</script>

<template>
  <AppDialog id="import-report-modal" :open="ui.importReportOpen" title-id="ra-import-report-title" title="📥 Settings Import Report"
    close-title="Close" @close="close">
    <div class="ra-modal-body">
      <div id="import-report-summary" class="ra-import-report-summary">
        <span v-for="c in chips" :key="c.action" class="ra-import-chip" :class="`ra-import-${c.action}`">
          <span>{{ c.label }}</span><span class="ra-import-chip-count">{{ c.count }}</span>
        </span>
      </div>
      <div id="import-report-notes" class="ra-import-report-notes">
        <div v-for="(n, i) in notes" :key="i" class="ra-import-report-note">• {{ n }}</div>
      </div>
      <div id="import-report-groups" class="ra-import-report-groups">
        <template v-if="groups.length > 0">
          <div class="ra-import-report-row ra-import-report-head">
            <span>Setting</span><span>Result</span><span>In the file</span><span>Now used</span><span>Why</span>
          </div>
          <div v-for="g in groups" :key="`${g.section}::${g.title}`" class="ra-import-report-group">
            <div class="ra-import-report-group-title"><span>{{ g.title }}</span><span>{{ g.section }} · {{ g.rows.length }}</span></div>
            <div class="ra-import-report-rows">
              <div v-for="(r, i) in g.rows" :key="i" class="ra-import-report-row">
                <span class="ra-import-cell ra-import-path" :title="r.path">{{ r.name }}</span>
                <span class="ra-import-cell ra-import-action" :class="`ra-import-${r.action}`">{{ r.action }}</span>
                <span class="ra-import-cell">{{ r.from }}</span>
                <span class="ra-import-cell">{{ r.to }}</span>
                <span class="ra-import-cell">{{ r.reason }}</span>
              </div>
            </div>
          </div>
        </template>
        <div v-else class="ra-import-report-note">{{ SettingsTransferConstants.TOASTS.reportEmpty }}</div>
      </div>
    </div>
    <div class="ra-modal-footer">
      <button class="ra-btn-primary" @click="close">Done</button>
    </div>
  </AppDialog>
</template>
