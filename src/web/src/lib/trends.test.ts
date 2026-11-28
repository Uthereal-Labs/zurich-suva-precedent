import { describe, expect, it } from "vitest";
import type { Decision } from "../api/types";
import { growth, minutesOf, monthlyHours, winRate } from "./trends";
import { makeRow } from "./testing";

describe("trends", () => {
  it("reads whole minutes from 0 to 600", () => {
    expect([minutesOf(""), minutesOf("12.7"), minutesOf("9000"), minutesOf("x")]).toEqual([0, 12, 600, 0]);
  });

  it("counts the hours of screening and of each drafted or approved summary per month", () => {
    const rows = [
      makeRow({ decided: "2026-04-02", summarised: true }),
      makeRow({ decided: "2026-04-03", decision: { approved_at: "2026-05-01" } as Decision }),
      makeRow({ decided: "2026-05-04" }),
    ];
    const months = monthlyHours(
      [
        { month: "2026-04", rulings: 30 },
        { month: "2026-05", rulings: 10 },
      ],
      rows,
      2,
      60,
    );
    expect(months.map((month) => [month.written, month.hours])).toEqual([
      [2, 3],
      [0, 20 / 60],
    ]);
  });

  it("rates the wins and ranks the growing topics", () => {
    expect(winRate({ win: 1, partial: 1, loss: 2 })).toBe(25);
    const topics = growth([
      { topic: "pension", counts: [2, 2, 2, 6] },
      { topic: "causality", counts: [4, 4, 4, 2] },
      { topic: "integrity", counts: [1, 1, 1, 1] },
    ]);
    expect(topics.map((topic) => [topic.topic, topic.change])).toEqual([
      ["pension", 200],
      ["causality", -50],
    ]);
  });
});
