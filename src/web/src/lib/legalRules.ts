// The legal rules that the page shows: the rules of the rulings in the period, filtered by reach and text, with
// the transferable rules first, then the rules that move case law, then the newest.

import type { LegalRule } from "../api/types";

export type Reach = "all" | "direct" | "general_part" | "indirect";

const REACH_ORDER: Record<string, number> = { direct: 0, general_part: 1, indirect: 2, none: 3 };
const STATUS_ORDER: Record<string, number> = { changed: 0, new: 0, specified: 1, restated: 2 };

function matches(rule: LegalRule, reach: Reach, needle: string): boolean {
  if (reach !== "all" && rule.transferability !== reach) return false;
  return !needle || `${rule.text} ${rule.concepts.join(" ")} ${rule.case}`.toLowerCase().includes(needle);
}

function compare(a: LegalRule, b: LegalRule): number {
  const reach = (REACH_ORDER[a.transferability] ?? 4) - (REACH_ORDER[b.transferability] ?? 4);
  if (reach !== 0) return reach;
  const status = (STATUS_ORDER[a.status ?? ""] ?? 3) - (STATUS_ORDER[b.status ?? ""] ?? 3);
  return status !== 0 ? status : b.decided.localeCompare(a.decided);
}

/** `inPeriod` says whether the ruling of a rule is in the chosen period. */
export function shownRules(rules: LegalRule[], inPeriod: (caseNo: string) => boolean, reach: Reach, query: string): LegalRule[] {
  const needle = query.trim().toLowerCase();
  return rules.filter((rule) => inPeriod(rule.case) && matches(rule, reach, needle)).toSorted(compare);
}
