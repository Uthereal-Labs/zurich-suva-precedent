import { describe, expect, it } from "vitest";
import { compareCase, mainActs, needsCheck, sortRows, stateOf } from "./briefing";
import { makeRow } from "./testing";

describe("briefing list", () => {
  it("orders case numbers by chamber, year and number", () => {
    const cases = ["9C_2/2025", "8C_10/2025", "8C_9/2025", "8C_1/2026"];
    expect(cases.toSorted(compareCase)).toEqual(["8C_9/2025", "8C_10/2025", "8C_1/2026", "9C_2/2025"]);
  });

  it("filters by grade and sorts by grade, then score, the older ruling first on a tie", () => {
    const rows = [
      makeRow({ case: "a", score: 0.5, decided: "2026-05-01", effective: 3 }),
      makeRow({ case: "b", score: 0.4, effective: 4 }),
      makeRow({ case: "c", score: 0.5, decided: "2026-04-01", effective: 3 }),
      makeRow({ case: "d", score: 1, effective: 2 }),
    ];
    expect(sortRows(rows, "relevant", { by: "grade", down: true }).map((row) => row.case)).toEqual(["b", "c", "a"]);
    expect(sortRows(rows, "look", { by: "grade", down: true }).map((row) => row.case)).toEqual(["d"]);
  });

  it("sorts grade 2 by the angle of the gist, then the near signal", () => {
    const rows = [
      makeRow({ case: "far", score: 0.45, effective: 2 }),
      makeRow({ case: "near", near: true, effective: 2 }),
      makeRow({ case: "indirect", angle: "indirect", effective: 2 }),
      makeRow({ case: "direct", angle: "direct", effective: 2 }),
    ];
    expect(sortRows(rows, "look", { by: "grade", down: true }).map((row) => row.case)).toEqual(["direct", "indirect", "near", "far"]);
  });

  it("filters the rejected rulings with a gist angle and flags the direct ones for a check", () => {
    const rows = [
      makeRow({ case: "kept", angle: "direct", effective: 4 }),
      makeRow({ case: "direct", angle: "direct", effective: 2 }),
      makeRow({ case: "indirect", angle: "indirect", effective: 1 }),
      makeRow({ case: "none", angle: "none", effective: 2 }),
    ];
    expect(sortRows(rows, "angle", { by: "grade", down: true }).map((row) => row.case)).toEqual(["direct", "indirect"]);
    expect(rows.filter(needsCheck).map((row) => row.case)).toEqual(["direct"]);
  });

  it("names the state of a row", () => {
    expect(stateOf(makeRow({ effective: 2 }))).toBe("rejected");
    expect(stateOf(makeRow({ effective: 3, summarised: true }))).toBe("draft");
    expect(stateOf(makeRow({ effective: 4 }))).toBe("pending");
  });

  it("names the main acts of a ruling without the procedural ones", () => {
    expect(mainActs({ BGG: 11, UVV: 7, UVG: 6, ATSG: 6, let: 1 })).toEqual(["UVV", "ATSG", "UVG"]);
  });
});
