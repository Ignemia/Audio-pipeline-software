// What belongs to the graph view only, and what one press of Escape discards.
import type { AppTab } from '../constants/appTabs.ts';

/** Node dialogs and the right-click menu are part of the graph; behind another view they wait or close. */
export function showsGraph(tab: AppTab): boolean {
  return tab === 'graph';
}

/** What the Escape key closes. */
export type EscapeTarget = 'help' | 'delayList' | 'health' | 'profiles' | 'addVirtualInput' | 'importReport' | 'graph' | 'settings' | 'nothing';

/** What is open when Escape is pressed. */
export interface EscapeFacts {
  tab: AppTab;
  hasHelp: boolean;
  hasDelayList: boolean;
  hasHealth: boolean;
  hasProfiles: boolean;
  hasAddVirtualInput: boolean;
  hasImportReport: boolean;
}

/** One press discards one thing: what is on top, never something that waits behind another view. */
export function escapeTarget({ tab, hasHelp, hasDelayList, hasHealth, hasProfiles, hasAddVirtualInput, hasImportReport }: EscapeFacts): EscapeTarget {
  if (hasHelp) return 'help';
  if (hasDelayList) return 'delayList';
  if (hasHealth) return 'health';
  if (hasProfiles) return 'profiles';
  if (showsGraph(tab) && hasAddVirtualInput) return 'addVirtualInput';
  if (hasImportReport) return 'importReport';
  if (showsGraph(tab)) return 'graph';
  if (tab === 'settings') return 'settings';
  return 'nothing';
}
