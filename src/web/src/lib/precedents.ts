// The page "Changes in case law": the rulings with a sign of case law, the strongest sign first (the API lists the
// signals of a row strongest first), then by score; the filter by kind of sign and the search.

import type { Signal, SignalKind } from "../api/types";
import { scoreOf, type Row } from "./data";
import { germanAct } from "./lawLinks";

/** The strongest sign first: it names the alert. */
export const SIGNAL_ORDER: SignalKind[] = ["change", "specify", "leading", "confirm"];

/** The signs that raise the red alert in the pane: the court changes or specifies case law. A BGE mark alone
 * ("leading") or a confirmation does not. */
export function movingSignals(row: Row): Signal[] {
  return row.signals.filter((signal) => signal.kind !== "leading" && signal.kind !== "confirm");
}

function rank(row: Row): number {
  return SIGNAL_ORDER.indexOf(row.signals[0].kind);
}

export function precedents(rows: Row[]): Row[] {
  return rows.filter((row) => row.signals.length > 0).toSorted((a, b) => rank(a) - rank(b) || scoreOf(b) - scoreOf(a));
}

export type SignalFilter = "all" | SignalKind;

export function signalFilter(value: string | null): SignalFilter {
  return SIGNAL_ORDER.find((kind) => kind === value) ?? "all";
}

export function hasSignal(row: Row, filter: SignalFilter): boolean {
  return filter === "all" || row.signals.some((signal) => signal.kind === filter);
}

/** The search: case number, subject, area, what the ruling decides, the acts it cites and the precedents. Each word
 * must match; an act in French or Italian ("LAI") and "ATF" find their German form. */
export function findsPrecedent(row: Row, query: string): boolean {
  const precedentsOf = row.signals.flatMap((signal) => signal.precedents);
  const text = [row.case, row.subject, row.area, row.contribution ?? "", ...Object.keys(row.laws_cited), ...precedentsOf].join(" ").toLowerCase();
  const words = query.toLowerCase().split(/\s+/).filter(Boolean);
  return words.every((word) => text.includes(word) || text.includes((germanAct(word) ?? (word === "atf" ? "bge" : word)).toLowerCase()));
}
