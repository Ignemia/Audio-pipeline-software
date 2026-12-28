// What every tab list does: arrow keys move between the tabs, and what a tab shows names its tab.

/** The tab `by` places further on, around the ends. */
export function tabAfter<Id extends string>(ids: readonly Id[], active: Id, by: number): Id {
  if (ids.length === 0) return active;
  const activeIndex = Math.max(0, ids.indexOf(active));
  return ids[(activeIndex + by + ids.length) % ids.length];
}

/** The attributes of what a tab shows; none while the parts are not tabs. */
export function tabPanelAttrs(isTab: boolean, tabElementId: string): Record<string, string> {
  return isTab ? { role: 'tabpanel', 'aria-labelledby': tabElementId } : {};
}
