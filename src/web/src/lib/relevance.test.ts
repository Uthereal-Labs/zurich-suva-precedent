import { describe, expect, it } from "vitest";
import type { Feature, Rules } from "../api/types";
import { featureFigures, scoreParts } from "./relevance";

const feature = (name: string, value: number, met: boolean) => ({ name, points: value, met }) as Feature;

describe("scoreParts", () => {
  it("caps the features and gives the rest to the assessment", () => {
    const parts = scoreParts(2.5, [feature("a", 0.6, true), feature("b", 0.6, true), feature("c", 0.15, false)], 100);
    expect([parts.featureSum, parts.featurePoints, parts.agentPoints]).toEqual([120, 100, 150]);
    expect(parts.unmet.map((item) => item.name)).toEqual(["c"]);
  });
});

describe("featureFigures", () => {
  it("gives a branch feature the share that Suva kept, and other features no figures", () => {
    const rules = { branches: [{ branch: "accident", rulings: 86, kept: 59 }] } as Rules;
    expect(featureFigures("branch_accident", rules)).toEqual({ k: 59, n: 86 });
    expect(featureFigures("suva_party", rules)).toBeUndefined();
  });
});
