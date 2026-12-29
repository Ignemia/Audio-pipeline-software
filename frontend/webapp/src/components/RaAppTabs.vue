<script setup lang="ts">
import { computed } from 'vue';
import { APP_TABS, type AppTab, hashOf } from '../constants/appTabs';
import { recording } from '../workstation/abRecording';
import { activeTab } from '../workstation/useAppTab';
import { reviewHref } from '../workstation/wsState';

/** Compare differs in three ways: its link opens the newest recording, it says what it is for and it counts the takes. */
const tabs = computed(() =>
  APP_TABS.map((tab) =>
    tab.id === 'compare'
      ? { ...tab, elementId: 'ra-btn-review-ab', href: reviewHref.value, title: 'Compare a recording before and after the filters', hasCount: true }
      : { ...tab, elementId: `ra-tab-${tab.id}`, href: hashOf(tab.id), title: undefined, hasCount: false }
  )
);
/** Marks the tab of the open page for screen readers. */
const ariaCurrentOf = (id: AppTab): 'page' | undefined => (activeTab.value === id ? 'page' : undefined);
</script>

<template>
  <nav class="ra-app-tabs" aria-label="Main">
    <a
      v-for="tab in tabs"
      :id="tab.elementId"
      :key="tab.id"
      class="ra-app-tabs__tab"
      :class="{ 'is-active': activeTab === tab.id }"
      :href="tab.href"
      :title="tab.title"
      :aria-current="ariaCurrentOf(tab.id)"
    >{{ tab.label }} <span v-if="tab.hasCount" v-show="recording.recCount > 0" id="ra-live-rec-count" class="ra-app-tabs__count">{{ recording.recCount }}</span></a>
  </nav>
</template>
