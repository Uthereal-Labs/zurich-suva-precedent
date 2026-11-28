// The open ruling tabs of the Briefing: a ruling that the lawyer opens gets a tab after the list. A move to the next
// ruling (J/K, approve) takes the place of the tab it leaves, so the tab bar does not fill up.

/** The tabs with `caseNo` open. With `swapFrom`, the new ruling replaces that tab. */
export function openTab(tabs: string[], caseNo: string, swapFrom: string | null = null): string[] {
  if (tabs.includes(caseNo)) return tabs;
  if (swapFrom && tabs.includes(swapFrom)) return tabs.map((open) => (open === swapFrom ? caseNo : open));
  return [...tabs, caseNo];
}

/** The tabs without `caseNo`, and the tab to show next: its neighbour, or `null` for the list. */
export function closeTab(tabs: string[], caseNo: string): { tabs: string[]; next: string | null } {
  const at = tabs.indexOf(caseNo);
  const rest = tabs.filter((open) => open !== caseNo);
  return { tabs: rest, next: rest.at(Math.min(at, rest.length - 1)) ?? null };
}
