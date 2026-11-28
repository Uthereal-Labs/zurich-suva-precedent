import { describe, expect, it } from "vitest";
import type { SignalKind } from "../api/types";
import { findsPrecedent, hasSignal, movingSignals, precedents, signalFilter } from "./precedents";
import { makeRow } from "./testing";

const signals = (...kinds: SignalKind[]) => kinds.map((kind) => ({ kind, reference: "", quote: "", precedents: ["BGE 145 V 2"], source: "wording" as const }));

describe("precedents", () => {
  it("keeps the rulings with a sign of case law, the strongest sign first, then by score", () => {
    const rows = [
      makeRow({ case: "a", signals: signals("leading"), score: 0.9 }),
      makeRow({ case: "b", signals: signals("change", "leading"), score: 0.1 }),
      makeRow({ case: "c", signals: signals("leading"), score: 1.2 }),
      makeRow({ case: "d", signals: [] }),
    ];
    expect(precedents(rows).map((row) => row.case)).toEqual(["b", "c", "a"]);
  });

  it("raises the alert only for a change or a specification, not for a BGE mark or a confirmation", () => {
    expect(movingSignals(makeRow({ signals: signals("leading", "confirm") }))).toEqual([]);
    expect(movingSignals(makeRow({ signals: signals("specify", "leading") })).map((signal) => signal.kind)).toEqual(["specify"]);
  });

  it("filters by the kind of sign and finds a ruling by its precedents or the acts it cites", () => {
    const row = makeRow({ signals: signals("specify"), laws_cited: { UVG: 2 } });
    expect([hasSignal(row, signalFilter("specify")), hasSignal(row, signalFilter("change")), hasSignal(row, signalFilter("x"))]).toEqual([
      true,
      false,
      true,
    ]);
    expect([findsPrecedent(row, "bge 145"), findsPrecedent(row, "ATF 145"), findsPrecedent(row, "LAA"), findsPrecedent(row, "ATSG")]).toEqual([
      true,
      true,
      true,
      false,
    ]);
  });
});
