// The second row of tabs inside a node's settings. A node without an entry shows its cards directly.
import type { ConfigMode, NodeId } from '../types/pipeline.ts';

export interface SubTab { id: string; label: string }

/** Only where the live card has no room above the tabs: that card, and the cards of a node without tabs of its own. */
export const LIVE_TAB: SubTab = { id: 'live', label: 'Live' };
export const MAIN_TAB: SubTab = { id: 'main', label: 'Settings' };
/** A tab of the advanced denoise dialog; the basic one gets it too while its model runs on the card games use. */
export const PERFORMANCE_TAB: SubTab = { id: 'performance', label: 'Performance' };

/** Cards at the top of another tab. They are a tab of their own in a small window, or while a panel asks for it. */
export const SPLIT_TABS: Partial<Record<NodeId, { tab: SubTab; within: string }>> = {
  speech_gate: { tab: { id: 'model', label: 'Model' }, within: 'detection' },
};

/** The tab split off another one: only in a small window or while the panel asks, never to make room for the live card. */
export function splitTabOf(type: NodeId, isSmallWindow: boolean, isAsked: boolean): SubTab | undefined {
  return isSmallWindow || isAsked ? SPLIT_TABS[type]?.tab : undefined;
}

/** Tabs whose id is their label in lower case. */
const tabs = (...labels: string[]): readonly SubTab[] => labels.map((label) => ({ id: label.toLowerCase(), label }));

export const NODE_SUB_TABS: Partial<Record<NodeId, Partial<Record<ConfigMode, readonly SubTab[]>>>> = {
  input: { basic: tabs('Input', 'Signal'), adv: tabs('Input', 'Signal') },
  gate: { adv: tabs('Levels', 'Timing', 'Detection') },
  aec: { basic: tabs('Echo', 'Reverb'), adv: tabs('Echo', 'Suppression', 'Reverb') },
  speech_gate: { basic: tabs('Detection', 'Timing'), adv: tabs('Detection', 'Timing', 'Output') },
  denoise: { basic: tabs('Processing', 'Models'), adv: [...tabs('Processing', 'Models'), PERFORMANCE_TAB] },
  comp: { adv: tabs('Levels', 'Timing', 'Detection') },
  limiter: { adv: tabs('Levels', 'Timing') },
  output: { adv: tabs('Routing', 'Levels') },
  anc_input: { basic: tabs('Source', 'Alignment'), adv: tabs('Device', 'Signal') },
  anc_filter: { basic: tabs('Cancellation', 'Alignment'), adv: tabs('Algorithm', 'Tuning') },
};
