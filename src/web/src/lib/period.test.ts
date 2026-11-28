import { describe, expect, it } from "vitest";
import { monthName, periodLabel } from "./period";

const month = (iso: string) => monthName(iso, "de");
const date = (iso: string, long?: boolean) => (long ? `long ${iso}` : iso);

describe("periodLabel", () => {
  it("names a month, a day, a part of a month and two dates", () => {
    expect(periodLabel({ from: "2026-05-01", to: "2026-05-31" }, "de", month, date)).toBe("Mai 2026");
    expect(periodLabel({ from: "2026-04-07", to: "2026-04-07" }, "de", month, date)).toBe("long 2026-04-07");
    expect(periodLabel({ from: "2026-05-01", to: "2026-05-15" }, "de", month, date)).toBe("1.–15. Mai 2026");
    expect(periodLabel({ from: "2026-05-01", to: "2026-05-15" }, "fr", month, date)).toBe("1–15 Mai 2026");
    expect(periodLabel({ from: "2026-04-28", to: "2026-05-02" }, "de", month, date)).toBe("2026-04-28 – 2026-05-02");
  });

  it("names a month from a date or a month key", () => {
    expect([monthName("2026-06-30", "fr"), monthName("2026-06", "en")]).toEqual(["juin", "June"]);
  });
});
