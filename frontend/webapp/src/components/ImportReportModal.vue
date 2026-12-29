<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue';
import { SettingsTransferConstants } from '../constants/settingsTransfer';
import { buildReportChips, buildReportGroups, buildReportNotes } from '../workstation/importReportView';
import { ui } from '../workstation/wsState';
import DialogCloseButton from './DialogCloseButton.vue';

const chips = computed(() => buildReportChips(ui.importReport));
const notes = computed(() => buildReportNotes(ui.importReport));
const groups = computed(() => buildReportGroups(ui.importReport));

const dialog = ref<HTMLElement | null>(null);

watch(() => ui.importReportOpen, (open) => {
  if (open) void nextTick(() => dialog.value?.focus());
});

/** Close the report. */
function close(): void {
  ui.importReportOpen = false;
}
</script>

<template>
  <div id="import-report-modal" class="ra-modal-overlay" :class="{ 'is-open': ui.importReportOpen }">
    <div ref="dialog" class="ra-modal-window" role="dialog" aria-modal="true" aria-labelledby="ra-import-report-title" tabindex="-1">
      <div class="ra-modal-header">
        <div id="ra-import-report-title" class="ra-modal-title">📥 Settings Import Report</div>
        <DialogCloseButton title="Close" @click="close" />
      </div>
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
            <div v-for="g in groups" :key="`${g.section}::${g.title}`" class="ra-import-report-group">
              <div class="ra-import-report-group-title"><span>{{ g.title }}</span><span>{{ g.section }} · {{ g.rows.length }}</span></div>
              <div class="ra-import-report-rows">
                <div v-for="(r, i) in g.rows" :key="i" class="ra-import-report-row">
                  <span class="ra-import-cell ra-import-path">{{ r.path }}</span>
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
        <button class="ra-btn-secondary" @click="close">Close</button>
        <button class="ra-btn-primary" @click="close">Done</button>
      </div>
    </div>
  </div>
</template>
