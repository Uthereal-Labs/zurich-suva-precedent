// The figures of the Trends page. The API counts the corpus (suva.trends); these functions only combine its counts.

import type { Tally, Trends } from "../api/types";
import type { Row } from "./data";

export const MAX_MINUTES = 600;
/** Topics with fewer rulings than this over the quarters do not show a growth figure. */
const MIN_TOPIC = 8;

/** Whole minutes from 0 to 600. An empty field counts as 0, so the result never shows NaN. */
export function minutesOf(text: string): number {
  const value = Math.trunc(Number(text));
  return Number.isFinite(value) ? Math.min(MAX_MINUTES, Math.max(0, value)) : 0;
}

export interface MonthHours {
  month: string;
  rulings: number;
  /** Summaries that the Writer drafted or that an expert approved in that month. */
  written: number;
  hours: number;
}

/** The expert hours saved each month: every ruling screened, every summary written. */
export function monthlyHours(months: Trends["months"], rows: Row[], screen: number, summary: number): MonthHours[] {
  const written = new Map<string, number>();
  for (const row of rows) {
    if (!row.summarised && !row.decision?.approved_at) continue;
    const month = row.decided.slice(0, 7);
    written.set(month, (written.get(month) ?? 0) + 1);
  }
  return months.map(({ month, rulings }) => {
    const count = written.get(month) ?? 0;
    return { month, rulings, written: count, hours: (rulings * screen + count * summary) / 60 };
  });
}

/** The share of wins, in percent. */
export function winRate(tally: Tally): number {
  const total = tally.win + tally.partial + tally.loss;
  return total ? Math.round((tally.win / total) * 100) : 0;
}

/** The topics with enough rulings, the fastest growth first: the last quarter against the average of the others. */
export function growth(topics: Trends["topics"]): (Trends["topics"][number] & { change: number })[] {
  return topics
    .filter((topic) => topic.counts.reduce((a, b) => a + b, 0) >= MIN_TOPIC)
    .map((topic) => {
      const before = topic.counts.slice(0, -1);
      const average = before.reduce((a, b) => a + b, 0) / Math.max(1, before.length);
      const last = topic.counts.at(-1) ?? 0;
      return { ...topic, change: average ? Math.round(((last - average) / average) * 100) : 0 };
    })
    .toSorted((a, b) => b.change - a.change);
}
