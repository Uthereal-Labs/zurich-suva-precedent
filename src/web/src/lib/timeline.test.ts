import { describe, expect, it } from "vitest";
import { boundsOf, buildDays, changedCases, isoWeek, ordered, squareAt, sumDays } from "./timeline";
import { makeRow } from "./testing";

describe("buildDays", () => {
  it("runs from the first to the last day with data, with a gap before each Monday", () => {
    const rows = [
      makeRow({ decided: "2026-04-01", effective: 4 }),
      makeRow({ decided: "2026-04-01", effective: 1 }),
      makeRow({ decided: "2026-04-01", effective: 2 }),
      makeRow({ decided: "2026-05-04", effective: 3 }),
    ];
    const { days, months, span } = buildDays(rows);
    expect(days[0]).toMatchObject({ iso: "2026-04-01", position: 0, rejected: 1 });
    expect(days[0].kept).toHaveLength(1);
    // Below the axis, grade 2 (worth a look) and grade 1 are counted apart.
    expect(days[0].look).toHaveLength(1);
    // Wednesday 1 April to Friday 3 April, then Monday 6 April after the gap.
    expect(days[3]).toMatchObject({ iso: "2026-04-06", position: 3.45 });
    expect(days.at(-1)?.iso).toBe("2026-05-04");
    expect(days.at(-1)?.kept).toHaveLength(1);
    // May is cut short by the data: it covers 1 May (a Friday) to 4 May only.
    expect(months.map((month) => [month.iso, month.end, month.label])).toEqual([
      ["2026-04-01", "2026-04-30", "2026-04-01"],
      ["2026-05-01", "2026-05-04", "2026-05-01"],
    ]);
    expect(span).toBeCloseTo(24 + 5 * 0.45);
  });

  it("numbers the weeks", () => {
    const { weeks } = buildDays([makeRow({ decided: "2026-04-14", effective: 4 })]);
    expect(weeks).toEqual([{ iso: "2026-04-14", position: 0, end: "2026-04-14", number: 16 }]);
    expect(boundsOf([])).toBeNull();
  });
});

describe("timeline helpers", () => {
  it("counts ISO weeks across the turn of the year", () => {
    expect(isoWeek(new Date(2026, 3, 13))).toBe(16);
    expect(isoWeek(new Date(2027, 0, 1))).toBe(53);
  });

  it("finds the square under a point, counted from the axis up", () => {
    const [a, b, c] = [makeRow({ case: "a", effective: 4 }), makeRow({ case: "b", effective: 3 }), makeRow({ case: "c", effective: 2 })];
    const day = { iso: "2026-04-01", position: 0, kept: [a, b], look: [c], rejected: 0 };
    expect(squareAt(day, 2, 8, 1.5)?.case).toBe("a");
    expect(squareAt(day, 8.8, 8, 1.5)).toBeNull();
    expect(squareAt(day, 10, 8, 1.5)?.case).toBe("b");
    // Grade 2 has no square: it is part of the bar below the axis.
    expect(squareAt(day, 20, 8, 1.5)).toBeNull();
  });

  it("sums the days of a period and orders the ends of a drag", () => {
    const { days } = buildDays([makeRow({ decided: "2026-04-01", effective: 4 }), makeRow({ decided: "2026-04-03" })]);
    expect(sumDays(days, ordered("2026-04-03", "2026-04-01"))).toEqual({ days: 3, kept: 1, look: 0, rejected: 1 });
  });

  it("finds the rulings whose grade changed", () => {
    const before = [makeRow({ case: "a", effective: 2 }), makeRow({ case: "b", effective: 2 })];
    const after = [makeRow({ case: "a", effective: 3 }), makeRow({ case: "b", effective: 2 })];
    expect([...changedCases(before, after)]).toEqual(["a"]);
  });
});
