import { describe, expect, it } from "vitest";
import type { LegalRule } from "../api/types";
import { shownRules } from "./legalRules";

function rule(fields: Partial<LegalRule>): LegalRule {
  return {
    id: "c1",
    kind: "rule_of_law",
    text: "Ein Unfall muss adäquat sein.",
    quotes: [],
    principal: true,
    status: "restated",
    scope: null,
    force: null,
    norms: [],
    concepts: [],
    precedents: [],
    case: "8C_1/2026",
    decided: "2026-04-01",
    transferability: "direct",
    ...fields,
  };
}

describe("shownRules", () => {
  it("puts transferable rules first, then rules that move case law, then the newest", () => {
    const rules = [
      rule({ case: "a", transferability: "indirect" }),
      rule({ case: "b", status: "restated", decided: "2026-05-01" }),
      rule({ case: "c", status: "changed" }),
      rule({ case: "d", status: "restated", decided: "2026-06-01" }),
    ];
    expect(shownRules(rules, () => true, "all", "").map((r) => r.case)).toEqual(["c", "d", "b", "a"]);
  });

  it("keeps the rules of the period that match the reach and the text", () => {
    const rules = [rule({ case: "a", concepts: ["Kausalität"] }), rule({ case: "b" }), rule({ case: "c", transferability: "indirect" })];
    expect(shownRules(rules, (caseNo) => caseNo !== "b", "direct", "kausal").map((r) => r.case)).toEqual(["a"]);
  });
});
