// The list of the Briefing: which rulings it shows, in which order, and the state word of each row.

import type { ListFilter } from "../api/types";
import { scoreOf, type Row } from "./data";
import { accepted, lookOrder } from "./grade";

/** "relevant": accepted (grade 3 or 4); "look": grade 2; "angle": rejected with a direct or indirect gist angle. */
export type Filter = ListFilter;
export type Sort = "grade" | "decided" | "case";

const CASE_RE = /^(\d*[A-Z]+)_(\d+)\/(\d{4})$/;

/** Order of case numbers: chamber prefix (for example "8C"), then year, then number, all numerically. */
export function compareCase(a: string, b: string): number {
  const x = CASE_RE.exec(a);
  const y = CASE_RE.exec(b);
  if (!x || !y) return a.localeCompare(b, "de", { numeric: true });
  return x[1].localeCompare(y[1], "de", { numeric: true }) || Number(x[3]) - Number(y[3]) || Number(x[2]) - Number(y[2]);
}

/** Acts that nearly every ruling cites (procedure, constitution): a row does not repeat them. */
const COMMON_ACTS = new Set(["BGG", "BV", "VwVG", "let"]);

/** The acts that the court applies most, without the common ones: the tags of a row. */
export function mainActs(laws: Record<string, number>, limit = 3): string[] {
  return Object.entries(laws)
    .filter(([act]) => !COMMON_ACTS.has(act))
    .toSorted((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))
    .slice(0, limit)
    .map(([act]) => act);
}

export function matches(row: Row, filter: Filter): boolean {
  if (filter === "angle") return !accepted(row.effective) && (row.angle === "direct" || row.angle === "indirect");
  return filter === "all" || (filter === "relevant" ? accepted(row.effective) : row.effective === 2);
}

/** A rejected ruling whose gist sees a direct angle for Suva: a hint to open it first. It never changes the grade. */
export function needsCheck(row: Row): boolean {
  return !accepted(row.effective) && row.angle === "direct";
}

/** The order of the grade column: the grade; inside grade 2 the gist angle and the near signal; then the score. */
export function compareGrade(a: Row, b: Row): number {
  return (
    a.effective - b.effective ||
    lookOrder(b, b.effective) - lookOrder(a, a.effective) ||
    scoreOf(a) - scoreOf(b)
  );
}

/** The rows of a filter in the chosen order. Equal grades and scores show the older ruling first. */
export function sortRows(rows: Row[], filter: Filter, sort: { by: Sort; down: boolean }): Row[] {
  const sign = sort.down ? -1 : 1;
  return rows
    .filter((row) => matches(row, filter))
    .toSorted((a, b) =>
      sort.by === "grade"
        ? sign * compareGrade(a, b) || a.decided.localeCompare(b.decided)
        : sort.by === "decided"
          ? sign * a.decided.localeCompare(b.decided)
          : sign * compareCase(a.case, b.case),
    );
}

/** The work state of an accepted ruling; a rejected ruling shows its grade instead. */
export function stateOf(row: Row): "approved" | "draft" | "pending" | "rejected" {
  if (row.decision?.approved_at) return "approved";
  if (!accepted(row.effective)) return "rejected";
  return row.summarised ? "draft" : "pending";
}

/** Keys typed here belong to the field or the floating layer, not to the list. */
export function ownsKeys(target: EventTarget | null): boolean {
  const element = target instanceof Element ? target : null;
  if (!element) return false;
  return Boolean(
    element.closest("input, textarea, select, [contenteditable=''], [contenteditable='true'], [role=dialog], [role=menu]") ||
      (element instanceof HTMLElement && element.isContentEditable),
  );
}
