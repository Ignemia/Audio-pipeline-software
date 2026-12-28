// What belongs to the graph view only, and what one press of Escape discards.
import type { AppTab } from '../constants/appTabs.ts';

/** Node dialogs and the right-click menu are part of the graph; behind another view they wait or close. */
export function showsGraph(tab: AppTab): boolean {
  return tab === 'graph';
}

export type EscapeTarget = 'help' | 'profiles' | 'graph' | 'settings' | 'nothing';

export interface EscapeFacts {
  tab: AppTab;
  hasHelp: boolean;
  hasProfiles: boolean;
  hasImportReport: boolean;
}

/** One press discards one thing: what is on top, never something that waits behind another view. */
export function escapeTarget({ tab, hasHelp, hasProfiles, hasImportReport }: EscapeFacts): EscapeTarget {
  if (hasHelp) return 'help';
  if (hasProfiles) return 'profiles';
  if (showsGraph(tab)) return 'graph';
  if (tab === 'settings' && !hasImportReport) return 'settings';
  return 'nothing';
}
