import { describe, expect, it } from "vitest";
import { appLink, blocks, caseOf, keyed, seconds, shownArguments } from "./answer";

describe("answer", () => {
  it("reads paragraphs, lists, bold text and citation marks", () => {
    expect(blocks("Zwei Urteile. [1][2]\n\n- **8C_609/2025** — publiziert [1]\n- 8C_571/2025")).toEqual([
      {
        kind: "paragraph",
        inlines: [
          { kind: "text", text: "Zwei Urteile. " },
          { kind: "cite", index: 1 },
          { kind: "cite", index: 2 },
        ],
      },
      {
        kind: "list",
        items: [
          [
            { kind: "strong", text: "8C_609/2025" },
            { kind: "text", text: " — publiziert " },
            { kind: "cite", index: 1 },
          ],
          [{ kind: "text", text: "8C_571/2025" }],
        ],
      },
    ]);
  });

  it("shows durations and the arguments that say something", () => {
    expect([seconds(412), seconds(12_400)]).toEqual(["0.4 s", "12 s"]);
    expect(shownArguments({ quarter: "2026-Q2", grade: null, text: "", offset: 0, branch: "accident" })).toEqual([
      ["quarter", "2026-Q2"],
      ["branch", "accident"],
    ]);
  });

  it("links a ruling or a list filter in the Briefing", () => {
    expect(caseOf("8C_107-2026")).toBe("8C_107/2026");
    expect(appLink({ ruling: "8C_107-2026", filter: "" })).toBe("/?u=8C_107%2F2026");
    expect(appLink({ ruling: "", filter: "look" })).toBe("/?f=look");
  });

  it("keys repeated content apart", () => {
    expect(keyed(["a", "b", "a"], (text) => text).map(({ key }) => key)).toEqual(["a", "b", "a#2"]);
  });
});
