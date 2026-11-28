import { describe, expect, it } from "vitest";
import type { Decision } from "../api/types";
import { correctionsOf, effectOf, gradeOf, sameSettings, withCutoff, withReview, type Settings } from "./rules";
import { makeRow } from "./testing";

const settings: Settings = {
  weights: { branch_accident: 0.6, branch_invalidity: 0.15, branch_other: 0.05, bge_planned: 0.25, bench_five: 0.15, suva_party: 0.05 },
  cutoff: 0.5,
  review: 0.35,
  cap: 1,
};
const decision = (fields: Partial<Decision>) => ({ grade: null, text_de: null, text_fr: null, history: [], ...fields }) as Decision;
const gradedAt = (time: string) => decision({ grade: 4, history: [{ at: time }] as Decision["history"] });

describe("rules", () => {
  it("grades a ruling with the weights, the triage and the near signals", () => {
    expect(gradeOf(makeRow({ branch: "accident", score: 0.6, baseline: 0.6, triage: "keep" }), settings)).toBe(4);
    expect(gradeOf(makeRow({ branch: "accident", score: 0.6, triage: "leave_out" }), settings)).toBe(3);
    expect(gradeOf(makeRow({ branch: "accident", score: 0.6, triage: "unsure" }), settings)).toBe(3);
    expect(gradeOf(makeRow({ score: null, rule: "outside" }), settings)).toBe(1);
    expect(gradeOf(makeRow({ score: null, rule: "outside", near: true }), settings)).toBe(2);
    expect(gradeOf(makeRow({ branch: "other", score: 0.1, angle: "indirect" }), settings)).toBe(2);
    expect(gradeOf(makeRow({ branch: "invalidity", score: 0 }), { ...settings, weights: { ...settings.weights, branch_invalidity: 0.4 } })).toBe(2);
    // The features count at most the cap: 0.6 + 0.25 is 0.7 with a cap of 0.7, under a cut-off of 0.75.
    const bge = makeRow({ branch: "accident", bge_planned: true, score: 0.6, baseline: 0.6 });
    expect(gradeOf(bge, { ...settings, cutoff: 0.75, cap: 0.7 })).toBe(2);
  });

  it("keeps the lawyer's grades and lists the moves", () => {
    const rows = [
      makeRow({ case: "a", branch: "accident", score: 0.6, effective: 1 }),
      makeRow({ case: "b", branch: "accident", score: 0.6, effective: 1, decision: decision({ grade: 1 }) }),
    ];
    const effect = effectOf(rows, settings);
    expect(effect.moves.map((move) => [move.row.case, move.to])).toEqual([["a", 3]]);
    expect(effect.after).toEqual({ 4: 0, 3: 1, 2: 0, 1: 1 });
  });

  it("compares settings to two decimals", () => {
    expect(sameSettings(settings, { ...settings, cutoff: 0.501 }, ["branch_accident"])).toBe(true);
  });

  it("lists the corrections, the newest first", () => {
    const rows = [makeRow({ case: "a", decision: gradedAt("2026-01-01") }), makeRow({ case: "b" }), makeRow({ case: "c", decision: gradedAt("2026-02-01") })];
    expect(correctionsOf(rows).map((item) => item.row.case)).toEqual(["c", "a"]);
  });

  it("keeps the review threshold 5 points below the relevance threshold", () => {
    expect(withCutoff(settings, 0.05)).toMatchObject({ cutoff: 0.1, review: 0.05 });
    expect(withReview(settings, 0.9).review).toBe(0.45);
  });
});
