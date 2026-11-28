import { describe, expect, it } from "vitest";
import type { Claim, Paragraph, RulingDetail } from "../api/types";
import { actsCited, cited, claimQuote, firstNumber, guillemets, previewOf, REF_RE, rulesOfLaw, sections } from "./citations";

const paragraph = (id: string, section: string, reference: string, text = "Text"): Paragraph => ({ id, section, reference, text }) as Paragraph;
const claim = (id: string, kind: string, principal: boolean, reference = "E. 4.2"): Claim =>
  ({ id, kind, principal, text: id, quotes: [{ paragraph: "p", reference, text: `quote ${id}`, verified: true }] }) as unknown as Claim;
const detail = (paragraphs: Paragraph[], claims: Claim[] = []) =>
  ({ paragraphs, knowledge: { claims, gaps: [] } }) as unknown as RulingDetail;

describe("citations", () => {
  it("finds the citations in a text and their first number", () => {
    const parts = "Siehe E. 4.1 und 5 sowie consid. 2.2-2.4.".split(REF_RE);
    expect(parts.filter((_, index) => index % 2 === 1)).toEqual(["E. 4.1 und 5", "consid. 2.2-2.4"]);
    expect(firstNumber("E. 4.1 und 5")).toBe("4.1");
  });

  it("previews the cited considerations: one with its sub-paragraphs, a list or a range", () => {
    const ruling = detail([
      paragraph("1", "facts", "E. 4"),
      paragraph("2", "considerations", "E. 4.1"),
      paragraph("3", "considerations", "E. 4.2"),
      paragraph("4", "considerations", "E. 5"),
      paragraph("5", "considerations", "E. 6"),
    ]);
    const ids = (citation: string) => cited(ruling, citation).map((found) => found.id);
    expect(ids("E. 4")).toEqual(["2", "3"]);
    expect(ids("E. 4.2 und 6")).toEqual(["3", "5"]);
    expect(ids("E. 4.2–6")).toEqual(["3", "4", "5"]);
    expect(previewOf(ruling, "E. 9")).toBeNull();
  });

  it("takes the quote of a rule of law before a principal claim", () => {
    const ruling = detail([], [claim("a", "finding", true), claim("b", "rule_of_law", false)]);
    expect(claimQuote(ruling, "4")?.text).toBe("quote b");
  });

  it("orders the rules of law principal first, then as in the ruling", () => {
    const claims = [claim("a", "rule_of_law", false), claim("b", "finding", true), claim("c", "rule_of_law", true)];
    expect(rulesOfLaw(claims).map((item) => item.id)).toEqual(["c", "a"]);
  });

  it("keeps the eight most cited acts", () => {
    const laws = Object.fromEntries(["UVG", "ATSG", "AufRBGer", "a", "IVG", "BGG", "ZGB", "OR", "KVG", "AHVG"].map((law, at) => [law, at]));
    expect(actsCited(laws).map(([law]) => law)).toEqual(["AHVG", "KVG", "OR", "ZGB", "BGG", "IVG", "AufRBGer", "ATSG"]);
  });

  it("groups paragraphs in runs of one section", () => {
    const runs = sections([paragraph("1", "facts", ""), paragraph("2", "facts", ""), paragraph("3", "considerations", "")]);
    expect(runs.map((run) => [run.section, run.items.length])).toEqual([
      ["facts", 2],
      ["considerations", 1],
    ]);
  });

  it("cuts a quote", () => {
    expect(guillemets("abcdef", 3)).toBe("«abc…»");
  });
});
