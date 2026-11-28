// The relevance rules: the grade of a ruling under other weights, and what a change of the weights moves.

import type { Decision, Feature, Grade } from "../api/types";
import type { Row } from "./data";
import { emptyCounts } from "./grade";

export type FeatureId = Feature["name"];

export interface Settings {
  weights: Record<FeatureId, number>;
  cutoff: number;
  review: number;
  /** The features together count at most this much. */
  cap: number;
}

export interface Move {
  row: Row;
  from: Grade;
  to: Grade;
}

/** The relevance threshold cannot go below 10 points; the review threshold stays 5 points below it. */
export const MIN_CUTOFF = 0.1;
const GAP = 0.05;

export function round(value: number): number {
  return Math.round(value * 100) / 100;
}

/** Grade 2 or 1 of an excluded ruling: worth a look when the gist sees an angle for Suva or it is near Suva's areas. */
function excludedGrade(row: Row): Grade {
  return row.angle === "direct" || row.angle === "indirect" || row.near ? 2 : 1;
}

/** The grade of a ruling under the settings, by the same rules as the API (suva.api.repository). */
export function gradeOf(row: Row, settings: Settings): Grade {
  // A rule decides first: it excludes (no score) or includes the ruling, whatever the weights.
  if (row.score === null) return excludedGrade(row);
  if (row.rule) return 4;
  const w = settings.weights;
  let baseline = w[`branch_${row.branch}`];
  if (row.bge_planned) baseline += w.bge_planned;
  if (row.bench >= 5) baseline += w.bench_five;
  if (row.suva_party) baseline += w.suva_party;
  let score = Math.min(baseline, settings.cap);
  if (row.assessed) score += row.score - row.baseline;
  // The API compares the score to two decimals.
  score = round(score);
  // From the cut-off, the triage harness decides between 4 (it keeps the ruling) and 3, as in the API.
  if (score >= settings.cutoff) return row.triage === "keep" ? 4 : 3;
  return score >= settings.review ? 2 : excludedGrade(row);
}

/** A new relevance threshold; the review threshold follows it down. */
export function withCutoff(settings: Settings, value: number): Settings {
  const cutoff = Math.max(MIN_CUTOFF, value);
  return { ...settings, cutoff, review: Math.max(0, Math.min(settings.review, round(cutoff - GAP))) };
}

/** A new review threshold, kept below the relevance threshold. */
export function withReview(settings: Settings, value: number): Settings {
  return { ...settings, review: Math.max(0, Math.min(value, round(settings.cutoff - GAP))) };
}

export function sameSettings(a: Settings, b: Settings, ids: FeatureId[]): boolean {
  return (
    round(a.cutoff) === round(b.cutoff) &&
    round(a.review) === round(b.review) &&
    ids.every((id) => round(a.weights[id]) === round(b.weights[id]))
  );
}

/** The counts today and with the settings, and the rulings that change grade. The lawyer's own grades stay. */
export function effectOf(rows: Row[], settings: Settings) {
  const before = emptyCounts();
  const after = emptyCounts();
  const moves: Move[] = [];
  for (const row of rows) {
    const from = row.effective;
    const to = row.decision?.grade ? row.effective : gradeOf(row, settings);
    before[from] += 1;
    after[to] += 1;
    if (from !== to) moves.push({ row, from, to });
  }
  return { before, after, moves };
}

/** The rulings that the lawyer corrected (a grade or an edited summary), the newest first. */
export function correctionsOf(rows: Row[]): { row: Row; decision: Decision; at: string }[] {
  return rows
    .flatMap((row) => {
      const decision = row.decision;
      return decision && (decision.grade || decision.text_de || decision.text_fr)
        ? [{ row, decision, at: decision.history.at(-1)?.at ?? "" }]
        : [];
    })
    .toSorted((a, b) => b.at.localeCompare(a.at));
}
