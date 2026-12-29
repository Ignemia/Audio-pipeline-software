<script setup lang="ts">
// The cards of a node in tabs, one slot per tab. Every tab stays in the page, so live values and element ids
// never go away. The slot "live" is above the tabs, or a tab of its own when the dialog has no room for it.
// A node and mode without tabs shows all other slots together.
import { computed } from 'vue';
import { SPLIT_TABS, LIVE_TAB, MAIN_TAB, type SubTab } from '../../constants/nodeSubTabs';
import type { NodeId } from '../../types/pipeline';
import { useCrowdedDialog } from '../../workstation/liveCardRoom';
import { chosenSubTab, dialogTabs, openSubTab } from '../../workstation/subTabs';
import { closeHelp } from '../../workstation/helpBox';
import RaTabRow from '../RaTabRow.vue';

const props = defineProps<{ type: NodeId; adv: boolean; isSplit?: boolean; extraTab?: SubTab }>();
/** A card may ask whether the live card is a tab. */
const slots = defineSlots<Record<string, (cards: { key?: string; hasLiveTab?: boolean }) => unknown>>();

const isCrowded = useCrowdedDialog();
const choice = computed(() =>
  dialogTabs({
    type: props.type,
    mode: props.adv ? 'adv' : 'basic',
    hasLiveCard: Boolean(slots[LIVE_TAB.id]),
    isCrowded: isCrowded.value,
    isSplitAsked: Boolean(props.isSplit),
    extraTab: props.extraTab,
  })
);
const hasLiveTab = computed(() => choice.value.hasLiveTab);
const splitTab = computed(() => choice.value.splitTab);
const tabs = computed(() => choice.value.tabs);
const active = computed(() => {
  const chosen = chosenSubTab(props.type);
  return (tabs.value.find((tab) => tab.id === chosen) ?? tabs.value[0])?.id;
});
/** The slots a tab shows. */
function slotsOf(id: string): string[] {
  if (id === MAIN_TAB.id) return Object.keys(slots).filter((name) => name !== LIVE_TAB.id);
  const extra = SPLIT_TABS[props.type];
  return extra?.within === id && !splitTab.value ? [extra.tab.id, id] : [id];
}
const rowTabs = computed(() => tabs.value.map((tab) => ({ ...tab, elementId: `ra-subtab-${tab.id}`, controls: `ra-subtab-panel-${tab.id}` })));

/** Show a tab, closing any open help. */
function open(id: string): void {
  closeHelp();
  openSubTab(props.type, id);
}
</script>

<template>
  <slot v-if="!hasLiveTab" :name="LIVE_TAB.id" />
  <div v-if="tabs.length > 0" class="ra-subtabs">
    <RaTabRow class="ra-subtabs__row" :tabs="rowTabs" :active="active ?? ''" tab-class="ra-subtabs__tab" @select="open" />
    <div
      v-for="tab in tabs"
      v-show="tab.id === active"
      :id="`ra-subtab-panel-${tab.id}`"
      :key="tab.id"
      class="ra-subtabs__panel ra-param-grid"
      role="tabpanel"
      :aria-labelledby="`ra-subtab-${tab.id}`"
    >
      <slot v-for="name in slotsOf(tab.id)" :key="name" :name="name" :has-live-tab="hasLiveTab" />
    </div>
  </div>
  <template v-else>
    <slot v-for="name in slotsOf(MAIN_TAB.id)" :key="name" :name="name" />
  </template>
</template>
