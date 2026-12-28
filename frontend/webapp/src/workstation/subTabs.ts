// Which sub-tabs a node dialog has, and which is open. The open one is kept outside the panels, because a preset or a mode change redraws them.
import { reactive } from 'vue';
import { LIVE_TAB, MAIN_TAB, NODE_SUB_TABS, splitTabOf, type SubTab } from '../constants/nodeSubTabs';
import type { ConfigMode, NodeId } from '../types/pipeline';
import { isCompact, isTightDialog } from './windowLayout';

const chosen = reactive(new Map<NodeId, string>());

/** The tabs of a node's settings at this level of detail. */
const subTabsOf = (node: NodeId, mode: ConfigMode): readonly SubTab[] => NODE_SUB_TABS[node]?.[mode] ?? [];

/** What decides which tabs a dialog has. */
export interface DialogContent {
  type: NodeId;
  mode: ConfigMode;
  hasLiveCard: boolean;
  isCrowded: boolean; // the dialog has no room for the live card above the tabs
  isSplitAsked: boolean;
  extraTab?: SubTab;
}

/** The tabs a dialog shows. */
export interface DialogTabs {
  tabs: readonly SubTab[];
  hasLiveTab: boolean;
  splitTab: SubTab | undefined;
}

/** The tabs of a node's dialog in this window: its own ones, "Settings", the split tab and "Live". */
export function dialogTabs(content: DialogContent): DialogTabs {
  const hasLiveTab = content.hasLiveCard && (isTightDialog.value || content.isCrowded);
  const splitTab = splitTabOf(content.type, isCompact.value, content.isSplitAsked);
  const listed = subTabsOf(content.type, content.mode);
  const own = content.extraTab ? [...listed, content.extraTab] : listed;
  const first = hasLiveTab && own.length === 0 ? [MAIN_TAB] : own;
  return { tabs: [...first, ...(splitTab ? [splitTab] : []), ...(hasLiveTab ? [LIVE_TAB] : [])], hasLiveTab, splitTab };
}

/** The tab last opened for this node. */
export const chosenSubTab = (node: NodeId): string | undefined => chosen.get(node);

/** Remember the tab opened for this node. */
export function openSubTab(node: NodeId, id: string): void {
  chosen.set(node, id);
}
